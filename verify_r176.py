# -*- coding: utf-8 -*-
"""r176 검증 — 게시위치(admin-loc) 설치코스 표(#locDetail) · 인쇄(printLoc) 5줄마다 굵은 가로 구분선.

    python3 seosan-banner-lottery/multipage/verify_r176.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261226r176 · 구버전(20261226r175/20261226r174) 잔존 0
 2) style.css — .loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important; …}
    · @media print body.print-loc .loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important; …}
    · r175 기능(.loc-item.is-prep 등) 유지
 3) app.js — renderLocDetail(): 데이터 행 (i + 1) % 5 === 0 이면 tr 에 loc-row-5 클래스
    · r175 기능(locApps 공문 뒤쪽 정렬 · renderLoc is-prep · locFloatBar · locDefaultWeek · loc-date b · printLoc) 유지
 4) README r176 절 · docs/releases-r176.md
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단)]
 5) admin-loc 로드 — app.js?v=20261226r176 · 기본 회차 2026-12-28 주차
 6) 20줄 이상 광고건(현재 상태에서 독립 계산 · 최대 행 수 광고건) — 5·10·15·20…번째 행에만 loc-row-5
 7) 화면 — 5n 행 모든 칸 border-bottom 이 일반 행(1px · #e2e8f2)과 다르게 굵고(계산 2px · CSS 2.5px) 진함 #475569
    · 요일 행 배경(월·화·수) 위에서도 같은 구분선 · 행 배경은 유지
 8) 21·22행 등 마지막 행이 5의 배수가 아닌 광고건 — 5n 행만 표시 · 마지막 행은 일반 1px
    · 5행 미만 광고건 — loc-row-5 없음
 9) 설치지역 역순(locRowRev) — 뒤집힌 표시 순서에서도 5n 번째 행마다 구분선
10) 인쇄(printLoc → @media print + body.print-loc) — 5n 행 border-bottom 2px · #475569 · solid · 인쇄 색 보정 exact
    · PDF(vector) — #475569 가로 구분선이 5n 행마다(6칸 이어짐) · 30행 기준 6줄 · 1쪽 첫 페이지에 표시
11) 모바일 390px — 5n 행 구분선 유지 · 가로 넘침 0
12) 콘솔 오류 0 · 공용 DB 쓰기 차단 · version/state 해시 그대로
"""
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
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261226r176'
OLD = ['20261226r175', '20261226r174']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r176')
STATE_ROW = [None]
V0 = [None]
H0 = [None]

VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
RID = '2026-W51'
WK = '2026-12-28'
SEP = '#475569'
SEP_RGB = 'rgb(71, 85, 105)'
LINE_RGB = 'rgb(226, 232, 242)'
DAY_BG = {'mon': 'rgb(251, 233, 220)', 'tue': 'rgb(231, 242, 222)', 'wed': 'rgb(225, 238, 249)'}


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def rows_of(a):
    ap = a.get('assignedPlaces') or []
    if ap:
        return [x.get('pid') for x in ap]
    if a.get('assignedTo'):
        return [a['assignedTo']]
    out = []
    keys = ['priority1'] if a.get('designatedOnly') else ['priority1', 'priority2', 'priority3']
    for k in keys:
        arr = a.get(k)
        if not isinstance(arr, list):
            arr = [a.get('p1'), a.get('p2'), a.get('p3')] if k == 'priority1' else []
        for x in arr:
            if x and x not in out:
                out.append(x)
    return out


def week_apps(state):
    return [a for a in state['apps']
            if a.get('status') not in VOID and (a.get('round') == RID or (a.get('postStart') or '')[:10] == WK)]


