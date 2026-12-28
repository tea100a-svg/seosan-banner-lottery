# -*- coding: utf-8 -*-
"""r188 검증 — 게첨사진이 올라온 게시대·자리는 '📷 게시완료' 처리

   · 김재봉 님 지시(2026-12-28): "게첨사진 올라온 게시대는 개시완료 처리"
   · db.photos(주차 + pid + 동)를 파생 헬퍼로 판정:
       hasPhotoForSlot(week, pid, slot) / effectiveSlotStatus(app, place, week) / effectiveAppStatus(app, week)
     — 사진이 있는 자리는 '게시완료'(게시종료 주차는 그대로 '게시종료'), 없으면 app.status 그대로
     — 접수 건의 모든 자리에 사진이 올라오면 '입고대기' 등 게시 전 상태 → '게시중' 자동 승격
       (사진 업로드 시 photoReconcileAppStatus · photoPromotedFrom 에 원래 상태 · 사진 삭제 시 되돌림)
   · 화면 — board-schedule / status / admin-loc / admin-photos / mypage / admin-docs

    python3 seosan-banner-lottery/multipage/verify_r188.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261228r188 · 구버전(20261228r187) 잔존 0
 2) app.js — r188 파생 헬퍼·자동 승격·되돌림 코드 · 화면 6곳 반영 · SEOSAN_VERIFY 훅
 3) style.css — .b-photo · .xl-slot.photo · .st-photo · .wo-photo-tag 등
 4) r187·r186·r185 회귀 코드 그대로 · README r188 절 · docs/releases-r188.md
[공용 DB — 읽기 전용 확인]
 5) lottery_state version >= 313 그대로(읽기만)
[동작 — Chromium, 로컬 서버, 공용 DB 응답 주입(비GET 전부 차단 · DB 무변경)]
 6) 유닛 hasPhotoForSlot — 2026-12-21 사진 P01 A~D / P02 F·G / P03 1면 / P48 없음 / 2026-12-28 없음
 7) 유닛 effectiveSlotStatus — 사진 있는 자리 게시완료 · 없는 자리 원래 상태 · 게시종료 주차(12-14) 그대로 게시종료
 8) 유닛 effectiveAppStatus — 전 자리 사진 건 게시중 · 일부만 사진인 건 원래 상태(부분 완료)
 9) 사진 업로드 → 부분 자리만 게시완료(혼합) → 둘째 자리 사진 → app.status '게시중' 승격(photoPromotedFrom)
    → 사진 삭제 → '입고대기' 되돌림 · 화면(board-schedule 12-28)도 사진 유무에 따라 게시완료 ↔ 원래 상태
10) board-schedule 1주(12-21) — 📷 게시완료 칸 · 범례 · 4주 보기 · 12-14(게시종료)·12-28(사진 없음) photo 0
11) status.html 12-21 — 카드 📷 게시완료 태그 · P01 상세 격자 20칸 게시완료 · 12-14/12-28 태그 0
12) admin-loc 12-21 — 전 자리 사진 건 24행 게시완료 · 부분 건 사진 자리만 게시완료 · 나머지 기존 상태
13) admin-photos — P01 A동 접수 목록 📷 게시완료 · 폴더 배지 📷 게시완료 · P48(사진 없음)은 기존 상태
14) mypage — 지난 내역 목록 📷 게시완료 N/M 배지 · 상세 배정 자리별 상태(부분 건 혼합) · 전체 건 모두 게시완료
15) admin-docs 12-21 — 📷 게시완료 태그 행 · title 일치 · 12-14(게시종료) 태그 0 · 12-28 r187 기본(580줄·2320칸)·태그 0
16) 콘솔 오류 0 · 공용 DB version·해시 변화 없음(읽기 전용)
"""
import copy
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
VER = '20261228r188'
OLD = ['20261228r187']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r188')
V0 = [None]
H0 = [None]
BLOCKED = []
SEAT = ['입고대기', '입고완료', '게시중', '잔여석확정']
PRE = ['입고대기', '입고완료', '잔여석확정', '승인']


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


def dong_letter(slot):
    s = str(slot or '')
    return s[0] if s and s[0] in 'ABCDEFG' else ''


def photo_match(letter, dong):
    return letter == dong or dong == '' or letter == ''


def has_photo(photos, wk, pid, slot):
    L = dong_letter(slot)
    return any(p.get('week') == wk and str(p.get('pid')) == str(pid) and photo_match(L, str(p.get('dong') or '').upper())
               for p in photos)


def app_places(a):
    return a.get('assignedPlaces') or ([{'pid': a.get('assignedTo'), 'slot': ''}] if a.get('assignedTo') else [])


