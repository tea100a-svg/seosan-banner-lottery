# -*- coding: utf-8 -*-
"""r168 검증 — 작업지시서 순서: 의료원사거리(5단) → 석림육교 → 의료원담장.

    python3 seosan-banner-lottery/multipage/verify_r168.py

[정적]
 1) 캐시 버스터 전 페이지(33개) 20261225r168 · 구버전(20261225r167) 잔존 0
 2) WORK_ORDER_SEQ — 석림주공사거리 → 의료원사거리 → 석림육교 → 의료원담장 → 애향삼거리 · 108개 · 중복 0 · r165 고잠교차로 자리 유지
 3) routeIdxOf — ROUTE_ORDER[이름 그대로] 우선 · LOC_GROUP_MAP(의료원담장→의료원사거리) 유지 · OFFICIAL_FULL_BOARDS 유지
 4) README r168 절 · docs/releases-r168.md · EXCEL_SEED_REV 9 · RAW_PLACES 의료원사거리/의료원담장 그대로
[동작 — Chromium, 로컬 서버, 공용 DB 읽기 전용(응답을 라우트로 주입)]
 5) admin-docs.html — app.js?v=20261225r168 · 공용 서버 연결(v0)
 6) 2026-12-21 주차 작업지시서 — 의료원사거리A1~D5(20줄) → 석림육교C1~B5(15줄) → 의료원담장F1~G2(4줄) → 애향삼거리
    · 의료원담장이 의료원사거리·석림육교보다 앞에 나오지 않음(수정 전 순서 아님)
 7) '빈 게시대 포함(전체)' — 게시대 순서가 WORK_ORDER_SEQ 번호 오름차순(다른 게시대 순서는 그대로)
 8) 콘솔 오류 0 · 공용 DB version 변경 없음(읽기 전용)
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
VER = '20261225r168'
OLD = '20261225r167'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
WEEK = '2026-12-21'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r168')
STATE_ROW = [None]
V0 = [None]
WQ_ITEMS = []
LOC_GROUP = {}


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
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r168.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r168.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    wq = app.find('var WORK_ORDER_SEQ = [')
    wq_b = app[wq:app.find('];', wq)]
    items = re.findall(r"'([^']+)'", wq_b)
    WQ_ITEMS.extend(items)
    i_sp = items.index('석림주공사거리') if '석림주공사거리' in items else -1
    i_h = items.index('의료원사거리') if '의료원사거리' in items else -1
    i_g = items.index('석림육교') if '석림육교' in items else -1
    i_w = items.index('의료원담장') if '의료원담장' in items else -1
    i_a = items.index('애향삼거리') if '애향삼거리' in items else -1
    chk("WORK_ORDER_SEQ — 의료원사거리(5단) → 석림육교 → 의료원담장 → 애향삼거리 (앞: 석림주공사거리)",
        i_sp >= 0 and i_sp + 1 == i_h and i_h + 1 == i_g and i_g + 1 == i_w and i_w + 1 == i_a,
        (i_sp, i_h, i_g, i_w, i_a))
    chk('WORK_ORDER_SEQ — 108개 · 중복 0 · 의료원담장 1개 · r165 고잠교차로(부석정류소앞 다음·창리사거리 앞) 그대로',
        len(items) == 108 and len(set(items)) == 108 and items.count('의료원담장') == 1
        and i_g < i_w < i_a <= 4
        and items.index('부석정류소앞') < items.index('고잠교차로') < items.index('창리사거리'),
        (len(items), len(set(items))))
    chk('routeIdxOf — ROUTE_ORDER[이름 그대로] 우선(분리 게시대 의료원담장 별도 순서) · 없을 때만 locGroupName',
        "function routeIdxOf(name) {\n    var raw = String(name || '');" in app
        and "if (ROUTE_ORDER[raw] !== undefined) return ROUTE_ORDER[raw];" in app
        and "var gn = locGroupName(raw);\n    var v = ROUTE_ORDER[gn];" in app)
    chk('LOC_GROUP_MAP 의료원담장→의료원사거리 유지(위치 개소수 1곳) · OFFICIAL_FULL_BOARDS 유지 · RAW_PLACES 의료원 2종 그대로',
        "'의료원담장': '의료원사거리'," in app and "var OFFICIAL_FULL_BOARDS = { '의료원담장': ['E', 'F'] };" in app
        and "['월','석림동','의료원사거리',5,4]," in app
        and "['월','석림동','의료원담장',2,2,[2,2],['F','G']]," in app)
    chk('README r168 절 · docs/releases-r168.md · EXCEL_SEED_REV 9 유지',
        ('r168 개정' in readme) and (VER in readme) and ('의료원담장' in readme) and ('r168' in reldoc)
        and ('var EXCEL_SEED_REV = 9;' in app))


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


WEEK_HEAD = ['석림주공사거리', '의료원사거리', '석림육교', '의료원담장', '애향삼거리',
             '잠홍야구장입구사거리', '국립농산물품질관리원', '중앙병원앞', '음암교차로', '운산나들목',
             '개나리@입구', '동서간선도로입구', '잠홍삼거리', '온석교차로', '서령고앞']
ALL_HEAD = ['석림주공사거리', '의료원사거리', '석림육교', '의료원담장', '애향삼거리',
            '잠홍야구장입구사거리', '국립농산물품질관리원', '중앙병원앞', '음암교차로', '운산나들목',
            '용장리', '개나리@입구', '동서간선도로입구', '잠홍삼거리', '온석교차로', '서령고앞']

ROWS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr')).map(r => {
  const td = r.querySelector('td'); return td ? td.textContent.replace(/\\s+/g, ' ').trim() : '';
})"""


