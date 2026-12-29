# -*- coding: utf-8 -*-
"""r191 검증 — 게시위치(admin-loc) 입고확인 토글 시 접수 상태를 '입고완료'로 반영

   · 김재봉 님 지시(2026-12-29): "내가 홈피에서 입고 완료 눌렀는데 아직도 입고 대기로 뜨는거야? 문제점 파악"
     → "응 난 게시위치에서 입고완료 눌렀어"
   · toggleLocDelivered(id) — 입고 확인을 켜면 deliveredQty 세팅 · 입고대기/잔여석확정 → 입고완료
     (지난 주 게첨 건만 게시중 · 이번 주·다음 주는 입고완료로 두고, 전 자리 게첨사진이 다 있으면 r188 규칙으로 게시중 승격)
     해제하면 입고완료 → 입고대기 복원(게시중·게시종료는 유지 · 사진 승격 건은 photoPromotedFrom 도 입고대기로)
   · confirmDeliver(ids) — a.round === ROUND.id 대신 게첨 주 기준(이번 주·다음 주 입고 확인 → 입고완료 · 지난 주 → 게시중)
   · r188 photoReconcileAppStatus / effectiveAppStatus — 입고대기 · 입고완료 모두 게시중 자동 승격 확인
   · 공용 DB lottery_state v325 — delivered===true && status==='입고대기' 45건 → '입고완료' (2026-12-28 35 · 2027-01-04 4 · 2027-01-25 3 · 2027-02-01 3)

    python3 seosan-banner-lottery/_deploy/verify_r191.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261229r191 · 구버전(20261229r190) 잔존 0
 2) app.js — deliveredStatusOf · applyDeliveredStatus · toggleLocDelivered(입고완료 반영·복원·deliveredQty) · confirmDeliver(게첨 주 기준)
 3) r188 자동 승격 유지 — PHOTO_PRE_POST_STATUS 에 '입고대기'·'입고완료' 모두 포함 · photoReconcileAppStatus
 4) admin-loc.html 안내 문구 갱신 · README r191 · docs/releases-r191.md
[공용 DB — 읽기 전용]
 5) lottery_state REST 200 · version >= 325 · delivered+입고대기 0건 · 12-28 35 입고완료/32 게시중 · 2027-01-04 4 입고완료/111 입고대기
[동작 — Chromium, 로컬 서버, 공용 DB 응답 주입(비GET 전부 차단 · DB 무변경)]
 6) admin-loc 기본 주 2027-01-04 — G-2026-W52-01 상세 '입고완료' · 7행 '입고완료' 배지 · 목록 태그 '입고'
 7) admin-loc 2027-01-04 G-2026-W52-01 입고확인 해제 → '입고대기' 복원(행 📦 입고확인) → 다시 확인 → '입고완료' · deliveredQty 7
 8) admin-loc 2027-01-04 미입고 2026-W52-01 입고확인 → '입고완료' · deliveredQty 1 · 미입고 111→110 → 해제 → '입고대기' · 111
 9) admin-loc 2026-12-28 — BM-261224-162 상세 '입고완료'(게시중 아님) · 📷 게시완료 16 + 입고완료 4행 · 해제/복원
10) admin-loc 2026-12-28 주 전체 — 입고완료 35 + 게시중 32 · delivered+입고대기 0
11) r188 승격(입고완료 → 게시중) — BM-261224-141 에 사진 등록 → 게시중·photoPromotedFrom '입고완료' · 해제 시 photoPromotedFrom '입고대기' · 사진 삭제 시 '입고대기' 복원
12) r188 승격(입고대기 → 게시중) — 사진 등록 → 게시중(photoPromotedFrom '입고대기') · 사진 삭제 → '입고대기'
13) confirmDeliver — 2026-12-28 → 입고완료 · 2027-01-04 → 입고완료 · 지난 주(2026-12-21) → 게시중
14) admin-deliver — 입고 대기 111건 · 입고 확인 10건 · G-2026-W52-01 '입고 확인' 배지 + '게시 시작' 버튼
15) mypage(회원 M-3005) — 2026-12-28·2027-01-04 입고 확인 건 '입고 완료 · 게시 대기' 배지 · '현수막 입고 대기' 0
16) 콘솔 오류 0 · 공용 DB version/hash 그대로(비GET 차단)
"""
import copy
import datetime
import functools
import glob
import hashlib
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261229r191'
OLD = ['20261229r190']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r191')
V0 = [None]
H0 = [None]
BLOCKED = []


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def week_of(a):
    return str(a.get('start') or a.get('week') or '')[:10]


