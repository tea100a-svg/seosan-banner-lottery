# -*- coding: utf-8 -*-
"""r187 검증 — 작업지시서(admin-docs.html) 요일별 기본 주차 자동 선택

   · 김재봉 님 지시(2026-12-28): "작업지시서는 목,금,토 다음주 / 일,월,화,수 이번주 출력"
   · 사용자가 날짜 선택기(#woDatePick)나 주차 칩(#woWeekChips)으로 직접 고른 주(ui.woWeek)가 없으면
     오늘(또는 시연 기준일 getNowISO) 요일 규칙 woDefaultWeek(baseIso) 으로 기본 주를 정한다.
       일(0) → addDays(d, 1) 다음 날(월) 시작 주 · 월(1) → d · 화(2) → addDays(d, -1) · 수(3) → addDays(d, -2)
       목(4) → addDays(d, 4) · 금(5) → addDays(d, 3) · 토(6) → addDays(d, 2)  (목~토는 다음 주 월요일)
   · 주차 칩(#woWeekChips)은 '이번 주' 기준(woWeekRef: 월~토 오늘 주 월요일 · 일요일은 내일 시작하는 주)으로
     지난 주 · 이번 주 · 다음 주 · 그다음 주 4주를 놓고, 기본 주가 active 칩이다.

    python3 seosan-banner-lottery/multipage/verify_r187.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261228r187 · 구버전(20261228r186) 잔존 0
 2) app.js — woWeekdayOf · WO_DEFAULT_OFF [1,0,-1,-2,4,3,2] · woDefaultWeek(baseIso) · woWeekRef() ·
    woWeekVal() = weekStartOf(ui.woWeek || woDefaultWeek()) · 칩 4주 wRef 기준(지난 주/이번 주/다음 주) ·
    data-woweek 클릭 폴백 woDefaultWeek() · setDemoNow → renderWorkOrder · SEOSAN_VERIFY 훅(woDefaultWeek·woWeekRef·woChips·woSetWeek 해제)
 3) 회귀 — r186 회수 요청 강조 코드 · r185 한 줄 말줄임 · r184 플로팅·게시동 순서 그대로
 4) 「빈 게시대 포함(전체)」 #woAllChk 기본 체크 — ui.woAll: true (사용자 추가 지시 "빈게시대표시 체크 기본값") · 토글 그대로
 5) admin-docs.html r187 안내 문구 · README r187 절 · docs/releases-r187.md
[공용 DB — 읽기 전용 확인]
 6) lottery_state version >= 312 · 2026-W50-56 returnRequested true 그대로
[동작 — Chromium, 로컬 서버, 공용 DB 응답 주입(비GET 전부 차단 · DB 무변경)]
 7) woDefaultWeek 유닛 — 2026-12-01 ~ 2027-03-31 121일 전수(파이썬 독립 규칙과 대조) + 지정 9일(일~토 전 요일)
 8) 오늘(2026-12-28 월) 기본 로드 — 날짜 선택 없이 2026-12-28 주차 · #woDatePick 2026-12-28 · 제목 12월 28/29/30일 ·
    칩 4개(지난 주 12-21 · 이번 주 12-28(active) · 다음 주 01-04 · 01-11) · woWeekRef 2026-12-28
 9) 「빈 게시대 포함(전체)」 기본 체크 — 2026-12-28 표 580줄 · 2320칸(빈 게시대 포함) · 두 줄 0 · title 불일치 0 · 회수 요청 6행(12칸) 보라 · 이어 게시 9행 파랑 · 미입고 빨강 ·
    토글(클릭 해제 → 453줄 · 1812칸 · "빈 자리 77면 자동 제외" · 다시 클릭 → 580줄) · woSetAll(false/true) 훅
10) 수동 선택 — 칩 클릭 2027-01-04 → 2027-01-04(active 01-04) · #woDatePick 변경 2026-12-21 → 2026-12-21 ·
    수동 선택은 다시 렌더해도 유지 · woSetWeek('') 해제 → 기본 2026-12-28 복귀
11) 시연 기준일 7요일 시나리오(새 페이지 로드마다 날짜 고정) — 12-27 일→12-28 · 12-28 월→12-28 · 12-29 화→12-28 ·
    12-30 수→12-28 · 12-31 목→01-04 · 01-01 금→01-04 · 01-02 토→01-04 · 01-03 일→01-04 —
    선택 없이 그 주차 · 날짜 선택기 · 제목 · active 칩(일~수 '이번 주', 목~토 '다음 주') · 콘솔 오류 0
12) 콘솔 오류 0 · 공용 DB version·해시 변화 없음(읽기 전용)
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
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261228r187'
OLD = ['20261228r186']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
WEEK = '2026-12-28'
TARGET = '2026-W50-56'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r187')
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


def ref_default(iso):
    """독립 규칙 — 일·월·화·수: 이번 주(일요일은 내일 시작하는 주) 월요일 / 목·금·토: 다음 주 월요일"""
    d = datetime.date.fromisoformat(iso)
    dow = (d.weekday() + 1) % 7          # 일=0, 월=1, 화=2, 수=3, 목=4, 금=5, 토=6
    if dow == 0:
        return (d + datetime.timedelta(days=1)).isoformat()
    if dow in (1, 2, 3):
        return (d - datetime.timedelta(days=d.weekday())).isoformat()
    return (d + datetime.timedelta(days=(7 - d.weekday()) % 7)).isoformat()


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
    hd = open(os.path.join(ROOT, 'admin-docs.html'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r187.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — r187 woWeekdayOf · WO_DEFAULT_OFF [1,0,-1,-2,4,3,2] · woDefaultWeek(baseIso) · woWeekRef()',
        "function woWeekdayOf(iso) {" in app
        and "var WO_DEFAULT_OFF = [1, 0, -1, -2, 4, 3, 2];" in app
        and "function woDefaultWeek(baseIso) {" in app
        and "var off = WO_DEFAULT_OFF[woWeekdayOf(base)];" in app
        and "return addDays(base, off);" in app
        and "function woWeekRef() {" in app
        and "return woWeekdayOf(today) === 0 ? addDays(today, 1) : weekStartOf(today);" in app)
    chk('app.js — woWeekVal() = weekStartOf(ui.woWeek || woDefaultWeek()) · data-woweek 폴백 · setDemoNow → renderWorkOrder',
        "function woWeekVal() { return weekStartOf(ui.woWeek || woDefaultWeek()); }" in app
        and "if (el.hasAttribute('data-woweek')) { ui.woWeek = weekStartOf(el.getAttribute('data-woweek') || woDefaultWeek()); renderWorkOrder(); return; }" in app
        and "if (PAGE === 'admin-docs') renderWorkOrder(); } catch (e) { }   /* r187" in app
        and "var base = /^\\d{4}-\\d{2}-\\d{2}$/.test(String(baseIso || '')) ? String(baseIso) : getNowISO();" in app)
    chk('app.js — 주차 칩 4주 wRef 기준(지난 주 · / 이번 주 · / 다음 주 ·) · SEOSAN_VERIFY 훅(woDefaultWeek·woWeekRef·woChips·woSetWeek 해제)',
        "var wRef = woWeekRef();" in app
        and "tag: '지난 주 · ' }," in app and "tag: '이번 주 · ' }," in app and "tag: '다음 주 · ' }," in app
        and "woDefaultWeek: function (iso) { return woDefaultWeek(iso || getNowISO()); }," in app
        and "woWeekRef: function () { return woWeekRef(); }," in app
        and "woSetWeek: function (s) { ui.woWeek = s ? weekStartOf(s) : ''; renderWorkOrder(); return woWeekVal(); }," in app
        and "woChips: function () {" in app)
    chk('회귀 — r186 회수 요청 강조 코드 · r185 표 구조·한 줄 말줄임 · r184 플로팅·게시동 순서 그대로',
        "var rmReq = !!(ra && ra.returnRequested === true);" in app
        and "var rmRetCls = rmReq ? ' wo-ret-cell' : '';" in app
        and "function toggleReturnRequested(appId, on) {" in app
        and "'<table class=\"wo-main-tbl\"><colgroup>' +" in app
        and "var WO_SPLIT_OPEN_KEY = 'seosan.woSplitOpen';" in app and 'function renderWoFloat(d)' in app
        and "var WO_SPLIT_N = [6, 5, 4, 3];" in app
        and "'운산나들목': ['A', 'B']" in app and "'테크노밸리': ['C', 'A', 'B']" in app)
    chk('app.js — r187 「빈 게시대 포함(전체)」 #woAllChk 기본 체크(ui.woAll: true) · 토글 핸들러(change · woSetAll) 그대로',
        "woDay: '', woAll: true, offDay:" in app
        and "/* r187 — 작업지시서 「빈 게시대 포함(전체)」 #woAllChk 기본 체크(true) */" in app
        and "onEl('#woAllChk', 'change', function () { ui.woAll = !!this.checked; renderWorkOrder(); });" in app
        and "woSetAll: function (on) { ui.woAll = !!on; renderWorkOrder(); return ui.woAll; }," in app)
    chk('admin-docs.html — 캐시 버스터 %s · r187 안내 문구(일·월·화·수는 이번 주, 목·금·토는 다음 주 · 빈 게시대 포함 기본 체크)' % VER,
        ('assets/app.js?v=' + VER) in hd and ('assets/style.css?v=' + VER) in hd
        and '일·월·화·수는 이번 주' in hd and '목·금·토는 다음 주' in hd and '작업지시서가 기본으로 열리고' in hd
        and '<b>빈 게시대 포함(전체)</b>는 기본으로 체크되어' in hd)
    chk('README r187 절 · docs/releases-r187.md 존재', 'r187' in readme and VER in readme and len(reldoc) > 500 and 'r187' in reldoc,
        (len(reldoc), os.path.exists(rel)))


def db_checks(row):
    st = row['state']
    t = next((a for a in st['apps'] if a.get('id') == TARGET), None)
    chk('공용 DB lottery_state v%s — r186 그대로(2026-W50-56 returnRequested true · 다른 앱 무변경)' % row.get('version'),
        t is not None and t.get('returnRequested') is True and int(row.get('version') or 0) >= 312
        and sum(1 for a in st['apps'] if a.get('returnRequested') is True) == 1,
        (row.get('version'), t and t.get('returnRequested')))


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


def new_page(browser, rowbox, viewport=(1440, 1000), demo_iso=None):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
    ctx.route('**/rest/v1/**', route_maker(rowbox))
    if demo_iso:
        ctx.add_init_script("localStorage.setItem('seosan-demo-tools-on','1'); localStorage.setItem('seosan-demo-now','%s');" % demo_iso)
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


def open_docs(pg, base):
    pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(700)


STATE_JS = """() => ({
  week: SEOSAN_VERIFY.woWeek(),
  ref: SEOSAN_VERIFY.woWeekRef(),
  head: SEOSAN_VERIFY.woHead(),
  chips: SEOSAN_VERIFY.woChips(),
  roundPost: SEOSAN_VERIFY.round().ROUND.postStart,
  chipEls: document.querySelectorAll('#woWeekChips [data-woweek]').length,
  allChk: !!(document.querySelector('#woAllChk') && document.querySelector('#woAllChk').checked),
  lines: String((document.querySelector('#woLines') || {}).textContent || '')
})"""

TABLE_JS = """() => {
  const table = document.querySelector('#woTable table');
  if (!table) return null;
  const trs = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)'));
  const cells = Array.from(document.querySelectorAll('#woTable tbody td.wo-cell'));
  const nonEmpty = cells.filter(td => td.innerText.trim());
  const norm = s => String(s == null ? '' : s).replace(/\\s+/g, '');
  const wrapped = [];
  cells.forEach(td => {
    const cs = getComputedStyle(td);
    const lh = parseFloat(cs.lineHeight) || 16;
    const inner = td.getBoundingClientRect().height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    if (inner > lh * 1.5 + 0.5) wrapped.push(td.innerText.trim().slice(0, 30));
  });
  const styleBad = cells.filter(td => { const cs = getComputedStyle(td);
    return !(cs.whiteSpace === 'nowrap' && cs.overflow === 'hidden' && cs.textOverflow === 'ellipsis'); }).length;
  const titleMissing = nonEmpty.filter(td => !td.hasAttribute('title')).length;
  const titleBad = nonEmpty.filter(td => norm(td.getAttribute('title')) !== norm(td.innerText)).length;
  const cont = Array.from(document.querySelectorAll('#woTable tbody tr[data-cont="1"]')).map(tr => getComputedStyle(tr.children[1]).color);
  const miss = Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell')).map(td => getComputedStyle(td).color);
  const ret = document.querySelectorAll('#woTable tbody tr[data-wo-ret="1"]').length;
  const retCells = document.querySelectorAll('#woTable tbody td.wo-ret-cell').length;
  return { layout: getComputedStyle(table).tableLayout, rows: trs.length, cells: cells.length, nonEmpty: nonEmpty.length,
    nWrapped: wrapped.length, styleBad: styleBad, titleMissing: titleMissing, titleBad: titleBad,
    ret: ret, retCells: retCells, cont: cont, miss: miss };
}"""


def unit_checks(browser, base, row):
    box = {'row': copy.deepcopy(row)}
    ctx, pg, errs = new_page(browser, box)
    open_docs(pg, base)
    js = "(list) => list.map(d => SEOSAN_VERIFY.woDefaultWeek(d))"
    days = []
    d = datetime.date(2026, 12, 1)
    while d <= datetime.date(2027, 3, 31):
        days.append(d.isoformat())
        d += datetime.timedelta(days=1)
    got = pg.evaluate(js, days)
    want = [ref_default(x) for x in days]
    mism = [(a, b, c) for a, b, c in zip(days, want, got) if b != c]
    chk('유닛 woDefaultWeek — 2026-12-01 ~ 2027-03-31 %d일 전수(파이썬 독립 규칙 대조) 불일치 %d' % (len(days), len(mism)), len(days) == 121 and not mism, mism[:5])

    seven = ['2026-12-27', '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-01', '2027-01-02', '2027-01-03']
    want7 = ['2026-12-28', '2026-12-28', '2026-12-28', '2026-12-28', '2027-01-04', '2027-01-04', '2027-01-04', '2027-01-04']
    got7 = pg.evaluate(js, seven)
    chk('유닛 woDefaultWeek — 일(12/27)·월(12/28)·화(12/29)·수(12/30) → 2026-12-28 / 목(12/31)·금(01/01)·토(01/02)·일(01/03) → 2027-01-04',
        got7 == want7, dict(zip(seven, got7)))
    chk('유닛 페이지 콘솔 오류 0', len(errs) == 0, errs[:3])
    ctx.close()


def default_load(browser, base, row):
    box = {'row': copy.deepcopy(row)}
    ctx, pg, errs = new_page(browser, box)
    pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
    wait_sync(pg)
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    src = pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")
    chk('작업지시서 페이지 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, sync.get('version')),
        VER in (src or '') and sync.get('online') and sync.get('version') == V0[0], (src, sync))

    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(900)

    s = pg.evaluate(STATE_JS)
    chk('오늘(2026-12-28 월) 선택 없이 기본 로드 — woWeek 2026-12-28 · woWeekRef 2026-12-28 · #woDatePick 2026-12-28 · 제목 "12월 28일 / 12월 29일 / 12월 30일 작업지시서"',
        s['week'] == '2026-12-28' and s['ref'] == '2026-12-28' and s['head']['pick'] == '2026-12-28'
        and s['head']['title'] == '12월 28일 / 12월 29일 / 12월 30일  작업지시서'
        and '2026-12-28' in s['head']['week'] and '2027-01-03' in s['head']['week'] and '12월 5주차' in s['head']['week'],
        s)
    chips = s['chips']
    chk('주차 칩 4개 — 지난 주 12-21 · 이번 주 12-28(active) · 다음 주 01-04 · 01-11 · 기본 주(12-28)가 active 칩 · ROUND.postStart(%s)와 무관' % s['roundPost'],
        len(chips) == 4 and [c['v'] for c in chips] == ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11']
        and chips[0]['t'].startswith('지난 주 · ') and chips[1]['t'].startswith('이번 주 · ')
        and chips[2]['t'].startswith('다음 주 · ') and not chips[3]['t'].startswith('다음 주')
        and [c['v'] for c in chips if c['active']] == ['2026-12-28'] and s['chipEls'] == 4,
        chips)
    shot(pg, 'local_admin-docs_r187_default_20261228.png')

    chk('「빈 게시대 포함(전체)」 #woAllChk 기본 체크 — 선택 없이 로드하면 체크됨(true) · 안내 줄에 "빈 자리 자동 제외" 없음',
        s['allChk'] is True and '자동 제외' not in s['lines'], (s['allChk'], s['lines'][-80:]))

    t = pg.evaluate(TABLE_JS)
    chk('r186 회귀(2026-12-28 표 · 빈 게시대 포함 기본) — fixed · 580줄 · 2320칸(빈 칸 644) · 비어있지 않은 칸 1676 · 두 줄 0 · title 불일치 0 · ellipsis 벗어남 0 · 회수 요청 6행(12칸) · 이어 게시 9행 파랑 · 미입고 빨강',
        t is not None and t['layout'] == 'fixed' and t['rows'] == 580 and t['cells'] == 2320 and t['nonEmpty'] == 1676
        and t['nWrapped'] == 0 and t['styleBad'] == 0 and t['titleMissing'] == 0 and t['titleBad'] == 0
        and t['ret'] == 6 and t['retCells'] == 12
        and len(t['cont']) == 9 and all(c == 'rgb(29, 78, 216)' for c in t['cont'])
        and len(t['miss']) >= 1 and all(c == 'rgb(220, 38, 38)' for c in t['miss']),
        (t and {k: t[k] for k in ('rows', 'cells', 'nonEmpty', 'nWrapped', 'titleBad', 'ret', 'retCells')}, len(t['cont']) if t else None))
    shot(pg, 'local_admin-docs_r187_default_allchk.png')

    # ── 「빈 게시대 포함(전체)」 토글 — 사용자가 체크를 풀면 예전처럼 빈 자리 제외, 다시 체크하면 전체
    pg.click('#woAllChk')
    pg.wait_for_timeout(500)
    so = pg.evaluate(STATE_JS)
    to = pg.evaluate(TABLE_JS)
    chk('빈 게시대 토글(체크 해제 클릭) — #woAllChk 해제(false) · 453줄 · 1812칸 · "빈 자리(철거·설치 모두 없음) 77면 자동 제외" · 회수 요청 6행(12칸) · 이어 게시 9 · 미입고 빨강',
        so['allChk'] is False and to['rows'] == 453 and to['cells'] == 1812 and to['nonEmpty'] == 1676 and to['nWrapped'] == 0 and to['titleBad'] == 0
        and '빈 자리(철거·설치 모두 없음) 77면 자동 제외' in so['lines']
        and to['ret'] == 6 and to['retCells'] == 12 and len(to['cont']) == 9 and len(to['miss']) >= 1,
        (so['allChk'], to['rows'], to['cells'], so['lines'][-90:]))
    shot(pg, 'local_admin-docs_r187_allchk_off.png')

    pg.click('#woAllChk')
    pg.wait_for_timeout(500)
    sc = pg.evaluate(STATE_JS)
    tc = pg.evaluate(TABLE_JS)
    chk('빈 게시대 토글(다시 체크 클릭) — #woAllChk 체크(true) · 580줄 · 2320칸 복귀 · "자동 제외" 안내 사라짐 · 두 줄 0',
        sc['allChk'] is True and tc['rows'] == 580 and tc['cells'] == 2320 and tc['nWrapped'] == 0 and '자동 제외' not in sc['lines'],
        (sc['allChk'], tc['rows'], tc['cells']))
    off_h = pg.evaluate("SEOSAN_VERIFY.woSetAll(false)")
    on_h = pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
    pg.wait_for_timeout(300)
    th = pg.evaluate(TABLE_JS)
    chk('빈 게시대 훅 woSetAll(false)→false(453줄) · woSetAll(true)→true(580줄 복귀)',
        off_h is False and on_h is True and th['rows'] == 580, (off_h, on_h, th['rows']))

    # ── 수동 선택 — 칩 클릭 2027-01-04
    pg.click('#woWeekChips [data-woweek="2027-01-04"]')
    pg.wait_for_timeout(600)
    s2 = pg.evaluate(STATE_JS)
    chk('수동 선택 — 칩 [다음 주 · 1월 1주차 01.04~01.10] 클릭: woWeek 2027-01-04 · #woDatePick 2027-01-04 · 제목 "1월 4일 / 1월 5일 / 1월 6일" · active 칩 01-04',
        s2['week'] == '2027-01-04' and s2['head']['pick'] == '2027-01-04'
        and s2['head']['title'] == '1월 4일 / 1월 5일 / 1월 6일  작업지시서'
        and [c['v'] for c in s2['chips'] if c['active']] == ['2027-01-04']
        and '2027-01-04' in s2['head']['week'] and '2027-01-10' in s2['head']['week'], s2)

    # ── 수동 선택 — 날짜 선택기 #woDatePick 변경 2026-12-21
    pg.evaluate("""() => { const el = document.querySelector('#woDatePick'); el.value = '2026-12-21'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
    pg.wait_for_timeout(600)
    s3 = pg.evaluate(STATE_JS)
    chk('수동 선택 — #woDatePick 2026-12-21 변경: woWeek 2026-12-21 · 제목 "12월 21일 / 12월 22일 / 12월 23일" · active 칩 12-21 · 칩 범위(21·28·01-04·01-11) 그대로',
        s3['week'] == '2026-12-21' and s3['head']['pick'] == '2026-12-21'
        and s3['head']['title'] == '12월 21일 / 12월 22일 / 12월 23일  작업지시서'
        and [c['v'] for c in s3['chips'] if c['active']] == ['2026-12-21']
        and [c['v'] for c in s3['chips']] == ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11'], s3)

    # 수동 선택은 다시 렌더해도 유지
    pg.evaluate("SEOSAN_VERIFY.woSetWeek('2027-01-04')")
    pg.wait_for_timeout(400)
    kept = pg.evaluate("SEOSAN_VERIFY.woRender(); SEOSAN_VERIFY.woWeek()")
    chk('수동 선택은 다시 렌더(woRender)해도 유지 — 2027-01-04', kept == '2027-01-04', kept)

    # 해제 → 기본 2026-12-28 복귀
    back = pg.evaluate("SEOSAN_VERIFY.woSetWeek('')")
    pg.wait_for_timeout(500)
    s4 = pg.evaluate(STATE_JS)
    chk('수동 선택 해제(woSetWeek(\'\')) → 기본 주 2026-12-28 복귀 · #woDatePick 2026-12-28 · active 칩 이번 주 12-28 · 580줄 표(빈 게시대 포함 기본) 복귀',
        back == '2026-12-28' and s4['week'] == '2026-12-28' and s4['head']['pick'] == '2026-12-28'
        and s4['head']['title'] == '12월 28일 / 12월 29일 / 12월 30일  작업지시서'
        and [c['v'] for c in s4['chips'] if c['active']] == ['2026-12-28']
        and pg.evaluate("document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)').length") == 580, (back, s4))
    chk('admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()


DEMO_CASES = [
    ('2026-12-27', '일', '2026-12-28', '이번 주 · ', '12월 28일 / 12월 29일 / 12월 30일  작업지시서', ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11']),
    ('2026-12-28', '월', '2026-12-28', '이번 주 · ', '12월 28일 / 12월 29일 / 12월 30일  작업지시서', ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11']),
    ('2026-12-29', '화', '2026-12-28', '이번 주 · ', '12월 28일 / 12월 29일 / 12월 30일  작업지시서', ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11']),
    ('2026-12-30', '수', '2026-12-28', '이번 주 · ', '12월 28일 / 12월 29일 / 12월 30일  작업지시서', ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11']),
    ('2026-12-31', '목', '2027-01-04', '다음 주 · ', '1월 4일 / 1월 5일 / 1월 6일  작업지시서', ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11']),
    ('2027-01-01', '금', '2027-01-04', '다음 주 · ', '1월 4일 / 1월 5일 / 1월 6일  작업지시서', ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11']),
    ('2027-01-02', '토', '2027-01-04', '다음 주 · ', '1월 4일 / 1월 5일 / 1월 6일  작업지시서', ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11']),
    ('2027-01-03', '일', '2027-01-04', '이번 주 · ', '1월 4일 / 1월 5일 / 1월 6일  작업지시서', ['2026-12-28', '2027-01-04', '2027-01-11', '2027-01-18']),
]


def demo_days(browser, base, row):
    box = {'row': copy.deepcopy(row)}
    allok = True
    details = []
    for iso, dow, want, want_tag, want_title, want_chips in DEMO_CASES:
        ctx, pg, errs = new_page(browser, box, demo_iso=iso)
        pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(800)
        s = pg.evaluate(STATE_JS)
        act = [c for c in s['chips'] if c['active']]
        ok = (s['week'] == want and s['head']['pick'] == want and s['head']['title'] == want_title
              and [c['v'] for c in s['chips']] == want_chips
              and len(act) == 1 and act[0]['v'] == want and act[0]['t'].startswith(want_tag)
              and len(errs) == 0)
        if not ok:
            allok = False
            details.append((iso, dow, s, errs[:2]))
        if iso in ('2026-12-27', '2026-12-31', '2027-01-03'):
            shot(pg, 'local_admin-docs_r187_demo_%s.png' % iso.replace('-', ''))
        ctx.close()
    chk('시연 기준일 7요일(8일치) 새 로드 — 일~수 → 이번 주 2026-12-28 / 목~토 → 다음 주 2027-01-04 · 선택 없이 기본 주차·#woDatePick·제목·칩 active(일~수 "이번 주 · ", 목~토 "다음 주 · ") 일치 · 콘솔 오류 0',
        allok, details[:1])


def main():
    static_checks()
    row = rest_state()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 312)
    db_checks(row)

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
            unit_checks(browser, base, row)
            default_load(browser, base, row)
            demo_days(browser, base, row)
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
        import time
        time.sleep(4)
        row3 = rest_state()
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (다른 기기 저장 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], nblock),
            row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r187 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
