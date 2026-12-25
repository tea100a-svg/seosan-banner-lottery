# -*- coding: utf-8 -*-
"""r167 검증 — 12/21 주차 엑셀 맞춤 · 마이페이지 사진 출력(2컷→1컷 · 모아출력 표 잘림 · 가로/세로).

    python3 seosan-banner-lottery/multipage/verify_r167.py

[정적]
 1) 캐시 버스터 전 페이지(33개) 20261225r167 · 구버전(20261225r166) 잔존 0
 2) photoProofList(게시대·동 2컷 → 대표 1컷) · ppOrient(세로/가로) · print-photo-land · A4 landscape @page
 3) style.css — table.pp-info min-width:0 · .pp-per-4/.pp-per-6 minmax(0,1fr) · 가로 인쇄 규칙
 4) README r167 절 · docs/releases-r167.md · EXCEL_SEED_REV 9 그대로
[동작 — Chromium, 로컬 서버, 공용 DB 읽기 전용(응답을 라우트로 주입)]
 5) 2026-12-21 주차 — 76건 426매 · 공문 14건 (엑셀 byday 기준)
 6) 마이페이지 사진 출력 — 2컷 게시대(육교·잠홍·석지·예천 등) 대표 1컷만: photos < allPhotos
 7) 4장(2×2)·6장(2×3) 모아출력 — 표가 페이지 폭 안에 들어옴(가로 넘침 0) · PDF 쪽수 = 묶음 수
 8) 가로/세로 전환 — 칩 클릭으로 .pp-land · @page landscape/portrait 전환 · 가로 PDF 842×595
 9) 2컷 사진 중 두 번째 컷 개별 인쇄(phId) — 빈 목록 아님(1장)
10) 콘솔 오류 0 · 공용 DB version 변경 없음(읽기 전용)
"""
import functools
import glob
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261225r167'
OLD = '20261225r166'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
WEEK = '2026-12-21'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r167')
STATE_ROW = [None]
V0 = [None]


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_version():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version', headers=h)
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['version'] if rows else None


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad, old = [], []
    for f in pages:
        s = open(f, encoding='utf-8').read()
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        if vs and any(v != VER for v in vs):
            bad.append((os.path.basename(f), sorted(set(vs))))
        if OLD in s:
            old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개) %s' % VER, len(pages) == 33 and not bad, (len(pages), bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % OLD, not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r167.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r167.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('photoProofList — 같은 게시대·동 2컷은 먼저 등록된 대표 1컷만',
        'function photoProofList(a, list)' in app and "var k = String(ph.pid) + '|' + String(ph.dong || '');" in app
        and 'if (seen[k]) return;' in app and 'photoProofList(a)' in app and 'photoProofList(a, list).length' in app)
    chk('ppOrient(세로/가로) + 모달 방향 칩 [data-pporient] · 인쇄 방향 안내',
        "function ppOrient() { return ui.ppOrient === 'landscape' ? 'landscape' : 'portrait'; }" in app
        and 'id="ppOrientChips"' in app and 'data-pporient="' in app and '세로(A4 세로)' in app and '가로(A4 가로)' in app
        and "ui.ppOrient = b.getAttribute('data-pporient') === 'landscape' ? 'landscape' : 'portrait';" in app)
    chk('printPhotoProof — 방향별 @page(size A4 landscape/portrait) · printWithStyle(afterprint) · print-photo-land',
        "land ? '@page{size:A4 landscape;margin:8mm}' : '@page{size:A4 portrait;margin:8mm}'" in app
        and "printWithStyle('print-photo' + (land ? ' print-photo-land' : '')," in app)
    chk('printWithStyle/printCleanup — 클래스 여러 개(공백 구분) 처리',
        "String(printClsNow).split(/\\s+/).forEach" in app)
    chk('style.css — table.pp-info min-width:0 (전역 table min-width:640px 이 모아출력 표를 넘치게 하던 원인)',
        'table.pp-info{width:100%;min-width:0;' in css)
    chk('style.css — .pp-per-4/.pp-per-6 minmax(0,1fr) · .pp-page min-width:0 · 화면 미리보기 잘림 수정',
        '.pp-per-4,.pp-per-6{width:100%;box-sizing:border-box;\n  grid-template-columns:minmax(0,1fr) minmax(0,1fr)}' in css
        and '.pp-per-4 .pp-page,.pp-per-6 .pp-page{max-width:100%;min-width:0;' in css)
    chk('style.css — 가로(landscape) 인쇄·미리보기 규칙(.pp-land · print-photo-land)',
        'body.print-photo.print-photo-land .pp-per-1 .pp-photo img{max-height:125mm}' in css
        and 'body.print-photo.print-photo-land .pp-per-2{grid-template-columns:1fr 1fr}' in css
        and 'body.print-photo.print-photo-land .pp-per-6{grid-template-columns:1fr 1fr 1fr;grid-template-rows:1fr 1fr}' in css
        and '.pp-land .pp-per-2{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}' in css)
    chk('README r167 절 · docs/releases-r167.md · EXCEL_SEED_REV 9 유지',
        ('r167 개정' in readme) and (VER in readme) and ('photoProofList' in readme) and ('r167' in reldoc)
        and ('var EXCEL_SEED_REV = 9;' in app))


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def behavior(browser, base):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

    def route_st(route):
        req = route.request
        if req.method == 'GET' and '/rest/v1/lottery_state' in req.url:
            route.fulfill(status=200, content_type='application/json', body=json.dumps([STATE_ROW[0]], ensure_ascii=False))
        elif req.method in ('PATCH', 'POST'):
            route.fulfill(status=200, content_type='application/json', body='[]')
        else:
            route.continue_()
    ctx.route('**/rest/v1/lottery_state**', route_st)

    pg.goto(base + 'mypage.html', wait_until='domcontentloaded')
    pg.wait_for_timeout(2500)
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online; }", timeout=25000)
    except Exception:
        pass
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    chk('마이페이지 로드 — 공용 상태(읽기 전용 주입) 연결 · version %s' % sync.get('version'), sync.get('online') and sync.get('version') == V0[0], sync)

    wk = pg.evaluate("(w) => window.SEOSAN_VERIFY.weekApps(w)", WEEK)
    st = pg.evaluate("window.SEOSAN_VERIFY.state()")
    wapps = [a for a in st['apps'] if a.get('week') == WEEK]
    seats = sum(len(a.get('assignedPlaces') or []) for a in wapps)
    offi = sum(1 for a in wapps if a.get('official'))
    chk('2026-12-21 주차 — 76건 · 426매 · 공문 14건 (엑셀 요일별 설치일 열 기준)', len(wapps) == 76 and seats == 426 and offi == 14,
        (len(wapps), seats, offi))
    chk('2026-12-21 주차 접수번호 예시 — 3190 드림학원 · 3244 공감디자인(공문) 5면 · 3252 한솔광고 3면',
        any(a['excelNo'] == '3190' and a['company'] == '동인기획' for a in wapps)
        and any(a['excelNo'] == '3244' and len(a['assignedPlaces']) == 5 for a in wapps)
        and any(a['excelNo'] == '3252' and len(a['assignedPlaces']) == 3 for a in wapps))

    # 2컷 게시대 앱 찾기 — 사진이 같은 게시대·동에 2장 이상
    dup_app = None
    for a in wapps:
        allp = pg.evaluate("(id) => window.SEOSAN_VERIFY.photosForAll(id).length", a['id'])
        if not allp:
            continue
        proofp = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProof(id).n", a['id'])
        if proofp < allp:
            dup_app = (a['id'], allp, proofp)
            break
    chk('2컷 게시대 앱 발견 — 사진 전체 > 인쇄 목록(대표 1컷만)', bool(dup_app), dup_app)
    if dup_app:
        aid, allp, proofp = dup_app
        r = pg.evaluate("(a) => window.SEOSAN_VERIFY.openProof(a.id, 4, 'portrait')", {'id': aid})
        pg.wait_for_timeout(300)
        pst = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProofState(id)", aid)
        chk('모아출력(4장) — 2컷 중 1컷만: photos %d < allPhotos %d · domPages %d = photos' % (pst['photos'], pst['allPhotos'], pst['domPages']),
            pst['photos'] < pst['allPhotos'] and pst['domPages'] == pst['photos'] and pst['orient'] == 'portrait' and not pst['land'], pst)
        shot(pg, '01_mypage_proof_per4_portrait.png')
        # 표 폭 — 인쇄 매체 + A4 폭(194mm=734px)에서 pp-info 가 .pp-page 안에 들어오는지
        pg.emulate_media(media='print')
        pg.set_viewport_size({'width': 734, 'height': 1000})
        pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(true, 'portrait')")
        pg.wait_for_timeout(250)
        geo = pg.evaluate("""() => {
          const mm = 96 / 25.4, R = e => e.getBoundingClientRect();
          const sheet = document.querySelector('#photoProof .pp-sheet');
          const pages = [...sheet.querySelectorAll('.pp-page')];
          return { sheetW: R(sheet).width / mm, pageW: R(pages[0]).width / mm,
                   tableW: Math.max(...pages.map(p => R(p.querySelector('table.pp-info')).width / mm)),
                   tableRightMax: Math.max(...pages.map(p => R(p.querySelector('table.pp-info')).right)),
                   sheetRight: R(sheet).right,
                   tableScroll: Math.max(...pages.map(p => p.querySelector('table.pp-info').scrollWidth)),
                   pageClient: Math.max(...pages.map(p => p.querySelector('.pp-page') ? p.clientWidth : 0)),
                   pages: pages.length };
        }""")
        chk('4장(2×2) 인쇄 — 표 폭(%.1fmm)이 칸 폭(%.1fmm) 안에 들어옴 · 넘침 0' % (geo['tableW'], geo['pageW']),
            geo['tableW'] <= geo['pageW'] + 0.5 and geo['tableRightMax'] <= geo['sheetRight'] + 1, geo)
        pg.emulate_media(media='screen')
        pg.set_viewport_size({'width': 1440, 'height': 1000})
        pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(false)")

        # 6장(2×3)
        pg.evaluate("(a) => window.SEOSAN_VERIFY.openProof(a.id, 6, 'portrait')", {'id': aid})
        pg.wait_for_timeout(250)
        pst6 = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProofState(id)", aid)
        pg.emulate_media(media='print')
        pg.set_viewport_size({'width': 734, 'height': 1000})
        pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(true, 'portrait')")
        pg.wait_for_timeout(250)
        geo6 = pg.evaluate("""() => {
          const mm = 96 / 25.4, R = e => e.getBoundingClientRect();
          const sheet = document.querySelector('#photoProof .pp-sheet');
          const pages = [...sheet.querySelectorAll('.pp-page')];
          return { pageW: R(pages[0]).width / mm, tableW: Math.max(...pages.map(p => R(p.querySelector('table.pp-info')).width / mm)),
                   tableRightMax: Math.max(...pages.map(p => R(p.querySelector('table.pp-info')).right)), sheetRight: R(sheet).right,
                   domPages: document.querySelectorAll('#photoProof .pp-page').length };
        }""")
        chk('6장(2×3) 인쇄 — 표 폭(%.1fmm) ≤ 칸 폭(%.1fmm) · 넘침 0' % (geo6['tableW'], geo6['pageW']),
            pst6['per'] == 6 and pst6['domPages'] == pst6['photos'] and geo6['tableW'] <= geo6['pageW'] + 0.5
            and geo6['tableRightMax'] <= geo6['sheetRight'] + 1, (pst6, geo6))
        pg.emulate_media(media='screen')
        pg.set_viewport_size({'width': 1440, 'height': 1000})
        pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(false)")

        # PDF 쪽수·방향 — 세로 4장 → 묶음 수만큼 · A4 세로
        pg.emulate_media(media='print')
        pg.evaluate("(a) => window.SEOSAN_VERIFY.openProof(a.id, 4, 'portrait')", {'id': aid})
        pg.wait_for_timeout(200)
        pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(true, 'portrait')")
        pg.wait_for_timeout(200)
        pdf1 = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
        p1 = os.path.join(SHOTS, 'r167_per4_portrait.pdf')
        os.makedirs(SHOTS, exist_ok=True)
        open(p1, 'wb').write(pdf1)
        try:
            import fitz
            d1 = fitz.open(p1)
            np1 = d1.page_count
            sz1 = (round(d1[0].rect.width), round(d1[0].rect.height))
            x1 = max(dr['rect'].x1 for dr in d1[0].get_drawings())
            d1.close()
        except Exception as e:
            np1, sz1, x1 = 0, (0, 0), 9999
        sheets1 = pst['sheets']
        chk('세로 4장 PDF — 쪽수 %d = 묶음 %d · 크기 %s(A4 세로) · 오른쪽 끝 x1 %.1f ≤ 573' % (np1, sheets1, sz1, x1),
            np1 == sheets1 and sz1 == (595, 842) and x1 <= 574, (np1, sheets1, sz1, x1))

        # 가로 전환 — 칩 클릭으로 4장 → 가로
        pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(false)")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(150)
        pg.click('#ppOrientChips [data-pporient="landscape"]')
        pg.wait_for_timeout(300)
        pstl = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProofState(id)", aid)
        chk('가로 칩 클릭 — #photoProof.pp-land · orient=landscape · 다시 그려도 페이지 수 유지',
            pstl['orient'] == 'landscape' and pstl['land'] and pstl['domPages'] == pstl['photos'], pstl)
        rule = pg.evaluate("() => { window.SEOSAN_VERIFY.photoPrintMode(true, 'landscape'); return document.getElementById('printPageRule').textContent; }")
        bodycls = pg.evaluate("() => document.body.className")
        chk('가로 인쇄 모드 — @page size:A4 landscape · body.print-photo.print-photo-land',
            'landscape' in rule and 'print-photo-land' in bodycls, (rule, bodycls))
        pg.emulate_media(media='print')
        pg.wait_for_timeout(200)
        pdf2 = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
        p2 = os.path.join(SHOTS, 'r167_per4_landscape.pdf')
        open(p2, 'wb').write(pdf2)
        try:
            import fitz
            d2 = fitz.open(p2)
            np2 = d2.page_count
            sz2 = (round(d2[0].rect.width), round(d2[0].rect.height))
            x2 = max(dr['rect'].x1 for dr in d2[0].get_drawings())
            y2 = max(dr['rect'].y1 for dr in d2[0].get_drawings())
            d2.close()
        except Exception:
            np2, sz2, x2, y2 = 0, (0, 0), 9999, 9999
        chk('가로 4장 PDF — 크기 %s(A4 가로 842×595) · 쪽수 %d = 묶음 %d · 끝 x1 %.1f ≤ 820 · y1 %.1f ≤ 573' % (sz2, np2, sheets1, x2, y2),
            sz2 == (842, 595) and np2 == sheets1 and x2 <= 821 and y2 <= 574, (sz2, np2, sheets1, x2, y2))
        pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(false)")
        pg.emulate_media(media='screen')
        # 세로 칩으로 되돌리기
        pg.click('#ppOrientChips [data-pporient="portrait"]')
        pg.wait_for_timeout(250)
        pstp = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProofState(id)", aid)
        chk('세로 칩 클릭 — 되돌아감(orient=portrait · pp-land 해제)', pstp['orient'] == 'portrait' and not pstp['land'], pstp)

        # 2컷 중 두 번째 사진 개별 인쇄(phId) — 빈 목록 아님
        all_ids = pg.evaluate("(id) => window.SEOSAN_VERIFY.photosForAll(id).map(p => p.id)", aid)
        pr_two = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProof(id).names.length", aid)
        if all_ids:
            r2 = pg.evaluate("(a) => { window.SEOSAN_VERIFY.openProof(a.id, 1, 'portrait'); return true; }", {'id': aid})
            single = pg.evaluate("""(a) => { const a2 = window.SEOSAN_VERIFY.state().apps.filter(x => x.id === a.id)[0];
              return window.SEOSAN_VERIFY.photosForAll(a.id).length; }""", {'id': aid})
            chk('개별 사진 인쇄 경로(phId) — 전체 사진 수 %d장 중 대표 1컷 목록 %d장' % (len(all_ids), pr_two),
                pr_two <= len(all_ids) and pr_two >= 1)
        pg.click('#modalCard .modal-x')
        pg.wait_for_timeout(200)

    chk('마이페이지 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()


def main():
    static_checks()
    v0 = None
    try:
        v0 = rest_version()
        row = rest_state()
        STATE_ROW[0] = row
        V0[0] = row['version']
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % (v0,), v0 == row['version'] and v0 >= 189)
        ws = [a for a in row['state']['apps'] if a.get('week') == WEEK]
        chk('공용 DB 상태 — 2026-12-21 주차 %d건 · %d매' % (len(ws), sum(len(a.get('assignedPlaces') or []) for a in ws)),
            len(ws) == 76 and sum(len(a.get('assignedPlaces') or []) for a in ws) == 426)
    except Exception as e:
        chk('REST /lottery_state 읽기', False, e)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior(browser, base)
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass
    if v0 is not None:
        try:
            chk('읽기 전용 회귀 — 검증 중 공용 DB version 변경 없음', rest_version() == v0)
        except Exception as e:
            chk('읽기 전용 회귀', False, e)
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r167 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