def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad, old = [], []
    nv = 0
    for f in pages:
        s = open(f, encoding='utf-8').read()
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        nv += len(vs)
        if vs and any(v != VER for v in vs):
            bad.append((os.path.basename(f), sorted(set(vs))))
        for oi in OLD:
            if oi in s:
                old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개 · ?v= %d곳) %s' % (nv, VER), len(pages) == 33 and nv == 97 and not bad, (len(pages), nv, bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % '/'.join(OLD), not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r191.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''
    hloc = open(os.path.join(ROOT, 'admin-loc.html'), encoding='utf-8').read()

    chk('app.js — r191 deliveredStatusOf · applyDeliveredStatus(입고대기/잔여석확정 → 입고완료 · 지난 주만 게시중 · r188 photoReconcileAppStatus 호출)',
        'function deliveredStatusOf(a) {' in app
        and "return (wk < weekStartOf(getNowISO())) ? '게시중' : '입고완료';" in app
        and 'function applyDeliveredStatus(a) {' in app
        and "if (st !== '입고대기' && st !== '잔여석확정') return false;" in app
        and "a.status = deliveredStatusOf(a);" in app
        and 'try { photoReconcileAppStatus(wk); } catch (e) { }' in app)
    chk('app.js — toggleLocDelivered: deliveredQty 세팅 · 입고 시 applyDeliveredStatus · 해제 시 입고완료 → 입고대기(게시중 유지 · photoPromotedFrom 입고대기)',
        "a.deliveredQty = awardedOf(a) || qtyOf(a);\n      applyDeliveredStatus(a);" in app
        and "if (a.status === '입고완료') a.status = '입고대기';" in app
        and "else if (a.status === '게시중' && a.photoPromotedFrom === '입고완료') a.photoPromotedFrom = '입고대기';" in app
        and "if (a.status === '입고완료') a.status = '입고대기';" in app.split('function toggleLocDelivered(id) {')[1].split('function toggleLocSlotMissing')[0])
    chk('app.js — confirmDeliver: 회차 번호(a.round === ROUND.id) 대신 게첨 주 기준 applyDeliveredStatus',
        "a.status = (a.round === ROUND.id) ? '입고완료' : '게시중';" not in app
        and "applyDeliveredStatus(a);\n      n += 1;" in app
        and "/* r191 — 회차 번호(a.round === ROUND.id) 대신 게첨 주 기준" in app)
    chk('r188 자동 승격 유지 — PHOTO_PRE_POST_STATUS 에 입고대기·입고완료 모두 · photoReconcileAppStatus 승격/되돌림 · effectiveAppStatus',
        "var PHOTO_PRE_POST_STATUS = ['입고대기', '입고완료', '잔여석확정', '승인'];" in app
        and 'function photoReconcileAppStatus(week) {' in app
        and "if (PHOTO_PRE_POST_STATUS.indexOf(st) >= 0) {" in app
        and "a.photoPromotedFrom = st;" in app
        and "a.status = PHOTO_PRE_POST_STATUS.indexOf(back) >= 0 ? back : '입고대기';" in app
        and 'function effectiveAppStatus(app, week) {' in app)
    chk('admin-loc.html 안내 문구 — 입고확인 시 접수 상태도 입고완료 · 다시 누르면 입고대기 · 전 자리 사진 시 게시중 자동 승격',
        '입고확인</b>을 누르면 접수 상태도 <b>입고완료</b>로 함께 바뀌고(다시 누르면 <b>입고대기</b>로 복원), 배정된 모든 자리에 게첨사진이 올라오면 <b>게시중</b>으로 자동 승격됩니다' in hloc)
    chk('README r191 절 · docs/releases-r191.md 존재 · 캐시 버스터 %s 기재' % VER,
        'r191' in readme and VER in readme
        and len(reldoc) > 500 and 'r191' in reldoc and VER in reldoc, (len(reldoc), os.path.exists(rel)))


