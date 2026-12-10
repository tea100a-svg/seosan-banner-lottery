# -*- coding: utf-8 -*-
"""공문 접수(admin-official.html) 3단계 게시대 선택 — 3종 접힘 폴더 검증.

    python3 seosan-banner-lottery/verify_official_folders.py

· 📋 일반 지정게시대 · 🏛️ 공문전용 저단게시대 · ⚖️ 정치행정 게시대 3개 폴더가 기본 접힘으로 뜨는지
· 폴더를 펼치고 게시대를 담으면 그 폴더가 열린 채 유지되는지
· 게시대·동 검색 시 결과가 있는 폴더가 저절로 펼쳐지는지
· 담기·해제 · 📍 동·단수 팝업이 그대로 동작하는지 · 콘솔 오류 0건
· 스크린샷: downloads/verify_admin_official_folders.png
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

OUT = '/workspace/downloads/verify_admin_official_folders.png'
RESULTS = []


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:300]))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width': 1600, 'height': 1000})
            ctx.add_init_script("try{localStorage.setItem('seosan.officerRole','proxy_staff')}catch(e){}")
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))
            page.goto(base + 'admin-official.html', wait_until='load')
            page.wait_for_timeout(800)

            # 시연용 공문 샘플로 기관·문구·수량 채우고 3단계로
            page.click('[data-offsample="welfare"]')
            page.wait_for_timeout(400)
            page.click('[data-offstep="2"]')
            page.wait_for_timeout(400)
            page.fill('#offQty', '2')
            page.dispatch_event('#offQty', 'input')
            page.wait_for_timeout(300)
            page.click('[data-offstep="3"]')
            page.wait_for_timeout(500)
            chk('3단계 표시', 'active' in (page.get_attribute('#offStep3', 'class') or ''),
                page.get_attribute('#offStep3', 'class'))

            # r150 — 기본 보기는 📍 지역(읍면동)별 이다. 구분별 폴더 검증은 [📋 구분별]로 바꾼 뒤 한다.
            page.click('#offViewBar [data-offview="kind"]')
            page.wait_for_timeout(450)
            folds = page.eval_on_selector_all('#offPlaces .bs-fold', 'els => els.map(e => e.getAttribute("data-offfold"))')
            chk('폴더 3종', folds == ['normal', 'official', 'political'], folds)
            counts = page.eval_on_selector_all('#offPlaces .bs-fold-n b', 'els => els.map(e => Number(e.textContent))')
            # r126부터 개소수는 위치 기준(분리 게시대 4쌍은 1개소) — 일반 77개소 (카드 81장)
            chk('개수 배지 (일반 77개소 · 공문전용 30 · 정치행정 2)', len(counts) == 3 and counts[0] >= 77 and counts[1] == 30 and counts[2] == 2, counts)
            chk('기본 접힘 3개', page.eval_on_selector_all('#offPlaces .bs-fold-body', 'els => els.every(e => e.hidden)'))

            # 일반 폴더 펼치기
            page.click('[data-offfoldtoggle="normal"]')
            page.wait_for_timeout(300)
            chk('일반 폴더 펼침', not page.eval_on_selector('#offFoldBody-normal', 'e => e.hidden'))
            chk('공문전용 폴더는 접힘 유지', page.eval_on_selector('#offFoldBody-official', 'e => e.hidden'))

            # 일반 게시대 담기
            first = page.eval_on_selector('#offFoldBody-normal .fc-item[data-offpick]', 'e => e.getAttribute("data-offpick")')
            page.click('#offFoldBody-normal .fc-item[data-offpick]')
            page.wait_for_timeout(500)
            if page.is_visible('#modalCard'):
                page.click('#modalCard [data-close]')
                page.wait_for_timeout(300)
            chk('일반 게시대 담김', page.eval_on_selector('#offFoldBody-normal .fc-item.picked', 'e => !!e'))
            chk('담은 뒤에도 일반 폴더 열림', not page.eval_on_selector('#offFoldBody-normal', 'e => e.hidden'))

            # 동·단수 팝업 (기존 동작)
            has_slot = page.eval_on_selector_all('#offFoldBody-normal .fc-item.picked [data-offslotmodal]', 'els => els.length') > 0
            chk('동·단수 버튼 존재', has_slot)
            if has_slot:
                page.click('#offFoldBody-normal .fc-item.picked [data-offslotmodal]')
                page.wait_for_timeout(500)
                chk('동·단수 팝업 열림', page.is_visible('#modalCard'))
                page.click('#modalCard [data-close]')
                page.wait_for_timeout(300)

            # 공문전용 저단 게시대 담기 — 폴더를 펼친 뒤 선택
            page.click('[data-offfoldtoggle="official"]')
            page.wait_for_timeout(300)
            page.click('#offFoldBody-official .fc-item[data-offpick]')
            page.wait_for_timeout(400)
            chk('공문전용 게시대 담김', page.eval_on_selector_all('#offFoldBody-official .fc-item.picked', 'els => els.length') >= 1)
            chk('선택 수 반영', page.eval_on_selector('#offQtyLine', 'e => e.textContent').strip().startswith('선택 2'),
                page.eval_on_selector('#offQtyLine', 'e => e.textContent'))

            # 접기 동작 — 담긴 게시대가 있어도 사용자가 접으면 접힌다
            page.click('[data-offfoldtoggle="official"]')
            page.wait_for_timeout(250)
            chk('공문전용 폴더 접기', page.eval_on_selector('#offFoldBody-official', 'e => e.hidden'))
            chk('펼침 표시 문구', '📂' in page.eval_on_selector('#offPlaces [data-offfoldtoggle="official"] .bs-fold-x', 'e => e.textContent'))

            # 검색 — 결과가 있는 폴더만 펼침
            page.fill('#offSearchIn', '의료원')
            page.wait_for_timeout(600)
            chk('검색 결과 폴더 열림', not page.eval_on_selector('#offFoldBody-normal', 'e => e.hidden'))
            chk('검색 결과만 표시', page.eval_on_selector_all('#offFoldBody-normal .fc-item', 'els => els.length') > 0
                and page.eval_on_selector_all('#offFoldBody-normal .fc-item', 'els => els.length') < 20,
                page.eval_on_selector_all('#offFoldBody-normal .fc-item', 'els => els.length'))
            page.fill('#offSearchIn', '')
            page.wait_for_timeout(600)

            # 스크린샷 — 3종 접힘 폴더가 한눈에: 일반·공문전용은 접고 정치행정(2개소)만 펼친 상태
            if page.eval_on_selector('#offFoldBody-normal', 'e => !e.hidden'):
                page.click('[data-offfoldtoggle="normal"]')
                page.wait_for_timeout(200)
            if page.eval_on_selector('#offFoldBody-official', 'e => !e.hidden'):
                page.click('[data-offfoldtoggle="official"]')
                page.wait_for_timeout(200)
            if page.eval_on_selector('#offFoldBody-political', 'e => e.hidden'):
                page.click('[data-offfoldtoggle="political"]')
                page.wait_for_timeout(200)
            page.evaluate("() => { var el = document.getElementById('offPlaces'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 235); }")
            page.wait_for_timeout(3600)   # 토스트가 사라진 뒤 촬영
            page.screenshot(path=OUT, full_page=False)

            # 4단계 확인 → 등록까지 그대로 (등록 동작 회귀)
            page.click('[data-offstep="4"]')
            page.wait_for_timeout(400)
            sumtxt = page.inner_text('#offSummary') if page.is_visible('#offSummary') else ''
            chk('4단계 확인 내용', page.is_visible('#offSummary') and '배정 게시대' in sumtxt and '공문 수수료' in sumtxt, sumtxt[:80])
            before = page.eval_on_selector_all('#offTable tbody tr', 'els => els.length')
            page.click('#btnOffAdd')
            page.wait_for_timeout(700)
            after = page.eval_on_selector_all('#offTable tbody tr', 'els => els.length')
            chk('등록 후 목록 1건 증가', after == before + 1, '%s → %s' % (before, after))
            browser.close()
    finally:
        httpd.shutdown()

    chk('콘솔 오류 0건', len(errors) == 0, ' | '.join(errors[:8]))
    ok = all(r[1] for r in RESULTS)
    print('\n%d/%d 통과 · 콘솔오류 %d건 · 스크린샷 %s' % (sum(1 for r in RESULTS if r[1]), len(RESULTS), len(errors), OUT))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
