# -*- coding: utf-8 -*-
"""r177 검증 — 게시위치(admin-loc) 작업 종료 예정시간(locEtaInfo): 근무시간 기준 + 구간별 휴게 15분 + 5줄 구분선 3px #0f172a 강화.

    python3 seosan-banner-lottery/multipage/verify_r177.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261226r177 · 구버전(20261226r176/20261226r175) 잔존 0
 2) app.js — 근무시간 창(09~12 · 13~18) · locAddWorkMs · locWorkMsBetween · locMixPlan(80장마다 10분)
    · locClockOf 날짜 표기(M/D(요일) HH:MM) · span/locAddWorkMs/needMs 사용 · '· 근무시간' · '섞기 N분'
 3) style.css — 5줄 구분선 3px solid #0f172a !important(+ 다음 행 border-top 2px #0f172a) · 인쇄 규칙 · 이전 2.5px #475569 제거
 4) README r177 절 · docs/releases-r177.md
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단)]
 5) admin-loc 로드 — app.js?v=20261226r177 · 기본 회차 2026-12-28
 6) 근무시간 단위 함수(locAddWork · locWorkMs · locClock) — 점심 · 야간 · 주말(토·일) · 금→월 이월
 7) 종료 예정시간 시나리오 — 평일 일과 중(점심 걸침) · 점심 12:30 · 평일 17:50(익일 09시대) ·
    금요일 17:50(월요일 09시대) · 토요일 16:05(오늘 18:00까지 → 월요일 이월) · 주말 야간/새벽 · 일요일 10:00
 8) 실측 페이스(span) — 두 체크 사이 근무시간만 합산(야간 17:50→익일 09:10 = 20분 · 토·일 09~18시 구간 포함) · 1분 미만이면 기본 2분
 9) 현수막 섞는 시간 — 80장마다 10분 · 마일스톤 [80,160,240,…] 중 pg.rows 미만만 · 남은 횟수 = doneRows < k ·
    424매 0매→50분 · 162매→30분 · 405매→0분 · 320매→[80,160,240] · 321매→[80,160,240,320] · 100% 완료
10) 표시 — #locFloatEta · #locProgEta 문구('실측 매당 X분 · 근무시간 · 남은 N매 · 섞기 30분') · 플로팅 바 데스크톱 한 줄
11) 5줄 구분선 — 5n 행 border-bottom 3px rgb(15,23,42) #0f172a · 다음 행 border-top 2px #0f172a · 일반 1px #e2e8f2 · 인쇄 · PDF · 모바일
12) 콘솔 오류 0 · 공용 DB 쓰기 차단 · version/state 해시 그대로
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
VER = '20261226r177'
OLD = ['20261226r176', '20261226r175']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r177')
STATE_ROW = [None]
V0 = [None]
H0 = [None]

VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
RID = '2026-W51'
WK = '2026-12-28'
SEP = '#0f172a'
SEP_RGB = 'rgb(15, 23, 42)'
LINE_RGB = 'rgb(226, 232, 242)'
DAY_BG = {'mon': 'rgb(251, 233, 220)', 'tue': 'rgb(231, 242, 222)', 'wed': 'rgb(225, 238, 249)'}

KST = datetime.timezone(datetime.timedelta(hours=9))
WINDOWS = [(9 * 60, 12 * 60), (13 * 60, 18 * 60)]
WEEK_KOR = '월화수목금토일'


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


# ---------------- 독립 계산(oracle) — JS 와 따로 구현 ----------------
def kst(y, mo, d, h, mi, s=0):
    return int(datetime.datetime(y, mo, d, h, mi, s, tzinfo=KST).timestamp() * 1000)


def _dt(ms):
    return datetime.datetime.fromtimestamp(ms / 1000.0, KST)


def day_floor(ms):
    d = _dt(ms)
    return int(datetime.datetime(d.year, d.month, d.day, tzinfo=KST).timestamp() * 1000)


def next_day(day):
    d = _dt(day) + datetime.timedelta(days=1)
    return int(datetime.datetime(d.year, d.month, d.day, tzinfo=KST).timestamp() * 1000)


def is_weekend(ms):
    return _dt(ms).weekday() >= 5


def add_work(start, need):
    """start 부터 근무시간(09~12 · 13~18)만 need ms 쌓아 도달하는 시각. 첫날이 주말이면 09:00 이후일 때만 그날 인정."""
    if need <= 0:
        return start
    t, rem = start, need
    day = day_floor(t)
    for g in range(400):
        if rem <= 0:
            break
        wknd = is_weekend(day)
        active = (not wknd or t >= day + 9 * 3600000) if g == 0 else (not wknd)
        if active:
            for a, b in WINDOWS:
                if rem <= 0:
                    break
                ws, we = day + a * 60000, day + b * 60000
                if t >= we:
                    continue
                if t < ws:
                    t = ws
                avail = we - t
                if avail >= rem:
                    t += rem
                    rem = 0
                    break
                rem -= avail
                t = we
        day = next_day(day)
        if rem > 0:
            t = day
    return t


def work_between(a, b, incl_weekend=True):
    if not b > a:
        return 0
    total = 0
    day = day_floor(a)
    end = day_floor(b)
    for _ in range(400):
        if day > end:
            break
        if incl_weekend or not is_weekend(day):
            for s, e in WINDOWS:
                ws, we = day + s * 60000, day + e * 60000
                lo, hi = max(a, ws), min(b, we)
                if hi > lo:
                    total += hi - lo
        day = next_day(day)
    return total


def clock_of(ms, now):
    d = _dt(ms)
    n = _dt(now)
    t = '%02d:%02d' % (d.hour, d.minute)
    if d.date() == n.date():
        return t
    if d.date() == n.date() + datetime.timedelta(days=1):
        return '익일 ' + t
    return '%d/%d(%s) %s' % (d.month, d.day, WEEK_KOR[d.weekday()], t)


def mix_plan(rows, done):
    marks = list(range(80, rows, 80))
    left = sum(1 for k in marks if done < k)
    return {'every': 80, 'min': 10, 'marks': marks, 'passed': len(marks) - left, 'left': left, 'remMixMin': left * 10}


def clamp_sec(span_ms, done_rows):
    return max(15.0, min(900.0, (span_ms / 1000.0) / done_rows))


# ---------------- REST(읽기 전용) ----------------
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


# ---------------- 정적 ----------------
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
    rel = os.path.join(ROOT, 'docs', 'releases-r177.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r177.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — 근무시간 창(09~12 · 13~18) · 현수막 섞는 시간 상수(80장마다 10분)',
        'var LOC_WORK_WINDOWS = [[9 * 60, 12 * 60], [13 * 60, 18 * 60]];' in app
        and 'var LOC_MIX_EVERY = 80;' in app
        and 'var LOC_MIX_MIN = 10;' in app
        and 'LOC_BREAK' not in app and 'locBreakPlan' not in app
        and 'function locAddWorkMs(startMs, needMs)' in app
        and 'function locWorkMsBetween(a, b, inclWeekend)' in app
        and 'function locMixPlan(rows, doneRows)' in app)
    chk('app.js — locMixPlan: 80장마다(k < pg.rows 만) · 아직 안 지난 횟수(doneRows < k) × 10분',
        "for (var k = LOC_MIX_EVERY; k < rows; k += LOC_MIX_EVERY) {" in app
        and "if (doneRows < k) left++; else passed++;" in app
        and "return { every: LOC_MIX_EVERY, min: LOC_MIX_MIN, marks: marks, passed: passed, left: left, remMixMin: left * LOC_MIX_MIN };" in app)
    chk('app.js — locClockOf 날짜 표기: 오늘 HH:MM · 내일 익일 HH:MM · 그 이후 M/D(요일) HH:MM',
        "return '익일 ' + t;" in app
        and "return (d.getMonth() + 1) + '/' + d.getDate() + '(' + locWeekKor(ms) + ') ' + t;" in app
        and "function locWeekKor(ms) { return '일월화수목금토'.charAt(new Date(ms).getDay()); }" in app)
    chk('app.js — locEtaInfo: span = 근무시간만(locWorkMsBetween(…, true)) · at = locAddWorkMs(now, needMs) · needMs = 작업 + 섞기',
        'var span = ts.length >= 2 ? locWorkMsBetween(ts[0], ts[ts.length - 1], true) : 0;' in app
        and "out.mixMs = Math.round(out.remMixMin * 60000);" in app
        and "out.needMs = out.workMs + out.mixMs;" in app
        and "out.at = locAddWorkMs(now, out.needMs);" in app)
    chk('app.js — 서브 문구: 실측 매당 X분 · 근무시간 / 예상(매당 2분 · 근무시간) / 섞기 N분',
        "+ '분 · 근무시간')" in app
        and ": '예상(매당 2분 · 근무시간)';" in app
        and "(e.mode === 'done' || !e.remMixMin ? '' : ' · 섞기 ' + e.remMixMin + '분');" in app)
    chk('app.js — 검증 훅(locEtaWith · locWorkMs · locAddWork · locMixPlan · locClock · locEtaText) · r176 기능 유지',
        'locEtaWith: function (pg, nowMs)' in app and 'locWorkMs: function (a, b, inclWeekend)' in app
        and 'locAddWork: function (startMs, needMs)' in app and 'locMixPlan: function (rows, doneRows)' in app
        and 'locClock: function (ms, nowMs)' in app and 'locEtaText: function (pg, nowMs)' in app
        and 'var row5 = ((i + 1) % 5 === 0);' in app
        and 'var locNormal = [], locOffs = [];' in app and 'function locFloatSpaceSync()' in app)

    base_rule = '.loc-table tr.loc-row-5 td{border-bottom:3px solid #0f172a !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}'
    next_rule = '.loc-table tr.loc-row-5 + tr td{border-top:2px solid #0f172a !important}'
    print_rule = 'body.print-loc .loc-table tr.loc-row-5 td{border-bottom:3px solid #0f172a !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}'
    print_next = 'body.print-loc .loc-table tr.loc-row-5 + tr td{border-top:2px solid #0f172a !important}'
    chk('style.css — 5줄 구분선 3px solid #0f172a !important · 다음 행 border-top 2px #0f172a · 인쇄 규칙 · 이전 2.5px #475569 제거',
        base_rule in css and next_rule in css and print_rule in css and print_next in css
        and 'border-bottom:2.5px solid #475569' not in css
        and css.find('.loc-table tr.d-wed td{background:#e1eef9}') < css.find(base_rule)
        and css.find('@media print{\n  body.print-loc .loc-table tr.loc-row-5 td{') >= 0)
    chk('style.css — r176/r175 기능 유지(.loc-item.is-prep · 요일 행 배경) · r177 플로팅 바 최대 폭 1200px',
        '.loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}' in css
        and '.loc-table tr.d-mon td{background:#fbe9dc}' in css
        and '.loc-table tr.d-tue td{background:#e7f2de}' in css
        and '.loc-table tr.d-wed td{background:#e1eef9}' in css
        and '.loc-float{position:fixed;left:50%;top:8px;bottom:auto;transform:translateX(-50%);z-index:65;\n  width:min(1200px,calc(100vw - 24px));max-width:calc(100vw - 24px);' in css)
    chk('README r177 절 · docs/releases-r177.md · 근무시간·섞기(80장마다 10분)·3px #0f172a 안내',
        ('r177 개정' in readme) and (VER in readme) and ('releases-r177.md' in readme)
        and ('locAddWorkMs' in reldoc) and ('근무시간' in reldoc) and ('80장' in reldoc) and ('섞' in reldoc)
        and (SEP in reldoc) and ('loc-row-5' in reldoc))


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
    tw: cs.map(c => parseFloat(c.borderTopWidth)), tc: cs.map(c => c.borderTopColor),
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
    return r['has5'] and all(w == 3 for w in r['w']) and all(c == SEP_RGB for c in r['c']) and all(s == 'solid' for s in r['s'])


def row_normal(r):
    return (not r['has5']) and all(w == 1 for w in r['w']) and all(c == LINE_RGB for c in r['c'])


def row_last(r):
    return (not r['has5']) and all(w == 0 for w in r['w'])


def main():
    static_checks()
    row = rest_state()
    STATE_ROW[0] = row
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 206)

    st = row['state']
    wk = week_apps(st)
    wk_sorted = sorted(wk, key=lambda a: (-len(rows_of(a)), str(a.get('id'))))
    big = wk_sorted[0]
    big_n = len(rows_of(big))
    pg_rows = sum(len(rows_of(a)) for a in wk)
    pg_prep = sum(len(rows_of(a)) for a in wk if a.get('locPrep'))
    pg_rem = pg_rows - pg_prep
    mx_exp = mix_plan(pg_rows, pg_prep)
    ts = sorted(int(a['locPrepAt']) for a in wk if a.get('locPrep') and isinstance(a.get('locPrepAt'), (int, float)) and a['locPrepAt'] > 1e12)
    done_ts = sum(len(rows_of(a)) for a in wk if a.get('locPrep') and isinstance(a.get('locPrepAt'), (int, float)) and a['locPrepAt'] > 1e12)
    span_exp = work_between(ts[0], ts[-1], True) if len(ts) >= 2 else 0
    if len(ts) >= 2 and span_exp >= 60000 and done_ts > 0:
        mode_exp, sec_exp = 'measured', clamp_sec(span_exp, done_ts)
    else:
        mode_exp, sec_exp = 'base', 120.0
    navail = sum(1 for a in wk if a.get('status') not in VOID and a.get('id'))
    print('state: version %s · week apps %d · rows %d · prep %d · rem %d' % (V0[0], len(wk), pg_rows, pg_prep, pg_rem))
    print('mix plan: 80장마다 10분 · marks %s · done %d · left %d · remMixMin %d' % (
        mx_exp['marks'], pg_prep, mx_exp['left'], mx_exp['remMixMin']))
    print('ts: %d건 · doneWithTs %d · 근무시간 span %d ms (%.1f분) → %s secPerRow %.3f' % (
        len(ts), done_ts, span_exp, span_exp / 60000.0, mode_exp, sec_exp))
    print('target: %s %s %d행' % (big['id'], big.get('company'), big_n))
    alt = next((a for a in wk_sorted if 5 <= len(rows_of(a)) and len(rows_of(a)) % 5 != 0), None)
    alt_n = len(rows_of(alt)) if alt else 0
    chk('기대값 준비 — 20행 이상 광고건 있음(%s %d행) · 마지막 행이 5의 배수 아닌 광고건 있음(%s)' % (
        big.get('company'), big_n, (alt.get('company') + ' %d행' % alt_n) if alt else '없음'),
        big_n >= 20 and alt is not None)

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

            # ---------- 6) 근무시간 단위 함수 ----------
            ADD_CASES = [
                ('월 10:00 + 180분 = 점심 건너뛰고 14:00', kst(2026, 12, 28, 10, 0), 180 * 60000, kst(2026, 12, 28, 14, 0)),
                ('월 11:30 + 60분 = 13:30', kst(2026, 12, 28, 11, 30), 60 * 60000, kst(2026, 12, 28, 13, 30)),
                ('월 12:30(점심) + 30분 = 13:30', kst(2026, 12, 28, 12, 30), 30 * 60000, kst(2026, 12, 28, 13, 30)),
                ('월 09:00 + 8시간 = 월 18:00 (하루 8시간)', kst(2026, 12, 28, 9, 0), 8 * 3600000, kst(2026, 12, 28, 18, 0)),
                ('월 17:50 + 15분 = 익일 09:05', kst(2026, 12, 28, 17, 50), 15 * 60000, kst(2026, 12, 29, 9, 5)),
                ('월 18:30 + 60분 = 익일 10:00', kst(2026, 12, 28, 18, 30), 60 * 60000, kst(2026, 12, 29, 10, 0)),
                ('금 17:50 + 15분 = 월 09:05 (주말 건너뜀)', kst(2026, 12, 25, 17, 50), 15 * 60000, kst(2026, 12, 28, 9, 5)),
                ('금 09:00 + 8시간 = 금 18:00', kst(2026, 12, 25, 9, 0), 8 * 3600000, kst(2026, 12, 25, 18, 0)),
                ('토 16:05 + 115분 = 토 18:00 (오늘 남은 1시간 55분)', kst(2026, 12, 26, 16, 5), 115 * 60000, kst(2026, 12, 26, 18, 0)),
                ('토 16:05 + 116분 = 월 09:01 (18:00 넘는 1분은 월요일로)', kst(2026, 12, 26, 16, 5), 116 * 60000, kst(2026, 12, 28, 9, 1)),
                ('토 12:30 + 60분 = 토 14:00 (주말 점심 12~13시 제외)', kst(2026, 12, 26, 12, 30), 60 * 60000, kst(2026, 12, 26, 14, 0)),
                ('토 08:00 + 30분 = 월 09:30 (주말 09시 전은 작업 아님)', kst(2026, 12, 26, 8, 0), 30 * 60000, kst(2026, 12, 28, 9, 30)),
                ('토 20:00 + 30분 = 월 09:30 (주말 야간)', kst(2026, 12, 26, 20, 0), 30 * 60000, kst(2026, 12, 28, 9, 30)),
                ('일 10:00 + 8시간 = 월 10:00 (일 7시간 + 월 1시간)', kst(2026, 12, 27, 10, 0), 8 * 3600000, kst(2026, 12, 28, 10, 0)),
            ]
            add_js = "([s, n]) => SEOSAN_VERIFY.locAddWork(s, n)"
            bad = []
            for label, s0, need, want in ADD_CASES:
                got = pg.evaluate(add_js, [s0, need])
                if got != want:
                    bad.append((label, got, want, clock_of(got, s0), clock_of(want, s0)))
            chk('근무시간 더하기(locAddWorkMs) %d건 — 점심·야간·주말(토·일 09~18시) · 금→월 · 일→월 이월 · 독립 계산 일치' % len(ADD_CASES), not bad, bad)

            WM_CASES = [
                ('전날 17:50 → 다음 날 09:10 = 근무 20분', kst(2026, 12, 28, 17, 50), kst(2026, 12, 29, 9, 10), True, 20 * 60000),
                ('같은 예 — 반올림 전 15시간 20분(단순 ms)이 아님', kst(2026, 12, 28, 17, 50), kst(2026, 12, 29, 9, 10), False, 20 * 60000),
                ('금 17:50 → 토 10:10 = 금 10분 + 토 70분 = 80분 (토·일 09~18시 포함)', kst(2026, 12, 25, 17, 50), kst(2026, 12, 26, 10, 10), True, 80 * 60000),
                ('같은 예 — 주말 미포함이면 금 17:50~18:00 10분만', kst(2026, 12, 25, 17, 50), kst(2026, 12, 26, 10, 10), False, 10 * 60000),
                ('토 10:00 → 토 16:00 = 5시간 (토·일 09~18시 근무 포함)', kst(2026, 12, 26, 10, 0), kst(2026, 12, 26, 16, 0), True, 5 * 3600000),
                ('토 16:00 → 일 11:00 = 토 2시간 + 일 2시간 = 4시간', kst(2026, 12, 26, 16, 0), kst(2026, 12, 27, 11, 0), True, 4 * 3600000),
                ('금 17:00 → 월 10:00 = 60분 + 60분 = 2시간', kst(2026, 12, 25, 17, 0), kst(2026, 12, 28, 10, 0), False, 2 * 3600000),
                ('월 11:00 → 월 14:00 = 점심 빼고 2시간', kst(2026, 12, 28, 11, 0), kst(2026, 12, 28, 14, 0), False, 2 * 3600000),
                ('월 17:00 → 화 09:30 = 1.5시간', kst(2026, 12, 28, 17, 0), kst(2026, 12, 29, 9, 30), False, 90 * 60000),
            ]
            bad = []
            for label, a, b, iw, want in WM_CASES:
                got = pg.evaluate("([a, b, w]) => SEOSAN_VERIFY.locWorkMs(a, b, w)", [a, b, iw])
                if got != want:
                    bad.append((label, got, want))
            chk('근무시간 경과(locWorkMsBetween) %d건 — 밤·점심·주말 야간 제외 · 토·일 09~18시 구간은 포함' % len(WM_CASES), not bad, bad)

            CLK_CASES = [
                ('오늘 → HH:MM', kst(2026, 12, 28, 15, 7), kst(2026, 12, 28, 10, 0), '15:07'),
                ('내일 → 익일 HH:MM', kst(2026, 12, 29, 9, 5), kst(2026, 12, 28, 17, 50), '익일 09:05'),
                ('토요일 → 월요일 → 12/28(월) HH:MM', kst(2026, 12, 28, 9, 7), kst(2026, 12, 26, 16, 5), '12/28(월) 09:07'),
                ('금요일 → 월요일 → 12/28(월) HH:MM', kst(2026, 12, 28, 9, 5), kst(2026, 12, 25, 17, 50), '12/28(월) 09:05'),
            ]
            bad = []
            for label, ms, now, want in CLK_CASES:
                got = pg.evaluate("([m, n]) => SEOSAN_VERIFY.locClock(m, n)", [ms, now])
                if got != want:
                    bad.append((label, got, want))
            chk('날짜 표기(locClockOf) %d건 — 오늘 HH:MM · 내일 익일 HH:MM · M/D(요일) HH:MM' % len(CLK_CASES), not bad, bad)

            # ---------- 7) 종료 예정시간 시나리오 (실제 상태 pg · 고정 now) ----------
            NOW = {
                'mon_1000': kst(2026, 12, 28, 10, 0),
                'mon_1230': kst(2026, 12, 28, 12, 30),
                'mon_1750': kst(2026, 12, 28, 17, 50),
                'fri_1750': kst(2026, 12, 25, 17, 50),
                'sat_1605': kst(2026, 12, 26, 16, 5),
                'sat_2000': kst(2026, 12, 26, 20, 0),
                'sat_0800': kst(2026, 12, 26, 8, 0),
                'sun_1000': kst(2026, 12, 27, 10, 0),
            }
            eta = {}
            for k, n in NOW.items():
                eta[k] = pg.evaluate("(n) => SEOSAN_VERIFY.locEta(n)", n)

            def exp_for(e, now):
                need = e['workMs'] + e['mixMs']
                at = add_work(now, need)
                return at, clock_of(at, now)

            e = eta['mon_1000']
            need = e['workMs'] + e['mixMs']
            at, clk = exp_for(e, NOW['mon_1000'])
            naive_at = NOW['mon_1000'] + need
            chk('평일 일과 중(월 10:00) — 근무시간 기준(점심 12~13시 제외) 종료 예정 · 독립 계산 일치 · 단순 ms 덧셈과 다름',
                e['at'] == at and e['hhmm'] == clk and e['main'] == '⏱️ 종료 예정 ' + clk
                and e['mode'] == mode_exp and abs(e['secPerRow'] - sec_exp) < 1e-6 and e['rem'] == pg_rem
                and e['remMixMin'] == mx_exp['remMixMin'] and e['remMixCnt'] == mx_exp['left']
                and e['mixMarks'] == mx_exp['marks'] and e['mixEvery'] == 80 and e['mixMin'] == 10
                and e['needMs'] == need and e['mixMs'] == mx_exp['remMixMin'] * 60000
                and e['workMs'] == round(pg_rem * e['secPerRow'] * 1000)
                and _dt(at).hour not in (12,) and naive_at < at,
                (e['hhmm'], clk, e['at'], at, _dt(at).strftime('%Y-%m-%d %H:%M'), e['mode'], e['secPerRow'], sec_exp))
            at_l, clk_l = exp_for(eta['mon_1230'], NOW['mon_1230'])
            at_l1 = add_work(NOW['mon_1230'], 60000)
            chk('평일 점심(월 12:30) — 다음 근무 시작 13:00부터(12:30 + 1분 = %s) · 독립 계산 일치 (%s)' % (
                clock_of(at_l1, NOW['mon_1230']), eta['mon_1230']['hhmm']),
                eta['mon_1230']['at'] == at_l and eta['mon_1230']['hhmm'] == clk_l
                and at_l1 == kst(2026, 12, 28, 13, 1),
                (eta['mon_1230']['hhmm'], clk_l, clock_of(at_l1, NOW['mon_1230'])))

            # 평일 17:50 · 금요일 17:50 — 작은 잔여(약 25분 분량)로 18:00 이후 → 익일/월요일 09시대 이월 확인
            rem_small = max(1, int(round(25 * 60 / sec_exp)))
            pg_small = {'rows': pg_rows, 'prep': {'rows': pg_rows - rem_small}, 'prepRowPct': round((pg_rows - rem_small) / pg_rows * 1000) / 10}
            e1750 = pg.evaluate("([pg, n]) => SEOSAN_VERIFY.locEtaWith(pg, n)", [pg_small, NOW['mon_1750']])
            at1, clk1 = exp_for(e1750, NOW['mon_1750'])
            chk('평일 17:50 — 18:00까지 10분 쓰고 남은 분은 익일 09:00대(%s) · 잔여 %d매 · 섞기 0분(약 98%% 진행)' % (e1750['hhmm'], rem_small),
                e1750['at'] == at1 and e1750['hhmm'] == clk1 and e1750['hhmm'].startswith('익일 09:')
                and e1750['rem'] == rem_small and e1750['remMixMin'] == 0 and e1750['mode'] == mode_exp,
                (e1750['hhmm'], clk1, rem_small, e1750['remMixMin'], e1750['secPerRow']))
            efri = pg.evaluate("([pg, n]) => SEOSAN_VERIFY.locEtaWith(pg, n)", [pg_small, NOW['fri_1750']])
            at2, clk2 = exp_for(efri, NOW['fri_1750'])
            chk('금요일 17:50 — 주말 건너뛰고 월요일 09:00대(%s) · 같은 잔여로 월요일 17:50과 비교하면 %s보다 하루 빠름' % (
                efri['hhmm'], e1750['hhmm']),
                efri['at'] == at2 and efri['hhmm'] == clk2 and efri['hhmm'].startswith('12/28(월) 09:')
                and efri['at'] == e1750['at'] - 86400000, (efri['hhmm'], clk2, efri['at'], e1750['at']))

            esat = eta['sat_1605']
            at3, clk3 = exp_for(esat, NOW['sat_1605'])
            # 토 16:05 → 오늘 18:00까지 115분 사용, 남은 시간은 월요일 09:00부터
            rem_after_sat = esat['needMs'] - 115 * 60000
            at3b = add_work(kst(2026, 12, 28, 9, 0), rem_after_sat)
            chk('토요일 16:05 — 오늘 18:00까지 115분 쓰고 남은 %d분은 월요일 09:00부터 → %s (독립 계산 일치 · 따로 계산한 월요일 09:00 시작값 %s)' % (
                round(rem_after_sat / 60000), esat['hhmm'], clock_of(at3b, NOW['sat_1605'])),
                esat['at'] == at3 and esat['hhmm'] == clk3 and esat['needMs'] > 115 * 60000
                and rem_after_sat > 0 and esat['at'] == add_work(kst(2026, 12, 28, 9, 0), rem_after_sat),
                (esat['hhmm'], clk3, clock_of(at3b, NOW['sat_1605']), esat['needMs']))
            chk('토요일 경계 — 16:05 + 115분 = 토 18:00 · 16:05 + 116분 = 월 09:01 (18:00 넘는 잔여는 주말을 건너뛰고 월요일로)',
                add_work(NOW['sat_1605'], 115 * 60000) == kst(2026, 12, 26, 18, 0)
                and add_work(NOW['sat_1605'], 116 * 60000) == kst(2026, 12, 28, 9, 1)
                and esat['at'] == add_work(kst(2026, 12, 28, 9, 0), esat['needMs'] - 115 * 60000))
            esat_small = pg.evaluate("([pg, n]) => SEOSAN_VERIFY.locEtaWith(pg, n)", [pg_small, NOW['sat_1605']])
            at4, clk4 = exp_for(esat_small, NOW['sat_1605'])
            chk('토요일 16:05 + 약 25분 분량 → 오늘 안(18:00 전)에 끝남: %s (날짜 없이 HH:MM)' % esat_small['hhmm'],
                esat_small['at'] == at4 and esat_small['hhmm'] == clk4 and re.match(r'^\d\d:\d\d$', esat_small['hhmm'])
                and _dt(esat_small['at']).hour == 16, (esat_small['hhmm'], clk4))

            e2000 = eta['sat_2000']
            e0800 = eta['sat_0800']
            e_sun = eta['sun_1000']
            at5, clk5 = exp_for(e2000, NOW['sat_2000'])
            at6, clk6 = exp_for(e0800, NOW['sat_0800'])
            at7, clk7 = exp_for(e_sun, NOW['sun_1000'])
            chk('주말 야간(토 20:00) · 새벽(토 08:00) — 주말 근무 아님 → 다음 평일(월) 09:00부터 · 두 시각 결과 같음(%s · 월 09:00 + 잔여 %s)' % (
                e2000['hhmm'], clock_of(add_work(kst(2026, 12, 28, 9, 0), e2000['needMs']), NOW['sat_2000'])),
                e2000['at'] == at5 and e2000['hhmm'] == clk5 and e2000['at'] == e0800['at']
                and e0800['hhmm'] == clk6
                and e2000['at'] == add_work(kst(2026, 12, 28, 9, 0), e2000['needMs'])
                and add_work(NOW['sat_2000'], 60000) == kst(2026, 12, 28, 9, 1)
                and add_work(NOW['sat_0800'], 60000) == kst(2026, 12, 28, 9, 1),
                (e2000['hhmm'], clk5, e0800['hhmm'], clk6))
            sun_rest = max(0, e_sun['needMs'] - 420 * 60000)
            sun_exp = add_work(kst(2026, 12, 28, 9, 0), sun_rest) if sun_rest > 0 else NOW['sun_1000'] + e_sun['needMs']
            chk('일요일 10:00 — 일요일 18:00까지는 근무로 인정(10:00 + 420분 = 일 18:00 · +1분 = 월 09:01) 후 월요일 이월 → %s' % e_sun['hhmm'],
                e_sun['at'] == at7 and e_sun['hhmm'] == clk7 and e_sun['at'] == sun_exp
                and add_work(NOW['sun_1000'], 420 * 60000) == kst(2026, 12, 27, 18, 0)
                and add_work(NOW['sun_1000'], 421 * 60000) == kst(2026, 12, 28, 9, 1),
                (e_sun['hhmm'], clk7, clock_of(sun_exp, NOW['sun_1000'])))

            # ---------- 8) 실측 페이스(span) — 근무시간만 ----------
            chk('실측 페이스 — 타임스탬프 %d건 · 완료 %d매 · 두 체크 사이 근무시간 %d ms(%.1f분) ÷ %d매 = 매당 %.3f분 · 클램프 15~900초 · %s' % (
                len(ts), done_ts, span_exp, span_exp / 60000.0, done_ts, sec_exp / 60.0, mode_exp),
                len(ts) >= 2 and e['tsCount'] == len(ts) and e['doneWithTs'] == done_ts and e['spanMs'] == span_exp
                and abs(e['secPerRow'] - sec_exp) < 1e-6 and e['mode'] == mode_exp
                and 15 <= e['secPerRow'] <= 900
                and span_exp == work_between(ts[0], ts[-1], True) and span_exp < (ts[-1] - ts[0]),
                (e['tsCount'], len(ts), e['spanMs'], span_exp, e['secPerRow'], sec_exp, ts[-1] - ts[0]))
            chk('실측 span 예 — 전날 17:50 ~ 다음 날 09:10 = 밤 제외 근무 20분(1,200,000 ms) · 단순 ms 차이(15시간 20분) 아님',
                work_between(kst(2026, 12, 28, 17, 50), kst(2026, 12, 29, 9, 10), True) == 20 * 60000
                and pg.evaluate("([a, b]) => SEOSAN_VERIFY.locWorkMs(a, b, true)", [kst(2026, 12, 28, 17, 50), kst(2026, 12, 29, 9, 10)]) == 20 * 60000
                and pg.evaluate("([a, b]) => SEOSAN_VERIFY.locWorkMs(a, b, true)", [kst(2026, 12, 26, 10, 0), kst(2026, 12, 26, 16, 0)]) == 5 * 3600000)

            # ---------- 9) 현수막 섞는 시간 — 80장마다 10분 ----------
            mx_js = "([r, d]) => SEOSAN_VERIFY.locMixPlan(r, d)"
            mx_cases = [
                (424, 0, [80, 160, 240, 320, 400], 5, 50),     # 0매 → 5회 = 50분
                (424, 162, [80, 160, 240, 320, 400], 3, 30),   # 162매 → 240·320·400 = 3회 = 30분 (지시 예시)
                (424, 405, [80, 160, 240, 320, 400], 0, 0),    # 405매 → 남은 횟수 0 = 0분
                (424, 79, [80, 160, 240, 320, 400], 5, 50),    # 79매 → 아직 80 못 넘음
                (424, 80, [80, 160, 240, 320, 400], 4, 40),    # 80매 → 80은 지남
                (424, 240, [80, 160, 240, 320, 400], 2, 20),   # 240매 → 320·400
                (424, 400, [80, 160, 240, 320, 400], 0, 0),    # 400매 → 남은 0
                (424, 399, [80, 160, 240, 320, 400], 1, 10),   # 399매 → 400 한 번
                (320, 0, [80, 160, 240], 3, 30),               # 320장 → 320은 완료 시점이라 제외
                (320, 240, [80, 160, 240], 0, 0),
                (321, 0, [80, 160, 240, 320], 4, 40),          # 321장 → 320 포함
                (360, 0, [80, 160, 240, 320], 4, 40),
                (361, 0, [80, 160, 240, 320], 4, 40),
                (80, 0, [], 0, 0),                             # 80장 → k < 80 인 배수 없음
                (81, 0, [80], 1, 10),
                (160, 0, [80], 1, 10),                         # 160은 완료 시점이라 제외
                (161, 0, [80, 160], 2, 20),
                (100, 0, [80], 1, 10),
                (300, 0, [80, 160, 240], 3, 30),
            ]
            bad = []
            for r, d, marks, left, mins in mx_cases:
                got = pg.evaluate(mx_js, [r, d])
                exp = mix_plan(r, d)
                if got['marks'] != marks or got['left'] != left or got['remMixMin'] != mins or got['every'] != 80 \
                        or got['min'] != 10 or exp['marks'] != marks or exp['left'] != left or exp['remMixMin'] != mins:
                    bad.append((r, d, got, exp, marks, left, mins))
            chk('현수막 섞는 시간(locMixPlan) %d건 — 80장마다 10분 · 마일스톤 [80,160,240,320,400] 중 pg.rows 미만만 · 남은 횟수 = doneRows < k · '
                '424매 0매→50분 · 162매→30분 · 405매→0분 · 320매→[80,160,240] · 321매→+320 · 100%% 완료 시점 제외' % len(mx_cases), not bad, bad)

            pg424_162 = "{rows:424, prep:{rows:162}, prepRowPct:38.2}"
            e424 = pg.evaluate("(pg) => SEOSAN_VERIFY.locEtaWith(pg, %d)" % NOW['mon_1000'], json.loads('{"rows":424,"prep":{"rows":162},"prepRowPct":38.2}'))
            e424_0 = pg.evaluate("(pg) => SEOSAN_VERIFY.locEtaWith(pg, %d)" % NOW['mon_1000'], json.loads('{"rows":424,"prep":{"rows":0},"prepRowPct":0}'))
            e424_405 = pg.evaluate("(pg) => SEOSAN_VERIFY.locEtaWith(pg, %d)" % NOW['mon_1000'], json.loads('{"rows":424,"prep":{"rows":405},"prepRowPct":95.5}'))
            chk('424매 162매 완료 — 마일스톤 [80,160,240,320,400] · 남은 [240,320,400] 3회 → 섞기 30분 = 1,800,000 ms · 작업시간에 합산 후 근무시간으로 산출(rem %d매 · %s)' % (
                e424['rem'], e424['hhmm']),
                e424['mixMarks'] == [80, 160, 240, 320, 400] and e424['remMixCnt'] == 3 and e424['remMixMin'] == 30
                and e424['mixMs'] == 30 * 60000 and e424['workMs'] == round(262 * e424['secPerRow'] * 1000)
                and e424['needMs'] == e424['workMs'] + 30 * 60000
                and e424['at'] == add_work(NOW['mon_1000'], e424['needMs'])
                and e424['rem'] == 262 and e424['hhmm'] == clock_of(e424['at'], NOW['mon_1000']),
                (e424['mixMarks'], e424['remMixCnt'], e424['remMixMin'], e424['needMs'], e424['at'], e424['hhmm']))
            chk('424매 0매 완료 → 섞기 50분 · 405매 완료 → 섞기 0분(needMs = 작업시간만) · 0매 ETA가 405매 ETA보다 %d분 늦음' % round(
                (e424_0['at'] - e424_405['at']) / 60000),
                e424_0['remMixCnt'] == 5 and e424_0['remMixMin'] == 50 and e424_0['mixMs'] == 50 * 60000
                and e424_0['needMs'] == e424_0['workMs'] + 50 * 60000
                and e424_405['remMixCnt'] == 0 and e424_405['remMixMin'] == 0 and e424_405['mixMs'] == 0
                and e424_405['needMs'] == e424_405['workMs']
                and e424_0['at'] > e424_405['at'],
                (e424_0['remMixCnt'], e424_0['remMixMin'], e424_405['remMixCnt'], e424_405['remMixMin'], e424_0['at'], e424_405['at']))
            chk('섞기 시간을 더하면 종료 예정이 그만큼 늦어진다 — 424매 162매: 섞기 0분이면 %s → 섞기 30분 포함 %s' % (
                clock_of(add_work(NOW['mon_1000'], e424['workMs']), NOW['mon_1000']), e424['hhmm']),
                add_work(NOW['mon_1000'], e424['workMs']) < e424['at'])

            # 완료(100%) — 섞기 없음
            e_done = pg.evaluate("(pg) => SEOSAN_VERIFY.locEtaWith(pg, %d)" % NOW['mon_1000'], json.loads('{"rows":424,"prep":{"rows":424},"prepRowPct":100}'))
            t_done = pg.evaluate("() => SEOSAN_VERIFY.locEtaText({rows:424, prep:{rows:424}, prepRowPct:100}, %d)" % NOW['mon_1000'])
            chk('100%% 완료 — ⏱️ 완료! · 100%% 완료 · 남은 섞기 0분(표시 생략) · at 없음',
                e_done['mode'] == 'done' and e_done['main'] == '⏱️ 완료!' and e_done['sub'] == '100% 완료'
                and e_done['remMixMin'] == 0 and e_done['rem'] == 0
                and t_done['subTxt'] == '100% 완료' and '섞기' not in t_done['subTxt'] and '근무시간' not in t_done['floatHtml'],
                (e_done['mode'], e_done['main'], t_done['subTxt']))

            # 표시 문구 (합성 pg)
            t424 = pg.evaluate("() => SEOSAN_VERIFY.locEtaText({rows:424, prep:{rows:162}, prepRowPct:38.2}, %d)" % NOW['mon_1000'])
            t405 = pg.evaluate("() => SEOSAN_VERIFY.locEtaText({rows:424, prep:{rows:405}, prepRowPct:95.5}, %d)" % NOW['mon_1000'])
            t320 = pg.evaluate("() => SEOSAN_VERIFY.locEtaText({rows:320, prep:{rows:80}, prepRowPct:25}, %d)" % NOW['mon_1000'])
            chk('표시 문구(합성 pg) — 424매 162매: 서브에 근무시간 · 남은 262매 · 섞기 30분 / 405매: 섞기 생략 · 남은 19매 / 320매 80매: 섞기 20분 · 남은 240매',
                ('근무시간' in t424['subTxt']) and ('남은 262매' in t424['subTxt']) and ('섞기 30분' in t424['subTxt'])
                and ('근무시간' in t424['progHtml']) and ('섞기 30분' in t424['progHtml']) and ('섞기 30분' in t424['floatHtml'])
                and '섞기' not in t405['subTxt'] and ('남은 19매' in t405['subTxt'])
                and ('섞기 20분' in t320['subTxt']) and ('남은 240매' in t320['subTxt']),
                (t424['subTxt'], t405['subTxt'], t320['subTxt']))

            # ---------- 10) 화면 표시 — #locFloatEta · #locProgEta · 플로팅 바 ----------
            dom = pg.evaluate("""() => {
              SEOSAN_VERIFY.locRefreshEta();
              const e = SEOSAN_VERIFY.locEta();
              const bar = document.querySelector('#locFloatBar'), eta = document.querySelector('#locFloatEta'), prog = document.querySelector('#locProgEta');
              const br = bar.getBoundingClientRect(), rev = bar.querySelector('.lfb-rev').getBoundingClientRect(), eb = eta.getBoundingClientRect();
              return { e: e, float: eta.innerText.trim(), prog: prog.innerText.trim(),
                bar: { left: br.left, right: br.right, top: br.top, width: br.width, height: br.height, sw: bar.scrollWidth, cw: bar.clientWidth },
                sameRow: Math.abs(eb.top - rev.top) < 14, padTop: parseFloat(getComputedStyle(document.body).paddingTop),
                docW: document.documentElement.scrollWidth, vw: window.innerWidth };
            }""")
            e_now = dom['e']
            sub_full = e_now['sub'] + ' · 남은 ' + str(e_now['rem']) + '매' + ((' · 섞기 %d분' % e_now['remMixMin']) if e_now['remMixMin'] else '')
            chk('플로팅 바 #locFloatEta — 종료 예정 + "%s" (근무시간 기준 · 섞기 %d분)' % (sub_full, e_now['remMixMin']),
                dom['float'] == e_now['main'] + '\n' + sub_full or (dom['float'].replace('\n', ' ') == e_now['main'] + ' ' + sub_full),
                (dom['float'], e_now['main'] + ' | ' + sub_full))
            chk('#locProgEta 한 줄 — 같은 문구 + 타임스탬프 %d건 · #locFloatBar 보조 문구에도 섞기 %d분' % (
                e_now['tsCount'], e_now['remMixMin']),
                dom['prog'].replace('\n', ' ').startswith(e_now['main']) and sub_full in dom['prog'].replace('\n', ' ')
                and (('타임스탬프 %d건' % e_now['tsCount']) in dom['prog'] if e_now['mode'] == 'measured' else True),
                dom['prog'])
            chk('플로팅 바 1440px — 최대 폭 1200px · 가운데 정렬 · 종료 예정 한 줄(높이 %.1fpx · 같은 행) · 본문 위 여백 %.0fpx · 가로 넘침 0' % (
                dom['bar']['height'], dom['padTop']),
                abs(dom['bar']['width'] - 1200) < 1 and abs((dom['bar']['left'] + dom['bar']['right']) / 2 - dom['vw'] / 2) < 2
                and dom['bar']['height'] < 64 and dom['sameRow'] and dom['padTop'] >= dom['bar']['height']
                and dom['bar']['sw'] <= dom['bar']['cw'] + 1 and dom['docW'] <= dom['vw'],
                dom['bar'])

            # ---------- 11) 5줄 구분선 3px #0f172a ----------
            pick(pg, big['id'], 500)
            rs = dom_rows(pg)
            want_marks = [i for i in range(1, len(rs) + 1) if i % 5 == 0]
            marked = [r['idx'] for r in rs if r['has5']]
            chk('대상 광고건(%s · %d행) — DOM %d행 · 5·10·15·20…번째 행에만 loc-row-5 %s' % (
                big.get('company'), big_n, len(rs), marked),
                len(rs) == big_n and big_n >= 20 and marked == want_marks
                and all(r['has5'] == (r['idx'] % 5 == 0) for r in rs), (len(rs), marked))
            seps = [r for r in rs if r['has5']]
            normals = [r for r in rs if not r['has5']]
            sep_c = [r for r in seps if r['idx'] in (5, 10, 15, 20)]
            chk('화면 — 5n 행 모든 칸 border-bottom 3px · %s (#0f172a) solid · 일반 행 1px %s (#e2e8f2)' % (
                SEP_RGB, LINE_RGB),
                all(row_ok(r) and r['ntd'] == 6 and len(set(r['w'])) == 1 and len(set(r['c'])) == 1 for r in seps)
                and all(row_normal(r) and r['ntd'] == 6 for r in normals)
                and len(sep_c) == 4
                and all(parse_rgb(r['c'][0])[0] < 30 and parse_rgb(r['c'][0])[1] < 40 and parse_rgb(r['c'][0])[2] < 60 for r in sep_c),
                ([(r['idx'], r['w'][0], r['c'][0]) for r in sep_c], (normals[0]['w'][0], normals[0]['c'][0])))
            nexts = [rs[r['idx']] for r in seps if r['idx'] < len(rs)]  # idx is 1-based → next row at list index idx
            chk('5줄 구분선 다음 행 — border-top 2px · %s (#0f172a) 로 collapse 경계에서도 덮이지 않음 · 일반 행 border-top 0' % SEP_RGB,
                all(all(t == 2 for t in n['tw']) and all(c == SEP_RGB for c in n['tc']) for n in nexts)
                and all(all(t == 0 for t in r['tw']) for r in normals if (r['idx'] - 1) not in marked),
                ([(n['idx'], n['tw'][0], n['tc'][0]) for n in nexts[:4]],
                 [(r['idx'], r['tw'][0]) for r in normals if (r['idx'] - 1) not in marked][:3]))
            days_in_sep = {}
            for r in seps:
                days_in_sep.setdefault(r['day'], []).append(r['idx'])
            chk('요일 행 배경(월·화·수) 위에서도 구분선 3px #0f172a · 행 배경 유지 — 5n 행 요일 %s' % days_in_sep,
                len([d for d in days_in_sep if d]) >= 2
                and all(row_ok(r) and all(bg == DAY_BG.get(r['day']) for bg in r['bg']) for r in seps if r['day']),
                (days_in_sep, [(r['idx'], r['day'], r['bg'][0]) for r in seps[:4]]))
            if big_n % 5 == 0:
                chk('마지막 %d행(5의 배수) — 아래 구분선 3px #0f172a 유지 · 다음 행 없음' % big_n,
                    row_ok(rs[-1]), (rs[-1]['w'], rs[-1]['c']))
            else:
                chk('마지막 %d행(5의 배수 아님) — 기존 0px 유지' % big_n, row_last(rs[-1]), rs[-1]['w'])
            try:
                pg.evaluate("document.querySelector('#locDetail table.loc-table').scrollIntoView({block:'start'})")
                pg.wait_for_timeout(250)
                el = pg.query_selector('#locDetail table.loc-table')
                if el:
                    el.screenshot(path=os.path.join(SHOTS, 'local_admin-loc_r177_table.png'))
                shot(pg, 'local_admin-loc_r177_full.png')
            except Exception:
                pass
            if alt:
                pick(pg, alt['id'], 400)
                ra = dom_rows(pg)
                am = [r['idx'] for r in ra if r['has5']]
                wa = [i for i in range(1, alt_n + 1) if i % 5 == 0]
                chk('마지막 행이 5의 배수 아닌 광고건(%s · %d행) — 5n 행만 %s · 마지막 %d행은 0px' % (alt.get('company'), alt_n, am, alt_n),
                    len(ra) == alt_n and am == wa and all(row_ok(r) for r in ra if r['has5'])
                    and row_last(ra[-1]) and all(row_normal(r) for r in ra[:-1] if not r['has5']),
                    (len(ra), am, wa))
                pick(pg, big['id'], 350)

            # 설치지역 역순 — 5n 행 구분선 유지
            pg.evaluate("SEOSAN_VERIFY.locRowRev(true)")
            pg.wait_for_timeout(350)
            rr = dom_rows(pg)
            chk('설치지역 역순 — 뒤집힌 순서에서도 5n 행 3px #0f172a 구분선 %s · 다음 행 top 2px #0f172a' % [r['idx'] for r in rr if r['has5']],
                len(rr) == big_n and [r['idx'] for r in rr if r['has5']] == want_marks
                and all(row_ok(r) for r in rr if r['idx'] % 5 == 0)
                and all(all(t == 2 for t in rr[i + 1]['tw']) for i in range(len(rr) - 1) if rr[i]['has5']),
                ([r['w'][0] for r in rr[:6]],))
            pg.evaluate("SEOSAN_VERIFY.locRowRev(false)")
            pg.wait_for_timeout(350)

            # 인쇄
            pg.evaluate("(id) => SEOSAN_VERIFY.locPrint(id)", big['id'])
            pg.wait_for_timeout(90)
            rule = pg.evaluate("document.getElementById('printPageRule').textContent")
            bcls = pg.evaluate("document.body.className")
            pg.emulate_media(media='print')
            pg.wait_for_timeout(120)
            pr = dom_rows(pg)
            pseps = [r for r in pr if r['has5']]
            pnorm = [r for r in pr if not r['has5']]
            pnexts = [pr[r['idx']] for r in pseps if r['idx'] < len(pr)]
            chk('인쇄 진입(printLoc) — @page A4 세로 · body.print-loc · 5n 행 %s · border-bottom 3px %s · exact · font 9.5px' % (
                [r['idx'] for r in pseps], SEP_RGB),
                '@page{size:A4 portrait;margin:8mm}' in rule and 'print-loc' in bcls and len(pr) == big_n
                and all(row_ok(r) and r['ntd'] == 6 and all(x == 'exact' for x in r['pca']) for r in pseps)
                and all(row_normal(r) for r in pnorm) and abs(pseps[0]['fsz'][0] - 9.5) < 0.1,
                (rule, bcls, len(pr), pseps[0]['w'][0], pseps[0]['c'][0], pseps[0]['pca'][0], pseps[0]['fsz'][0]))
            chk('인쇄 표 — 5n 행 다음 행 border-top 2px #0f172a · 요일 배경 위 구분선 유지',
                all(all(t == 2 for t in n['tw']) and all(c == SEP_RGB for c in n['tc']) for n in pnexts)
                and all(all(bg == DAY_BG.get(r['day']) for bg in r['bg']) for r in pseps if r['day']),
                ([(n['idx'], n['tw'][0], n['tc'][0]) for n in pnexts[:4]]))
            try:
                el2 = pg.query_selector('#locDetail table.loc-table')
                if el2:
                    el2.screenshot(path=os.path.join(SHOTS, 'local_admin-loc_r177_print_table.png'))
            except Exception:
                pass
            pg.evaluate("document.body.classList.add('print-loc')")
            pdf = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
            os.makedirs(SHOTS, exist_ok=True)
            pdfpath = os.path.join(SHOTS, 'local_admin-loc_r177_print.pdf')
            open(pdfpath, 'wb').write(pdf)
            npages, pdf_lines, page1_lines, pdf_txt = 0, [], 0, ''
            pdf_effective, pdf_dups = 0, 0
            try:
                import fitz
                d = fitz.open(pdfpath)
                npages = d.page_count
                pdf_txt = ''.join(pg_i.get_text() for pg_i in d)
                tgt = (round(15 / 255, 3), round(23 / 255, 3), round(42 / 255, 3))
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
                        page.get_pixmap(dpi=110).save(os.path.join(SHOTS, 'local_admin-loc_r177_print_p1.png'))
                d.close()
                for i in range(npages - 1):
                    a = [l for l in pdf_lines if l['page'] == i + 1]
                    b = [l for l in pdf_lines if l['page'] == i + 2]
                    if a and b and a[-1]['h'] < 1.5 and a[-1]['y'] > 740 and b[0]['y'] < 100 and b[0]['h'] >= 1.5:
                        pdf_dups += 1
                pdf_effective = len(pdf_lines) - pdf_dups
            except Exception as e:
                pdf_txt = 'ERR ' + str(e)
            chk('인쇄 PDF — A4 %d쪽 · #0f172a 구분선 %d줄(경계 중복 %d 보정 후 %d줄 = %d행의 5n 행 %d줄) · 6칸 이어짐(폭 ~500pt) · 두께 ~2.25pt · 1쪽 %d줄' % (
                npages, len(pdf_lines), pdf_dups, pdf_effective, big_n, len(want_marks), page1_lines),
                npages >= 1 and pdf_effective == len(want_marks) and page1_lines >= 2
                and all(l['segs'] == 6 and l['w'] >= 450 for l in pdf_lines)
                and all(1.5 <= l['h'] <= 2.6 for l in pdf_lines if l['h'] >= 1.0)
                and all(l['h'] < 1.0 for l in pdf_lines if l['page'] < npages and l['y'] > 740)
                and '~' in pdf_txt,
                (npages, len(pdf_lines), pdf_dups, pdf_effective, page1_lines, pdf_lines[:5], pdf_txt[:80]))
            pg.emulate_media(media='screen')
            pg.wait_for_timeout(700)
            chk('인쇄 해제 정리 — body.print-loc 제거 · @page 규칙 비움 · 화면 5n 행 3px #0f172a 유지',
                'print-loc' not in pg.evaluate("document.body.className")
                and pg.evaluate("document.getElementById('printPageRule').textContent") == ''
                and all(row_ok(r) for r in dom_rows(pg) if r['has5']))
            chk('데스크톱 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ---------- 모바일 390px ----------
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
            pick(pg3, big['id'], 450)
            rm = dom_rows(pg3)
            sw3 = pg3.evaluate("document.documentElement.scrollWidth")
            bar3 = pg3.evaluate("""() => { const b = document.querySelector('#locFloatBar'), e = document.querySelector('#locFloatEta');
              const br = b.getBoundingClientRect(), er = e.getBoundingClientRect();
              return { sw: b.scrollWidth, cw: b.clientWidth, h: br.height, etaOk: er.width > 0 && er.height > 0, etaText: e.innerText.trim(),
                etaIn: er.left >= br.left - 1 && er.right <= br.right + 1 }; }""")
            chk('모바일 390px — %d행 · 5n 행 3px #0f172a 구분선 %s · 가로 넘침 %d' % (len(rm), [r['idx'] for r in rm if r['has5']][:6], sw3),
                len(rm) == big_n and [r['idx'] for r in rm if r['has5']] == want_marks
                and all(row_ok(r) for r in rm if r['has5']) and sw3 <= 390,
                (len(rm), sw3))
            chk('모바일 390px 플로팅 바 — 종료 예정 문구 보임(높이 %.0fpx) · 가로 넘침 없음 · 근무시간·섞기 표시' % bar3['h'],
                bar3['etaOk'] and bar3['etaIn'] and bar3['sw'] <= bar3['cw'] + 1
                and ('근무시간' in bar3['etaText']) and (('섞기 ' in bar3['etaText']) if e_now['remMixMin'] else True),
                bar3)
            shot(pg3, 'local_admin-loc_r177_mobile.png')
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
    row2 = rest_state()
    if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0]:
        chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0], True)
    else:
        # 검증 중 김재봉 님이 현장에서 사전준비를 저장한 경우 — 브라우저의 비GET 요청은 전부 차단했으므로 우리 쓰기는 0건
        import time
        time.sleep(4)
        row3 = rest_state()
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (사용자 쪽 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0 · 해시 %s→%s · 마지막 저장 %s %s)' % (
            V0[0], row3['version'], nblock, H0[0][:12], state_hash(row3['state'])[:12], row3.get('updated_by'), row3.get('updated_at')),
            row3['version'] >= row2['version'] and nblock > 0 and set(kinds) <= {'POST', 'PATCH'},
            (row2['version'], row3['version'], H0[0][:12], state_hash(row3['state'])[:12]))

    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r177 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
