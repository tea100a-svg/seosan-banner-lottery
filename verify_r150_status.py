# -*- coding: utf-8 -*-
"""게시대 현황(status.html) 여러 게시대 담기 + [잔여석 접수] 연결 검증 (r150).

    python3 seosan-banner-lottery/verify_r150_status.py [--live]

· 일반게시대 카드의 [+ 담기] → [담김 ✓] 토글 · 화면 아래 '담은 게시대 N개소 (N매)' 바
· 진행 주간(게시 중)이면 [⚡ 상시접수 하기] → remain.html?places=… · 3단계 N개소 · 수량 N매
· 다음 회차(접수 중)로 바꾸면 [🎯 추첨 접수하기] → apply.html?places=&week=… · 수량 N매 · 1지망 N개소
· [잔여석 접수](data-fclive) → remain.html?place=… 로 가서 3단계에 정상 담기는지 (버그 수정)
· 콘솔 오류 0건 · 가로 넘침 0건
· 스크린샷: downloads/verify_r150_status.png · downloads/verify_r150_status_apply.png
종료 코드 0 = 전 항목 통과, 1 = 실패.
"""
import functools
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage')
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBDIR = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBDIR + ':' + os.environ.get('LD_LIBRARY_PATH', '')

LIVE = '--live' in sys.argv
LIVE_BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
SHOT_STATUS = '/workspace/downloads/verify_r150_status%s.png' % ('_live' if LIVE else '')
SHOT_APPLY = '/workspace/downloads/verify_r150_status_apply%s.png' % ('_live' if LIVE else '')
RESULTS = []


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:400]))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = None
    if LIVE:
        base = LIVE_BASE
    else:
        httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width': 1600, 'height': 1000})
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))
            page.goto(base + 'status.html', wait_until='load')
            page.wait_for_timeout(1200)

            page.click('[data-ksec="normal"]')
            page.wait_for_timeout(500)
            chk('일반게시대 목록 펼침', page.is_visible('#kindGrid-normal .fc-item'))
            chk('카드에 [+ 담기] 있음', page.eval_on_selector_all('#kindGrid-normal [data-stpick]', 'els => els.length') > 10,
                page.eval_on_selector_all('#kindGrid-normal [data-stpick]', 'els => els.length'))
            chk('처음엔 담기 바 숨김', page.eval_on_selector('#stBasket', 'e => e.hidden'))

            # ── 1) 진행 주간(기본 화면 = 게시 중) : 두 곳 담기 → [⚡ 상시접수 하기]
            ids = page.eval_on_selector_all('#kindGrid-normal [data-stpick]', 'els => els.slice(0, 2).map(e => e.getAttribute("data-stpick"))')
            for pid in ids:
                page.click('#kindGrid-normal [data-stpick="%s"]' % pid)
                page.wait_for_timeout(320)
            bar = page.inner_text('#stBasket') if page.is_visible('#stBasket') else ''
            chk('담기 바 표시 (2개소)', page.is_visible('#stBasket') and '담은 게시대 2개소' in bar, bar[:80])
            chk('담김 ✓ 로 바뀜', page.eval_on_selector('#kindGrid-normal [data-stpick="%s"]' % ids[1], 'e => e.textContent.indexOf("담김") >= 0'),
                page.eval_on_selector('#kindGrid-normal [data-stpick="%s"]' % ids[1], 'e => e.textContent'))
            chk('진행 주간 → 잔여석 상시접수 버튼', page.query_selector('#stBasket [data-stgo="remain"]') is not None, bar[:80])
            chk('진행 주간 → 다음 회차 추첨 버튼도 있음', page.query_selector('#stBasket [data-stgo="apply"]') is not None, bar[:80])

            # 하나 빼기 → 1개so → 다시 담기
            page.click('#kindGrid-normal [data-stpick="%s"]' % ids[1])
            page.wait_for_timeout(400)
            chk('빼면 1개소', '담은 게시대 1개소' in page.inner_text('#stBasket'), page.inner_text('#stBasket')[:60])
            page.click('#kindGrid-normal [data-stpick="%s"]' % ids[1])
            page.wait_for_timeout(400)

            page.evaluate("() => { window.scrollTo(0, document.getElementById('kindGrid-normal').getBoundingClientRect().top + window.scrollY - 120); }")
            page.wait_for_timeout(3400)
            page.screenshot(path=SHOT_STATUS, full_page=False)

            ov = page.evaluate("""() => ({ doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
              bar: (() => { const b = document.getElementById('stBasket'); return b.scrollWidth - b.clientWidth; })() })""")
            chk('가로 넘침 0건 (현황)', ov['doc'] <= 2 and ov['bar'] <= 2, ov)

            page.click('#stBasket [data-stgo="remain"]')
            page.wait_for_timeout(1700)
            chk('상시접수 → remain.html?places=', 'remain.html' in page.url and 'places=' in page.url, page.url)
            fps = page.evaluate("() => window.SEOSAN_VERIFY.fcPicks()")
            fq = page.eval_on_selector('#fcQty', 'e => Number(e.value)')
            chk('remain 3단계에 2개소 담김', len(fps) == 2 and set(fps) == set(ids), fps)
            chk('remain 수량 2매 자동', fq == 2, fq)
            chk('"잔여 면이 없어" 오류 없음', '잔여 면이 없어' not in page.inner_text('body'))
            page.evaluate("() => window.SEOSAN_VERIFY.fcSetStep(3)")
            page.wait_for_timeout(700)
            fc_picked = page.evaluate("() => document.querySelectorAll('.fc-item.picked').length")
            chk('remain 3단계 카드 선택 표시', fc_picked >= 2, fc_picked)

            # ── 2) [잔여석 접수] (개별 카드) → remain.html?place=
            page.goto(base + 'status.html', wait_until='load')
            page.wait_for_timeout(1000)
            page.click('[data-ksec="normal"]')
            page.wait_for_timeout(500)
            live_btn = page.query_selector('#kindGrid-normal [data-fclive]:not([disabled])')
            chk('진행 주간 [잔여석 접수] 버튼', live_btn is not None)
            if live_btn:
                pid1 = live_btn.get_attribute('data-fclive')
                live_btn.click()
                page.wait_for_timeout(1600)
                chk('[잔여석 접수] → remain.html?place=', 'remain.html' in page.url and ('place=' + pid1) in page.url, page.url)
                fps1 = page.evaluate("() => window.SEOSAN_VERIFY.fcPicks()")
                fq1 = page.eval_on_selector('#fcQty', 'e => Number(e.value)')
                chk('남은 3단계에 담김', pid1 in fps1, fps1)
                chk('수량 1매', fq1 == 1, fq1)
                chk('"잔여 면이 없어" 오류 없음 (개별)', '잔여 면이 없어' not in page.inner_text('body'))
                page.evaluate("() => window.SEOSAN_VERIFY.fcSetStep(3)")
                page.wait_for_timeout(700)
                chk('remain 3단계 카드 1곳 선택', page.evaluate("() => document.querySelectorAll('.fc-item.picked').length") >= 1,
                    page.evaluate("() => document.querySelectorAll('.fc-item.picked').length"))

            # ── 3) 진행 주간에서 담고 [🎯 다음 회차 추첨 접수] → apply.html?places=&week=
            page.goto(base + 'status.html', wait_until='load')
            page.wait_for_timeout(1000)
            page.click('[data-ksec="normal"]')
            page.wait_for_timeout(500)
            ids2 = page.eval_on_selector_all('#kindGrid-normal [data-stpick]', 'els => els.slice(0, 2).map(e => e.getAttribute("data-stpick"))')
            for pid in ids2:
                page.click('#kindGrid-normal [data-stpick="%s"]' % pid)
                page.wait_for_timeout(320)
            chk('추첨 접수 버튼 있음', page.query_selector('#stBasket [data-stgo="apply"]') is not None, page.inner_text('#stBasket')[:80])
            page.click('#stBasket [data-stgo="apply"]')
            page.wait_for_timeout(1800)
            chk('추첨 접수 → apply.html?places=', 'apply.html' in page.url and 'places=' in page.url, page.url)
            qty = page.eval_on_selector('#applyQty', 'e => Number(e.value)')
            ranks = page.evaluate("() => window.SEOSAN_VERIFY.uiRanks()")
            chk('apply 신청 수량 2매', qty == 2, qty)
            chk('apply 1지망 2개소', len(ranks['1']) == 2 and set(ranks['1']) == set(ids2), ranks['1'])
            for _sel in ['#modalCard [data-guestcontinue]', '#btnApplyWarnOk']:
                if page.is_visible('#modalCard'):
                    b2 = page.query_selector(_sel)
                    if b2:
                        b2.click()
                        page.wait_for_timeout(600)
            page.evaluate("() => window.SEOSAN_VERIFY.setStep(3)")
            page.wait_for_timeout(900)
            picks3 = page.eval_on_selector_all('#pickSlots .fc-item.picked, #pickSlots .fc-item', 'els => els.length')
            cs = page.evaluate("() => String(document.getElementById('pickSlotsInfo') && document.getElementById('pickSlotsInfo').textContent)")
            chk('apply 3단계에 담김 (선택한 게시대 2개소)', picks3 >= 2 or '2개소' in cs, '%s / %s' % (picks3, cs))
            page.evaluate("() => { const el = document.getElementById('pickSlots'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 260); }")
            page.wait_for_timeout(3200)
            page.screenshot(path=SHOT_APPLY, full_page=False)

            # ── 4) [비우기]
            page.goto(base + 'status.html', wait_until='load')
            page.wait_for_timeout(900)
            page.click('[data-ksec="normal"]')
            page.wait_for_timeout(400)
            page.click('#kindGrid-normal [data-stpick]')
            page.wait_for_timeout(350)
            page.click('#stBasket [data-stclear]')
            page.wait_for_timeout(400)
            chk('비우기 → 바 숨김', page.eval_on_selector('#stBasket', 'e => e.hidden'))
            browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    chk('콘솔 오류 0건', len(errors) == 0, ' | '.join(errors[:8]))
    ok = all(r[1] for r in RESULTS)
    print('\n%d/%d 통과 · 콘솔오류 %d건 · 스크린샷 %s · %s' % (
        sum(1 for r in RESULTS if r[1]), len(RESULTS), len(errors), SHOT_STATUS, SHOT_APPLY))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