def split_board(label, names):
    """줄 라벨('의료원사거리A1', '억대리B1', '의료원담장F1📁 …')에서 게시대 이름을 찾는다 — 게시대 목록 이름 중 가장 긴 접두사."""
    best = ''
    for nm in names:
        if label.startswith(nm) and len(nm) > len(best):
            best = nm
    if not best:
        m = re.match(r'^(.*?)([A-Z]?\d+)(\s|📁|$)', label)
        best = m.group(1) if m else label
    rest = label[len(best):].strip()
    mc = re.match(r'^([A-Z]?\d+)', rest)
    return best, (mc.group(1) if mc else '')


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
        elif req.method in ('PATCH', 'POST', 'DELETE'):
            route.fulfill(status=200, content_type='application/json', body='[]')
        else:
            route.continue_()
    ctx.route('**/rest/v1/lottery_state**', route_st)

    pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
    pg.wait_for_timeout(2500)
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online; }", timeout=25000)
    except Exception:
        pass
    src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    chk('작업지시서 페이지 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, sync.get('version')),
        VER in (src or '') and sync.get('online') and sync.get('version') == V0[0], (src, sync))

    # 게시대 이름 목록(라벨에서 이름 분리용)
    pnames = pg.evaluate("window.SEOSAN_VERIFY.placements().map(p => p.name)")
    pnames = sorted(set([n for n in pnames if n]), key=len, reverse=True)

    def eff_idx(nm):
        if nm in WQ_ITEMS:
            return WQ_ITEMS.index(nm)
        g = LOC_GROUP.get(nm)
        return WQ_ITEMS.index(g) if (g and g in WQ_ITEMS) else None

    # 2026-12-21 주차 (이번 회차 실제 작업지시서)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(900)
    rows = pg.evaluate(ROWS_JS)
    pairs = [split_board(r, pnames) for r in rows]
    names = []
    for nm, _code in pairs:
        if not names or names[-1] != nm:
            names.append(nm)
    w_idx = [eff_idx(n) for n in names]
    chk('2026-12-21 주차 작업지시서 — 게시대 순서 첫 15개(석림주공사거리 → 의료원사거리 → 석림육교 → 의료원담장 → 애향삼거리…)',
        names[:len(WEEK_HEAD)] == WEEK_HEAD, names[:18])
    chk('2026-12-21 주차 — 게시대 %d곳 모두 WORK_ORDER_SEQ 순서 오름차순(다른 게시대 순서는 그대로)' % len(names),
        len(names) >= 65 and all(x is not None for x in w_idx)
        and all(w_idx[i] <= w_idx[i + 1] for i in range(len(w_idx) - 1)),
        [n for n, x in zip(names, w_idx) if x is None][:5])

    idx = {}
    for i, (nm, _c) in enumerate(pairs):
        idx.setdefault(nm, []).append(i)
    ok_blocks = all(k in idx for k in ('석림주공사거리', '의료원사거리', '석림육교', '의료원담장', '애향삼거리'))
    if ok_blocks:
        last_txt = lambda k: max(idx[k])
        first = lambda k: min(idx[k])
        chk('의료원사거리(20줄) → 석림육교(15줄) → 의료원담장(F1·F2·G1·G2 4줄) → 애향삼거리 순서',
            len(idx['의료원사거리']) == 20 and len(idx['석림육교']) == 15 and len(idx['의료원담장']) == 4
            and last_txt('석림주공사거리') < first('의료원사거리') and last_txt('의료원사거리') < first('석림육교')
            and last_txt('석림육교') < first('의료원담장') and last_txt('의료원담장') < first('애향삼거리'),
            {k: (first(k), last_txt(k), len(idx[k])) for k in ('의료원사거리', '석림육교', '의료원담장')})
        chk('의료원담장 라벨 — F1·F2·G1·G2 (석림육교 다음) · 의료원사거리 A1~D5 · 석림육교 C,A,B',
            [pairs[i][1] for i in idx['의료원담장']] == ['F1', 'F2', 'G1', 'G2']
            and pairs[first('의료원사거리')][1] == 'A1' and pairs[last_txt('의료원사거리')][1] == 'D5'
            and pairs[first('석림육교')][1] == 'C1' and pairs[last_txt('석림육교')][1] == 'B5',
            ([pairs[i][1] for i in idx['의료원담장']], pairs[first('석림육교')], pairs[last_txt('석림육교')]))
    shot(pg, '01_workorder_2026-12-21.png')

    # 빈 게시대 포함(전체) — 모든 일반 게시대가 WORK_ORDER_SEQ 순서 오름차순인지(다른 게시대 순서는 그대로)
    pg.evaluate("window.SEOSAN_VERIFY.woSetAll(true)")
    pg.wait_for_timeout(700)
    rows2 = pg.evaluate(ROWS_JS)
    names2 = []
    for r in rows2:
        nm, _c = split_board(r, pnames)
        if not names2 or names2[-1] != nm:
            names2.append(nm)
    a_idx = [eff_idx(n) for n in names2]
    missing = [n for n, x in zip(names2, a_idx) if x is None]
    chk("'빈 게시대 포함(전체)' — %d줄 · 게시대 %d곳 · 모두 WORK_ORDER_SEQ 순서 오름차순 (다른 게시대 순서 그대로)"
        % (len(rows2), len(names2)),
        len(rows2) > len(rows) and len(names2) == 82 and not missing
        and all(a_idx[i] <= a_idx[i + 1] for i in range(len(a_idx) - 1)),
        (len(rows2), len(names2), missing[:5]))
    chk("전체 보기에서도 의료원 구간 — 의료원사거리 → 석림육교 → 의료원담장 (첫 16개 순서)",
        names2[:len(ALL_HEAD)] == ALL_HEAD
        and names2.index('의료원사거리') < names2.index('석림육교') < names2.index('의료원담장'),
        names2[:8])
    # 되돌리기(원래 화면) — 빈 게시대 보기 해제
    pg.evaluate("window.SEOSAN_VERIFY.woSetAll(false)")
    pg.wait_for_timeout(500)
    chk('작업지시서 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()


def main():
    static_checks()
    v0 = None
    try:
        v0 = rest_version()
        row = rest_state()
        STATE_ROW[0] = row
        V0[0] = row['version']
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % (v0,), v0 == row['version'] and v0 >= 190)
        # LOC_GROUP_MAP(분리 게시대 → 묶는 게시대 이름) — 정적 검사와 동작 검사에서 함께 쓴다
        try:
            app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
            lg = app[app.find('var LOC_GROUP_MAP = {'):]
            lg = lg[:lg.find('};')]
            for k, v in re.findall(r"'([^']+)':\s*'([^']+)'", lg):
                LOC_GROUP[k] = v
        except Exception:
            pass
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
    print('\n=== r168 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