def shot(pg, name):
    try:
        pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.className = 'toast'; }")
        pg.wait_for_timeout(120)
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def route_maker(rowbox):
    def route_st(route):
        rq = route.request
        if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
            route.fulfill(status=200, content_type='application/json', body=json.dumps([rowbox['row']], ensure_ascii=False))
        elif rq.method != 'GET' and '/rest/v1/' in rq.url:
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
            route.fulfill(status=200, content_type='application/json', body='[]')
        else:
            route.continue_()
    return route_st


def new_page(browser, rowbox, viewport=(1440, 1000)):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
    ctx.route('**/rest/v1/**', route_maker(rowbox))
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    return ctx, pg, errs


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
    except Exception:
        pass


def open_page(pg, base, page):
    pg.goto(base + page, wait_until='domcontentloaded')
    wait_sync(pg)
    pg.wait_for_timeout(700)


def main():
    static_checks()
    row = rest_state()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    st = row['state']
    apps = st.get('apps') or []
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], int(row.get('version') or 0) >= 325)
    bad = [a.get('id') for a in apps if a.get('delivered') is True and a.get('status') == '입고대기']
    chk('공용 DB — delivered===true && status===입고대기 0건 (r191 CAS 보정 완료)', len(bad) == 0, bad[:5])
    byw = {}
    for wk in ['2026-12-28', '2027-01-04', '2027-01-25', '2027-02-01']:
        sel = [a for a in apps if week_of(a) == wk]
        byw[wk] = {
            'total': len(sel),
            '입고완료': sum(1 for a in sel if a.get('status') == '입고완료'),
            '게시중': sum(1 for a in sel if a.get('status') == '게시중'),
            '입고대기': sum(1 for a in sel if a.get('status') == '입고대기'),
        }
    chk('공용 DB — 2026-12-28 입고완료 35 · 게시중 32 / 2027-01-04 입고완료 4 · 입고대기 111 / 2027-01-25·02-01 입고완료 3·3',
        byw['2026-12-28']['입고완료'] == 35 and byw['2026-12-28']['게시중'] == 32 and byw['2026-12-28']['입고대기'] == 0
        and byw['2027-01-04']['입고완료'] == 4 and byw['2027-01-04']['입고대기'] == 111
        and byw['2027-01-25']['입고완료'] == 3 and byw['2027-02-01']['입고완료'] == 3, byw)
    print('  DB 요약:', byw)

    # 기대값 준비
    a28 = next(a for a in apps if a.get('id') == 'BM-261224-162')
    a52 = next(a for a in apps if a.get('id') == 'G-2026-W52-01')
    a52und = next(a for a in apps if a.get('id') == '2026-W52-01')
    a141 = next(a for a in apps if a.get('id') == 'BM-261224-141')
    a172 = next(a for a in apps if a.get('id') == 'BM-261224-172')
    a21 = next(a for a in apps if week_of(a) == '2026-12-21' and a.get('status') == '게시중' and a.get('assignedPlaces'))
    chk('기대값 준비 — BM-261224-162(2026-12-28 20매 입고완료) · G-2026-W52-01(2027-01-04 7매 입고완료) · 2026-W52-01(입고대기) · BM-261224-141(1매 입고완료)',
        a28.get('status') == '입고완료' and a52.get('status') == '입고완료' and a52und.get('status') == '입고대기'
        and a141.get('status') == '입고완료' and len(a141.get('assignedPlaces') or []) == 1 and a172.get('status') == '입고완료',
        (a28.get('status'), a52.get('status'), a52und.get('status'), a141.get('status'), a172.get('status')))

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

            # ============ admin-loc ============
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-loc.html')
            chk('admin-loc 기본 주 — 오늘(2026-12-29 화) 기준 다음 주 2027-01-04', pg.evaluate("SEOSAN_VERIFY.locWeek()") == '2027-01-04', pg.evaluate("SEOSAN_VERIFY.locWeek()"))
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")

            # 6) 2027-01-04 G-2026-W52-01 표시 (입고완료)
            pg.evaluate("() => { const el=document.querySelector('[data-locpick=\"G-2026-W52-01\"]'); if (el) el.click(); }")
            pg.wait_for_timeout(300)
            d6 = pg.evaluate("""() => ({
                item: (document.querySelector('[data-locpick="G-2026-W52-01"]') || {}).innerText || '',
                head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
                rows: Array.from(document.querySelectorAll('.loc-table tbody tr')).map(tr => (tr.querySelector('.loc-deliver-td') || {}).innerText || ''),
                green: document.querySelectorAll('.loc-deliver-td .badge.b-green').length,
                start: document.querySelectorAll('.loc-deliver-td [data-locdeliver]').length })""")
            chk('admin-loc 2027-01-04 G-2026-W52-01 — 상세 머리 \'입고완료\' · 7행 전부 \'입고완료\' 배지 · 목록 태그 \'입고\'',
                '입고완료' in d6['head'] and '입고대기' not in d6['head'] and '게시중' not in d6['head']
                and len(d6['rows']) == 7 and d6['green'] == 7 and all('입고완료' in x for x in d6['rows'])
                and ' 입고 ' in (' ' + d6['item'].replace('\n', ' ') + ' '), d6)
            shot(pg, 'local_admin-loc_20270104_G-2026-W52-01.png')

            # 7) G-2026-W52-01 입고확인 해제 → 입고대기 → 다시 확인 → 입고완료
            r7a = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('G-2026-W52-01')")
            pg.wait_for_timeout(300)
            s7a = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'G-2026-W52-01');
                return { d: a.delivered, st: a.status, dAt: a.deliveredAt, eff: SEOSAN_VERIFY.effectiveApp('G-2026-W52-01', '2027-01-04'),
                    head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
                    btn: document.querySelectorAll('.loc-deliver-td [data-locdeliver]').length,
                    item: (document.querySelector('[data-locpick="G-2026-W52-01"]') || {}).innerText || '' }; }""")
            chk('admin-loc G-2026-W52-01 입고확인 해제 — delivered false · status 입고대기 · 머리 \'입고대기\' · 7행 📦 입고확인 버튼 · 목록 \'미입고\'',
                r7a is False and s7a['d'] is False and s7a['st'] == '입고대기' and s7a['eff'] == '입고대기'
                and '입고대기' in s7a['head'] and s7a['btn'] == 7 and '미입고' in s7a['item'], (r7a, s7a))
            r7b = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('G-2026-W52-01')")
            pg.wait_for_timeout(300)
            s7b = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'G-2026-W52-01');
                return { d: a.delivered, st: a.status, dq: a.deliveredQty, eff: SEOSAN_VERIFY.effectiveApp('G-2026-W52-01', '2027-01-04'),
                    head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
                    green: document.querySelectorAll('.loc-deliver-td .badge.b-green').length,
                    item: (document.querySelector('[data-locpick="G-2026-W52-01"]') || {}).innerText || '' }; }""")
            chk('admin-loc G-2026-W52-01 다시 입고확인 — status 입고완료 · deliveredQty 7 · 머리 \'입고완료\' · 7행 \'입고완료\' · 목록 \'입고\'',
                r7b is True and s7b['d'] is True and s7b['st'] == '입고완료' and s7b['dq'] == 7 and s7b['eff'] == '입고완료'
                and '입고완료' in s7b['head'] and s7b['green'] == 7 and ' 입고 ' in (' ' + s7b['item'].replace('\n', ' ') + ' '), (r7b, s7b))

            # 8) 2027-01-04 미입고 2026-W52-01 → 입고확인 → 입고완료 → 해제 → 입고대기
            c8a = pg.evaluate("SEOSAN_VERIFY.locMissedCount()")
            pg.evaluate("() => { const el=document.querySelector('[data-locpick=\"2026-W52-01\"]'); if (el) el.click(); }")
            pg.wait_for_timeout(250)
            r8a = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('2026-W52-01')")
            pg.wait_for_timeout(300)
            s8a = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === '2026-W52-01');
                return { d: a.delivered, st: a.status, dq: a.deliveredQty, miss: SEOSAN_VERIFY.locMissedCount(),
                    head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
                    green: document.querySelectorAll('.loc-deliver-td .badge.b-green').length }; }""")
            chk('admin-loc 2027-01-04 미입고 2026-W52-01 입고확인 → status 입고완료 · deliveredQty 1 · 미입고 %d→%d · 머리 \'입고완료\' · 행 \'입고완료\' 배지' % (c8a, c8a - 1),
                r8a is True and s8a['d'] is True and s8a['st'] == '입고완료' and s8a['dq'] == 1 and s8a['miss'] == c8a - 1
                and '입고완료' in s8a['head'] and s8a['green'] == 1, (c8a, r8a, s8a))
            r8b = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('2026-W52-01')")
            pg.wait_for_timeout(300)
            s8b = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === '2026-W52-01');
                return { d: a.delivered, st: a.status, miss: SEOSAN_VERIFY.locMissedCount(),
                    head: (document.querySelector('.loc-detail-head') || {}).innerText || '' }; }""")
            chk('admin-loc 2026-W52-01 입고확인 해제 — status 입고대기 복원 · 미입고 %d · 머리 \'입고대기\'' % c8a,
                r8b is False and s8b['d'] is False and s8b['st'] == '입고대기' and s8b['miss'] == c8a and '입고대기' in s8b['head'], (r8b, s8b))
            shot(pg, 'local_admin-loc_20270104_toggle.png')

            # 9) 2026-12-28 BM-261224-162 (20매 · 게첨사진 16/20)
            pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-28')")
            pg.wait_for_timeout(400)
            pg.evaluate("() => { const el=document.querySelector('[data-locpick=\"BM-261224-162\"]'); if (el) el.click(); }")
            pg.wait_for_timeout(300)
            d9 = pg.evaluate("""() => ({
                head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
                rows: document.querySelectorAll('.loc-table tbody tr').length,
                photo: document.querySelectorAll('.loc-deliver-td .badge.b-photo').length,
                green: document.querySelectorAll('.loc-deliver-td .badge.b-green').length,
                miss: SEOSAN_VERIFY.locMissedCount(),
                item: (document.querySelector('[data-locpick="BM-261224-162"]') || {}).innerText || '',
                eff: SEOSAN_VERIFY.effectiveApp('BM-261224-162', '2026-12-28') })""")
            chk('admin-loc 2026-12-28 BM-261224-162 — 상세 머리 \'입고완료\'(게시중·입고대기 아님) · 20행 중 📷 게시완료 16 + 입고완료 4 · 목록 📷 16/20',
                '입고완료' in d9['head'] and '입고대기' not in d9['head'] and '게시중' not in d9['head']
                and d9['rows'] == 20 and d9['photo'] == 16 and d9['green'] == 4 and d9['eff'] == '입고완료'
                and '📷 게시완료 16/20' in d9['item'] and d9['miss'] == 1, d9)
            shot(pg, 'local_admin-loc_20261228_BM-261224-162.png')

            r9a = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('BM-261224-162')")
            pg.wait_for_timeout(350)
            s9a = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-162');
                return { d: a.delivered, st: a.status, miss: SEOSAN_VERIFY.locMissedCount(),
                    head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
                    btn: document.querySelectorAll('.loc-deliver-td [data-locdeliver]').length,
                    photo: document.querySelectorAll('.loc-deliver-td .badge.b-photo').length,
                    item: (document.querySelector('[data-locpick="BM-261224-162"]') || {}).innerText || '' }; }""")
            chk('admin-loc BM-261224-162 입고확인 해제 — status 입고대기 · 머리 \'입고대기\' · 사진 없는 4행 📦 입고확인(사진 16행은 📷 게시완료 유지) · 목록 \'미입고\' · 미입고 %d→%d' % (d9['miss'], s9a['miss']),
                r9a is False and s9a['d'] is False and s9a['st'] == '입고대기' and '입고대기' in s9a['head']
                and s9a['btn'] == 4 and s9a['photo'] == 16 and '미입고' in s9a['item'] and s9a['miss'] == d9['miss'] + 1, (r9a, s9a))
            r9b = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('BM-261224-162')")
            pg.wait_for_timeout(350)
            s9b = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-162');
                return { d: a.delivered, st: a.status, dq: a.deliveredQty,
                    head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
                    photo: document.querySelectorAll('.loc-deliver-td .badge.b-photo').length,
                    green: document.querySelectorAll('.loc-deliver-td .badge.b-green').length,
                    miss: SEOSAN_VERIFY.locMissedCount(),
                    ef: SEOSAN_VERIFY.effectiveApp('BM-261224-162', '2026-12-28') }; }""")
            chk('admin-loc BM-261224-162 다시 입고확인 — status 입고완료 · deliveredQty 20 · 📷 16 + 입고완료 4 · effectiveApp \'입고완료\' · 미입고 %d 복귀' % s9b['miss'],
                r9b is True and s9b['d'] is True and s9b['st'] == '입고완료' and s9b['dq'] == 20
                and '입고완료' in s9b['head'] and s9b['photo'] == 16 and s9b['green'] == 4 and s9b['ef'] == '입고완료'
                and s9b['miss'] == d9['miss'], (r9b, s9b))

            # 10) 2026-12-28 주 전체 상태
            wk10 = pg.evaluate("""() => { const list = SEOSAN_VERIFY.apps().filter(a => (a.start || a.week || '').slice(0, 10) === '2026-12-28');
                const c = {}; list.forEach(a => { c[a.status] = (c[a.status] || 0) + 1; });
                return { total: list.length, c: c, bad: list.filter(a => a.delivered === true && a.status === '입고대기').length }; }""")
            chk('2026-12-28 주 전체 — 67건 · 입고완료 35 · 게시중 32 · delivered+입고대기 0',
                wk10['total'] == 67 and wk10['c'].get('입고완료') == 35 and wk10['c'].get('게시중') == 32 and wk10['bad'] == 0, wk10)

            # 11) r188 승격 — 입고완료 → 게시중 (BM-261224-141 · 1매 P62:B3 · 사진 없음)
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            ph11 = pg.evaluate("() => SEOSAN_VERIFY.photoAddRaw({ week: '2026-12-28', pid: 'P62', dong: 'B', name: 'r191_test.png', sample: true, deferSave: true })")
            pg.wait_for_timeout(200)
            s11a = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-141');
                return { st: a.status, from: a.photoPromotedFrom, eff: SEOSAN_VERIFY.effectiveApp('BM-261224-141', '2026-12-28') }; }""")
            chk('r188 승격(입고완료 → 게시중) — BM-261224-141 에 P62 B동 사진 등록 → status 게시중 · photoPromotedFrom \'입고완료\' · effectiveApp \'게시중\'',
                s11a['st'] == '게시중' and s11a['from'] == '입고완료' and s11a['eff'] == '게시중', s11a)
            r11b = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('BM-261224-141')")
            s11b = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-141');
                return { d: a.delivered, st: a.status, from: a.photoPromotedFrom }; }""")
            chk('r188 승격 건 입고확인 해제 — 게시중 유지 · photoPromotedFrom \'입고대기\' 로 보정',
                r11b is False and s11b['d'] is False and s11b['st'] == '게시중' and s11b['from'] == '입고대기', (r11b, s11b))
            pg.evaluate("(id) => SEOSAN_VERIFY.photoDelete(id)", ph11['id'])
            pg.wait_for_timeout(250)
            s11c = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-141');
                return { st: a.status, from: a.photoPromotedFrom, d: a.delivered }; }""")
            chk('사진 삭제 → r188 되돌림 — status \'입고대기\' 복원(photoPromotedFrom → \'입고완료\' 아님)',
                s11c['st'] == '입고대기' and not s11c.get('from') and s11c['d'] is False, s11c)
            r11d = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('BM-261224-141')")
            s11d = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-141');
                return { d: a.delivered, st: a.status, dq: a.deliveredQty }; }""")
            chk('BM-261224-141 다시 입고확인 — status 입고완료 · deliveredQty 1',
                r11d is True and s11d['d'] is True and s11d['st'] == '입고완료' and s11d['dq'] == 1, (r11d, s11d))

            # 12) r188 승격 — 입고대기 → 게시중 (같은 건을 해제한 뒤 사진 등록)
            pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('BM-261224-141')")   # → 입고대기 (delivered false · 사진 없음)
            pg.wait_for_timeout(150)
            pre12 = pg.evaluate("() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-141'); return { st: a.status, d: a.delivered }; }")
            ph12 = pg.evaluate("() => SEOSAN_VERIFY.photoAddRaw({ week: '2026-12-28', pid: 'P62', dong: 'B', name: 'r191_test2.png', sample: true, deferSave: true })")
            pg.wait_for_timeout(200)
            s12a = pg.evaluate("() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-141'); return { st: a.status, from: a.photoPromotedFrom }; }")
            chk('r188 승격(입고대기 → 게시중) — 입고대기 건에 P62 B동 사진 등록 → 게시중 · photoPromotedFrom \'입고대기\'',
                pre12['st'] == '입고대기' and s12a['st'] == '게시중' and s12a['from'] == '입고대기', (pre12, s12a))
            pg.evaluate("(id) => SEOSAN_VERIFY.photoDelete(id)", ph12['id'])
            pg.wait_for_timeout(250)
            s12b = pg.evaluate("() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-141'); return { st: a.status, from: a.photoPromotedFrom }; }")
            chk('r188 사진 삭제 되돌림 — 입고대기 복원', s12b['st'] == '입고대기' and not s12b.get('from'), s12b)

            # 13) confirmDeliver — 게첨 주 기준
            #   13a) 2026-12-28 BM-261224-172 를 입고대기·미입고로 되돌려 놓고 deliver()
            pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-172');
                a.status = '입고대기'; a.delivered = false; a.deliveredAt = null; delete a.deliveredQty; delete a.photoPromotedFrom; delete a.missingSlots; }""")
            pg.evaluate("() => SEOSAN_VERIFY.deliver(['BM-261224-172'])")
            pg.wait_for_timeout(200)
            s13a = pg.evaluate("() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-172'); return { st: a.status, d: a.delivered, dq: a.deliveredQty }; }")
            chk('confirmDeliver 2026-12-28(이번 주) — status 입고완료(게시중 아님) · delivered true · deliveredQty 1',
                s13a['st'] == '입고완료' and s13a['d'] is True and s13a['dq'] == 1, s13a)
            #   13b) 2027-01-04 미입고(2026-W52-01) deliver() → 입고완료
            pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === '2026-W52-01'); a.status = '입고대기'; a.delivered = false; }""")
            pg.evaluate("() => SEOSAN_VERIFY.deliver(['2026-W52-01'])")
            pg.wait_for_timeout(150)
            s13b = pg.evaluate("() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === '2026-W52-01'); return { st: a.status, d: a.delivered, dq: a.deliveredQty }; }")
            chk('confirmDeliver 2027-01-04(다음 주) — status 입고완료 · delivered true · deliveredQty 1',
                s13b['st'] == '입고완료' and s13b['d'] is True and s13b['dq'] == 1, s13b)
            #   13c) 지난 주(2026-12-21) 입고대기로 되돌린 뒤 deliver() → 게시중
            pg.evaluate("""(id) => { const a = SEOSAN_VERIFY.apps().find(x => x.id === id);
                a.status = '입고대기'; a.delivered = false; a.deliveredAt = null; delete a.photoPromotedFrom; }""", a21['id'])
            pg.evaluate("(id) => SEOSAN_VERIFY.deliver([id])", a21['id'])
            pg.wait_for_timeout(150)
            s13c = pg.evaluate("(id) => { const a = SEOSAN_VERIFY.apps().find(x => x.id === id); return { st: a.status, d: a.delivered, dq: a.deliveredQty }; }", a21['id'])
            chk('confirmDeliver 지난 주(2026-12-21 %s) — status 게시중' % a21['id'],
                s13c['st'] == '게시중' and s13c['d'] is True, s13c)

            chk('admin-loc 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ============ admin-deliver (실제 공용 DB 스냅샷 그대로) ============
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-deliver.html')
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(200)
            d14 = pg.evaluate("""() => {
                const info = (document.querySelector('#deliverInfo') || {}).innerText || '';
                const tr = Array.from(document.querySelectorAll('#deliverTable tbody tr')).find(x => x.innerText.indexOf('G-2026-W52-01') >= 0);
                const starts = Array.from(document.querySelectorAll('#deliverTable [data-poststart]')).map(x => x.getAttribute('data-poststart'));
                return { info: info, row: tr ? tr.innerText.replace(/\\s+/g, ' ') : '',
                    hasBadge: !!(tr && tr.querySelector('.badge.b-green') && tr.innerText.indexOf('입고 확인') >= 0),
                    hasStart: !!(tr && tr.querySelector('[data-poststart="G-2026-W52-01"]')), starts: starts }; }""")
            chk('admin-deliver — 입고 대기 111건 · 입고 확인 10건 · G-2026-W52-01 \'입고 확인\' 배지 + \'게시 시작\' 버튼',
                '입고 대기 111건' in d14['info'] and '입고 확인 10건' in d14['info']
                and d14['hasBadge'] and d14['hasStart']
                and all(x in d14['starts'] for x in ['G-2026-W52-01', 'G-2026-W52-02', 'G-2026-W52-03', 'G-2026-W52-04']), d14)
            shot(pg, 'local_admin-deliver_r191.png')
            chk('admin-deliver 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ============ mypage (회원 M-3005 · 광고랜드) ============
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'mypage.html')
            pg.evaluate("SEOSAN_VERIFY.setSession('M-3005')")
            pg.wait_for_timeout(400)
            pg.evaluate("SEOSAN_VERIFY.openMpSection('draw'); SEOSAN_VERIFY.openMpSection('live')")
            pg.wait_for_timeout(450)
            d15 = pg.evaluate("""() => {
                const body = document.body.innerText || '';
                const rows = Array.from(document.querySelectorAll('.mp-row')).map(r => r.innerText.replace(/\\s+/g, ' '));
                const pick = id => rows.find(r => r.indexOf(id) >= 0) || '';
                return { done: body.indexOf('입고 완료 · 게시 대기') >= 0, wait: body.indexOf('현수막 입고 대기') >= 0,
                    a52: pick('G-2026-W52-01'), a28: pick('BM-261224-247'), a178: pick('BM-261224-178') }; }""")
            chk('mypage(회원 M-3005) — G-2026-W52-01 · BM-261224-247 · BM-261224-178 \'입고 완료 · 게시 대기\' 배지 · \'현수막 입고 대기\' 0',
                d15['done'] and not d15['wait']
                and '입고 완료 · 게시 대기' in d15['a52'] and '입고 완료 · 게시 대기' in d15['a28'] and '입고 완료 · 게시 대기' in d15['a178'], d15)
            shot(pg, 'local_mypage_r191.png')
            chk('mypage 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass

    nblock = len(BLOCKED)
    kinds = sorted(set(x.split(' ')[0] for x in BLOCKED))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (nblock, kinds))
    row2 = rest_state()
    if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0]:
        chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0], True)
    else:
        time.sleep(4)
        row3 = rest_state()
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%s → v%s (다른 기기 저장 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], nblock),
            row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r191 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
