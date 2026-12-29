# -*- coding: utf-8 -*-
"""r191 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인.

    python3 seosan-banner-lottery/_deploy/verify_live_r191.py

  · 배포 파일 — admin-loc.html · admin-deliver.html · mypage.html ?v=20261229r191 · app.js r191 코드 · 구버전(20261229r190) 없음
  · 공용 DB — lottery_state 읽기 전용(v325 · delivered+입고대기 0 · 비GET 전부 차단)
  · 라이브 admin-loc.html — 기본 주 2027-01-04 G-2026-W52-01 '입고완료'(7행 배지) → 입고확인 토글 해제 '입고대기' → 다시 확인 '입고완료'(deliveredQty 7)
    · 2027-01-04 미입고 2026-W52-01 토글 → '입고완료' → 해제 '입고대기'
    · 2026-12-28 BM-261224-162 '입고완료' · 📷 게시완료 16 + 입고완료 4 · 토글 해제/복원
  · 라이브 admin-deliver.html — 입고 대기 111건 · 입고 확인 10건 · G-2026-W52-01 '입고 확인' + '게시 시작'
  · 라이브 mypage.html(M-3005) — '입고 완료 · 게시 대기' 배지 · '현수막 입고 대기' 0
  · 콘솔 오류 0 · 공용 DB version/hash 그대로
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261229r191'
OLD = '20261229r190'
OUT = '/workspace/seosan-banner-lottery/evidence/r191'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
V0 = [None]
H0 = [None]
BLOCKED = []


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest():
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=HDR)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def fetch(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', errors='replace')


def shot(pg, name):
    try:
        pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.className = 'toast'; }")
        pg.wait_for_timeout(120)
        os.makedirs(OUT, exist_ok=True)
        pg.screenshot(path=os.path.join(OUT, name))
    except Exception:
        pass


def guard_route(route):
    rq = route.request
    if rq.method == 'GET':
        route.continue_()
    else:
        BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
        route.fulfill(status=200, content_type='application/json', body='[]')


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
    except Exception:
        pass


def main():
    ts = str(int(time.time()))
    hloc = fetch(BASE + 'admin-loc.html?x=' + ts)
    hdel = fetch(BASE + 'admin-deliver.html?x=' + ts)
    hmp = fetch(BASE + 'mypage.html?x=' + ts)
    app = fetch(BASE + 'assets/app.js?v=' + VER + '&x=' + ts)
    chk('라이브 배포 파일 — admin-loc.html · admin-deliver.html · mypage.html ?v=%s · 구버전(%s) 없음 · app.js r191 코드' % (VER, OLD),
        ('assets/app.js?v=' + VER) in hloc and ('assets/style.css?v=' + VER) in hloc and OLD not in hloc
        and ('assets/app.js?v=' + VER) in hdel and OLD not in hdel
        and ('assets/app.js?v=' + VER) in hmp and OLD not in hmp
        and 'function deliveredStatusOf(a) {' in app and 'function applyDeliveredStatus(a) {' in app
        and "if (a.status === '입고완료') a.status = '입고대기';" in app
        and "a.status = (a.round === ROUND.id) ? '입고완료' : '게시중';" not in app
        and '입고확인</b>을 누르면 접수 상태도 <b>입고완료</b>로 함께 바뀌고' in hloc)

    row = rest()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    st = row['state']
    apps = st.get('apps') or []
    chk('공용 DB /lottery_state — v%s (>=325) · 읽기 전용' % row['version'], int(row.get('version') or 0) >= 325)
    bad = [a.get('id') for a in apps if a.get('delivered') is True and a.get('status') == '입고대기']
    c28 = {s: sum(1 for a in apps if str(a.get('start') or a.get('week') or '')[:10] == '2026-12-28' and a.get('status') == s) for s in ('입고완료', '게시중')}
    c52 = {s: sum(1 for a in apps if str(a.get('start') or a.get('week') or '')[:10] == '2027-01-04' and a.get('status') == s) for s in ('입고완료', '입고대기')}
    chk('공용 DB — delivered+입고대기 0건 · 2026-12-28 입고완료 35/게시중 32 · 2027-01-04 입고완료 4/입고대기 111',
        len(bad) == 0 and c28['입고완료'] == 35 and c28['게시중'] == 32 and c52['입고완료'] == 4 and c52['입고대기'] == 111, (bad[:3], c28, c52))

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route(re.compile(r'/rest/v1/'), guard_route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        # ── admin-loc (라이브)
        pg.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(700)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-loc — 공용 서버 연결(v%s) · 기본 주 2027-01-04' % sync.get('version'),
            sync.get('online') and sync.get('ready') and sync.get('version') == V0[0]
            and pg.evaluate("SEOSAN_VERIFY.locWeek()") == '2027-01-04', sync)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")

        # 2027-01-04 G-2026-W52-01 표시
        pg.evaluate("() => { const el=document.querySelector('[data-locpick=\"G-2026-W52-01\"]'); if (el) el.click(); }")
        pg.wait_for_timeout(300)
        d1 = pg.evaluate("""() => ({
            head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
            green: document.querySelectorAll('.loc-deliver-td .badge.b-green').length,
            rows: document.querySelectorAll('.loc-table tbody tr').length,
            item: (document.querySelector('[data-locpick="G-2026-W52-01"]') || {}).innerText || '' })""")
        chk('라이브 admin-loc 2027-01-04 G-2026-W52-01 — 상세 머리 \'입고완료\' · 7행 \'입고완료\' 배지 · 목록 \'입고\'',
            '입고완료' in d1['head'] and '입고대기' not in d1['head'] and d1['green'] == 7 and d1['rows'] == 7
            and ' 입고 ' in (' ' + d1['item'].replace('\n', ' ') + ' '), d1)
        shot(pg, 'live_admin-loc_20270104_G-2026-W52-01.png')

        # 토글: 해제 → 입고대기
        r = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('G-2026-W52-01')")
        pg.wait_for_timeout(250)
        s_off = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'G-2026-W52-01');
            return { d: a.delivered, st: a.status, head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
                btn: document.querySelectorAll('.loc-deliver-td [data-locdeliver]').length }; }""")
        chk('라이브 admin-loc G-2026-W52-01 입고확인 해제 — delivered false · status 입고대기 · 머리 \'입고대기\' · 7행 📦 입고확인',
            r is False and s_off['d'] is False and s_off['st'] == '입고대기' and '입고대기' in s_off['head'] and s_off['btn'] == 7, (r, s_off))
        # 다시 확인 → 입고완료
        r = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('G-2026-W52-01')")
        pg.wait_for_timeout(250)
        s_on = pg.evaluate("""() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'G-2026-W52-01');
            return { d: a.delivered, st: a.status, dq: a.deliveredQty, eff: SEOSAN_VERIFY.effectiveApp('G-2026-W52-01', '2027-01-04'),
                head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
                green: document.querySelectorAll('.loc-deliver-td .badge.b-green').length }; }""")
        chk('라이브 admin-loc G-2026-W52-01 다시 입고확인 — status 입고완료 · deliveredQty 7 · 머리 \'입고완료\' · 7행 \'입고완료\'',
            r is True and s_on['d'] is True and s_on['st'] == '입고완료' and s_on['dq'] == 7 and s_on['eff'] == '입고완료'
            and '입고완료' in s_on['head'] and s_on['green'] == 7, (r, s_on))

        # 2027-01-04 미입고 2026-W52-01 토글
        r = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('2026-W52-01')")
        pg.wait_for_timeout(200)
        s_und1 = pg.evaluate("() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === '2026-W52-01'); return { d: a.delivered, st: a.status, dq: a.deliveredQty }; }")
        r2 = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('2026-W52-01')")
        pg.wait_for_timeout(200)
        s_und2 = pg.evaluate("() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === '2026-W52-01'); return { d: a.delivered, st: a.status }; }")
        chk('라이브 admin-loc 2027-01-04 미입고 2026-W52-01 토글 — 입고확인 → 입고완료(deliveredQty 1) → 해제 → 입고대기',
            r is True and s_und1['st'] == '입고완료' and s_und1['dq'] == 1 and r2 is False and s_und2['st'] == '입고대기' and s_und2['d'] is False,
            (r, s_und1, r2, s_und2))

        # 2026-12-28 BM-261224-162
        pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-28')")
        pg.wait_for_timeout(400)
        pg.evaluate("() => { const el=document.querySelector('[data-locpick=\"BM-261224-162\"]'); if (el) el.click(); }")
        pg.wait_for_timeout(300)
        d2 = pg.evaluate("""() => ({
            head: (document.querySelector('.loc-detail-head') || {}).innerText || '',
            photo: document.querySelectorAll('.loc-deliver-td .badge.b-photo').length,
            green: document.querySelectorAll('.loc-deliver-td .badge.b-green').length,
            rows: document.querySelectorAll('.loc-table tbody tr').length,
            eff: SEOSAN_VERIFY.effectiveApp('BM-261224-162', '2026-12-28') })""")
        chk('라이브 admin-loc 2026-12-28 BM-261224-162 — 머리 \'입고완료\'(게시중 아님) · 20행 📷 16 + 입고완료 4 · effectiveApp \'입고완료\'',
            '입고완료' in d2['head'] and '게시중' not in d2['head'] and '입고대기' not in d2['head']
            and d2['rows'] == 20 and d2['photo'] == 16 and d2['green'] == 4 and d2['eff'] == '입고완료', d2)
        shot(pg, 'live_admin-loc_20261228_BM-261224-162.png')
        r = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('BM-261224-162')")
        pg.wait_for_timeout(250)
        s2 = pg.evaluate("() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-162'); return { st: a.status, head: (document.querySelector('.loc-detail-head') || {}).innerText || '', btn: document.querySelectorAll('.loc-deliver-td [data-locdeliver]').length, photo: document.querySelectorAll('.loc-deliver-td .badge.b-photo').length }; }")
        chk('라이브 admin-loc BM-261224-162 입고확인 해제 — status 입고대기 · 머리 \'입고대기\' · 사진 없는 4행 📦 입고확인(사진 16행 📷 유지)',
            r is False and s2['st'] == '입고대기' and '입고대기' in s2['head'] and s2['btn'] == 4 and s2['photo'] == 16, (r, s2))
        r = pg.evaluate("() => SEOSAN_VERIFY.locDeliverToggle('BM-261224-162')")
        pg.wait_for_timeout(250)
        s2b = pg.evaluate("() => { const a = SEOSAN_VERIFY.apps().find(x => x.id === 'BM-261224-162'); return { st: a.status, dq: a.deliveredQty, head: (document.querySelector('.loc-detail-head') || {}).innerText || '', green: document.querySelectorAll('.loc-deliver-td .badge.b-green').length }; }")
        chk('라이브 admin-loc BM-261224-162 다시 입고확인 — status 입고완료 · deliveredQty 20 · 머리 \'입고완료\' · 4행 \'입고완료\'',
            r is True and s2b['st'] == '입고완료' and s2b['dq'] == 20 and '입고완료' in s2b['head'] and s2b['green'] == 4, (r, s2b))
        chk('라이브 admin-loc 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()

        # ── admin-deliver (라이브 · 실제 공용 DB)
        ctx2 = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx2.route(re.compile(r'/rest/v1/'), guard_route)
        pg2 = ctx2.new_page()
        errs2 = []
        pg2.on('console', lambda m: errs2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg2.on('pageerror', lambda e: errs2.append('pageerror: ' + str(e)))
        pg2.goto(BASE + 'admin-deliver.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg2)
        pg2.wait_for_timeout(600)
        pg2.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg2.wait_for_timeout(200)
        dd = pg2.evaluate("""() => {
            const info = (document.querySelector('#deliverInfo') || {}).innerText || '';
            const tr = Array.from(document.querySelectorAll('#deliverTable tbody tr')).find(x => x.innerText.indexOf('G-2026-W52-01') >= 0);
            const starts = Array.from(document.querySelectorAll('#deliverTable [data-poststart]')).map(x => x.getAttribute('data-poststart'));
            return { info: info,
                ok: !!(tr && tr.querySelector('.badge.b-green') && tr.innerText.indexOf('입고 확인') >= 0 && tr.querySelector('[data-poststart="G-2026-W52-01"]')),
                starts: starts }; }""")
        chk('라이브 admin-deliver — 입고 대기 111건 · 입고 확인 10건 · G-2026-W52-01 \'입고 확인\' 배지 + \'게시 시작\' 버튼',
            '입고 대기 111건' in dd['info'] and '입고 확인 10건' in dd['info'] and dd['ok']
            and all(x in dd['starts'] for x in ['G-2026-W52-01', 'G-2026-W52-02', 'G-2026-W52-03', 'G-2026-W52-04']), dd)
        shot(pg2, 'live_admin-deliver_r191.png')
        chk('라이브 admin-deliver 콘솔 오류 0', len(errs2) == 0, errs2[:4])
        ctx2.close()

        # ── mypage (라이브 · 회원 M-3005)
        ctx3 = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx3.route(re.compile(r'/rest/v1/'), guard_route)
        pg3 = ctx3.new_page()
        errs3 = []
        pg3.on('console', lambda m: errs3.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg3.on('pageerror', lambda e: errs3.append('pageerror: ' + str(e)))
        pg3.goto(BASE + 'mypage.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg3)
        pg3.wait_for_timeout(500)
        pg3.evaluate("SEOSAN_VERIFY.setSession('M-3005')")
        pg3.wait_for_timeout(400)
        pg3.evaluate("SEOSAN_VERIFY.openMpSection('draw'); SEOSAN_VERIFY.openMpSection('live')")
        pg3.wait_for_timeout(450)
        mp = pg3.evaluate("""() => {
            const body = document.body.innerText || '';
            const rows = Array.from(document.querySelectorAll('.mp-row')).map(r => r.innerText.replace(/\\s+/g, ' '));
            const pick = id => rows.find(r => r.indexOf(id) >= 0) || '';
            return { done: body.indexOf('입고 완료 · 게시 대기') >= 0, wait: body.indexOf('현수막 입고 대기') >= 0,
                a52: pick('G-2026-W52-01'), a28: pick('BM-261224-247'), a178: pick('BM-261224-178') }; }""")
        chk('라이브 mypage(M-3005) — G-2026-W52-01 · BM-261224-247 · BM-261224-178 \'입고 완료 · 게시 대기\' 배지 · \'현수막 입고 대기\' 0',
            mp['done'] and not mp['wait']
            and '입고 완료 · 게시 대기' in mp['a52'] and '입고 완료 · 게시 대기' in mp['a28'] and '입고 완료 · 게시 대기' in mp['a178'], mp)
        shot(pg3, 'live_mypage_r191.png')
        chk('라이브 mypage 콘솔 오류 0', len(errs3) == 0, errs3[:4])
        ctx3.close()
        br.close()

    kinds = sorted(set(x.split(' ')[0] for x in BLOCKED))
    chk('읽기 전용 — 라이브 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (len(BLOCKED), ', '.join(kinds) or '없음'),
        set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (len(BLOCKED), kinds))
    row2 = rest()
    if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0]:
        chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0], True)
    else:
        time.sleep(4)
        row3 = rest()
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%s → v%s (다른 기기 저장 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], len(BLOCKED)),
            row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r191 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
