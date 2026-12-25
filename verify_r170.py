# -*- coding: utf-8 -*-
"""r170 검증 — 게시위치: 월·화·수 게시 시작일(요일별 날짜) · 해당 주 설치 진행률(%) · 정순/역순 출력.

    python3 seosan-banner-lottery/multipage/verify_r170.py

[정적]
 1) 캐시 버스터 전 페이지(33개) 20261225r170 · 구버전(20261225r169) 잔존 0
 2) app.js — locRowsOf 요일별 게시 시작일(boardPostStart(p, wkA)) · locPeriodTxt(MM/DD~MM/DD) · 공문 예외 기간(locExplicitPeriodOf)
    · locProgress(locPrep·delivered · 건/매 · 요일별) · renderLocProgress · locRev 역순(out.reverse)
 3) admin-loc.html — #locProgress · #locRevChips · data-locrev
 4) style.css — .loc-progress/.lp-bar/.lp-day · 인쇄에서 .loc-progress 숨김
 5) README r170 절 · docs/releases-r170.md · WORK_ORDER_SEQ 108 · EXCEL_SEED_REV 9 그대로
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단)]
 6) 2026-12-21 주차(12월 4주차) 기본 화면 — 76건 · 게첨 완료 0/76건 (0.0%) · 입고 100.0%
 7) 요일별 게시 시작일 — 월 12/21~12/27 · 화 12/22~12/28 · 수 12/23~12/29 (모든 행 요일=시작요일 일치, 3종 날짜가 서로 다름)
 8) 정렬 — 설치요일(월→화→수) → 작업지시서 동선(WORK_ORDER_SEQ) 오름차순
 9) 2026-12-28 주차(12월 5주차) — 67건 · 423매 · 입고 23/67건 (34.3%) · 163/423매 (38.5%) · 요일별 176/156/91매
10) 진행률 갱신 — 게첨 사전준비 완료 체크(locPrep) 2건 → 2/67건 (3.0%) · 입고확인 클릭 1건 → 24/67건 (35.8%) · 해제 → 되돌아감
11) 역순 — 목록 순서 정확히 뒤집기 · 상세 코스 표가 정순의 역순 · "↕ 역순 출력" 표시 · 역순에서도 목록 '요일 시작' 라벨 유지
12) 인쇄 — 역순 선택 시 인쇄 표도 역순 · 진행률 칸은 인쇄에서 숨김 · A4 세로 PDF 정상(내용 넘침 없음) · 정순 복귀
13) 공문 예외 기간(가상 14일 공문) — 명시된 기간 그대로(12/21~01/03), 7일 공문은 요일별 날짜
14) 콘솔 오류 0 · 공용 DB version/state 변경 없음(읽기 전용)
"""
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
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261225r170'
OLD = '20261225r169'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r170')
STATE_ROW = [None]
V0 = [None]
H0 = [None]

EXCL = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
DAY_MON = {'월': 0, '화': 1, '수': 2}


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


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def parse_work_order_seq(app):
    i = app.find('var WORK_ORDER_SEQ = [')
    j = app.find('];', i)
    return re.findall(r"'([^']+)'", app[i:j])


def parse_loc_group(app):
    i = app.find('var LOC_GROUP_MAP = {')
    j = app.find('};', i)
    return dict(re.findall(r"'([^']+)'\s*:\s*'([^']+)'", app[i:j]))


def parse_low_boards(app):
    i = app.find('var LOW_BOARD_RAW = [')
    j = app.find('];', i)
    rows = re.findall(r"\[\s*'([^']*)'\s*,\s*'([^']*)'", app[i:j])
    return {('L%02d' % (k + 1)): (r[0], r[1]) for k, r in enumerate(rows)}