def parse_rgb(s):
    m = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)', s or '')
    return tuple(int(x) for x in m.groups()) if m else None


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
    rel = os.path.join(ROOT, 'docs', 'releases-r176.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r176.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    base_rule = '.loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}'
    print_rule = 'body.print-loc .loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}'
    chk('style.css — 5줄 구분선 규칙 .loc-table tr.loc-row-5 td (2.5px solid #475569 !important · 인쇄 색 보정 exact)',
        base_rule in css and print_rule in css
        and css.find('.loc-table tr.d-wed td{background:#e1eef9}') < css.find(base_rule)
        and css.find('@media print{\n  body.print-loc .loc-table tr.loc-row-5 td{') >= 0)
    chk('style.css — r175 기능 유지(.loc-item.is-prep #eaf7ed · 왼쪽 4px #2e7d32 · .is-prep.on #e1f2e6) · 요일 행 배경 규칙 유지',
        '.loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}' in css
        and '.loc-item.is-prep.on{border-color:var(--blue);border-left-color:#2e7d32;background:#e1f2e6;box-shadow:0 0 0 2px rgba(28,111,184,.2)}' in css
        and '.loc-table tr.d-mon td{background:#fbe9dc}' in css
        and '.loc-table tr.d-tue td{background:#e7f2de}' in css
        and '.loc-table tr.d-wed td{background:#e1eef9}' in css)
    chk('app.js — renderLocDetail(): (i + 1) % 5 === 0 인 데이터 행 tr 에만 loc-row-5 클래스',
        'var row5 = ((i + 1) % 5 === 0);' in app
        and "(rowOn ? ' addr-open' : '') + (row5 ? ' loc-row-5' : '')" in app
        and "var row5" in app[app.find('function renderLocDetail()'):app.find('function renderLocDetail()') + 9000])
    chk('app.js — r175 기능 유지(locApps 공문 뒤쪽 · is-prep · locFloatBar · locDefaultWeek · loc-date b · printLoc)',
        'var locNormal = [], locOffs = [];' in app
        and 'return locNormal.concat(locOffs);' in app
        and "'<button type=\"button\" class=\"loc-item' + (a.locPrep ? ' is-prep' : '') + (a.id === ui.locSel ? ' on' : '')" in app
        and 'function locFloatSpaceSync()' in app and 'function locDefaultWeek()' in app
        and 'mono loc-date' in app and 'function printLoc(id)' in app)
    chk('README r176 절 · docs/releases-r176.md · 5줄 구분선 안내',
        ('r176 개정' in readme) and (VER in readme) and ('releases-r176.md' in readme)
        and ('loc-row-5' in reldoc) and (SEP in reldoc) and ('5줄' in reldoc) and ('인쇄' in reldoc))


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=30000)
    except Exception:
        pass


DOM_ROWS = """() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map((tr, i) => {
  const tds = Array.from(tr.children);
  const cs = tds.map(td => getComputedStyle(td));
  return { idx: i + 1, cls: tr.className, has5: tr.classList.contains('loc-row-5'), ntd: tds.length,
    day: tr.classList.contains('d-mon') ? 'mon' : (tr.classList.contains('d-tue') ? 'tue' : (tr.classList.contains('d-wed') ? 'wed' : '')),
    w: cs.map(c => parseFloat(c.borderBottomWidth)), c: cs.map(c => c.borderBottomColor), s: cs.map(c => c.borderBottomStyle),
    bg: cs.map(c => c.backgroundColor),
    pca: cs.map(c => (c.getPropertyValue('print-color-adjust') || c.getPropertyValue('-webkit-print-color-adjust') || '').trim()),
    fsz: cs.map(c => parseFloat(c.fontSize)) };
})"""


def dom_rows(pg):
    return pg.evaluate(DOM_ROWS)


def pick(pg, app_id, settle=350):
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", app_id)
    pg.wait_for_timeout(settle)


def row_ok(r):
    return r['has5'] and all(w >= 2 for w in r['w']) and all(c == SEP_RGB for c in r['c']) and all(s == 'solid' for s in r['s'])


def row_normal(r):
    return (not r['has5']) and all(w == 1 for w in r['w']) and all(c == LINE_RGB for c in r['c'])


def row_last(r):
    # 기존 공통 규칙 tr:last-child td{border-bottom:0} — 5의 배수가 아닌 마지막 행은 아래 테두리 없음
    return (not r['has5']) and all(w == 0 for w in r['w'])


