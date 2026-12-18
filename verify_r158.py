# -*- coding: utf-8 -*-
"""r158 검증 — Supabase 공용 실서버 DB 동기화 (브라우저별 localStorage 탈피).

    python3 seosan-banner-lottery/multipage/verify_r158.py [--live]

⚠️ 이 스크립트는 **실제 공용 서버(Supabase `lottery_state`)를 초기 시드 v1 로 되돌립니다.**
   로컬 모드에서도 서버는 진짜 공용 DB 입니다. 그래서 실행하려면 `SB_ALLOW_RESET=1` 을 붙여야 합니다.
   (2026-12-18 r161 검증에서 이 스크립트를 그냥 돌렸다가 공용 state 가 v34 → 시드 v1 로 되돌려진 일이 있습니다.)

[정적]
 1) 캐시 버스터가 전 페이지 20261216r158
 2) app.js — Supabase URL·publishable 키, 외부 CDN(supabase-js) 없이 fetch
 3) 비밀키(sb_secret_/service_role) 코드·저장소에 없음
 4) docs/supabase-sync-setup.sql — 테이블·RLS·Realtime SQL
 5) 상태 배지 문구·요소
[실서버 연동 — 로컬 서버/라이브 + Chromium]
 6) /rest/v1/lottery_state?select=id,version → HTTP 200
 7) Context A 첫 로드 → 서버 main 상태(v1) 받아 🟢 표시, 콘솔 오류 0
 8) Context B(별도 쿠키/localStorage) 로드 → 같은 v1
 9) A에서 접수(잔여석 예약) → 서버 version 증가, 감사 기록 POST
10) B(새로고침 없음) 9초 폴링으로 A의 접수 동기화 (앱 목록에 등장)
11) B의 localStorage 캐시를 낡게 바꾼 뒤 새로고침 → 서버 상태가 이긴다
12) A에서 취소(회수) → reclaimAt 오픈 시각이 저장되고
13) B에도 같은 reclaimAt 잠금이 적용 (잔여·잠금 수 동일)
14) B가 입력 중인 폼 값은 원격 동기화 때 날아가지 않고, 입력을 마치면 조용히 반영
15) 로그인 세션은 기기별(localStorage) — 서버 state 에 session 없음, A 세션 유지
16) 주요 페이지(동기화 켜진 상태) 콘솔 오류 0 · 상태 배지 · 가로 넘침 0
17) main 행이 없을 때 초기 시드 POST (모의 응답으로 경로 확인)
18) 종료 직전 더미 데이터 원복 — 깨끗한 r158 초기 시드 v1 + 테스트 완료 감사 기록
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
import time
import urllib.request

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBDIR = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBDIR + ':' + os.environ.get('LD_LIBRARY_PATH', '')

LIVE = '--live' in sys.argv
LIVE_BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
VER = '20261216r158'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
TEST_ACTOR = 'verify_r158 테스트'
RESULTS = []
ERR = []


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:500]))


def rest(method, path, body=None, timeout=40):
    data = json.dumps(body).encode('utf-8') if body is not None else None
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    if data is not None:
        h['Content-Type'] = 'application/json'
        h['Prefer'] = 'return=representation'
    req = urllib.request.Request(SB + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read().decode('utf-8')
            return r.status, (json.loads(txt) if txt else None)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode('utf-8') or 'null')
        except Exception:
            return e.code, None


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad_ver, old_ver = [], []
    for f in pages:
        s = open(f, encoding='utf-8').read()
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        if vs and any(v != VER for v in vs):
            bad_ver.append((os.path.basename(f), sorted(set(vs))))
        if re.search(r'\?v=2026121[0-9]r15[0-7]', s):
            old_ver.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지 %s' % VER, not bad_ver, bad_ver[:4])
    chk('구버전 캐시 버스터(r157 이하) 잔존 0', not old_ver, old_ver[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    chk('app.js — Supabase URL·publishable 키', (SB in app) and (KEY in app))
    chk('app.js — 외부 CDN(supabase-js) 없이 순수 fetch',
        ('supabase-js' not in app) and ('cdn.jsdelivr' not in app) and ('esm.sh' not in app)
        and ('/rest/v1/lottery_state' in app) and ('/rest/v1/lottery_audit' in app))
    chk('app.js — 9초 폴링·visibilitychange', ('SB_POLL_MS = 9000' in app) and ('visibilitychange' in app))
    chk('app.js — 세션 기기 분리 키(seosan-banner-session)', 'seosan-banner-session' in app)
    chk('app.js — 상태 배지 문구', ('공용 서버 연결됨' in app) and ('공용 서버 오프라인' in app) and ('syncBadge' in app))
    secret_bad = []
    for pat in ['sb_secret_', 'service_role']:
        for f in pages + [os.path.join(ROOT, 'assets', 'app.js')]:
            if not os.path.isfile(f):
                continue
            if pat in open(f, encoding='utf-8').read():
                secret_bad.append((os.path.basename(f), pat))
    chk('비밀키(sb_secret_/service_role) 코드·저장소에 없음', not secret_bad, secret_bad[:4])

    sqlp = os.path.join(ROOT, 'docs', 'supabase-sync-setup.sql')
    if not os.path.isfile(sqlp):
        sqlp = os.path.join(os.path.dirname(ROOT), 'docs', 'supabase-sync-setup.sql')
    sqlt = open(sqlp, encoding='utf-8').read() if os.path.isfile(sqlp) else ''
    chk('docs/supabase-sync-setup.sql — lottery_state·lottery_audit·RLS·Realtime',
        all(k in sqlt for k in ['create table if not exists public.lottery_state',
                                'create table if not exists public.lottery_audit',
                                'enable row level security', 'lottery_state_update',
                                'lottery_audit_insert', 'supabase_realtime']), len(sqlt))
    return pages


def wait_sync(page, minver=None, timeout=16000, need_idle=True):
    t0 = time.time()
    s = None
    while time.time() - t0 < timeout / 1000.0:
        try:
            s = page.evaluate("() => window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState ? window.SEOSAN_VERIFY.syncState() : null")
        except Exception:
            s = None
        if s and s.get('ready') and s.get('online'):
            if (minver is None or s.get('version', 0) >= minver) and (not need_idle or (not s.get('saving') and not s.get('pending'))):
                return s
        page.wait_for_timeout(350)
    return s or {}


def close_modal(page):
    try:
        page.evaluate("""() => { const m = document.querySelector('#modal.open'); if (!m) return false;
            const b = m.querySelector('[data-close]'); if (b) { b.click(); return true; }
            const bg = m.querySelector('.modal-bg'); if (bg) { bg.click(); return true; } return false; }""")
        page.wait_for_timeout(250)
    except Exception:
        pass


def new_ctx(browser, actor, vw=1600, vh=1000):
    ctx = browser.new_context(viewport={'width': vw, 'height': vh})
    init = ("try{localStorage.setItem('seosan-sb-actor','%s');"
            "if(!localStorage.getItem('seosan-demo-now'))localStorage.setItem('seosan-demo-now','2026-12-16');"
            "if(!localStorage.getItem('seosan-demo-time'))localStorage.setItem('seosan-demo-time','10:00');}catch(e){}" % actor)
    ctx.add_init_script(init)
    return ctx


def main():
    # ⚠️ 공용 서버 상태를 초기 시드로 되돌리는 스크립트 — 실수로 돌리지 않게 잠금
    if os.environ.get('SB_ALLOW_RESET') != '1':
        print('중단 — verify_r158.py 는 실행 중 공용 서버(lottery_state id=main)를 초기 시드 v1 로 되돌립니다.\n'
              '  로컬 모드여도 쓰는 곳은 실제 공용 DB 라서, 그사이 쌓인 접수·공지·정책이 날아갑니다.\n'
              '  정말 초기화해도 된다면: SB_ALLOW_RESET=1 python3 verify_r158.py [--live]')
        sys.exit(2)
    pages = static_checks()
    socketserver.TCPServer.allow_reuse_address = True
    httpd = None
    if LIVE:
        base = LIVE_BASE
    else:
        httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    seed = None
    audit_base = 0
    try:
        st, rows = rest('GET', '/rest/v1/lottery_state?select=id,version')
        chk('REST /lottery_state?select=id,version → HTTP 200', st == 200 and isinstance(rows, list), (st, rows))
        st, a0 = rest('GET', '/rest/v1/lottery_audit?select=id&order=id.desc&limit=1')
        audit_base = (a0[0]['id'] if isinstance(a0, list) and a0 else 0)

        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

            # ── r158 깨끗한 초기 시드 만들기 (동기화 끈 새 브라우저)
            cseed = browser.new_context(viewport={'width': 1400, 'height': 900})
            cseed.add_init_script("try{localStorage.setItem('seosan-sb-sync-off','1');localStorage.setItem('seosan-demo-now','2026-12-16');localStorage.setItem('seosan-demo-time','10:00');}catch(e){}")
            pseed = cseed.new_page()
            pseed.goto(base + 'index.html?demo=1', wait_until='load')
            pseed.wait_for_timeout(1600)
            seed = pseed.evaluate("() => JSON.parse(JSON.stringify(window.SEOSAN_VERIFY.state()))")
            cseed.close()
            seed.pop('session', None)   # 공용 state 에는 기기 세션을 넣지 않는다 
            seed_apps = len(seed.get('apps', []))
            chk('깨끗한 r158 초기 시드 확보', seed_apps > 100 and 'reclaimAt' in seed, seed_apps)

            # 서버를 깨끗한 초기 시드 v1 로 되돌린다
            st, _ = rest('PATCH', '/rest/v1/lottery_state?id=eq.main', {
                'state': seed, 'version': 1, 'updated_at': '2026-12-16T06:00:00Z', 'updated_by': 'r158-verify-init'})
            st2, meta = rest('GET', '/rest/v1/lottery_state?select=id,version')
            chk('서버 main 초기화 (v1)', st in (200, 204) and st2 == 200 and meta and meta[0]['version'] == 1, (st, meta))

            # ── Context A
            ctxA = new_ctx(browser, TEST_ACTOR)
            A = ctxA.new_page()
            A.on('console', lambda m: ERR.append('A:' + m.text) if m.type == 'error' else None)
            A.on('pageerror', lambda e: ERR.append('Ae:' + str(e)))
            A.goto(base + 'index.html?demo=1', wait_until='load')
            sA = wait_sync(A, 1)
            badgeA = A.text_content('#syncBadge') or ''
            chk('Context A 첫 로드 — 서버 v1 받아 연결 표시', sA.get('online') and sA.get('version') == 1 and ('공용 서버 연결됨' in badgeA) and ('v1' in badgeA), (sA, badgeA))
            chk('Context A 초기 앱 수 = 시드와 같다', A.evaluate("() => window.SEOSAN_VERIFY.state().apps.length") == seed_apps)

            # ── Context B (완전히 분리된 쿠키/localStorage)
            ctxB = new_ctx(browser, TEST_ACTOR)
            B = ctxB.new_page()
            B.on('console', lambda m: ERR.append('B:' + m.text) if m.type == 'error' else None)
            B.on('pageerror', lambda e: ERR.append('Be:' + str(e)))
            B.goto(base + 'status.html?demo=1', wait_until='load')
            sB = wait_sync(B, 1)
            badgeB = B.text_content('#syncBadge') or ''
            chk('Context B 첫 로드 — 같은 v1', sB.get('version') == 1 and ('공용 서버 연결됨' in badgeB), (sB, badgeB))
            nB0 = B.evaluate("() => window.SEOSAN_VERIFY.state().apps.length")
            chk('Context B 초기 앱 수 A와 동일', nB0 == seed_apps, nB0)

            # ── A: 접수(잔여석 예약) → 서버 version 증가
            A.goto(base + 'remain.html?demo=1', wait_until='load')
            wait_sync(A, 1)
            close_modal(A)
            A.evaluate("() => window.SEOSAN_VERIFY.guestAccept()")
            book1 = A.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                const c = st.placements.find(p => !p.broken && !p.low && p.kind !== 'official' && V.fcLeftOf(p.id) > 0);
                if (!c) return null;
                const app = V.book(c.id, { name: '검증r158상사', biz: '', phone: '010-0000-1580' });
                return app ? { appId: app.id, pid: c.id, company: app.company } : null; }""")
            chk('Context A 접수(잔여석 예약) 생성', bool(book1), book1)
            sA = wait_sync(A, 2)
            time.sleep(0.6)
            st, meta = rest('GET', '/rest/v1/lottery_state?select=version,updated_at,updated_by')
            chk('접수 후 서버 version 증가 (≥2)', meta and meta[0]['version'] >= 2 and meta[0]['version'] == sA.get('version'), (meta, sA))
            chk('접수 후 A 배지 vN', ('v%d' % (sA.get('version') or 0)) in (A.text_content('#syncBadge') or ''), A.text_content('#syncBadge'))
            st, ar = rest('GET', '/rest/v1/lottery_audit?select=id,actor,action,detail&id=gt.%d&order=id.asc' % audit_base)
            acts = [(x.get('action'), x.get('actor')) for x in (ar or [])]
            chk('주요 변경 감사 기록 POST (action=잔여석, 테스트 작성자)', any(a[0] == '잔여석' for a in acts) and all(a[1] == TEST_ACTOR for a in acts), acts[:5])

            # ── B: 새로고침 없이 폴링으로 A가 넣은 접수 동기화
            t0 = time.time()
            sB = wait_sync(B, meta[0]['version'], timeout=15000)
            dt = time.time() - t0
            B.wait_for_timeout(500)
            hasB = B.evaluate("(id) => window.SEOSAN_VERIFY.state().apps.some(a => a.id === id)", book1['appId']) if book1 else False
            nB1 = B.evaluate("() => window.SEOSAN_VERIFY.state().apps.length")
            chk('Context B 폴링으로 version 따라잡음 (15초 안)', sB.get('version') == meta[0]['version'] and dt < 15, (sB, round(dt, 1)))
            chk('Context B에 A가 넣은 접수 기재', hasB and nB1 == seed_apps + 1, (hasB, nB1))
            chk('Context B 배지 vN 갱신', ('v%d' % meta[0]['version']) in (B.text_content('#syncBadge') or ''), B.text_content('#syncBadge'))

            # ── B: 낡은 localStorage 캐시를 새로고침해도 서버 상태가 이긴다
            B.evaluate("""(id) => { try { const k = 'seosan-banner-lottery-v6';
                const o = JSON.parse(localStorage.getItem(k) || '{}'); if (o.apps) { o.apps = o.apps.filter(a => a.id !== id); }
                o.__staleMarker = 1; localStorage.setItem(k, JSON.stringify(o)); return true; } catch (e) { return false; } }""", book1['appId'] if book1 else '')
            B.reload(wait_until='load')
            sB = wait_sync(B, meta[0]['version'])
            hasB2 = B.evaluate("(id) => window.SEOSAN_VERIFY.state().apps.some(a => a.id === id)", book1['appId']) if book1 else False
            cached = B.evaluate("(id) => { try { const o = JSON.parse(localStorage.getItem('seosan-banner-lottery-v6') || '{}'); return { n: (o.apps || []).length, has: (o.apps || []).some(a => a.id === id) }; } catch (e) { return null; } }", book1['appId'] if book1 else '')
            chk('새로고침 시 서버 상태가 낡은 localStorage 를 덮어쓰지 않음(서버 우선)', hasB2 and sB.get('version') == meta[0]['version'], (hasB2, sB))
            chk('로컬 캐시도 서버 상태로 복구', bool(cached) and cached.get('has') and cached.get('n') == seed_apps + 1, cached)

            # ── B: 취소(회수) → reclaimAt 잠금이 두 컨텍스트에 동일 적용
            A.goto(base + 'status.html?demo=1', wait_until='load')
            wait_sync(A, meta[0]['version'])
            B.goto(base + 'status.html?demo=1', wait_until='load')
            wait_sync(B, meta[0]['version'])
            tgt = A.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                const a = st.apps.filter(x => x.status === '입고대기' && !x.official && (x.assignedPlaces || []).length
                    && String(x.start) >= '2026-12-21').sort((x, y) => x.assignedPlaces.length - y.assignedPlaces.length)[0];
                if (!a) return null;
                const pid = a.assignedPlaces[0].pid, wk = String(a.start).slice(0, 10);
                return { id: a.id, pid: pid, week: wk, free: V.seatFree(pid, wk), locked: V.lockedCancelCount(pid, wk) }; }""")
            chk('취소 대상 입고대기 건 확보', bool(tgt), tgt)
            preVer = meta[0]['version'] if meta else 1
            if tgt:
                A.evaluate("(id) => window.SEOSAN_VERIFY.cancelKind(id, 'force')", tgt['id'])
                sA = wait_sync(A, preVer + 1)
                time.sleep(0.5)
                aAt = A.evaluate("(a) => window.SEOSAN_VERIFY.cancelAtList(a[0], a[1])", [tgt['pid'], tgt['week']])
                aLock = A.evaluate("(a) => window.SEOSAN_VERIFY.lockedCancelCount(a[0], a[1])", [tgt['pid'], tgt['week']])
                aFree = A.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a[0], a[1])", [tgt['pid'], tgt['week']])
                chk('취소 → A에 reclaimAt 오픈 시각 저장', len(aAt) == 1 and re.match(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$', aAt[0] or ''), aAt)
                chk('취소 직후 — 오픈 전 잠금(잔여 불변, 잠금 +1)', aFree == tgt['free'] and aLock == tgt['locked'] + 1, (tgt, aFree, aLock))
                st, meta2 = rest('GET', '/rest/v1/lottery_state?select=version')
                sB = wait_sync(B, meta2[0]['version'], timeout=15000)
                B.wait_for_timeout(600)
                bAt = B.evaluate("(a) => window.SEOSAN_VERIFY.cancelAtList(a[0], a[1])", [tgt['pid'], tgt['week']])
                bLock = B.evaluate("(a) => window.SEOSAN_VERIFY.lockedCancelCount(a[0], a[1])", [tgt['pid'], tgt['week']])
                bFree = B.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a[0], a[1])", [tgt['pid'], tgt['week']])
                chk('Context B에도 같은 reclaimAt 잠금 적용 (시각·잠금·잔여 동일)', bAt == aAt and bLock == aLock and bFree == aFree, (bAt, aAt, bLock, aLock, bFree, aFree))
                st, ar = rest('GET', '/rest/v1/lottery_audit?select=actor,action&id=gt.%d&order=id.asc' % audit_base)
                chk('취소 감사 기록 POST (action=취소)', any(x.get('action') == '취소' for x in (ar or [])), (ar or [])[-3:])

            # ── 폼 입력 보호 — B remain 에서 입력 중 A가 또 접수
            B.goto(base + 'remain.html?demo=1', wait_until='load')
            wait_sync(B, None)
            close_modal(B)
            B.evaluate("() => window.SEOSAN_VERIFY.guestAccept()")
            B.evaluate("""() => { const el = document.getElementById('fcAdvertiser'); if (!el) return false;
                el.focus(); el.value = '입력중광고주'; el.dispatchEvent(new Event('input', { bubbles: true })); return true; }""")
            vBefore = B.evaluate("() => window.SEOSAN_VERIFY.syncState().version")
            book2 = A.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                const c = st.placements.find(p => !p.broken && !p.low && p.kind !== 'official' && V.fcLeftOf(p.id) > 0
                    && (!window.__book1pid || p.id !== window.__book1pid));
                if (!c) return null;
                const app = V.book(c.id, { name: '검증r158둘째', biz: '', phone: '010-0000-1581' });
                return app ? app.id : null; }""")
            sA = wait_sync(A, vBefore + 1)
            sB = wait_sync(B, vBefore + 1, timeout=15000)
            B.wait_for_timeout(700)
            valMid = B.evaluate("() => (document.getElementById('fcAdvertiser') || {}).value || ''")
            pend = B.evaluate("() => window.SEOSAN_VERIFY.syncState().pendingRender")
            chk('B 입력 중 원격 변경 — version은 올라가고 입력값은 보존', sB.get('version', 0) >= vBefore + 1 and valMid == '입력중광고주' and pend is True, (sB, valMid, pend))
            B.evaluate("() => { const el = document.getElementById('fcAdvertiser'); if (el) el.blur(); }")
            B.wait_for_timeout(900)
            pend2 = B.evaluate("() => window.SEOSAN_VERIFY.syncState().pendingRender")
            hasB3 = B.evaluate("(id) => window.SEOSAN_VERIFY.state().apps.some(a => a.id === id)", book2) if book2 else False
            chk('입력 마친 뒤 조용히 다시 그려 원격 접수 반영', bool(book2) and hasB3 and pend2 is False, (book2, hasB3, pend2))

            # ── 세션 분리
            mid = A.evaluate("() => { const m = (window.SEOSAN_VERIFY.state().members || [])[0]; return m && m.id; }")
            A.evaluate("(id) => window.SEOSAN_VERIFY.setSession(id)", mid)
            A.wait_for_timeout(400)
            st, row = rest('GET', '/rest/v1/lottery_state?id=eq.main&select=state')
            srv = row[0]['state'] if row else {}
            chk('서버 lottery_state 에 로그인 세션(session) 없음', ('session' not in srv) and ('session' not in (srv.get('__staleMarker') and {} or {})), list(srv.keys())[:5])
            chk('A 기기에는 로그인 세션 유지', A.evaluate("() => window.SEOSAN_VERIFY.state().session") == mid, mid)
            vS = A.evaluate("() => window.SEOSAN_VERIFY.syncState().version")
            book3 = B.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                const c = st.placements.find(p => !p.broken && !p.low && p.kind !== 'official' && V.fcLeftOf(p.id) > 0);
                if (!c) return null; const app = V.book(c.id, { name: '검증r158셋째', biz: '', phone: '010-0000-1582' }); return app ? app.id : null; }""")
            sB = wait_sync(B, vS + 1)
            sA = wait_sync(A, vS + 1, timeout=15000)
            A.wait_for_timeout(500)
            chk('B 변경이 A에 동기화돼도 A의 로그인 세션은 그대로', A.evaluate("() => window.SEOSAN_VERIFY.state().session") == mid, A.evaluate("() => window.SEOSAN_VERIFY.state().session"))
            chk('B 기기는 A의 로그인 세션을 물려받지 않음', B.evaluate("() => window.SEOSAN_VERIFY.state().session") is None, B.evaluate("() => window.SEOSAN_VERIFY.state().session"))
            A.evaluate("() => window.SEOSAN_VERIFY.setSession(null)")
            A.wait_for_timeout(300)

            # ── 주요 페이지(동기화 켠 상태) 콘솔 오류 0 · 배지 · 가로 넘침
            ctxC = new_ctx(browser, TEST_ACTOR)
            C = ctxC.new_page()
            C.on('console', lambda m: ERR.append('C:' + m.text) if m.type == 'error' else None)
            C.on('pageerror', lambda e: ERR.append('Ce:' + str(e)))
            key_pages = ['index.html', 'status.html', 'board-schedule.html', 'apply.html', 'apply-event.html', 'remain.html',
                         'guide.html', 'guide-rules.html', 'guide-faq.html', 'members.html', 'mypage.html', 'mypage-detail.html',
                         'admin-draw.html', 'admin-deliver.html', 'admin-system.html', 'admin-official.html']
            bad_badge, bad_ov = [], []
            for pgname in key_pages:
                n0 = len(ERR)
                C.goto(base + pgname + '?demo=1', wait_until='load')
                try:
                    C.wait_for_function("() => document.getElementById('syncBadge') && /공용 서버/.test(document.getElementById('syncBadge').textContent)", timeout=9000)
                except Exception:
                    pass
                C.wait_for_timeout(350)
                if n0 != len(ERR):
                    bad_badge.append(pgname + ':err')
                btxt = C.text_content('#syncBadge') or ''
                if '공용 서버' not in btxt:
                    bad_badge.append((pgname, btxt))
                ov = C.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if ov > 2:
                    bad_ov.append((pgname, ov))
            chk('주요 %d개 페이지(동기화 켠 상태) 상태 배지 표시' % len(key_pages), not bad_badge, bad_badge[:4])
            chk('주요 페이지 가로 넘침 0', not bad_ov, bad_ov[:4])
            C.goto(base + 'index.html?demo=1', wait_until='load')
            wait_sync(C, None)
            C.screenshot(path='/workspace/downloads/verify_r158_home%s.png' % ('_live' if LIVE else ''))
            B.screenshot(path='/workspace/downloads/verify_r158_B%s.png' % ('_live' if LIVE else ''))

            # ── main 행이 없을 때 초기 시드 POST (모의 응답 — 실서버 안 건드림)
            ctxD = browser.new_context(viewport={'width': 1400, 'height': 900})
            ctxD.add_init_script("try{localStorage.setItem('seosan-sb-actor','verify_r158 테스트');localStorage.setItem('seosan-demo-now','2026-12-16');localStorage.setItem('seosan-demo-time','10:00');}catch(e){}")
            captured = {'post': None, 'cur': None}
            def handle(route):
                req = route.request
                if req.method == 'POST':
                    b = json.loads(req.post_data or '{}')
                    captured['post'] = b
                    row = {'id': b.get('id'), 'version': b.get('version'), 'updated_at': b.get('updated_at'),
                           'updated_by': b.get('updated_by'), 'state': b.get('state')}
                    captured['cur'] = row
                    route.fulfill(status=201, content_type='application/json', body=json.dumps(row))
                elif req.method == 'PATCH':
                    b = json.loads(req.post_data or '{}')
                    cur = captured['cur'] or {'id': 'main'}
                    row = {'id': 'main', 'version': b.get('version'), 'updated_at': b.get('updated_at'),
                           'updated_by': b.get('updated_by'), 'state': b.get('state')}
                    captured['cur'] = row
                    route.fulfill(status=200, content_type='application/json', body=json.dumps([row]))
                elif req.method == 'GET':
                    cur = captured['cur']
                    if cur is None:
                        route.fulfill(status=200, content_type='application/json', body='[]')
                    elif 'select=state' in req.url:
                        route.fulfill(status=200, content_type='application/json', body=json.dumps([cur]))
                    else:
                        route.fulfill(status=200, content_type='application/json',
                                      body=json.dumps([{'id': 'main', 'version': cur['version'], 'updated_at': cur['updated_at']}]))
                else:
                    route.fulfill(status=200, content_type='application/json', body='[]')
            def handle_audit(route):
                route.fulfill(status=201, content_type='application/json', body='[]')
            ctxD.route('**/rest/v1/lottery_state**', handle)
            ctxD.route('**/rest/v1/lottery_audit**', handle_audit)
            D = ctxD.new_page()
            D.on('console', lambda m: ERR.append('D:' + m.text) if m.type == 'error' else None)
            D.on('pageerror', lambda e: ERR.append('De:' + str(e)))
            D.goto(base + 'index.html?demo=1', wait_until='load')
            sD = wait_sync(D, 1)
            bD = D.text_content('#syncBadge') or ''
            post = captured['post'] or {}
            chk('main 행 없음 → 초기 시드 POST (id=main, version 1, state.apps)',
                bool(post) and post.get('id') == 'main' and post.get('version') == 1 and len((post.get('state') or {}).get('apps') or []) == seed_apps,
                (post.get('id'), post.get('version'), len((post.get('state') or {}).get('apps') or [])))
            chk('초기 시드 업로드 후 배지 연결됨(v1 이상)', sD.get('online') and sD.get('version', 0) >= 1 and ('공용 서버 연결됨' in bD), (sD, bD))
            ctxD.close()

            ctxC.close(); ctxA.close(); ctxB.close(); browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    chk('전체 콘솔·페이지 오류 0', not ERR, ERR[:4])

    # ── 더미 데이터 원복: 깨끗한 r158 초기 시드 v1 + 테스트 완료 감사 기록
    if seed is not None:
        st, _ = rest('PATCH', '/rest/v1/lottery_state?id=eq.main', {
            'state': seed, 'version': 1, 'updated_at': '2026-12-16T06:30:00Z', 'updated_by': 'r158-verify-restore'})
        st2, meta = rest('GET', '/rest/v1/lottery_state?select=version,state')
        final = meta[0] if meta else {}
        chk('검증 종료 — 서버를 깨끗한 r158 초기 시드 v1 로 원복', st in (200, 204) and final.get('version') == 1 and len((final.get('state') or {}).get('apps') or []) == seed_apps,
            (st, final.get('version'), len((final.get('state') or {}).get('apps') or [])))
        st, _ = rest('POST', '/rest/v1/lottery_audit', {
            'actor': 'verify_r158', 'action': '테스트 완료',
            'detail': {'note': 'r158 검증 더미 데이터 원복 완료 (초기 시드 v1)', 'base': 'live' if LIVE else 'local',
                       'at': time.strftime('%Y-%m-%d %H:%M:%S')}})
        st, ar = rest('GET', '/rest/v1/lottery_audit?select=id,actor,action&id=gt.%d&order=id.asc' % audit_base)
        tailrows = ar or []
        chk('감사 기록 — 테스트 완료 기록 남김 (삭제 정책 없음 확인)',
            any(x.get('action') == '테스트 완료' for x in tailrows), tailrows[-3:])
        bad_actor = [x for x in tailrows if x.get('actor') != TEST_ACTOR and x.get('actor') != 'verify_r158']
        chk('감사 기록 작성자 — 테스트 표시만 존재', not bad_actor, bad_actor[:3])

    bad = [r for r in RESULTS if not r[1]]
    print('\n결과: %d/%d 통과' % (len(RESULTS) - len(bad), len(RESULTS)))
    if bad:
        print('실패 항목:', [b[0] for b in bad])
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