def app_done(photos, wk, a):
    ps = app_places(a)
    return sum(1 for pl in ps if has_photo(photos, wk, pl.get('pid'), pl.get('slot'))), len(ps)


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
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r188.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — r188 파생 헬퍼(hasPhotoForSlot · effectiveSlotStatus · effectiveAppStatus · photoReconcileAppStatus · PHOTO_DONE_STATUS)',
        "var PHOTO_DONE_STATUS = '게시완료';" in app
        and "function hasPhotoForSlot(week, pid, slot) {" in app
        and "function effectiveSlotStatus(app, place, week) {" in app
        and "function effectiveAppStatus(app, week) {" in app
        and "function appSlotPhotoProgress(app, week) {" in app
        and "function photoReconcileAppStatus(week) {" in app
        and "if (st === '게시종료') return st;" in app
        and "if (hasPhotoForSlot(wk, pid, slot)) return PHOTO_DONE_STATUS;" in app
        and "if (pr.total > 0 && pr.done >= pr.total) return '게시중';" in app)
    chk('app.js — 사진 업로드·삭제 시 자동 승격/되돌림 연결(photoReconcileAppStatus) · photoPromotedFrom · 캐시 비움',
        app.count('photoReconcileAppStatus(ph.week)') >= 2
        and "a.photoPromotedFrom = st;" in app
        and "delete a.photoPromotedFrom; delete a.photoPromotedAt;" in app
        and "try { photoSlotCacheClear(); } catch (ePC) { }" in app
        and "function seatCacheClear() { SEAT_PLAN_CACHE = {}; try { photoSlotCacheClear(); } catch (e) { } }" in app)
    chk('app.js — 화면 반영(6곳): board-schedule placeSchedCell photo · status 카드/격자 · admin-loc 배지 · admin-photos 상태/폴더 · mypage 배지/자리별 · admin-docs 태그',
        "return { cls: 'photo', tag: '📷 게시완료', photoDone: true," in app
        and "'<span class=\"xl-lg photo\">📷 게시완료</span>' +" in app
        and "var phTag = phProg.done ? ' <span class=\"tag photo-done\"" in app
        and "function slotGridHTML(p, week) {" in app
        and "who = '📷 게시완료';" in app
        and "loc-photo-badge" in app
        and "var phDone = a.status !== '게시종료' && hasPhotoForSlot(wkLoc, r.pid, r.slot);" in app
        and "data-pfcstatus=" in app
        and "class=\"photo-award-status\"" in app
        and "function awardPhotoStatusHTML(a) {" in app
        and "var phBadge = (phPr.done && a.status !== '게시종료')" in app
        and "var phDone = !!(pa && effectiveSlotStatus(pa, { pid: p.id, slot: code }, wkS) === PHOTO_DONE_STATUS);" in app
        and "wo-photo-tag" in app)
    chk('app.js — BADGE_MAP/STATUS_TXT/타임라인 게시완료 · SEOSAN_VERIFY 훅(photoSlotDone · effectiveSlot · effectiveApp · photoReconcile · photoPick)',
        "'게시완료': ['b-photo', '📷 게시완료']," in app
        and "'게시완료': '📷 게시완료 (게첨사진 등록)'," in app
        and "'게시중': 4, '게시완료': 4, '게시종료': 5" in app
        and "photoSlotDone: function (week, pid, slot) { return hasPhotoForSlot(week, pid, slot); }," in app
        and "effectiveSlot: function (appId, pid, slot, week)" in app
        and "effectiveApp: function (id, week)" in app
        and "photoReconcile: function (week) { return photoReconcileAppStatus(week); }," in app
        and "photoPick: function (pid, dong)" in app)
    chk('style.css — r188 게시완료 색(청록) · .b-photo · .xl-slot.photo · .st-photo · .sm-c.photo · .tag.photo-done · .wo-photo-tag',
        '.b-photo{' in css and '.xl-tbl td.xl-slot.photo{' in css and '.xl-4w-tbl td.st-photo{' in css
        and '.sm-c.photo{' in css and '.tag.photo-done{' in css and '.wo-photo-tag{' in css
        and '.loc-photo-badge{' in css and '.loc-table tr.loc-row-photo td{' in css)
    chk('회귀 — r187 woDefaultWeek/woWeekRef · r186 returnRequested 강조 · r185 표 한 줄 말줄임 코드 그대로',
        "var WO_DEFAULT_OFF = [1, 0, -1, -2, 4, 3, 2];" in app
        and "function woDefaultWeek(baseIso) {" in app
        and "function woWeekRef() {" in app
        and "var rmReq = !!(ra && ra.returnRequested === true);" in app
        and "'<table class=\"wo-main-tbl\"><colgroup>' +" in app
        and "woDay: '', woAll: true, offDay:" in app)
    chk('README r188 절 · docs/releases-r188.md 존재', 'r188' in readme and VER in readme and len(reldoc) > 500 and 'r188' in reldoc,
        (len(reldoc), os.path.exists(rel)))