def main():
    static_checks()
    row = None
    try:
        row = rest_state()
        STATE_ROW[0] = row
        V0[0] = row['version']
        H0[0] = state_hash(row['state'])
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 206)
    except Exception as e:
        chk('REST /lottery_state 읽기', False, e)

    st = row['state']
    wk = week_apps(st)
    wk_sorted = sorted(wk, key=lambda a: (-len(rows_of(a)), str(a.get('id'))))
    big = wk_sorted[0]
    big_n = len(rows_of(big))
    target_id = big['id']
    pg24 = [a for a in wk_sorted if len(rows_of(a)) >= 5 and len(rows_of(a)) % 5 != 0]
    alt = pg24[0] if pg24 else None
    alt_n = len(rows_of(alt)) if alt else 0
    short = next((a for a in wk_sorted if 1 <= len(rows_of(a)) < 5), None)
    short_n = len(rows_of(short)) if short else 0
    park = next((a for a in wk_sorted if '박광규' in str(a.get('company', '')) and len(rows_of(a)) >= 20), None)
    print('state: version %s · week apps %d · rows %d' % (V0[0], len(wk), sum(len(rows_of(a)) for a in wk)))
    print('target: %s %s %d행%s' % (target_id, big.get('company'), big_n, (' · 박광규 있음' if park else ' · 현재 주차에 박광규 없음(최대 행 광고건 사용)')))
    if alt:
        print('alt: %s %s %d행' % (alt['id'], alt.get('company'), alt_n))
    if short:
        print('short: %s %s %d행' % (short['id'], short.get('company'), short_n))
    chk('기대값 준비 — 20줄 이상 광고건 있음(%s %d행) · 5의 배수 아닌 5줄 이상 광고건 있음(%s) · 5줄 미만 있음(%s)' % (
        big.get('company'), big_n, (alt.get('company') + ' %d행' % alt_n) if alt else '없음', (short.get('company') + ' %d행' % short_n) if short else '없음'),
        big_n >= 20 and alt is not None and short is not None)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]

    blocked = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})

            def route_st(route):
                rq = route.request
                if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
                    route.fulfill(status=200, content_type='application/json', body=json.dumps([row], ensure_ascii=False))
                elif rq.method != 'GET' and '/rest/v1/' in rq.url:
                    blocked.append(rq.method + ' ' + rq.url.split('?')[0])
                    route.fulfill(status=200, content_type='application/json', body='[]')
                else:
                    route.continue_()
            ctx.route('**/rest/v1/**', route_st)

            pg = ctx.new_page()
            errs = []
            pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
            pg.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
            wait_sync(pg)
            sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
            src = pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")
            chk('admin-loc 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s · 기본 회차 2026-12-28' % (VER, V0[0]),
                (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0]
                and pg.evaluate("SEOSAN_VERIFY.locWeek()") == WK, (src, sync.get('version'), pg.evaluate("SEOSAN_VERIFY.locWeek()")))
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(600)

            # ---------- 6) 20줄 이상 광고건 — 5n 행 loc-row-5 ----------
            pick(pg, target_id, 500)
            rs = dom_rows(pg)
            chk('대상 광고건(%s · %d행) 표시 — DOM %d행 = 기대 %d행' % (big.get('company'), big_n, len(rs), big_n),
                len(rs) == big_n and big_n >= 20, (len(rs), big_n))
            marked = [r['idx'] for r in rs if r['has5']]
            want_marks = [i for i in range(1, len(rs) + 1) if i % 5 == 0]
            chk('5·10·15·20…번째 데이터 행에만 loc-row-5 — %s (마지막 행 %d)' % (marked, len(rs)),
                marked == want_marks and want_marks[:4] == [5, 10, 15, 20]
                and all(r['has5'] == (r['idx'] % 5 == 0) for r in rs)
                and all(('loc-row-5' in r['cls']) == r['has5'] for r in rs), (marked, len(rs)))
            seps = [r for r in rs if r['has5']]
            normals = [r for r in rs if not r['has5']]
            sep_c = [r for r in seps if r['idx'] in (5, 10, 15, 20)]
            chk('화면 — 5n 행 모든 칸 border-bottom 이 굵고(계산 %s px · CSS 2.5px) 진한 #475569(rgb(71,85,105)) solid · 일반 행 1px rgb(226,232,242)' % (
                sep_c[0]['w'][0] if sep_c else '?'),
                all(row_ok(r) and r['ntd'] == 6 for r in seps)
                and all(row_normal(r) and r['ntd'] == 6 for r in normals)
                and all(r['idx'] in (5, 10, 15, 20) for r in sep_c)
                and all(r['w'][0] > normals[0]['w'][0] for r in sep_c)
                and all(parse_rgb(r['c'][0])[0] < parse_rgb(normals[0]['c'][0])[0] - 100 for r in sep_c),
                ([(r['idx'], r['w'][0], r['c'][0]) for r in sep_c], (normals[0]['w'][0], normals[0]['c'][0])))
            chk('5·10·15·20번째 행 — 6칸 모두 같은 굵기·색상(가로선이 표 전체 폭으로 이어짐)',
                len(sep_c) == 4 and all(len(set(r['w'])) == 1 and len(set(r['c'])) == 1 and r['w'][0] >= 2 for r in sep_c)
                and all(set(r['s']) == {'solid'} for r in sep_c),
                [(r['idx'], set(r['w']), set(r['c'])) for r in sep_c])
            days_in_sep = {}
            for r in seps:
                days_in_sep.setdefault(r['day'], []).append(r['idx'])
            day_bg_ok = all(all(bg == DAY_BG.get(r['day']) for bg in r['bg']) for r in seps if r['day'])
            chk('요일 행 배경(월·화·수) 위에서도 구분선 — 5n 행 요일 분포 %s · 그 행 배경은 요일 색 유지(월 #fbe9dc · 화 #e7f2de · 수 #e1eef9) · 테두리 #475569 그대로' % (
                days_in_sep),
                len([d for d in days_in_sep if d]) >= 2 and day_bg_ok
                and all(row_ok(r) for r in seps if r['day']),
                (days_in_sep, [(r['idx'], r['day'], r['bg'][0]) for r in seps[:4]]))
            pg.evaluate("document.querySelector('#locDetail table.loc-table').scrollIntoView({block:'start'})")
            pg.wait_for_timeout(250)
            try:
                os.makedirs(SHOTS, exist_ok=True)
                el = pg.query_selector('#locDetail table.loc-table')
                if el:
                    el.screenshot(path=os.path.join(SHOTS, 'local_admin-loc_r176_table.png'))
            except Exception:
                pass
            shot(pg, 'local_admin-loc_r176_full.png')

            # ---------- 8) 마지막 행이 5의 배수가 아닌 광고건 ----------
            if alt:
                pick(pg, alt['id'], 400)
                ra = dom_rows(pg)
                am = [r['idx'] for r in ra if r['has5']]
                want_a = [i for i in range(1, alt_n + 1) if i % 5 == 0]
                chk('마지막 행이 5의 배수가 아닌 광고건(%s · %d행) — 5n 행만( %s ) · 마지막 %d행은 loc-row-5 아님(기존 last-child 0px)' % (
                    alt.get('company'), alt_n, am, alt_n),
                    len(ra) == alt_n and am == want_a and len(am) == alt_n // 5
                    and all(row_ok(r) for r in ra if r['has5'])
                    and row_last(ra[-1]) and (not ra[-1]['has5'])
                    and all(row_normal(r) for r in ra[:-1] if not r['has5']),
                    (len(ra), am, want_a, (ra[-1]['idx'], ra[-1]['has5'], ra[-1]['w'])))
            if short:
                pick(pg, short['id'], 400)
                rsh = dom_rows(pg)
                chk('5줄 미만 광고건(%s · %d행) — loc-row-5 없음 · 마지막 행 제외 일반 1px' % (short.get('company'), short_n),
                    len(rsh) == short_n and not any(r['has5'] for r in rsh)
                    and all(row_normal(r) for r in rsh[:-1]) and row_last(rsh[-1]),
                    (len(rsh), [r['has5'] for r in rsh], [r['w'] for r in rsh]))

            # ---------- 9) 설치지역 역순 ----------
            pick(pg, target_id, 350)
            pg.evaluate("SEOSAN_VERIFY.locRowRev(true)")
            pg.wait_for_timeout(400)
            rr = dom_rows(pg)
            rmarks = [r['idx'] for r in rr if r['has5']]
            chk('설치지역 역순 — 뒤집힌 표시 순서에서도 5n 번째 행마다 구분선 %s · 5·10·15·20행 굵은 #475569 · 순번 1…%d 그대로' % (rmarks, len(rr)),
                len(rr) == big_n and rmarks == want_marks
                and all(row_ok(r) for r in rr if r['idx'] % 5 == 0)
                and all(row_normal(r) for r in rr if r['idx'] % 5 != 0)
                and [r['idx'] for r in rr] == list(range(1, len(rr) + 1)),
                (len(rr), rmarks[:6], [r['w'][0] for r in rr[:6]]))
            pg.evaluate("SEOSAN_VERIFY.locRowRev(false)")
            pg.wait_for_timeout(350)

            # ---------- 10) 인쇄(printLoc → @media print + body.print-loc) ----------
            pg.evaluate("(id) => SEOSAN_VERIFY.locPrint(id)", target_id)
            pg.wait_for_timeout(90)
            rule = pg.evaluate("document.getElementById('printPageRule').textContent")
            bcls = pg.evaluate("document.body.className")
            pg.emulate_media(media='print')
            pg.wait_for_timeout(120)
            pr = dom_rows(pg)
            pmarks = [r['idx'] for r in pr if r['has5']]
            pseps = [r for r in pr if r['has5']]
            pnorm = [r for r in pr if not r['has5']]
            chk('인쇄 진입(printLoc) — @page A4 세로 여백 8mm · body.print-loc · 5n 행 loc-row-5 %s 유지' % pmarks,
                '@page{size:A4 portrait;margin:8mm}' in rule and 'print-loc' in bcls
                and len(pr) == big_n and pmarks == want_marks, (rule, bcls, len(pr), pmarks[:6]))
            chk('인쇄 표 — 5n 행 모든 칸 border-bottom 계산 %s px · %s (#475569) · solid · 인쇄 색 보정 exact · 일반 행 1px %s' % (
                pseps[0]['w'][0] if pseps else '?', pseps[0]['c'][0] if pseps else '?', pnorm[0]['c'][0] if pnorm else '?'),
                len(pseps) == len(want_marks) and all(row_ok(r) and r['ntd'] == 6 for r in pseps)
                and all(row_normal(r) for r in pnorm)
                and all(r['w'][0] > pnorm[0]['w'][0] for r in pseps)
                and all(all(x == 'exact' for x in r['pca']) for r in pseps)
                and abs(pseps[0]['fsz'][0] - 9.5) < 0.1,
                ([(r['idx'], r['w'][0], r['c'][0], r['pca'][0], r['fsz'][0]) for r in pseps[:4]],
                 (pnorm[0]['w'][0], pnorm[0]['c'][0], pnorm[0]['fsz'][0])))
            chk('인쇄 표 — 요일 배경 위 5n 행도 같은 구분선(색·두께) · 배경 유지',
                all(row_ok(r) and all(bg == DAY_BG.get(r['day']) for bg in r['bg']) for r in pseps if r['day']),
                [(r['idx'], r['day'], r['bg'][0], r['c'][0]) for r in pseps[:4]])
            try:
                el2 = pg.query_selector('#locDetail table.loc-table')
                if el2:
                    el2.screenshot(path=os.path.join(SHOTS, 'local_admin-loc_r176_print_table.png'))
            except Exception:
                pass
            pg.evaluate("document.body.classList.add('print-loc')")
            pdf = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
            os.makedirs(SHOTS, exist_ok=True)
            pdfpath = os.path.join(SHOTS, 'local_admin-loc_r176_print.pdf')
            open(pdfpath, 'wb').write(pdf)
            npages, pdf_lines, page1_lines, pdf_txt = 0, [], 0, ''
            pdf_effective, pdf_dups = 0, 0
            try:
                import fitz
                d = fitz.open(pdfpath)
                npages = d.page_count
                pdf_txt = ''.join(pg_i.get_text() for pg_i in d)
                tgt = (round(71 / 255, 3), round(85 / 255, 3), round(105 / 255, 3))
                for pi, page in enumerate(d):
                    segs = {}
                    for dr in page.get_drawings():
                        fl = dr.get('fill')
                        if fl and tuple(round(v, 3) for v in fl) == tgt:
                            rc = dr['rect']
                            key = round(rc.y0, 1)
                            segs.setdefault(key, []).append((round(rc.x0, 1), round(rc.x1, 1), round(rc.height, 2)))
                    for y in sorted(segs):
                        arr = sorted(segs[y])
                        total_w = sum(x[1] - x[0] for x in arr)
                        pdf_lines.append({'page': pi + 1, 'y': y, 'segs': len(arr), 'w': total_w, 'h': arr[0][2], 'x0': arr[0][0], 'x1': arr[-1][1]})
                        if pi == 0:
                            page1_lines += 1
                    if pi == 0:
                        page.get_pixmap(dpi=110).save(os.path.join(SHOTS, 'local_admin-loc_r176_print_p1.png'))
                d.close()
                # 페이지 경계에 걸린 구분선은 앞쪽 페이지 끝에 잘린 조각(h<1.2, 아래쪽)과 다음 페이지 맨 위 줄로 두 번 그려질 수 있다 → 한 줄로 센다
                for i in range(npages - 1):
                    a = [l for l in pdf_lines if l['page'] == i + 1]
                    b = [l for l in pdf_lines if l['page'] == i + 2]
                    if a and b and a[-1]['h'] < 1.2 and a[-1]['y'] > 740 and b[0]['y'] < 100 and b[0]['h'] >= 1.2:
                        pdf_dups += 1
                pdf_effective = len(pdf_lines) - pdf_dups
            except Exception as e:
                pdf_txt = 'ERR ' + str(e)
            chk('인쇄 PDF — A4 %d쪽 · #475569 가로 구분선 %d줄(페이지 경계 중복 %d 보정 후 %d줄 = 30행의 6줄) · 줄마다 6칸 이어짐(폭 ~516pt) · 두께 0.75~1.5pt · 1쪽에 %d줄' % (
                npages, len(pdf_lines), pdf_dups, pdf_effective, page1_lines),
                npages >= 1 and pdf_effective == len(want_marks) and page1_lines >= 2
                and all(l['segs'] == 6 and l['w'] >= 450 and 0.5 <= l['h'] <= 2.0 for l in pdf_lines)
                and all(l['h'] >= 1.2 for l in pdf_lines if l['page'] > 1 and l['y'] < 100)
                and '~' in pdf_txt and ('설치코스' in pdf_txt or '게시' in pdf_txt),
                (npages, len(pdf_lines), pdf_dups, pdf_effective, page1_lines, pdf_lines[:5], pdf_txt[:80]))
            pg.emulate_media(media='screen')
            pg.wait_for_timeout(700)
            chk('인쇄 해제 정리 — body.print-loc 제거 · @page 규칙 비움 · 화면 5n 행 구분선 유지',
                'print-loc' not in pg.evaluate("document.body.className")
                and pg.evaluate("document.getElementById('printPageRule').textContent") == ''
                and all(row_ok(r) for r in dom_rows(pg) if r['has5']))
            chk('데스크톱 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ---------- 11) 모바일 390px ----------
            ctx3 = browser.new_context(viewport={'width': 390, 'height': 844})

            def route_st3(route):
                rq = route.request
                if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
                    route.fulfill(status=200, content_type='application/json', body=json.dumps([row], ensure_ascii=False))
                elif rq.method != 'GET' and '/rest/v1/' in rq.url:
                    blocked.append(rq.method + ' ' + rq.url.split('?')[0])
                    route.fulfill(status=200, content_type='application/json', body='[]')
                else:
                    route.continue_()
            ctx3.route('**/rest/v1/**', route_st3)
            pg3 = ctx3.new_page()
            errs3 = []
            pg3.on('console', lambda m: errs3.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pg3.on('pageerror', lambda e: errs3.append('pageerror: ' + str(e)))
            pg3.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
            wait_sync(pg3)
            pg3.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg3.wait_for_timeout(600)
            pick(pg3, target_id, 450)
            rm = dom_rows(pg3)
            sw3 = pg3.evaluate("document.documentElement.scrollWidth")
            mmarks = [r['idx'] for r in rm if r['has5']]
            chk('모바일 390px — 대상 %d행 · 5n 행 %s 구분선(계산 %s px · #475569) · 일반 1px · 가로 넘침 %d' % (
                len(rm), mmarks[:6], rm[4]['w'][0] if len(rm) >= 5 else '?', sw3),
                len(rm) == big_n and mmarks == want_marks
                and all(row_ok(r) for r in rm if r['has5'])
                and all(row_normal(r) for r in rm[:-1] if not r['has5'])
                and (row_ok(rm[-1]) if rm[-1]['has5'] else row_last(rm[-1]))
                and sw3 <= 390, (len(rm), mmarks[:6], sw3, rm[4] if len(rm) >= 5 else None))
            shot(pg3, 'local_admin-loc_r176_mobile.png')
            chk('모바일 390px 콘솔 오류 0', len(errs3) == 0, errs3[:3])
            ctx3.close()
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass

    nblock = len(blocked)
    kinds = sorted(set(x.split(' ')[0] for x in blocked))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (nblock, kinds))
    if V0[0] is not None:
        try:
            row2 = rest_state()
            chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0],
                row2['version'] == V0[0] and state_hash(row2['state']) == H0[0],
                (row2['version'], V0[0], state_hash(row2['state'])[:12], H0[0][:12]))
        except Exception as e:
            chk('읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r176 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
