# -*- coding: utf-8 -*-
"""공문 접수(admin-official.html) 3단계 — 📍 지역(읍면동) 펼침목록 검증 (r150).

    python3 seosan-banner-lottery/verify_r150.py [--live]

· 보기 전환 바(#offViewBar)가 검색창 위에 뜨고 기본이 📍 지역(읍면동)별 인지
· 지역 폴더가 동지역 우선(sortDongs) 순서로 뜨고, 기본은 모두 접힘인지
· 폴더를 펼치면 그 동네 게시대 카드가 0/2 공문 면·구분 배지와 함께 뜨는지
· 카드를 담으면 그 지역 폴더가 열린 채 유지되는지 · 선택 수 반영
· 검색어를 넣으면 해당 동네 폴더가 저절로 펼쳐지고 결과만 남는지
· 📋 구분별로 바꾸면 일반·공문전용·정치행정 3폴더가 되고 담은 게시대 폴더가 열리는지
· 📂 전체 펼치기 / ▾ 전체 접기
· 콘솔 오류 0건 · #offPlaces 가로 넘침 0건 · 등록까지 회귀
· 스크린샷: downloads/verify_r150_dong.png · downloads/verify_r150_kind.png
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
LIVE_URL = 'https://tea100a-svg.github.io/seosan-banner-lottery/admin-official.html'
SHOT_DONG = '/workspace/downloads/verify_r150_dong%s.png' % ('_live' if LIVE else '')
SHOT_KIND = '/workspace/downloads/verify_r150_kind%s.png' % ('_live' if LIVE else '')
RESULTS = []

DONG_ORD = ['동문1동', '동문2동', '부춘동', '석남동', '수석동']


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
        base = LIVE_URL
    else:
        httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d/admin-official.html' % httpd.server_address[1]
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width': 1600, 'height': 1000})
            ctx.add_init_script("try{localStorage.setItem('seosan.officerRole','proxy_staff')}catch(e){}")
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))
            page.goto(base, wait_until='load')
            page.wait_for_timeout(1200)

            page.click('[data-offsample="welfare"]')
            page.wait_for_timeout(400)
            page.click('[data-offstep="2"]')
            page.wait_for_timeout(400)
            page.fill('#offQty', '2')
            page.dispatch_event('#offQty', 'input')
            page.wait_for_timeout(300)
            page.click('[data-offstep="3"]')
            page.wait_for_timeout(600)
            chk('3단계 표시', 'active' in (page.get_attribute('#offStep3', 'class') or ''),
                page.get_attribute('#offStep3', 'class'))

            # ── 보기 전환 바
            chk('보기 바 존재', page.is_visible('#offViewBar'))
            chips = page.eval_on_selector_all('#offViewBar .chip', 'els => els.map(e => e.textContent.trim())')
            chk('보기 칩 2종 (지역·구분)', len(chips) == 2 and '지역' in chips[0] and '구분' in chips[1], chips)
            chk('기본 = 📍 지역(읍면동)별', page.eval_on_selector('#offViewBar [data-offview="dong"]', 'e => e.classList.contains("active")'),
                page.eval_on_selector('#offViewBar .chip.active', 'e => e.textContent'))

            # ── 지역 폴더
            keys = page.eval_on_selector_all('#offPlaces .bs-fold', 'els => els.map(e => e.getAttribute("data-offfold"))')
            names = page.eval_on_selector_all('#offPlaces .bs-fold-t', 'els => els.map(e => e.textContent.trim())')
            counts = page.eval_on_selector_all('#offPlaces .bs-fold-n b', 'els => els.map(e => Number(e.textContent))')
            chk('지역 폴더 15개', len(keys) == 15, '%s / %s' % (len(keys), names))
            chk('동지역이 읍·면보다 앞', names[:5] == DONG_ORD, names[:6])
            chk('지역 폴더 키(d- prefix)', all(k.startswith('d-') for k in keys), keys[:3])
            chk('기본 접힘', page.eval_on_selector_all('#offPlaces .bs-fold-body', 'els => els.every(e => e.hidden)'))
            total_cards = page.eval_on_selector_all('#offPlaces .fc-item[data-offpick]', 'els => els.length')
            chk('전체 게시대 113장', total_cards == 113, total_cards)
            chk('개소 배지 합 ≥ 게시대 수 합', sum(counts) >= 109, sum(counts))

            # ── 동문1동 폴더 펼치기
            page.click('[data-offfoldtoggle="d-동문1동"]')
            page.wait_for_timeout(350)
            chk('동문1동 펼침', not page.eval_on_selector('#offFoldBody-d-동문1동', 'e => e.hidden'))
            chk('다른 동네는 접힘 유지', page.eval_on_selector('#offFoldBody-d-석남동', 'e => e.hidden'))
            d1 = page.eval_on_selector_all('#offFoldBody-d-동문1동 .fc-item', 'els => els.map(e => e.querySelector(".fmain b").textContent)')
            d1_dong = page.eval_on_selector_all('#offFoldBody-d-동문1동 .fc-item .fmain > span', 'els => els.map(e => e.textContent.split(" · ")[0].trim())')
            badge = page.eval_on_selector('#offPlaces .bs-fold[data-offfold="d-동문1동"] .bs-fold-n b', 'e => Number(e.textContent)')
            chk('동문1동 카드 표시', len(d1) >= badge and all(d == '동문1동' for d in d1_dong), '%s장 / 배지 %s개소 · %s' % (len(d1), badge, d1[:2]))
            chk('카드에 공문 면 배지', page.eval_on_selector('#offFoldBody-d-동문1동 .fcount', 'e => /\\d+\\/\\d+/.test(e.textContent) && e.textContent.indexOf("공문 면") >= 0'),
                page.eval_on_selector('#offFoldBody-d-동문1동 .fcount', 'e => e.textContent'))

            # ── 담기
            first_id = page.eval_on_selector('#offFoldBody-d-동문1동 .fc-item[data-offpick]', 'e => e.getAttribute("data-offpick")')
            page.click('#offFoldBody-d-동문1동 .fc-item[data-offpick]')
            page.wait_for_timeout(600)
            if page.is_visible('#modalCard'):
                page.click('#modalCard [data-close]')
                page.wait_for_timeout(300)
            chk('지역 폴더에서 담김', page.eval_on_selector('#offFoldBody-d-동문1동 .fc-item.picked', 'e => !!e'), first_id)
            chk('담은 뒤에도 폴더 열림', not page.eval_on_selector('#offFoldBody-d-동문1동', 'e => e.hidden'))
            chk('선택 수 반영', page.eval_on_selector('#offQtyLine', 'e => e.textContent').strip().startswith('선택 1'),
                page.eval_on_selector('#offQtyLine', 'e => e.textContent'))

            # ── 검색 연동
            page.fill('#offSearchIn', '의료원')
            page.wait_for_timeout(700)
            shown = page.eval_on_selector_all('#offPlaces .bs-fold', 'els => els.map(e => e.getAttribute("data-offfold"))')
            open_now = page.eval_on_selector_all('#offPlaces .bs-fold .bs-fold-body', 'els => els.filter(e => !e.hidden).length')
            hits = page.eval_on_selector_all('#offPlaces .fc-item', 'els => els.length')
            chk('검색 결과 폴더만 남음', len(shown) == 1 and shown[0] == 'd-수석동', shown)
            chk('검색 결과 폴더 자동 펼침', open_now >= 1, open_now)
            chk('검색 결과만 표시', 0 < hits < 20, hits)
            page.fill('#offSearchIn', '')
            page.wait_for_timeout(700)
            chk('검색 해제 시 15개 복귀', page.eval_on_selector_all('#offPlaces .bs-fold', 'els => els.length') == 15)

            # ── 지역별 스크린샷 (동문1동 + 부춘동 펼침 · 위에서부터)
            page.click('[data-offfoldtoggle="d-부춘동"]')
            page.wait_for_timeout(350)
            page.evaluate("() => { document.getElementById('offPlaces').scrollTop = 0; var el = document.getElementById('offViewBar'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 235); }")
            page.mouse.move(800, 960)
            page.wait_for_timeout(3400)
            page.screenshot(path=SHOT_DONG, full_page=False)

            # ── 가로 넘침
            ov = page.evaluate("""() => {
              const box = document.getElementById('offPlaces');
              const bad = [...box.querySelectorAll('*')].filter(e => e.scrollWidth - e.clientWidth > 2 && !e.classList.contains('off-fc-list'));
              return { box: box.scrollWidth - box.clientWidth, doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                       bad: bad.slice(0, 4).map(e => e.className + ':' + (e.scrollWidth - e.clientWidth)) };
            }""")
            chk('가로 넘침 0건', ov['box'] <= 2 and ov['doc'] <= 2 and not ov['bad'], ov)

            # ── 구분별 전환
            page.click('#offViewBar [data-offview="kind"]')
            page.wait_for_timeout(500)
            kk = page.eval_on_selector_all('#offPlaces .bs-fold', 'els => els.map(e => e.getAttribute("data-offfold"))')
            chk('📋 구분별 3폴더', kk == ['normal', 'official', 'political'], kk)
            chk('전환 시 담은 게시대 폴더 열림', not page.eval_on_selector('#offFoldBody-normal', 'e => e.hidden'))
            chk('구분별 칩 active', page.eval_on_selector('#offViewBar [data-offview="kind"]', 'e => e.classList.contains("active")'))
            page.evaluate("() => { document.getElementById('offPlaces').scrollTop = 0; var el = document.getElementById('offViewBar'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 235); }")
            page.mouse.move(800, 960)
            page.wait_for_timeout(3200)
            page.screenshot(path=SHOT_KIND, full_page=False)

            # ── 전체 펼치기 / 접기 (구분별)
            page.click('#offViewBar [data-offfoldall="open"]')
            page.wait_for_timeout(400)
            chk('전체 펼치기', page.eval_on_selector_all('#offPlaces .bs-fold-body', 'els => els.every(e => !e.hidden)'),
                page.eval_on_selector_all('#offPlaces .bs-fold-body', 'els => els.filter(e => !e.hidden).length'))
            page.click('#offViewBar [data-offfoldall="close"]')
            page.wait_for_timeout(400)
            chk('전체 접기', page.eval_on_selector_all('#offPlaces .bs-fold-body', 'els => els.every(e => e.hidden)'))

            # ── 지역별로 되돌아가 다른 동네 게시대를 하나 더 담고 등록까지 (회귀)
            page.click('#offViewBar [data-offview="dong"]')
            page.wait_for_timeout(500)
            page.click('[data-offfoldtoggle="d-석남동"]')
            page.wait_for_timeout(400)
            page.click('#offFoldBody-d-석남동 .fc-item:not(.picked) button[data-offpick]:not([disabled])')
            page.wait_for_timeout(600)
            if page.is_visible('#modalCard'):
                if page.query_selector('#modalCard [data-offnearok]'):
                    page.click('#modalCard [data-offnearok]')
                else:
                    page.click('#modalCard [data-close]')
                page.wait_for_timeout(400)
            chk('둘째 게시대 담김 (2/2매)', page.eval_on_selector('#offQtyLine', 'e => e.textContent').strip().startswith('선택 2'),
                page.eval_on_selector('#offQtyLine', 'e => e.textContent'))
            page.click('[data-offstep="4"]')
            page.wait_for_timeout(400)
            sumtxt = page.inner_text('#offSummary') if page.is_visible('#offSummary') else ''
            chk('4단계 확인 내용', page.is_visible('#offSummary') and '배정 게시대' in sumtxt, sumtxt[:60])
            before = page.eval_on_selector_all('#offTable tbody tr', 'els => els.length')
            page.click('#btnOffAdd')
            page.wait_for_timeout(800)
            after = page.eval_on_selector_all('#offTable tbody tr', 'els => els.length')
            chk('등록 후 목록 1건 증가', after == before + 1, '%s → %s' % (before, after))
            browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    chk('콘솔 오류 0건', len(errors) == 0, ' | '.join(errors[:8]))
    ok = all(r[1] for r in RESULTS)
    print('\n%d/%d 통과 · 콘솔오류 %d건 · 스크린샷 %s · %s' % (
        sum(1 for r in RESULTS if r[1]), len(RESULTS), len(errors), SHOT_DONG, SHOT_KIND))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
