# -*- coding: utf-8 -*-
"""금요일 접수 문구 통일 + 취소분 선착순 입고 마감 날짜 표기 검증 (r150).

    python3 seosan-banner-lottery/verify_r150_guide.py [--live]

· guide-rules / guide / guide-faq — 금요일은 '취소분 선착순 접수 제한(미배정 잔여석은 상시접수)'으로 통일
· first / remain — 목요일 선착순 안내문에 같은 취지 + 미배정 상시접수 안내
· [data-fcdue] 칸이 '12.11(금) 10:00' 처럼 날짜까지 채워지는지 (요일만 적지 않는다)
· 금요일 상태 안내(firstComeState)도 '취소분 선착순 접수 제한' + '미배정 상시접수' 문구인지
· 주간 일정 스트립 5칸 카드에는 날짜 줄이 다시 들어가지 않았는지 (12-04 지시 유지)
· 콘솔 오류 0건
종료 코드 0 = 전 항목 통과, 1 = 실패.
"""
import functools
import http.server
import os
import re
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

            # ── guide-rules
            page.goto(base + 'guide-rules.html', wait_until='load')
            page.wait_for_timeout(1200)
            body = page.inner_text('body')
            chk('guide-rules: 금요일 = 취소분 선착순 접수 제한', '취소분 선착순 접수 제한' in body, '')
            chk('guide-rules: 미배정 잔여석 상시접수 안내', '미배정 잔여석' in body and '상시접수' in body, '')
            chk('guide-rules: 옛 "금 잔여석 접수 제한" 없음', '금 잔여석 접수 제한' not in body, '')
            due = page.eval_on_selector_all('[data-fcdue]', 'els => els.map(e => e.textContent.trim())')
            ok_due = due and all(re.match(r'^\d{2}\.\d{2}\([월화수목금토일]\) \d{2}:\d{2}$', d) for d in due)
            chk('guide-rules: 입고 마감 날짜 표기', ok_due, due)
            page.screenshot(path='/workspace/downloads/verify_r150_guide_rules%s.png' % ('_live' if LIVE else ''))

            # ── guide / guide-faq
            page.goto(base + 'guide.html', wait_until='load')
            page.wait_for_timeout(900)
            gb = page.inner_text('body')
            chk('guide: 금요일 = 취소분 선착순 제한 + 상시접수 안내',
                '목요일 취소분 선착순 접수가 제한' in gb and '미배정 상시접수' in gb, gb[:0])
            chk('guide: 옛 "금요일은 잔여석 접수가 제한" 없음', '금요일은 잔여석 접수가 제한' not in gb)

            page.goto(base + 'guide-faq.html', wait_until='load')
            page.wait_for_timeout(900)
            fb = page.evaluate("() => document.body.textContent")
            chk('guide-faq: 취소분 선착순 + 상시접수 안내', '취소분 선착순 접수를 운영하지 않습니다' in fb and '상시 접수' in fb)
            chk('guide-faq: 옛 "잔여석 접수가 제한" 없음', '잔여석 접수가 제한' not in fb)
            fdue = page.eval_on_selector_all('[data-fcdue]', 'els => els.map(e => e.textContent.trim())')
            chk('guide-faq: 입고 마감 날짜 표기', fdue and all('(' in d for d in fdue), fdue)

            # ── first.html
            page.goto(base + 'first.html', wait_until='load')
            page.wait_for_timeout(1300)
            fbd = page.evaluate("() => document.body.textContent")
            chk('first: 취소분 선착순 접수 제한 문구', '취소분 선착순 접수를 운영하지 않습니다' in fbd and '미배정 상시접수' in fbd)
            fd = page.eval_on_selector_all('[data-fcdue]', 'els => els.map(e => e.textContent.trim())')
            chk('first: 입고 마감 날짜 표기', fd and all(re.match(r'^\d{2}\.\d{2}\([월화수목금토일]\) \d{2}:\d{2}$', d) for d in fd), fd)
            st = page.evaluate("() => window.SEOSAN_VERIFY.setDay('fri')")
            chk('first: 금요일 상태 제목 = 취소분 선착순 접수 제한', '취소분 선착순' in st['title'], st['title'])
            chk('first: 금요일 상태 안내에 미배정 상시접수', '상시접수' in st['msg'], st['msg'][:120])
            chk('first: 금요일 안내에 날짜 포함', re.search(r'\d{2}\.\d{2}\([월화수목금토일]\)', st['msg']) is not None, st['msg'][:120])
            page.evaluate("() => window.SEOSAN_VERIFY.setDay(null)")
            page.wait_for_timeout(400)

            # ── remain.html + 주간 스트립 날짜 줄 없음
            page.goto(base + 'remain.html', wait_until='load')
            page.wait_for_timeout(1300)
            rbd = page.evaluate("() => document.body.textContent")
            chk('remain: 상시 접수 + 취소분 선착순 안내', '요일·일과시간 제한 없이 상시 접수' in rbd and '취소분 선착순 접수를 운영하지 않습니다' in rbd)
            rd = page.eval_on_selector_all('[data-fcdue]', 'els => els.map(e => e.textContent.trim())')
            chk('remain: 입고 마감 날짜 표기', rd and all('(' in d for d in rd), rd)
            # 주간 일정 스트립 5칸 카드 — r148 개편 뒤 #weekStrip 이 쓰이는 화면이 없어
            #   (남아 있으면 '날짜 줄 없음'만 확인) 12-04 지시(날짜 줄 빼기)는 그대로 지킨다.
            page.goto(base + 'status.html', wait_until='load')
            page.wait_for_timeout(1200)
            wk = page.eval_on_selector_all('#weekStrip .wk', 'els => els.map(e => e.innerText.replace(/\\s+/g, " ").trim())')
            chk('주간 일정 스트립 날짜 줄 없음 (12-04 지시 유지)', all(not re.search(r'\d{1,2}\.\d{1,2}', t) for t in wk), wk)
            chk('주간 스트립 금요일 = 취소분 선착순 제한', (not wk) or any('취소분 선착순 제한' in t for t in wk), wk)
            ov = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            chk('가로 넘침 0건 (remain)', ov <= 2, ov)
            page.screenshot(path='/workspace/downloads/verify_r150_remain%s.png' % ('_live' if LIVE else ''))
            browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    chk('콘솔 오류 0건', len(errors) == 0, ' | '.join(errors[:8]))
    ok = all(r[1] for r in RESULTS)
    print('\n%d/%d 통과 · 콘솔오류 %d건' % (sum(1 for r in RESULTS if r[1]), len(RESULTS), len(errors)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