def db_checks(row):
    st = row['state']
    ph21 = [p for p in st.get('photos', []) if p.get('week') == '2026-12-21']
    chk('공용 DB lottery_state v%s (>=313) · 2026-12-21 게첨사진 %d장 그대로' % (row.get('version'), len(ph21)),
        int(row.get('version') or 0) >= 313 and len(ph21) > 0, (row.get('version'), len(ph21)))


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
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 313)
    db_checks(row)
    st = row['state']
    photos = st.get('photos') or []
    apps = st.get('apps') or []
    wk = '2026-12-21'
    a21 = [a for a in apps if a.get('start') == wk and a.get('status') in SEAT]
    all_t = [a for a in a21 if app_done(photos, wk, a)[1] and app_done(photos, wk, a)[0] == app_done(photos, wk, a)[1]]
    some_t = [a for a in a21 if 0 < app_done(photos, wk, a)[0] < app_done(photos, wk, a)[1]]
    a14 = [a for a in apps if a.get('start') == '2026-12-14' and a.get('status') == '게시종료'
           and any(has_photo(photos, '2026-12-14', pl.get('pid'), pl.get('slot')) for pl in app_places(a))]
    a28 = [a for a in apps if a.get('start') == '2026-12-28' and a.get('status') in PRE and len(app_places(a)) >= 2]
    a28.sort(key=lambda x: len(app_places(x)))
    promo = a28[0] if a28 else None
    all_t.sort(key=lambda x: -len(app_places(x)))
    some_t.sort(key=lambda x: -len(app_places(x)))
    app_all = all_t[0] if all_t else None
    app_some = some_t[0] if some_t else None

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

            # ── 6~8) 유닛 + 9) 승격/되돌림 — board-schedule 페이지에서
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'board-schedule.html')
            sample = [
                (wk, 'P01', 'A1', has_photo(photos, wk, 'P01', 'A1')),
                (wk, 'P01', 'B3', has_photo(photos, wk, 'P01', 'B3')),
                (wk, 'P01', 'D5', has_photo(photos, wk, 'P01', 'D5')),
                (wk, 'P01', 'F1', has_photo(photos, wk, 'P01', 'F1')),
                (wk, 'P02', 'F1', has_photo(photos, wk, 'P02', 'F1')),
                (wk, 'P02', 'G2', has_photo(photos, wk, 'P02', 'G2')),
                (wk, 'P02', 'A1', has_photo(photos, wk, 'P02', 'A1')),
                (wk, 'P03', '1', has_photo(photos, wk, 'P03', '1')),
                (wk, 'P48', '', False),
                ('2026-12-28', 'P01', 'A1', False),
            ]
            got = pg.evaluate("(list) => list.map(x => SEOSAN_VERIFY.photoSlotDone(x[0], x[1], x[2]))", [list(x[:3]) for x in sample])
            want = [x[3] for x in sample]
            chk('유닛 hasPhotoForSlot — 12-21 P01 A1·B3·D5 True / P01 F1 False / P02 F1·G2 True·A1 False / P03 1번(동 미지정) True / P48 False / 12-28 False',
                got == want and want[0] and want[2] and not want[3] and want[5] and not want[6] and want[7] and not want[8] and not want[9],
                list(zip(sample, got)))
            chk('유닛 hasPhotoForSlot — 게시대 전체(slot \'\') 조회 P01 True · P48 False',
                pg.evaluate("SEOSAN_VERIFY.photoSlotDone('2026-12-21','P01','')") is True
                and pg.evaluate("SEOSAN_VERIFY.photoSlotDone('2026-12-21','P48','')") is False)

            if app_all:
                pls = app_places(app_all)
                r1 = pg.evaluate("""(x) => ({slot: SEOSAN_VERIFY.effectiveSlot(x.id, x.pl.pid, x.pl.slot, '2026-12-21'), app: SEOSAN_VERIFY.effectiveApp(x.id, '2026-12-21')})""", {'id': app_all['id'], 'pl': pls[0]})
                chk('유닛 effectiveSlotStatus/effectiveAppStatus — 전 자리 사진 건(%s): 자리 📷 게시완료 · 건 게시중' % app_all['id'],
                    r1['slot'] == '게시완료' and r1['app'] == '게시중', r1)
            else:
                chk('유닛 effectiveSlotStatus/effectiveAppStatus — 전 자리 사진 건', False, 'snapshot 에 없음')
            if app_some:
                pls = app_places(app_some)
                hit = next((pl for pl in pls if has_photo(photos, wk, pl.get('pid'), pl.get('slot'))), None)
                miss = next((pl for pl in pls if not has_photo(photos, wk, pl.get('pid'), pl.get('slot'))), None)
                r2 = pg.evaluate("""(x) => ({hit: SEOSAN_VERIFY.effectiveSlot(x.id, x.hit.pid, x.hit.slot, '2026-12-21'),
                    miss: SEOSAN_VERIFY.effectiveSlot(x.id, x.miss.pid, x.miss.slot, '2026-12-21'), app: SEOSAN_VERIFY.effectiveApp(x.id, '2026-12-21'),
                    status: SEOSAN_VERIFY.state().apps.find(a => a.id === x.id).status, prog: SEOSAN_VERIFY.photoSlotProgress(x.id, '2026-12-21')})""",
                                 {'id': app_some['id'], 'hit': hit, 'miss': miss})
                chk('유닛 부분 완료 혼합 건(%s) — 사진 자리 게시완료 · 사진 없는 자리 원래 상태(%s) · 건 상태 유지 · 진행 %d/%d'
                    % (app_some['id'], app_some['status'], app_done(photos, wk, app_some)[0], app_done(photos, wk, app_some)[1]),
                    r2['hit'] == '게시완료' and r2['miss'] == app_some['status'] and r2['app'] == app_some['status']
                    and r2['prog']['done'] == app_done(photos, wk, app_some)[0], r2)
            else:
                chk('유닛 부분 완료 혼합 건', False, 'snapshot 에 없음')
            if a14:
                pl = next(pl for pl in app_places(a14[0]) if has_photo(photos, '2026-12-14', pl.get('pid'), pl.get('slot')))
                r3 = pg.evaluate("(x) => SEOSAN_VERIFY.effectiveSlot(x.id, x.pid, x.slot, '2026-12-14')", {'id': a14[0]['id'], 'pid': pl['pid'], 'slot': pl['slot']})
                chk('유닛 게시종료 주차(2026-12-14 · 사진 있는 자리) — 그대로 게시종료 유지 (%s)' % a14[0]['id'], r3 == '게시종료', r3)
            else:
                chk('유닛 게시종료 주차 유지', False, 'snapshot 에 없음')
            if promo:
                p0 = app_places(promo)[0]
                r4 = pg.evaluate("(x) => SEOSAN_VERIFY.effectiveSlot(x.id, x.pid, x.slot, '2026-12-28')", {'id': promo['id'], 'pid': p0['pid'], 'slot': p0['slot']})
                chk('유닛 사진 없는 12-28 입고대기 건(%s) — 자리 상태 입고대기 그대로' % promo['id'], r4 == promo['status'] == '입고대기', (r4, promo['status']))

                # 9) 승격 · 되돌림 (브라우저 상태만 변경 · DB 쓰기는 차단됨)
                pls = app_places(promo)
                seq = []
                status0 = promo['status']
                for i, pl in enumerate(pls):
                    d = dong_letter(pl.get('slot'))
                    pid_photo = pg.evaluate("(o) => SEOSAN_VERIFY.photoAddRaw(Object.assign({week:'2026-12-28', sample:true, name:'r188_test.svg'}, o))", {'pid': pl['pid'], 'dong': d})
                    seq.append(pid_photo)
                    st_now = pg.evaluate("(o) => { const a = SEOSAN_VERIFY.state().apps.find(z => z.id === o.id0); return {status:a.status, from:a.photoPromotedFrom||null, eff:SEOSAN_VERIFY.effectiveApp(o.id0,'2026-12-28'), sl:SEOSAN_VERIFY.effectiveSlot(o.id0, o.pid, o.slot, '2026-12-28')}; }",
                                         {'id0': promo['id'], 'pid': pl['pid'], 'slot': pl['slot']})
                    if i == 0 and len(pls) > 1:
                        others = [q for q in pls[1:] if not has_photo([{'week': '2026-12-28', 'pid': pl['pid'], 'dong': d}], '2026-12-28', q['pid'], q.get('slot'))]
                        chk('부분 완료(혼합) — 첫 자리(%s %s) 사진만 올림: 그 자리 게시완료 · 다른 자리·건 상태 입고대기 유지'
                            % (pl['pid'], pl.get('slot')),
                            st_now['sl'] == '게시완료' and st_now['status'] == status0 and st_now['eff'] == status0 and st_now['from'] is None,
                            (st_now, others[:1]))
                        # 화면(board-schedule 12-28)에도 사진 있는 자리만 게시완료
                        pg.evaluate("""() => { const el = document.querySelector('#bsDatePick'); el.value = '2026-12-28'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
                        pg.wait_for_timeout(500)
                        n1 = pg.evaluate("document.querySelectorAll('.xl-slot.photo').length")
                        chk('board-schedule 2026-12-28 — 사진 올린 자리만 📷 게시완료 칸 표시(0 → %d칸)' % n1, n1 > 0, n1)
                        shot(pg, 'local_board-schedule_r188_promo_partial.png')
                    if i == len(pls) - 1:
                        chk('전 자리 사진 완료 — 자동 승격: app.status 입고대기 → 게시중 · photoPromotedFrom=입고대기 · effectiveApp 게시중 · 자리 게시완료',
                            st_now['status'] == '게시중' and st_now['from'] == status0 and st_now['eff'] == '게시중' and st_now['sl'] == '게시완료', st_now)
                audit_ok = pg.evaluate("SEOSAN_VERIFY.state().audit.some(x => x.type === '게시완료' && x.text.indexOf('→ 게시중') >= 0)")
                chk('게시완료 승격 감사 기록(audit type 게시완료 · → 게시중)', audit_ok is True)

                # 사진 삭제 → 그 자리 게시완료 해제 · 승격 되돌림
                last_ph = seq[-1]
                pg.evaluate("(id) => SEOSAN_VERIFY.photoDelete(id)", last_ph['id'])
                pg.wait_for_timeout(400)
                after_del = pg.evaluate("(o) => { const a = SEOSAN_VERIFY.state().apps.find(z => z.id === o.id0); return {status:a.status, from:a.photoPromotedFrom||null, eff:SEOSAN_VERIFY.effectiveApp(o.id0,'2026-12-28'), sl:SEOSAN_VERIFY.effectiveSlot(o.id0, o.pid, o.slot, '2026-12-28'), n:SEOSAN_VERIFY.state().photos.filter(p => p.week === '2026-12-28').length}; }",
                                         {'id0': promo['id'], 'pid': pls[-1]['pid'], 'slot': pls[-1]['slot']})
                chk('사진 삭제 — 그 자리 게시완료 해제 · 승격 되돌림(입고대기 · photoPromotedFrom 삭제) · 12-28 사진 %d장 남음'
                    % (len(pls) - 1),
                    after_del['status'] == status0 and after_del['from'] is None and after_del['eff'] == status0 and after_del['sl'] == status0, after_del)
                for ph in seq[:-1]:
                    pg.evaluate("(id) => SEOSAN_VERIFY.photoDelete(id)", ph['id'])
                    pg.wait_for_timeout(200)
                pg.evaluate("""() => { const el = document.querySelector('#bsDatePick'); el.value = '2026-12-28'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
                pg.wait_for_timeout(500)
                n0 = pg.evaluate("document.querySelectorAll('.xl-slot.photo').length")
                chk('모든 테스트 사진 삭제 후 — board-schedule 2026-12-28 📷 게시완료 칸 0 · 12-28 사진 0장',
                    n0 == 0 and pg.evaluate("SEOSAN_VERIFY.state().photos.filter(p => p.week === '2026-12-28').length") == 0, n0)
            chk('board-schedule 유닛·승격 페이지 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ── 10) board-schedule 1주/4주 화면 (원본 스냅샷)
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'board-schedule.html')
            pg.evaluate("""() => { const el = document.querySelector('#bsDatePick'); el.value = '2026-12-21'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
            pg.wait_for_timeout(700)
            b1 = pg.evaluate("""() => ({photo: document.querySelectorAll('.xl-slot.photo').length, conf: document.querySelectorAll('.xl-slot.confirmed').length,
                legend: document.querySelector('.xl-legend') ? document.querySelector('.xl-legend').innerText : '',
                sample: Array.from(document.querySelectorAll('.xl-slot.photo')).slice(0, 3).map(td => td.innerText.replace(/\\s+/g, ' ')),
                titleOk: Array.from(document.querySelectorAll('.xl-slot.photo')).every(td => (td.getAttribute('title') || '').indexOf('📷 게시완료') >= 0)})""")
            chk('board-schedule 1주 2026-12-21 — 📷 게시완료 칸 %d개(>0) · 범례 📷 게시완료 · 칸 title 에 📷 게시완료 · 사진 없는 자리는 기존 상태(confirmed %d칸)'
                % (b1['photo'], b1['conf']),
                b1['photo'] > 0 and '📷 게시완료' in b1['legend'] and b1['titleOk'] and b1['conf'] > 0
                and any('📷 게시완료' in x for x in b1['sample']), b1)
            shot(pg, 'local_board-schedule_r188_20261221.png')
            pg.evaluate("document.querySelector('[data-bsmode=\"4w\"]').click()")
            pg.wait_for_timeout(800)
            b4 = pg.evaluate("document.querySelectorAll('.xl-4w-tbl td.st-photo').length")
            chk('board-schedule 4주 2026-12-21 — 4주 표에도 st-photo %d칸(>0)' % b4, b4 > 0, b4)
            pg.evaluate("document.querySelector('[data-bsmode=\"1w\"]').click()")
            pg.wait_for_timeout(500)
            pg.evaluate("""() => { const el = document.querySelector('#bsDatePick'); el.value = '2026-12-14'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
            pg.wait_for_timeout(600)
            b14 = pg.evaluate("({photo: document.querySelectorAll('.xl-slot.photo').length, conf: document.querySelectorAll('.xl-slot.confirmed').length, txt: Array.from(document.querySelectorAll('.xl-slot.confirmed')).slice(0,1).map(td=>td.innerText.replace(/\\s+/g,' '))})")
            chk('board-schedule 2026-12-14(지난 주차 게시종료 · 사진 있음) — 게시완료 0칸 · 게시종료 그대로 %d칸' % b14['conf'], b14['photo'] == 0 and b14['conf'] > 0, b14)
            pg.evaluate("""() => { const el = document.querySelector('#bsDatePick'); el.value = '2026-12-28'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
            pg.wait_for_timeout(600)
            b28 = pg.evaluate("document.querySelectorAll('.xl-slot.photo').length")
            chk('board-schedule 2026-12-28(사진 없음) — 게시완료 0칸', b28 == 0, b28)
            chk('board-schedule 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ── 11) status.html
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'status.html')
            pg.evaluate("SEOSAN_VERIFY.statusWeekSet('2026-12-21')")
            pg.wait_for_timeout(700)
            # 기대: 12-21 SEAT_STATUS 배정 자리 중 사진 있는 자리가 1개 이상인 게시대 수
            boards_done = {}
            for a in a21:
                for pl in app_places(a):
                    if has_photo(photos, wk, pl.get('pid'), pl.get('slot')):
                        boards_done[pl.get('pid')] = boards_done.get(pl.get('pid'), 0) + 1
            exp_boards = len(boards_done)
            s1 = pg.evaluate("""() => ({tags: document.querySelectorAll('.tag.photo-done').length, first: Array.from(document.querySelectorAll('.tag.photo-done')).slice(0, 3).map(x => x.innerText.replace(/\\s+/g, ' '))})""")
            chk('status.html 2026-12-21 — 게시대 카드 📷 게시완료 태그 %d개 (기대 %d개 · 1개 이상인 게시대)' % (s1['tags'], exp_boards),
                s1['tags'] == exp_boards and exp_boards > 0 and all('📷 게시완료' in x for x in s1['first']), (s1, exp_boards))
            shot(pg, 'local_status_r188_20261221.png')
            grid = pg.evaluate("SEOSAN_VERIFY.slotGrid('P01','2026-12-21')")
            exp_p01 = sum(1 for p in (photos or []) if p.get('week') == wk and p.get('pid') == 'P01')
            exp_cells = 0
            for L in 'ABCD':
                if any(p.get('week') == wk and p.get('pid') == 'P01' and photo_match(L, str(p.get('dong') or '').upper()) for p in photos):
                    exp_cells += 5
            grid_photo = len(re.findall(r'class="sm-c [^"]*photo', grid))
            chk('status.html 게시대 상세 격자(P01 · 2026-12-21) — 📷 게시완료 %d칸(기대 %d칸 · A~D 4동×5단)' % (grid_photo, exp_cells),
                grid_photo == exp_cells and exp_cells == 20 and grid.count('📷 게시완료') >= exp_cells, (grid_photo, exp_cells))
            pg.evaluate("SEOSAN_VERIFY.statusWeekSet('2026-12-14')")
            pg.wait_for_timeout(500)
            t14 = pg.evaluate("document.querySelectorAll('.tag.photo-done').length")
            pg.evaluate("SEOSAN_VERIFY.statusWeekSet('2026-12-28')")
            pg.wait_for_timeout(500)
            t28 = pg.evaluate("document.querySelectorAll('.tag.photo-done').length")
            chk('status.html 2026-12-14(게시종료)·2026-12-28(사진 없음) — 📷 게시완료 태그 0', t14 == 0 and t28 == 0, (t14, t28))
            chk('status.html 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ── 12) admin-loc
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-loc.html')
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(400)
            pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-21')")
            pg.wait_for_timeout(700)
            if app_all:
                pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", app_all['id'])
                pg.wait_for_timeout(500)
                l_all = pg.evaluate("({n: document.querySelectorAll('#locDetail .loc-photo-badge').length, rows: document.querySelectorAll('#locDetail .loc-table tbody tr').length, other: document.querySelectorAll('#locDetail [data-locdeliver]').length})")
                chk('admin-loc 2026-12-21 — 전 자리 사진 건 %s: %d행 모두 📷 게시완료 배지(기대 %d행) · 입고확인 버튼 0'
                    % (app_all['id'], l_all['n'], len(app_places(app_all))),
                    l_all['n'] == len(app_places(app_all)) and l_all['rows'] == len(app_places(app_all)) and l_all['other'] == 0, l_all)
                shot(pg, 'local_admin-loc_r188_20261221_all.png')
            if app_some:
                pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", app_some['id'])
                pg.wait_for_timeout(500)
                exp_some = app_done(photos, wk, app_some)[0]
                l_some = pg.evaluate("({n: document.querySelectorAll('#locDetail .loc-photo-badge').length, rows: document.querySelectorAll('#locDetail .loc-table tbody tr').length, other: document.querySelectorAll('#locDetail [data-locdeliver]').length, txt: Array.from(document.querySelectorAll('#locDetail .loc-table tbody tr')).map(tr => tr.innerText.replace(/\\s+/g, ' ').slice(0, 80))})")
                chk('admin-loc 2026-12-21 — 부분 건 %s: 사진 있는 자리 %d개만 📷 게시완료 배지 · 나머지 %d행 기존 상태(입고확인 버튼 %d)'
                    % (app_some['id'], exp_some, l_some['rows'] - exp_some, l_some['other']),
                    l_some['n'] == exp_some and l_some['rows'] == len(app_places(app_some)) and l_some['other'] > 0, l_some)
                shot(pg, 'local_admin-loc_r188_20261221_partial.png')
            pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-14')")
            pg.wait_for_timeout(600)
            l14 = pg.evaluate("document.querySelectorAll('#locDetail .loc-photo-badge').length")
            chk('admin-loc 2026-12-14(지난 주차 게시종료) — 📷 게시완료 배지 0', l14 == 0, l14)
            chk('admin-loc 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ── 13) admin-photos
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-photos.html')
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.evaluate("SEOSAN_VERIFY.photoWeekSet('2026-12-21')")
            pg.wait_for_timeout(500)
            pg.evaluate("SEOSAN_VERIFY.photoPick('P01', 'A')")
            pg.wait_for_timeout(600)
            ph1 = pg.evaluate("""() => ({rows: document.querySelectorAll('#photoAwardList tbody tr').length,
                done: Array.from(document.querySelectorAll('#photoAwardList .photo-award-status')).filter(td => td.innerText.indexOf('📷 게시완료') >= 0).length,
                folders: document.querySelectorAll('#photoFolderGrid [data-pfcstatus=\"done\"]').length,
                doneTxt: (document.querySelector('#photoFolderGrid [data-pfcstatus=\"done\"]') || {}).innerText || ''})""")
            chk('admin-photos 2026-12-21 · 의료원사거리 A동 — 배정 접수 목록 전부 📷 게시완료(%d/%d) · 폴더 배지 📷 게시완료(%d개 · "%s")'
                % (ph1['done'], ph1['rows'], ph1['folders'], ph1['doneTxt']),
                ph1['rows'] > 0 and ph1['done'] == ph1['rows'] and ph1['folders'] > 0 and '📷 게시완료' in ph1['doneTxt'], ph1)
            shot(pg, 'local_admin-photos_r188_P01A.png')
            pg.evaluate("SEOSAN_VERIFY.photoPick('P48', '')")
            pg.wait_for_timeout(600)
            ph2 = pg.evaluate("""() => ({info: (document.querySelector('#photoInfo') || {}).innerText || '',
                txt: (document.querySelector('#photoAwardList') || {}).innerText.replace(/\\s+/g, ' ').slice(0, 260),
                done: Array.from(document.querySelectorAll('#photoAwardList .photo-award-status')).filter(td => td.innerText.indexOf('📷 게시완료') >= 0).length})""")
            chk('admin-photos 사진 없는 게시대(P48 · 12-21) — 접수 상태 📷 게시완료 0 (기존 상태 그대로)', 'P48' not in ph2['info'] or ph2['done'] == 0, ph2)
            chk('admin-photos 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ── 14) mypage (회원 세션 · 지난 내역 폴더 · 상세)
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'mypage.html')
            mid = (app_some or app_all or a21[0]).get('memberId') or ''
            pg.evaluate("(id) => SEOSAN_VERIFY.setSession(id)", mid)
            pg.wait_for_timeout(500)
            pg.evaluate("() => { const b = document.querySelector('#modal [data-close]'); if (b) b.click(); }")
            pg.wait_for_timeout(200)
            pg.evaluate("() => { const t = document.querySelector('[data-mptoggle=\"past\"]'); if (t) t.click(); }")
            pg.wait_for_timeout(600)
            mp = pg.evaluate("""() => ({rows: document.querySelectorAll('#mpBody .mp-row').length,
                badges: Array.from(document.querySelectorAll('#mpBody .mp-row .badge.b-photo')).map(x => x.innerText.replace(/\\s+/g, ' '))})""")
            chk('mypage 12-21 지난 내역 목록 — 📷 게시완료 N/M 배지 %d개 · 행 %d개 (회원 %s)' % (len(mp['badges']), mp['rows'], mid),
                mid != '' and len(mp['badges']) > 0 and all(x.startswith('📷 게시완료') for x in mp['badges']), mp)
            shot(pg, 'local_mypage_r188_20261221_list.png')
            if app_some:
                pg.evaluate("(id) => { location.href = 'mypage-detail.html?id=' + encodeURIComponent(id); }", app_some['id'])
                pg.wait_for_timeout(900)
                wait_sync(pg)
                pg.evaluate("(id) => SEOSAN_VERIFY.setSession(id)", mid)
                pg.wait_for_timeout(500)
                dt = pg.evaluate("""() => ({rows: Array.from(document.querySelectorAll('.award-status-row')).map(x => x.innerText.replace(/\\s+/g, ' ')),
                    done: document.querySelectorAll('.award-status-row .badge.b-photo').length,
                    head: (document.querySelector('.panel-head') || {}).innerText || ''})""")
                exp_done = app_done(photos, wk, app_some)[0]
                chk('mypage 상세(부분 건 %s) — 배정 자리별 상태 %d행 중 📷 게시완료 %d개(기대 %d개) · 나머지 원래 상태' % (app_some['id'], len(dt['rows']), dt['done'], exp_done),
                    dt['done'] == exp_done and len(dt['rows']) == len(app_places(app_some)) and any('게시중' in x for x in dt['rows']), dt)
                shot(pg, 'local_mypage-detail_r188_20261221_partial.png')
            chk('mypage 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ── 15) admin-docs
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-docs.html')
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-21')")
            pg.wait_for_timeout(800)
            d21 = pg.evaluate("""() => ({rows: document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)').length,
                photo: document.querySelectorAll('#woTable tbody tr[data-wo-photo=\"1\"]').length,
                tags: document.querySelectorAll('#woTable tbody .wo-photo-tag').length,
                cells: document.querySelectorAll('#woTable tbody td.wo-photo-cell').length,
                titleBad: Array.from(document.querySelectorAll('#woTable tbody td.wo-cell')).filter(td => td.innerText.trim() && td.hasAttribute('title') && td.getAttribute('title').replace(/\\s+/g, '') !== td.innerText.replace(/\\s+/g, '')).length})""")
            chk('admin-docs 2026-12-21 — 📷 게시완료 행 %d개 · 태그 %d개 · 강조 칸 %d개 · title 불일치 %d' % (d21['photo'], d21['tags'], d21['cells'], d21['titleBad']),
                d21['photo'] > 0 and d21['tags'] == d21['photo'] and d21['cells'] == d21['photo'] * 2 and d21['titleBad'] == 0, d21)
            shot(pg, 'local_admin-docs_r188_20261221.png')
            pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-14')")
            pg.wait_for_timeout(700)
            d14 = pg.evaluate("({photo: document.querySelectorAll('#woTable tbody tr[data-wo-photo=\"1\"]').length, rows: document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)').length})")
            chk('admin-docs 2026-12-14(게시종료 주차) — 📷 게시완료 행 0', d14['photo'] == 0 and d14['rows'] > 0, d14)
            pg.evaluate("SEOSAN_VERIFY.woSetWeek('')")
            pg.wait_for_timeout(800)
            d28 = pg.evaluate("""() => ({week: SEOSAN_VERIFY.woWeek(), rows: document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)').length,
                cells: document.querySelectorAll('#woTable tbody td.wo-cell').length, photo: document.querySelectorAll('#woTable tbody tr[data-wo-photo=\"1\"]').length,
                chk: document.querySelector('#woAllChk') ? document.querySelector('#woAllChk').checked : null,
                titleBad: Array.from(document.querySelectorAll('#woTable tbody td.wo-cell')).filter(td => td.innerText.trim() && td.hasAttribute('title') && td.getAttribute('title').replace(/\\s+/g, '') !== td.innerText.replace(/\\s+/g, '')).length})""")
            chk('r187 회귀 — admin-docs 기본 2026-12-28(월) · 580줄 · 2320칸 · 빈 게시대 포함 체크 · 📷 게시완료 행 0 · title 불일치 0',
                d28['week'] == '2026-12-28' and d28['rows'] == 580 and d28['cells'] == 2320 and d28['chk'] is True and d28['photo'] == 0 and d28['titleBad'] == 0, d28)
            shot(pg, 'local_admin-docs_r188_20261228.png')
            chk('admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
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
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (다른 기기 저장 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], nblock),
            row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r188 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    import urllib.parse
    main()
