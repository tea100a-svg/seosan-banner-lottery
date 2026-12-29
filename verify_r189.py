# -*- coding: utf-8 -*-
"""r189 검증 — 게첨사진 등록자 '마스터' → '현장실무자 김재봉'

   · 김재봉 님 지시(2026-12-29): "홈페이지 사진 내려 받을 때 올린사람 마스터로 표기 되잖아.
     그럼 홈페이지에 마스터가 관여하는것 처럼 보임.." · "내가 너랑 올린건 현장실무자 김재봉으로"
   · 코드 — photoByLabel() super → '현장실무자 김재봉' · photoByDisplay(ph) 로 예전 '마스터'/'AI 쪼코파이' 표시 정규화
     · addPhotoRecord by 정규화 · photoMeta · 확대 모달 · 게첨 확인서 · 사진 카드 · 보관함 검색
   · 공용 DB — lottery_state.photos 의 by '마스터'(105)·'AI 쪼코파이'(42) → '현장실무자 김재봉'(147) (v319 → v320)

    python3 seosan-banner-lottery/multipage/verify_r189.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261229r189 · 구버전(20261228r188) 잔존 0
 2) app.js — PHOTO_BY_FIELD·PHOTO_BY_LEGACY·photoByLabel·photoByDisplay · 표시 5곳 적용 · addPhotoRecord 정규화
 3) 역할 문구('협회직원 · 마스터'·'마스터 관리') 그대로 · r188 코드 회귀 없음 · README r189 · docs/releases-r189.md
[공용 DB — 읽기 전용 확인]
 4) lottery_state version >= 320 · photos 251장 — '현장실무자 김재봉' 147 · '이현장 (협회직원)' 78 · '김현장 (협회직원)' 26 · '마스터'/'AI 쪼코파이' 0
[동작 — Chromium, 로컬 서버, 공용 DB 응답 주입(비GET 전부 차단 · DB 무변경)]
 5) admin-photos.html(super · 2026-12-28) — 사진 카드 등록자 전부 '현장실무자 김재봉' · '마스터'/'AI 쪼코파이' 0
 6) 확대 보기 모달 — '등록일 · 현장실무자 김재봉' · '마스터' 0
 7) 게첨 확인서(photoProof) — '사진 등록 · <일시> · 현장실무자 김재봉' · '마스터'/'AI 쪼코파이' 0 · 파일명에 등록자 없음
 8) super 새 사진 등록 — by '현장실무자 김재봉' (by '마스터'/'AI 쪼코파이' 로 넣어도 정규화 · 다른 이름은 유지) · 카드·확인서 표시
 9) 예전 값('마스터'/'AI 쪼코파이')이 남은 상태 주입 — photoMeta·사진 카드·확인서 모두 '현장실무자 김재봉' 표시
10) mypage-detail(회원) — 사진 카드·게첨 확인서 '현장실무자 김재봉' · '마스터' 0
11) 콘솔 오류 0 · 공용 DB version·해시 변화 없음(읽기 전용)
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
VER = '20261229r189'
OLD = ['20261228r188']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r189')
FIELD = '현장실무자 김재봉'
LEGACY = ['마스터', 'AI 쪼코파이']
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
    rel = os.path.join(ROOT, 'docs', 'releases-r189.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''
    html_photos = open(os.path.join(ROOT, 'admin-photos.html'), encoding='utf-8').read()

    chk('app.js — PHOTO_BY_FIELD/PHOTO_BY_LEGACY · photoByLabel(super → 현장실무자 김재봉) · photoByDisplay(예전 값 정규화)',
        "var PHOTO_BY_FIELD = '현장실무자 김재봉';" in app
        and "var PHOTO_BY_LEGACY = ['마스터', 'AI 쪼코파이'];" in app
        and "function photoByLabel() { return currentAccessRole() === 'super' ? PHOTO_BY_FIELD :" in app
        and "function photoByDisplay(ph) { var b = String((ph && ph.by) || ''); return PHOTO_BY_LEGACY.indexOf(b) >= 0 ? PHOTO_BY_FIELD : b; }" in app
        and "currentAccessRole() === 'super' ? '마스터' :" not in app)
    chk('app.js — addPhotoRecord 가 by 를 photoByDisplay 로 정규화 · photoMeta 도 photoByDisplay',
        "by: photoByDisplay({ by: o.by }) || photoByLabel()," in app
        and "at: ph.at || '', by: photoByDisplay(ph)," in app)
    chk('app.js — 등록자 표시 4곳(확대 모달 · 게첨 확인서 · 사진 카드 · 보관함 검색)이 photoByDisplay 사용 · 남은 ph.by 직접 표시 0',
        "esc(ph.at || '—') + ' · ' + esc(photoByDisplay(ph)) + '<" in app
        and "(ph.at || '') + ' · ' + photoByDisplay(ph)) + '</td></tr>'" in app
        and "esc(ph.at || '') + ' · ' + esc(photoByDisplay(ph)) + '</span>'" in app
        and "ph.name || '', photoByDisplay(ph), ph.id].join(' ').toLowerCase();" in app
        and app.count('photoByDisplay(') >= 8
        and "esc(ph.by || '')" not in app
        and "(ph.by || '')" not in app)
    chk('역할 문구는 그대로 — admin-photos.html \"협회직원 · 마스터\" 안내 · 좌측 메뉴 \"마스터 관리\" 유지',
        '협회직원 · 마스터' in html_photos and '마스터 관리' in html_photos
        and "label: '마스터'" in app)
    chk('r188 회귀 — PHOTO_DONE_STATUS · hasPhotoForSlot · effectiveSlotStatus · photoReconcileAppStatus 그대로',
        "var PHOTO_DONE_STATUS = '게시완료';" in app
        and "function hasPhotoForSlot(week, pid, slot) {" in app
        and "function effectiveSlotStatus(app, place, week) {" in app
        and "function photoReconcileAppStatus(week) {" in app)
    chk('README r189 절 · docs/releases-r189.md 존재 · 캐시 버스터 %s 기재' % VER,
        'r189' in readme and VER in readme and len(reldoc) > 500 and 'r189' in reldoc and VER in reldoc,
        (len(reldoc), os.path.exists(rel)))


def db_checks(row):
    st = row['state']
    photos = st.get('photos') or []
    cnt = {}
    for p in photos:
        b = p.get('by') or ''
        cnt[b] = cnt.get(b, 0) + 1
    want = {FIELD: 147, '이현장 (협회직원)': 78, '김현장 (협회직원)': 26}
    chk('공용 DB lottery_state v%s (>=320) · photos %d장 · 등록자 분포 %s' % (row.get('version'), len(photos), cnt),
        int(row.get('version') or 0) >= 320 and len(photos) == 251 and cnt == want,
        (row.get('version'), len(photos), cnt))
    chk('공용 DB photos — \'마스터\' 0 · \'AI 쪼코파이\' 0 (전부 \'현장실무자 김재봉\'으로 정리)',
        sum(1 for p in photos if p.get('by') == '마스터') == 0 and sum(1 for p in photos if p.get('by') == 'AI 쪼코파이') == 0
        and sum(1 for p in photos if p.get('by') == FIELD) == 147)
    # 다른 필드 보존 표본 — 업로드 사진 1장은 path·bytes·quality·uploadedAt·expiresAt 이 있고 by 만 바뀌었어야
    one = next((p for p in photos if p.get('id') == 'PH-0001'), None)
    chk('공용 DB 표본 PH-0001 — by \'현장실무자 김재봉\' · path·bytes·quality·uploadedAt·expiresAt 보존',
        bool(one) and one.get('by') == FIELD and one.get('path') == '2026-12-21/P03/1798165984732-bdg9a2.jpg'
        and one.get('bytes') == 218286 and one.get('quality') == 0.66 and one.get('uploadedAt') == '2026-12-25 11:33'
        and one.get('expiresAt') == '2027-03-25', one and {k: one.get(k) for k in ('by', 'path', 'bytes', 'quality', 'uploadedAt', 'expiresAt')})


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
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 320)
    db_checks(row)
    st = row['state']
    photos = st.get('photos') or []
    # 2026-12-28 (AI 쪼코파이 → 현장실무자 김재봉) 사진이 가장 많은 게시대·동
    p28 = {}
    for p in photos:
        if p.get('week') == '2026-12-28':
            k = (p.get('pid'), p.get('dong') or '')
            p28[k] = p28.get(k, 0) + 1
    pick28 = sorted(p28.items(), key=lambda kv: -kv[1])[0][0] if p28 else ('P03', '')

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

            # ── 5~8) admin-photos (super) — 실제 정리된 공용 DB 스냅샷
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-photos.html')
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(300)
            pg.evaluate("SEOSAN_VERIFY.photoWeekSet('2026-12-28')")
            pg.wait_for_timeout(400)
            pg.evaluate("(x) => SEOSAN_VERIFY.photoPick(x.pid, x.dong)", {'pid': pick28[0], 'dong': pick28[1]})
            pg.wait_for_timeout(700)
            ap = pg.evaluate("""(x) => {
                const cards = Array.from(document.querySelectorAll('#photoList .photo-card'));
                const metas = cards.map(c => (c.querySelector('.pc-meta span') || {}).innerText || '');
                const listTxt = document.querySelector('#photoList').innerText;
                const meta = SEOSAN_VERIFY.photosOf('2026-12-28', x.pid, x.dong);
                return {n: cards.length, metas: metas.slice(0, 4),
                    fieldN: metas.filter(t => t.indexOf('현장실무자 김재봉') >= 0).length,
                    masterN: (listTxt.match(/마스터/g) || []).length, aiN: (listTxt.match(/AI 쪼코파이/g) || []).length,
                    cells: meta.length, bys: Array.from(new Set(meta.map(m => m.by))), expect: x.n};
            }""", {'pid': pick28[0], 'dong': pick28[1], 'n': pick28[1] and p28[pick28]})
            chk('admin-photos.html(super · 2026-12-28 · %s %s동) — 사진 카드 %d장 모두 등록자 \'현장실무자 김재봉\' · \'마스터\' 0 · \'AI 쪼코파이\' 0'
                % (pick28[0], pick28[1] or '(전체)', ap['n']),
                ap['n'] > 0 and ap['fieldN'] == ap['n'] and ap['masterN'] == 0 and ap['aiN'] == 0
                and ap['bys'] == [FIELD] and ap['n'] == p28[pick28], ap)
            shot(pg, 'local_admin-photos_r189_20261228.png')

            # 확대 보기 모달
            pg.evaluate("() => { const b = document.querySelector('#photoList .pc-img[data-photoview]'); if (b) b.click(); }")
            pg.wait_for_timeout(500)
            md = pg.evaluate("""() => { const m = document.querySelector('#modal') || document.querySelector('.modal'); const t = m ? m.innerText : '';
                return {open: !!m, txt: t.replace(/\\s+/g, ' ').slice(0, 500), hasField: t.indexOf('등록일') >= 0 && t.indexOf('현장실무자 김재봉') >= 0,
                    master: (t.match(/마스터/g) || []).length}; }""")
            chk('확대 보기 모달 — \'등록일 · 현장실무자 김재봉\' 표시 · \'마스터\' 0', md['open'] and md['hasField'] and md['master'] == 0, md)
            shot(pg, 'local_photo-modal_r189.png')
            pg.evaluate("() => { const b = document.querySelector('#modal [data-close], .modal [data-close]'); if (b) b.click(); }")
            pg.wait_for_timeout(250)

            # 게첨 확인서 — 사진이 연결된 접수 건
            ids = pg.evaluate("SEOSAN_VERIFY.photoAppIds()")
            id28 = next((x['id'] for x in ids if x.get('week') == '2026-12-28'), ids[0]['id'] if ids else None)
            pf = pg.evaluate("(id) => SEOSAN_VERIFY.photoProof(id)", id28)
            chk('게첨 확인서(photoProof · %s) — 사진 %d장 · \'사진 등록\' 칸에 \'현장실무자 김재봉\' · \'마스터\'/\'AI 쪼코파이\' 0 · 파일명에 등록자 없음'
                % (id28, pf['n'] if pf else -1),
                bool(pf) and pf['n'] > 0 and '사진 등록' in pf['html'] and ('· ' + FIELD) in pf['html']
                and '마스터' not in pf['html'] and 'AI 쪼코파이' not in pf['html']
                and all(('마스터' not in nm and '현장실무자' not in nm) for nm in pf['names']), (pf and pf['n'], pf and pf['html'][:200]))
            shot(pg, 'local_photo-proof_r189.png')

            # 스냅샷 photoMeta — by 전부 새 이름
            keep28 = pg.evaluate("""(x) => { const m = SEOSAN_VERIFY.photosOf('2026-12-28', x.pid, x.dong); return {n: m.length, bys: Array.from(new Set(m.map(z => z.by)))}; }""",
                                 {'pid': pick28[0], 'dong': pick28[1]})
            chk('photoMeta(photosOf) — 2026-12-28 %s %s동 사진 by 전부 \'현장실무자 김재봉\'' % (pick28[0], pick28[1] or '전체'),
                keep28['n'] > 0 and keep28['bys'] == [FIELD], keep28)

            # 8) super 새 사진 등록 — 등록자 표기
            t1 = pg.evaluate("(x) => SEOSAN_VERIFY.photoAdd({week:'2026-12-28', pid:x.pid, dong:x.dong, sample:true, name:'r189_new.svg'})", {'pid': pick28[0], 'dong': pick28[1]})
            t2 = pg.evaluate("(x) => SEOSAN_VERIFY.photoAddRaw({week:'2026-12-28', pid:x.pid, dong:x.dong, sample:true, name:'r189_old1.svg', by:'마스터'})", {'pid': pick28[0], 'dong': pick28[1]})
            t3 = pg.evaluate("(x) => SEOSAN_VERIFY.photoAddRaw({week:'2026-12-28', pid:x.pid, dong:x.dong, sample:true, name:'r189_old2.svg', by:'AI 쪼코파이'})", {'pid': pick28[0], 'dong': pick28[1]})
            t4 = pg.evaluate("(x) => SEOSAN_VERIFY.photoAddRaw({week:'2026-12-28', pid:x.pid, dong:x.dong, sample:true, name:'r189_other.svg', by:'홍길동 (협회직원)'})", {'pid': pick28[0], 'dong': pick28[1]})
            chk('새 사진 등록(super) — 기본 by \'현장실무자 김재봉\' · by \'마스터\'/\'AI 쪼코파이\' 로 넣어도 \'현장실무자 김재봉\' 정규화 · 다른 이름(\'홍길동 (협회직원)\')은 유지',
                t1['by'] == FIELD and t2['by'] == FIELD and t3['by'] == FIELD and t4['by'] == '홍길동 (협회직원)',
                (t1['by'], t2['by'], t3['by'], t4['by']))
            pg.evaluate("(x) => SEOSAN_VERIFY.photoPick(x.pid, x.dong)", {'pid': pick28[0], 'dong': pick28[1]})
            pg.wait_for_timeout(500)
            cardNew = pg.evaluate("""(id) => { const c = Array.from(document.querySelectorAll('#photoList .photo-card')).find(x => { const im = x.querySelector('.pc-img'); return im && im.getAttribute('data-photoview') === id; });
                return c ? c.innerText.replace(/\\s+/g, ' ').slice(0, 200) : ''; }""", t1['id'])
            chk('새 사진 카드 — 등록자 \'현장실무자 김재봉\' 표시 · \'마스터\' 0', FIELD in cardNew and '마스터' not in cardNew, cardNew)
            shot(pg, 'local_admin-photos_r189_new_upload.png')
            for tid in [t1['id'], t2['id'], t3['id'], t4['id']]:
                pg.evaluate("(id) => SEOSAN_VERIFY.photoDelete(id)", tid)
                pg.wait_for_timeout(150)
            chk('admin-photos 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ── 9) 예전 값이 남은 상태 주입 — 화면에서도 새 이름으로
            leg = copy.deepcopy(row)
            lp = next((x for x in leg['state']['photos'] if x.get('week') == '2026-12-28'), None)
            lp2 = next((x for x in leg['state']['photos'] if x.get('week') == '2026-12-28' and x is not lp), lp)
            if lp:
                lp['by'] = '마스터'
            if lp2:
                lp2['by'] = 'AI 쪼코파이'
            box = {'row': leg}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-photos.html')
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(300)
            pg.evaluate("SEOSAN_VERIFY.photoWeekSet('2026-12-28')")
            pg.wait_for_timeout(400)
            pg.evaluate("(x) => SEOSAN_VERIFY.photoPick(x.pid, x.dong)", {'pid': lp.get('pid'), 'dong': lp.get('dong') or ''})
            pg.wait_for_timeout(700)
            lg = pg.evaluate("""(x) => { const meta = SEOSAN_VERIFY.photosOf('2026-12-28', x.pid, x.dong); const txt = document.querySelector('#photoList').innerText;
                const pf = SEOSAN_VERIFY.photoProof(SEOSAN_VERIFY.photoAppIds().find(a => a.week === '2026-12-28') ? SEOSAN_VERIFY.photoAppIds().find(a => a.week === '2026-12-28').id : SEOSAN_VERIFY.photoAppIds()[0].id);
                const raw = SEOSAN_VERIFY.state().photos.filter(p => p.week === '2026-12-28').map(p => p.by);
                return {rawOld: raw.filter(b => b === '마스터' || b === 'AI 쪼코파이').length, bys: Array.from(new Set(meta.map(m => m.by))),
                    listMaster: (txt.match(/마스터/g) || []).length, listField: (txt.match(/현장실무자 김재봉/g) || []).length,
                    proofField: pf && pf.html.indexOf('· ' + '현장실무자 김재봉') >= 0, proofMaster: pf ? (pf.html.match(/마스터/g) || []).length : -1}; }""",
                                 {'pid': lp.get('pid'), 'dong': lp.get('dong') or ''})
            chk('예전 값 주입(사진 2장 by \'마스터\'·\'AI 쪼코파이\') — photoMeta·사진 카드·확인서 모두 \'현장실무자 김재봉\' 표시 · \'마스터\' 0',
                lg['rawOld'] >= 2 and lg['bys'] == [FIELD] and lg['listMaster'] == 0 and lg['listField'] > 0
                and lg['proofField'] and lg['proofMaster'] == 0, lg)
            shot(pg, 'local_admin-photos_r189_legacy.png')
            chk('예전 값 표시 페이지 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ── 10) mypage-detail (회원)
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'mypage.html')
            mm = pg.evaluate("""() => { const ids = SEOSAN_VERIFY.photoAppIds(); const apps = SEOSAN_VERIFY.state().apps;
                for (const x of ids) { const a = apps.find(z => z.id === x.id); if (!a || !a.memberId) continue;
                  const ps = SEOSAN_VERIFY.photosFor(a.id); const nf = ps.filter(p => p.by === '현장실무자 김재봉').length;
                  if (nf > 0) return {id: a.id, mid: a.memberId, week: x.week, n: x.n, field: nf}; }
                return null; }""")
            if mm:
                pg.evaluate("(id) => SEOSAN_VERIFY.setSession(id)", mm['mid'])
                pg.wait_for_timeout(400)
                pg.evaluate("() => { const b = document.querySelector('#modal [data-close]'); if (b) b.click(); }")
                pg.wait_for_timeout(200)
                pg.evaluate("(id) => { location.href = 'mypage-detail.html?id=' + encodeURIComponent(id); }", mm['id'])
                pg.wait_for_timeout(1000)
                wait_sync(pg)
                pg.evaluate("(id) => SEOSAN_VERIFY.setSession(id)", mm['mid'])
                pg.wait_for_timeout(700)
                mp = pg.evaluate("""() => { const box = document.querySelector('#mpPhotoBox');
                    const t = box ? box.innerText : '';
                    const cards = box ? Array.from(box.querySelectorAll('.photo-card')).map(c => c.innerText.replace(/\\s+/g, ' ').slice(0, 200)) : [];
                    return {open: !!box, cards: cards.length, txt: t.replace(/\\s+/g, ' ').slice(0, 300),
                        fieldN: cards.filter(c => c.indexOf('현장실무자 김재봉') >= 0).length,
                        master: (t.match(/마스터/g) || []).length, ai: (t.match(/AI 쪼코파이/g) || []).length}; }""")
                chk('mypage-detail(회원 · %s) — 게첨사진 카드 %d장 중 \'현장실무자 김재봉\' %d장(>0) · \'마스터\'/\'AI 쪼코파이\' 0' % (mm['id'], mp['cards'], mp['fieldN']),
                    mp['open'] and mp['cards'] > 0 and mp['fieldN'] >= 1 and mp['fieldN'] >= mm['field'] and mp['master'] == 0 and mp['ai'] == 0, (mp, mm))
                shot(pg, 'local_mypage-detail_r189_photo.png')
            else:
                chk('mypage-detail(회원) — 사진 연결 접수 건', False, '사진 있는 회원 접수 없음')
            chk('mypage-detail 콘솔 오류 0', len(errs) == 0, errs[:4])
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
    print('\n=== r189 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