def expected_week(state, rid, wk):
    """라이브 state에서 게시위치 대상·매수·요일·입고 수를 독립 계산 (자바스크립트 결과와 대조용)."""
    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    low = parse_low_boards(app)
    places = {p['id']: p for p in state['placements']}
    wseq = parse_work_order_seq(app)
    order = {n: i + 1 for i, n in enumerate(wseq)}
    lgm = parse_loc_group(app)
    apps = [a for a in state['apps'] if (a.get('round') == rid or (a.get('postStart') or '')[:10] == wk) and a.get('status') not in EXCL]

    def board(pid):
        if pid in places:
            return places[pid]['day'], places[pid]['name']
        if pid in low:
            return low[pid][0], low[pid][1]
        return '?', '?'

    def route(name):
        if name in order:
            return order[name]
        gn = lgm.get(name, name)
        return order.get(gn, 9999)

    out = {'apps': len(apps), 'rows': 0, 'delivApps': 0, 'delivRows': 0,
           'byDay': {'월': 0, '화': 0, '수': 0}, 'delivByDay': {'월': 0, '화': 0, '수': 0}}
    for a in apps:
        aps = a.get('assignedPlaces') or []
        rs = aps if aps else ([{'pid': a['assignedTo']}] if a.get('assignedTo') else [])
        out['rows'] += len(rs)
        if a.get('delivered'):
            out['delivApps'] += 1
            out['delivRows'] += len(rs)
        for x in rs:
            d, _n = board(x['pid'])
            if d in out['byDay']:
                out['byDay'][d] += 1
            if a.get('delivered') and d in out['delivByDay']:
                out['delivByDay'][d] += 1
    out['route'] = route
    out['board'] = board
    return out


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
        if OLD in s:
            old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개 · ?v= %d곳) %s' % (nv, VER), len(pages) == 33 and nv == 97 and not bad, (len(pages), nv, bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % OLD, not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    al = open(os.path.join(ROOT, 'admin-loc.html'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r170.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r170.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — 로우별 게시 시작일 boardPostStart(p, wkA) · locPeriodTxt(MM/DD~MM/DD) · 옛 월요일 고정 기간 없음',
        'var pStart = exP ? exP.start : boardPostStart(p, wkA);' in app
        and 'function locPeriodTxt(start, end) { return mmdd(start) + \'~\' + mmdd(end); }' in app
        and "period: pStart + ' ~ ' + addDays(pStart, 6)" not in app
        and 'period: locPeriodTxt(pStart, pEnd)' in app, 'periodTxt')
    chk('app.js — 공문 예외 기간 locExplicitPeriodOf (1주가 아닌 기간·월요일 아닌 시작일) · 공문 기간 그대로 표시',
        'function locExplicitPeriodOf(a) {' in app and "if ((isFinite(d) && d > 0 && d !== 7) || (s && wd(s) !== '월'))" in app
        and 'explicitPeriod: !!exP' in app)
    chk('app.js — 진행률 locProgress(locPrep·delivered · 건/매 · 요일별) · renderLocProgress · #locProgress',
        'function locProgress() {' in app and 'function renderLocProgress(wkLabel, pg) {' in app
        and "out.prepPct = locPct(out.prep.apps, out.apps);" in app and "out.delivRowPct = locPct(out.deliv.rows, out.rows);" in app
        and "byDay: { '월': { rows: 0, prep: 0, deliv: 0, apps: 0, prepApps: 0 }" in app
        and "renderLocProgress(wkLabel, pg);" in app)
    chk('app.js — 역순 locRev (정순 정렬을 정확히 뒤집음) · 목록 역순 · 목록 라벨은 첫 설치요일 유지',
        "if (ui.locRev) out.reverse();" in app and "if (ui.locRev) list = list.slice().reverse();" in app
        and "function locFirstDayOf(rows) {" in app and "locFirstDayOf(rows) + '요일 시작'" in app
        and "if (el.hasAttribute('data-locrev'))" in app and "locRev: function (on)" in app)
    chk('admin-loc.html — #locProgress · #locRevChips(정순/역순) · ?v=%s' % VER,
        'id="locProgress"' in al and 'id="locRevChips"' in al and VER in al)
    chk('style.css — .loc-progress/.lp-bar/.lp-day · 인쇄에서 .loc-progress 숨김 · 게시위치 표 장나눔(머리글 반복·행 안 나뉨)',
        '.loc-progress{' in css and '.lp-bar{' in css and '.lp-day{' in css
        and 'body.print-loc .loc-progress{display:none !important}' in css
        and 'body.print-loc .loc-table{table-layout:fixed !important;width:100% !important;page-break-inside:auto;break-inside:auto}' in css
        and 'body.print-loc .loc-table thead{display:table-header-group}' in css
        and 'body.print-loc .loc-detail-head{page-break-after:avoid;break-after:avoid}' in css)
    wseq = parse_work_order_seq(app)
    chk('r168 작업지시서 순서 유지 — WORK_ORDER_SEQ 108개 · 의료원사거리 → 석림육교 → 의료원담장 → 애향삼거리 · EXCEL_SEED_REV 9',
        len(wseq) == 108 and wseq.index('석림육교') + 1 == wseq.index('의료원담장') == wseq.index('애향삼거리') - 1
        and 'var EXCEL_SEED_REV = 9;' in app, len(wseq))
    chk('README r170 절 · docs/releases-r170.md · 게시위치 날짜·진행률·역순 안내',
        ('r170 개정' in readme) and (VER in readme) and ('releases-r170.md' in readme)
        and ('r170' in reldoc) and ('게시위치' in reldoc) and ('역순' in reldoc) and ('진행률' in reldoc))


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def behavior(browser, base):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
    row = STATE_ROW[0]
    blocked = []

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
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online; }", timeout=30000)
    except Exception:
        pass
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
    chk('admin-loc 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, V0[0]),
        (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0], (src, sync.get('version')))
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(700)

    st = pg.evaluate("SEOSAN_VERIFY.state()")
    e50 = expected_week(st, '2026-W50', '2026-12-21')
    e51 = expected_week(st, '2026-W51', '2026-12-28')

    # ---------- 6) 2026-12-21 주차 기본 화면 ----------
    info50 = pg.evaluate("document.querySelector('#locInfo').textContent")
    pr50 = pg.evaluate("SEOSAN_VERIFY.locProgress()")
    chk('12월 4주차(2026-12-21) 기본 — 76건 · 426매 · 게첨 완료 0/76건 (0.0%) · 입고 76/76건 (100.0%)',
        '2026년 12월 4주차' in info50 and '76건' in info50 and '게첨 완료 0/76건 (0.0%)' in info50
        and pr50['apps'] == e50['apps'] == 76 and pr50['rows'] == e50['rows'] == 426
        and pr50['prep']['apps'] == 0 and pr50['deliv']['apps'] == 76 and pr50['delivPct'] == 100,
        (info50, pr50['apps'], pr50['rows']))
    chk('진행률 요일별 매수(12월 4주차) — 월 %d · 화 %d · 수 %d매 (독립 계산과 일치)' % (e50['byDay']['월'], e50['byDay']['화'], e50['byDay']['수']),
        all(pr50['byDay'][d]['rows'] == e50['byDay'][d] for d in ('월', '화', '수'))
        and sum(e50['byDay'].values()) == e50['rows'], (pr50['byDay'], e50['byDay']))

    # ---------- 7) 요일별 게시 시작일 ----------
    rows1 = pg.evaluate("SEOSAN_VERIFY.locRows('G-2026-W50-01')")
    exp_week = {d: '12/%02d~12/%02d' % (21 + DAY_MON[d], 27 + DAY_MON[d]) for d in DAY_MON}
    bad_rows = []
    for r in rows1:
        if r['period'] != exp_week.get(r['day']):
            bad_rows.append((r['day'], r['period'], r['name']))
    days_in = sorted(set(r['day'] for r in rows1), key=lambda d: DAY_MON[d])
    starts_ok = all(datetime.date.fromisoformat(r['start']).weekday() == DAY_MON[r['day']] for r in rows1)
    chk('요일별 게시 시작일 — 월 %s · 화 %s · 수 %s (월요일 게시대가 전부 월요일 날짜로 나오던 버그 수정)' % (exp_week['월'], exp_week['화'], exp_week['수']),
        len(rows1) == 24 and not bad_rows and days_in == ['월', '화', '수'] and starts_ok
        and len(set(r['period'] for r in rows1)) == 3,
        (len(rows1), bad_rows[:5], days_in, starts_ok))
    chk('게시 시작일 실측(요일) — 2026-12-21 주차: 월 시작=월요일(12/21) · 화=화요일(12/22) · 수=수요일(12/23)',
        all(r['period'] == ('12/21~12/27' if r['day'] == '월' else ('12/22~12/28' if r['day'] == '화' else '12/23~12/29')) for r in rows1)
        and all(r['end'] == {'월': '2026-12-27', '화': '2026-12-28', '수': '2026-12-29'}[r['day']] for r in rows1))

    # 12월 5주차(12/28) — 수요일은 12/30~01/05 (해 넘어가는 주)
    pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-28')")
    pg.wait_for_timeout(500)
    rows51 = pg.evaluate("SEOSAN_VERIFY.locRows('BM-261224-162')")
    exp51 = {d: '12/%02d~01/%02d' % (28 + DAY_MON[d], 3 + DAY_MON[d]) for d in DAY_MON}
    chk('12월 5주차(12/28) — 월 12/28~01/03 · 화 12/29~01/04 · 수 12/30~01/05 (해 넘어가는 기간도 정확)',
        len(rows51) > 0 and all(r['period'] == exp51.get(r['day']) for r in rows51)
        and len(set(r['period'] for r in rows51)) == 3 and all(r['explicitPeriod'] is False for r in rows51),
        [(r['day'], r['period']) for r in rows51[:6]])

    # ---------- 8) 정렬 (설치요일 → 동선 순서) ----------
    seq_names = parse_work_order_seq(app_src())
    route_map = {n: i + 1 for i, n in enumerate(seq_names)}
    lgm = parse_loc_group(app_src())
    def route_idx(nm):
        if nm in route_map:
            return route_map[nm]
        return route_map.get(lgm.get(nm, nm), 9999)
    keys = [(DAY_MON[r['day']], route_idx(r['name'])) for r in rows1]
    chk('정순 정렬 — 설치요일(월→화→수) → 작업지시서 동선(WORK_ORDER_SEQ) 오름차순',
        keys == sorted(keys) and keys[0][0] == 0 and keys[-1][0] == 2, keys[:8])

    # ---------- 9) 12월 5주차 진행률 ----------
    info51 = pg.evaluate("document.querySelector('#locInfo').textContent")
    pr51 = pg.evaluate("SEOSAN_VERIFY.locProgress()")
    ptxt = pg.evaluate("document.querySelector('#locProgress').innerText.replace(/\\n+/g,' | ')")
    chk('12월 5주차(2026-12-28) 진행률 — 67건 · 423매 · 입고 23/67건 (34.3%) · 163/423매 (38.5%)',
        pr51['apps'] == e51['apps'] == 67 and pr51['rows'] == e51['rows'] == 423
        and pr51['deliv']['apps'] == e51['delivApps'] == 23 and pr51['deliv']['rows'] == e51['delivRows'] == 163
        and pr51['delivPct'] == 34.3 and pr51['delivRowPct'] == 38.5 and pr51['prep']['apps'] == 0,
        (pr51['apps'], pr51['rows'], pr51['deliv'], e51['delivApps'], e51['delivRows']))
    chk('12월 5주차 요일별 매수 — 월 %d · 화 %d · 수 %d매 · 입고 월 %d · 화 %d · 수 %d매' % (
        e51['byDay']['월'], e51['byDay']['화'], e51['byDay']['수'], e51['delivByDay']['월'], e51['delivByDay']['화'], e51['delivByDay']['수']),
        all(pr51['byDay'][d]['rows'] == e51['byDay'][d] and pr51['byDay'][d]['deliv'] == e51['delivByDay'][d] for d in ('월', '화', '수')),
        (pr51['byDay'], e51['byDay'], e51['delivByDay']))
    chk('진행률 칸 표시 — "0 / 67건 (0.0%)" · "23 / 67건 (34.3%)" · "163 / 423매 (38.5%)" · 요일별 월요일 0/176매 (0.0%)',
        '0 / 67건 (0.0%)' in ptxt and '23 / 67건 (34.3%)' in ptxt and '163 / 423매 (38.5%)' in ptxt
        and ('월요일 0/%d매 (0.0%%)' % e51['byDay']['월']) in ptxt and '게첨 완료 0/67건 (0.0%)' in info51,
        ptxt[:300])
    chk('진행률 바 — 게첨 사전준비 0% · 입고 34.3% (width)', 
        pg.evaluate("Array.from(document.querySelectorAll('#locProgress .lp-bar i')).map(i => i.style.width)") == ['0%', '34.3%'],
        pg.evaluate("Array.from(document.querySelectorAll('#locProgress .lp-bar i')).map(i => i.style.width)"))
    shot(pg, 'local_admin-loc_w51.png')

    # ---------- 10) 진행률 갱신 — locPrep · delivered ----------
    ids51 = pg.evaluate("SEOSAN_VERIFY.locBaseIds()")
    idA, idB = ids51[0], ids51[1]
    rA = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).length", idA)
    rB = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).length", idB)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPrep(id, true)", idA)
    pg.wait_for_timeout(250)
    p1 = pg.evaluate("SEOSAN_VERIFY.locProgress()")
    pg.evaluate("(id) => SEOSAN_VERIFY.locPrep(id, true)", idB)
    pg.wait_for_timeout(250)
    p2 = pg.evaluate("SEOSAN_VERIFY.locProgress()")
    info2 = pg.evaluate("document.querySelector('#locInfo').textContent")
    ptxt2 = pg.evaluate("document.querySelector('#locProgress').innerText.replace(/\\n+/g,' | ')")
    chk('게첨 사전준비 완료 체크(locPrep) → 진행률 갱신 — 1건 %d매 → 2건 %d매 · 2/67건 (3.0%%)' % (rA, rA + rB),
        p1['prep']['apps'] == 1 and p1['prep']['rows'] == rA and p2['prep']['apps'] == 2 and p2['prep']['rows'] == rA + rB
        and p2['prepPct'] == 3.0 and ('2 / 67건 (3.0%)' in ptxt2) and ('게첨 완료 2/67건 (3.0%)' in info2)
        and ('%d / 423매 (%.1f%%)' % (rA + rB, round((rA + rB) / 423 * 1000) / 10)) in ptxt2,
        (p1['prep'], p2['prep'], p2['prepPct'], info2))
    bd_ok = pg.evaluate("""(ids) => {
      const V = SEOSAN_VERIFY, P = V.locProgress();
      let exp = {'월':0,'화':0,'수':0};
      ids.forEach(function (id) { V.locRows(id).forEach(function (r) { if (exp[r.day] !== undefined) exp[r.day] += 1; }); });
      return ['월','화','수'].every(d => P.byDay[d].prep === exp[d]);
    }""", [idA, idB])
    chk('요일별 게첨 칩 — 체크한 두 건의 요일별 매수가 그대로 반영', bd_ok)

    # 입고확인 클릭 (미입고 건 하나)
    undeliv = pg.evaluate("""() => { const V = SEOSAN_VERIFY, st = V.state();
      const ids = V.locBaseIds();
      for (let i = 0; i < ids.length; i++) {
        const a = st.apps.filter(x => x.id === ids[i])[0];
        if (a && !a.delivered) return ids[i];
      }
      return ''; }""")
    rC = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).length", undeliv)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", undeliv)
    pg.wait_for_timeout(250)
    pg.click('#locDetail [data-locdeliver]')
    pg.wait_for_timeout(400)
    p3 = pg.evaluate("SEOSAN_VERIFY.locProgress()")
    ptxt3 = pg.evaluate("document.querySelector('#locProgress').innerText.replace(/\\n+/g,' | ')")
    chk('입고확인 클릭 → 진행률 갱신 — 24/67건 (35.8%%) · %d/423매' % (163 + rC),
        p3['deliv']['apps'] == 24 and p3['deliv']['rows'] == 163 + rC and p3['delivPct'] == 35.8
        and ('24 / 67건 (35.8%)' in ptxt3) and ('%d / 423매 (%.1f%%)' % (163 + rC, round((163 + rC) / 423 * 1000) / 10)) in ptxt3,
        (p3['deliv'], p3['delivPct'], ptxt3[:200]))
    pg.click('#locDetail [data-locdeliver]')
    pg.wait_for_timeout(400)
    p4 = pg.evaluate("SEOSAN_VERIFY.locProgress()")
    chk('입고확인 한 번 더 클릭(해제) → 23/67건 (34.3%) 로 되돌아감', p4['deliv']['apps'] == 23 and p4['delivPct'] == 34.3, (p4['deliv'], p4['delivPct']))

    # ---------- 11) 역순 ----------
    pg.evaluate("SEOSAN_VERIFY.locFilter('', '')")
    pg.wait_for_timeout(200)
    ids_norm = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
    # 여러 요일(월·화·수)에 걸친 건을 고른다
    target = pg.evaluate("""() => { const V = SEOSAN_VERIFY, ids = V.locBaseIds();
      let best = '', bn = 0;
      ids.forEach(function (id) { const rows = V.locRows(id); const ds = new Set(rows.map(r => r.day));
        if (ds.size === 3 && rows.length > bn) { best = id; bn = rows.length; } });
      return best || ids[0]; }""")
    norm_rows = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.place + '|' + r.period)", target)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", target)
    pg.wait_for_timeout(250)
    pg.evaluate("SEOSAN_VERIFY.locRev(true)")
    pg.wait_for_timeout(300)
    ids_rev = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
    rev_rows = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.place + '|' + r.period)", target)
    dom_rows = pg.evaluate("""() => Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => {
      const td = tr.querySelectorAll('td'); return td[1].innerText.trim() + '|' + td[2].innerText.replace(/\\s+/g, ' ').trim(); })""")
    dom_periods = pg.evaluate("Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => tr.querySelectorAll('td')[5].innerText.trim())")
    head_txt = pg.evaluate("document.querySelector('.loc-detail-head').innerText")
    chip_on = pg.evaluate("Array.from(document.querySelectorAll('#locRevChips .chip.active')).map(b => b.innerText.trim())")
    chk('역순 전환 — 목록 순서가 정순의 정확한 역순 (%d건)' % len(ids_norm),
        len(ids_norm) == 67 and ids_rev == ids_norm[::-1] and pg.evaluate("SEOSAN_VERIFY.locRev()") is True, (len(ids_norm), len(ids_rev)))
    chk('역순 상세 코스 — 정순(월→화→수 · 동선)을 정확히 뒤집음 (수→화→월) · 첫 행 %s → 마지막 행 %s' % (rev_rows[0].split('|')[0], rev_rows[-1].split('|')[0]),
        rev_rows == norm_rows[::-1] and len(rev_rows) == len(norm_rows) and rev_rows[0].startswith('수|')
        and rev_rows[-1].startswith('월|') and len(set(r.split('|')[0] for r in rev_rows)) == 3,
        (rev_rows[:2], rev_rows[-2:]))
    chk('역순 화면 표 — 첫 행이 수요일(%s) · 마지막 행이 월요일(%s) · "↕ 역순 출력" 표시 · 역순 칩 활성' % (dom_periods[0], dom_periods[-1]),
        dom_rows[0].startswith('수|') and dom_rows[-1].startswith('월|')
        and dom_periods[0] == rev_rows[0].split('|')[3] and dom_periods[-1] == rev_rows[-1].split('|')[3]
        and '역순 출력' in head_txt and chip_on == ['↕ 역순'], (dom_rows[:2], dom_rows[-2:], head_txt[:80], chip_on))
    # 목록 라벨의 '요일 시작'은 역순이어도 첫 설치요일 그대로
    first_item_txt = pg.evaluate("document.querySelector('#locList .loc-item').innerText.replace(/\\s+/g, ' ')")
    fid = ids_rev[0]
    fday = pg.evaluate("""(id) => { const rows = SEOSAN_VERIFY.locRows(id); const o = {'월':0,'화':1,'수':2};
      rows.sort((a, b) => o[a.day] - o[b.day]); return rows.length ? rows[0].day : ''; }""", fid)
    chk('역순 목록에서도 "N. 업체 … ○요일 시작" 라벨은 그 건의 첫 설치요일 유지 (%s요일)' % fday,
        (fday + '요일 시작') in first_item_txt, first_item_txt[:120])
    shot(pg, 'local_admin-loc_rev.png')

    # ---------- 12) 역순 인쇄 ----------
    os.makedirs(SHOTS, exist_ok=True)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPrint(id)", target)
    pg.wait_for_timeout(100)
    rule = pg.evaluate("document.getElementById('printPageRule').textContent")
    bcls = pg.evaluate("document.body.className")
    pg.emulate_media(media='print')
    pg.wait_for_timeout(250)
    pr = pg.evaluate("""() => {
      const rows = Array.from(document.querySelectorAll('#locDetail tbody tr'));
      const prog = document.querySelector('#locProgress');
      const left = document.querySelector('.loc-left');
      const wrap = document.querySelector('#locDetail table');
      const rect = wrap ? wrap.getBoundingClientRect() : null;
      return {
        n: rows.length,
        first: rows.length ? rows[0].innerText.replace(/\\s+/g, ' ').trim() : '',
        last: rows.length ? rows[rows.length - 1].innerText.replace(/\\s+/g, ' ').trim() : '',
        progDisp: prog ? getComputedStyle(prog).display : 'none',
        leftDisp: left ? getComputedStyle(left).display : 'none',
        tableW: rect ? Math.round(rect.width) : 0, docW: document.documentElement.clientWidth,
        vis: document.querySelector('#locPanel') ? getComputedStyle(document.querySelector('#locPanel')).visibility : 'none'
      };
    }""")
    chk('역순 인쇄 — @page A4 세로 · body.print-loc · 인쇄 표도 역순(첫 행 수요일 %s)' % pr['first'][:30],
        '@page{size:A4 portrait;margin:8mm}' in rule and 'print-loc' in bcls
        and pr['vis'] == 'visible' and pr['n'] == len(norm_rows)
        and pr['first'].split(' ')[1] == '수' and pr['last'].split(' ')[1] == '월',
        (rule, bcls, pr['n'], pr['first'][:60], pr['last'][:60]))
    chk('인쇄에서 진행률 칸·왼쪽 목록 숨김 · 표 폭이 용지 안(문서 폭 %dpx 이하)' % pr['docW'],
        pr['progDisp'] == 'none' and pr['leftDisp'] == 'none' and pr['tableW'] <= pr['docW'], pr)
    pdf1 = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
    p1path = os.path.join(SHOTS, 'r170_loc_rev.pdf')
    open(p1path, 'wb').write(pdf1)
    try:
        import fitz
        d1 = fitz.open(p1path)
        np1 = d1.page_count
        sz1 = (round(d1[0].rect.width), round(d1[0].rect.height))
        pgt = [pg_i.get_text() for pg_i in d1]
        txt1 = ''.join(pgt)
        d1[0].get_pixmap(dpi=100).save(os.path.join(SHOTS, 'local_print_rev_p1.png'))
        d1.close()
    except Exception as e:
        np1, sz1, txt1, pgt = 0, (0, 0), str(e), []
    chk('역순 인쇄 PDF — A4 세로 %s · %d쪽 · 본문에 게시기간·게시동이 있음' % (sz1, np1),
        sz1 == (595, 842) and np1 >= 1 and ('/' in txt1 and '~' in txt1) and ('게시' in txt1 or '의료원' in txt1 or '석림' in txt1),
        (sz1, np1, txt1[:200]))
    chk('역순 인쇄 PDF 레이아웃 — 첫 장에 머리글과 표가 함께 시작(머리글만 있는 빈 첫 장 없음) · 다음 장에도 표 머리글 반복',
        np1 >= 1 and len(pgt) >= 1 and ('설치요일' in pgt[0]) and ('~' in pgt[0])
        and (np1 < 2 or ('설치요일' in pgt[1] and '~' in pgt[1])),
        [len(x) for x in pgt] + [x[:80] for x in pgt[:2]])
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(700)
    chk('인쇄 뒤 정리 — body.print-loc 해제 · @page 규칙 비움',
        'print-loc' not in pg.evaluate("document.body.className") and pg.evaluate("document.getElementById('printPageRule').textContent") == '')

    # 정순 복귀 + 정순 인쇄
    pg.evaluate("SEOSAN_VERIFY.locRev(false)")
    pg.wait_for_timeout(250)
    norm_rows2 = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.place + '|' + r.period)", target)
    chk('정순 복귀 — 상세 코스가 원래 순서(월→화→수)로 돌아옴',
        norm_rows2 == norm_rows and pg.evaluate("SEOSAN_VERIFY.locRev()") is False
        and pg.evaluate("document.querySelector('#locList .loc-item') ? true : false") is True)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPrint(id)", target)
    pg.wait_for_timeout(100)
    pg.emulate_media(media='print')
    pg.wait_for_timeout(250)
    f_norm = pg.evaluate("document.querySelector('#locDetail tbody tr').innerText.replace(/\\s+/g, ' ').trim()")
    chk('정순 인쇄 — 첫 행 월요일 (%s)' % f_norm[:30], f_norm.split(' ')[1] == '월', f_norm[:80])
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(700)

    # ---------- 13) 공문 예외 기간 ----------
    ex_res = pg.evaluate("""() => {
      const V = SEOSAN_VERIFY, st = V.state();
      const rec = { id: 'TEST-R170-OFF', company: '검증공문', text: '검증용 14일 공문', official: true,
        round: '2026-W50', start: '2026-12-21', end: '2027-01-03', days: 14, status: '게시중',
        delivered: false, qty: 2, awardedQty: 2,
        assignedPlaces: [{ pid: 'P01', qty: 1, slot: 'A1' }, { pid: 'P31', qty: 1, slot: 'A1' }] };
      st.apps.push(rec);
      const rows = V.locRows('TEST-R170-OFF').map(r => ({ day: r.day, period: r.period, explicit: r.explicitPeriod, start: r.start, end: r.end }));
      const idx = st.apps.findIndex(a => a.id === 'TEST-R170-OFF');
      if (idx >= 0) st.apps.splice(idx, 1);
      return rows;
    }""")
    chk('공문 예외 기간(가상 14일 공문) — 두 게시대 모두 명시 기간 12/21~01/03 그대로 · explicitPeriod true',
        len(ex_res) == 2 and all(r['period'] == '12/21~01/03' and r['explicit'] is True and r['start'] == '2026-12-21' and r['end'] == '2027-01-03' for r in ex_res),
        ex_res)
    ex7 = pg.evaluate("""() => { const V = SEOSAN_VERIFY;
      const off = V.locRows('G-2026-W50-01').filter(r => r.day === '화').map(r => ({ period: r.period, explicit: r.explicitPeriod }));
      return { off: off.slice(0, 2), days: V.locRows('G-2026-W50-01').filter(r => r.explicitPeriod).length }; }""")
    chk('1주(7일) 공문은 요일별 날짜 그대로(화요일 12/22~12/28) · 예외 flag 없음',
        ex7['days'] == 0 and ex7['off'] and all(x['period'] == '12/22~12/28' and x['explicit'] is False for x in ex7['off']), ex7)

    # 기본 주차 화면으로 복귀 후 스크린샷
    pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-21')")
    pg.wait_for_timeout(400)
    pg.evaluate("SEOSAN_VERIFY.locPick('G-2026-W50-01')")
    pg.wait_for_timeout(300)
    shot(pg, 'local_admin-loc_w50.png')

    chk('게시위치 동작 중 콘솔 오류 0', len(errs) == 0, errs[:4])

    nblock = len(blocked)
    kinds = sorted(set(x.split(' ')[0] for x in blocked))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (nblock, kinds))
    ctx.close()


_APP_SRC = [None]


def app_src():
    if _APP_SRC[0] is None:
        _APP_SRC[0] = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    return _APP_SRC[0]


def main():
    static_checks()
    v0 = None
    try:
        row = rest_state()
        STATE_ROW[0] = row
        V0[0] = row['version']
        H0[0] = state_hash(row['state'])
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % (v0 if v0 else row['version'],),
            v0 is None and row['version'] >= 190)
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
    if V0[0] is not None:
        try:
            row2 = rest_state()
            chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0],
                row2['version'] == V0[0] and state_hash(row2['state']) == H0[0],
                (row2['version'], V0[0], state_hash(row2['state'])[:12], H0[0][:12]))
        except Exception as e:
            chk('읽기 전용 회귀', False, e)
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r170 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
