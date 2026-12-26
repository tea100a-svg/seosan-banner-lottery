# -*- coding: utf-8 -*-
"""r180 검증 — ① 작업지시서 설치(게시) 요약 · 묶음(박스) 분할표 ② 게시위치 부분미입고 행 흐리게 · 요일색 제거.

    python3 seosan-banner-lottery/multipage/verify_r180.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261226r180 · 구버전(20261226r179) 잔존 0
 2) app.js — woInstallSummary · woInstallSumLine · woSplitNum/woSplitTxt/woSplitPct · woSplitTableHTML · woInstallSumHTML
    · WO_SPLIT_N [5, 4, 3] · data-wosplit 토글(ui.woSplit) · 검증 훅(woSummary · woSplit · woSplitTxt · woSplitToggle)
 3) style.css — r180 .wo-sum · .wo-split-tbl · 부분미입고 행 흰 바탕 · 앞쪽 글씨 흐리게(opacity .45) · 마지막 칸 선명
    · r178 주황 배경(#fff0e4) 제거 · r177 5줄 구분선 유지 · 요일 배경 유지
 4) admin-docs.html 안내 문구 · README r180 절 · docs/releases-r180.md
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단)]
 5) 작업지시서(admin-docs) 2026-12-28 주차 — #woSumLine = 독립 계산(oracle) 문구와 일치 · 월+화+수 합계 = 총 협회설치 매수
    · SEOSAN_VERIFY.woSummary() = oracle · 기존 설치(게시) 총합(woCounts)과 일치
 6) 묶음(박스) 분할표 — 12행(5등분 5 + 4등분 4 + 3등분 3) · 단계·% 라벨 · 모든 칸 = oracle(반올림 첫째 자리) · 마지막 단계 = 요일 합계
    · 184 예시(36.8 / 73.6 / 110.4 / 147.2 / 184) 단위 함수 일치 · 155 · 90 · 177 · 156 · 91 등
 7) 분할표 접기/펴기([data-wosplit]) · 요일 필터(월/화/수)를 눌러도 요약은 주간 합계 그대로 · 인쇄(print-wo)에서 표·요약 유지
 8) 다른 주차(2027-01-04 · 2026-12-21) — oracle 일치(저단 게시대 포함)
 9) 직접설치 · 입고 전 합성 상태(메모리 복사본만 수정) — 직접설치로 분류·협회설치에서 제외·분할표는 협회설치만 · 입고 전은 협회설치에 포함 + 안내
10) 게시위치(admin-loc) 부분미입고 — 요일 배경·주황 배경 사라지고 흰 바탕 · 왼쪽 연회색 점선 · 앞쪽 칸 글씨 흐리게(opacity .45)
    · 마지막 칸 ⚠️ 미입고(부족) 버튼 선명(opacity 1) · 5줄 구분선 3px #0f172a 유지 · 일반 행 요일 배경 유지 · 인쇄도 동일 · 해제 시 원복
11) 콘솔 오류 0 · 공용 DB 쓰기 차단 · version/state 해시 그대로
"""
import copy
import datetime
import functools
import glob
import hashlib
import http.server
import json
import math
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
VER = '20261226r180'
OLD = ['20261226r179']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r180')
STATE_ROW = [None]
V0 = [None]
H0 = [None]

WO_STATUS = ['입고대기', '입고완료', '게시중', '잔여석확정']
KST = datetime.timezone(datetime.timedelta(hours=9))


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


# ---------------- 독립 계산(oracle) — JS 와 따로 구현 ----------------
def low_board_days():
    """app.js 의 LOW_BOARD_RAW 배열에서 L01..L32 순서대로 요일을 읽는다."""
    src = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    i = src.index('var LOW_BOARD_RAW = [')
    seg = src[i:src.index('];', i)]
    days = re.findall(r"\[\s*'([월화수])'", seg)
    return {'L%02d' % (n + 1): d for n, d in enumerate(days)}


LOW_DAYS = low_board_days()


def week_of(s):
    """날짜(YYYY-MM-DD)가 속한 월요일(주 시작)."""
    d = datetime.date.fromisoformat(str(s)[:10])
    return (d - datetime.timedelta(days=d.weekday())).isoformat()


def add_days(iso, n):
    return (datetime.date.fromisoformat(iso) + datetime.timedelta(days=n)).isoformat()


def boards_of(state):
    m = {}
    for p in state.get('placements', []):
        m[p['id']] = {'day': p.get('day'), 'broken': bool(p.get('broken'))}
    for pid, d in LOW_DAYS.items():
        m.setdefault(pid, {'day': d, 'broken': False})
    return m


def places_of(a):
    ap = a.get('assignedPlaces') or []
    if ap:
        return [x.get('pid') for x in ap]
    if a.get('assignedTo'):
        return [a['assignedTo']]
    return []


def now_stamp():
    n = datetime.datetime.now(KST)
    return n.strftime('%Y-%m-%d %H:%M')


def classify(a, now=None):
    """installModeOf 와 같은 규칙(독립 구현) — 'assoc' | 'direct' | 'pending'."""
    now = now or now_stamp()
    if a.get('remainRule'):
        wk = week_of(a.get('start') or a.get('week') or '')
        cut = add_days(wk, -4) + ' 18:00'
        at = str(a.get('deliveredAt') or '')
        if at:
            return 'assoc' if at <= cut else 'direct'
        booked = str(a.get('appliedAt') or a.get('at') or '')
        if (booked and booked > cut) or now > cut:
            return 'direct'
        return 'pending'
    if a.get('directInstall'):
        return 'direct'
    return 'assoc'


def wo_oracle(state, wk, now=None):
    """woData 의 post 를 게시대 요일별로, installModeOf 기준 협회설치/직접설치 집계."""
    bd = boards_of(state)
    out = {'total': 0, 'pending': 0,
           'assoc': {'byDay': {'월': 0, '화': 0, '수': 0}, 'total': 0},
           'direct': {'byDay': {'월': 0, '화': 0, '수': 0}, 'total': 0}}
    for a in state.get('apps', []):
        if a.get('status') not in WO_STATUS:
            continue
        st = a.get('start')
        if not st or week_of(st) != wk:
            continue
        for pid in places_of(a):
            b = bd.get(pid)
            if not b or b['broken']:
                continue
            day = b['day'] if b['day'] in ('월', '화', '수') else '월'
            k = classify(a, now)
            out['total'] += 1
            if k == 'direct':
                out['direct']['total'] += 1
                out['direct']['byDay'][day] += 1
            else:
                out['assoc']['total'] += 1
                out['assoc']['byDay'][day] += 1
                if k == 'pending':
                    out['pending'] += 1
    return out


def sum_line(sm):
    def dt(bd):
        return ' ( 월 %d매, 화 %d매, 수 %d매 )' % (bd['월'], bd['화'], bd['수'])
    return '총 %d매 설치 / 협회설치 : %d매%s / 직접설치 : %d매%s' % (
        sm['total'], sm['assoc']['total'], dt(sm['assoc']['byDay']), sm['direct']['total'], dt(sm['direct']['byDay']))


def split_fmt(total, n, k):
    """n등분 k단계 누적 매수 — 정확히 반올림(반올림)해 정수면 정수, 아니면 첫째 자리까지."""
    num = total * k * 10
    den = n
    r = (2 * num + den) // (2 * den)      # floor(num/den + 0.5) — half up
    return str(r // 10) if r % 10 == 0 else '%.1f' % (r / 10.0)


def split_oracle(by_day):
    rows = []
    for n in (5, 4, 3):
        for k in range(1, n + 1):
            rows.append({'div': n, 'k': k,
                         'pct': ('%g' % (round(k / n * 1000) / 10.0)),
                         'v': [split_fmt(by_day[d], n, k) for d in ('월', '화', '수')]})
    return rows


# ---------------- REST(읽기 전용) ----------------
def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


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
    docs = open(os.path.join(ROOT, 'admin-docs.html'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r180.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r180.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — 작업지시서 설치 요약 함수(woInstallSummary · woInstallSumLine · woSplitNum/Txt/Pct · woSplitTableHTML · woInstallSumHTML)',
        'var WO_SPLIT_N = [5, 4, 3];' in app
        and 'function woSplitNum(total, n, k) {' in app
        and 'return Math.round(v * 10) / 10;' in app
        and 'function woSplitTxt(v) {' in app
        and 'function woSplitPct(n, k) { return Math.round(k / n * 1000) / 10; }' in app
        and 'function woInstallSummary(d) {' in app
        and 'var m = installModeOf(a);' in app
        and "if (m.k === 'direct') {" in app
        and "if (m.k === 'pending') out.pending += 1;" in app
        and 'function woInstallSumLine(sm) {' in app
        and "return '총 <b>' + sm.total + '</b>매 설치 / 협회설치 : <b>' + sm.assoc.total + '</b>매' + dayTxt(sm.assoc.byDay) +" in app
        and "' / 직접설치 : <b>' + sm.direct.total + '</b>매' + dayTxt(sm.direct.byDay);" in app
        and 'function woSplitTableHTML(byDay) {' in app
        and 'id="woSplitTbl"' in app
        and 'data-wsdiv=' in app and 'data-wsk=' in app and 'data-wsday=' in app
        and 'function woInstallSumHTML(d) {' in app
        and 'id="woSumLine"' in app
        and 'data-wosplit="1"' in app and 'aria-expanded=' in app)
    chk('app.js — 설치 요약·분할표를 renderWorkOrder 두 갈래(일정 있을 때·없을 때) 모두에 넣고 · 접기/펴기 토글(ui.woSplit) · 검증 훅',
        app.count('woInstallSumHTML(d)') == 3
        and "'</div>' + woInstallSumHTML(d);" in app
        and 'woInstallSumHTML(d);' in app
        and "if (el.hasAttribute('data-wosplit')) { ui.woSplit = !(ui.woSplit !== false); renderWorkOrder(); return; }" in app
        and '[data-wosplit],[data-woday]' in app
        and 'woSummary: function () { return woInstallSummary(woData()); },' in app
        and 'woSplit: function (total, n, k) { return woSplitNum(total, n, k); },' in app
        and 'woSplitTxt: function (total, n, k) { return woSplitTxt(woSplitNum(total, n, k)); },' in app
        and 'woSplitToggle: function (on) { ui.woSplit = (on === undefined) ? !(ui.woSplit !== false) : !!on; renderWorkOrder(); return ui.woSplit !== false; },' in app)

    chk('style.css — r180 작업지시서 요약·분할표(.wo-sum · .wo-split-tbl) · 인쇄(print-wo) 규칙 · r177/r178 유지',
        '.wo-sum{display:flex;flex-wrap:wrap;align-items:flex-start;gap:8px 18px;' in css
        and '.wo-sum-line{font-size:13.5px;font-weight:700;color:#12233d;' in css
        and '.wo-sheet .wo-split-tbl{min-width:0 !important;width:auto;border-collapse:collapse;' in css
        and 'body.print-wo #woSheet .wo-split-btn, body.print-wo #woSheet .wo-split-cap{display:none !important}' in css
        and 'body.print-wo #woSheet .wo-split-tbl{width:auto !important;table-layout:auto !important;' in css)
    chk('style.css — 부분미입고 행(tr.loc-row-missing) 흰 바탕 · 요일색 제거 · 앞쪽 글씨 흐리게(opacity .45) · 마지막 칸 선명 · 인쇄 동일',
        '.loc-table tr.loc-row-missing td,\n.loc-table tr.loc-row-missing.d-mon td,\n.loc-table tr.loc-row-missing.d-tue td,\n.loc-table tr.loc-row-missing.d-wed td{background:#ffffff !important;' in css
        and '.loc-table tr.loc-row-missing td:not(:last-child) > *{opacity:.45}' in css
        and '.loc-table tr.loc-row-missing td:last-child{opacity:1}' in css
        and 'border-left:1px dashed #cbd5e1 !important' in css
        and '.loc-table tr.loc-row-missing .loc-day-tag{background:transparent !important;border:1px dashed #cbd5e1 !important;color:#94a3b8 !important}' in css
        and 'body.print-loc .loc-table tr.loc-row-missing td,\n  body.print-loc .loc-table tr.loc-row-missing.d-mon td,' in css
        and 'body.print-loc .loc-table tr.loc-row-missing.loc-row-5 td{border-bottom:3px solid #0f172a !important;' in css)
    chk('style.css — r178 주황 경고 배경(#fff0e4) 완전 제거 · r177 5줄 구분선 3px #0f172a · 요일 배경 유지 · 같은 행이 요일·5줄 클래스와 함께 붙어도(tr.d-mon.loc-row-5.loc-row-missing) r180 규칙이 이김',
        'background:#fff0e4' not in css
        and '.loc-table tr.loc-row-5 td{border-bottom:3px solid #0f172a !important;' in css
        and '.loc-table tr.d-mon td{background:#fbe9dc}' in css
        and '.loc-table tr.d-tue td{background:#e7f2de}' in css
        and '.loc-table tr.d-wed td{background:#e1eef9}' in css
        and css.index('.loc-table tr.loc-row-missing td:not(:last-child) > *{opacity:.45}') > css.index('.loc-table tr.loc-row-5 td{border-bottom:3px solid #0f172a !important;')
        and '.loc-table tr.loc-row-missing td:not(:last-child){color:#94a3b8}' in css)
    chk('admin-docs.html — 설치 요약 · 📦 묶음(박스) 분할표 안내 · ?v=%s · README r180 절 · docs/releases-r180.md' % VER,
        '상단에는 설치(게시)만 요약한 <b>설치 요약</b>과 협회설치 매수를 5·4·3등분 한 <b>📦 묶음(박스) 분할표</b>가 나옵니다.' in docs
        and ('assets/app.js?v=' + VER) in docs and ('assets/style.css?v=' + VER) in docs
        and ('r180 개정' in readme) and (VER in readme) and ('releases-r180.md' in readme)
        and ('woInstallSummary' in reldoc) and ('분할표' in reldoc) and ('opacity' in reldoc) and ('loc-row-missing' in reldoc) and ('#ffffff' in reldoc))


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
    except Exception:
        pass


WO_DOM = """() => {
  const sum = document.querySelector('#woSum');
  const line = document.querySelector('#woSumLine');
  const tbl = document.querySelector('#woSplitTbl');
  const btn = document.querySelector('[data-wosplit]');
  const rows = Array.from(document.querySelectorAll('#woSplitTbl tbody tr')).map(tr => {
    const dv = tr.querySelector('th.ws-div'), st = tr.querySelector('.ws-step');
    return { div: Number(tr.getAttribute('data-wsdiv')), k: Number(tr.getAttribute('data-wsk')), cls: tr.className,
      head: dv ? dv.innerText.replace(/\\s+/g, ' ').trim() : '',
      step: st ? st.innerText.replace(/\\s+/g, ' ').trim() : '',
      days: Array.from(tr.querySelectorAll('td.ws-v')).map(td => td.getAttribute('data-wsday')),
      v: Array.from(tr.querySelectorAll('td.ws-v')).map(td => td.textContent.trim()) };
  });
  const ths = tbl ? Array.from(tbl.querySelectorAll('thead th')).map(th => th.innerText.replace(/\\s+/g, ' ').trim()) : [];
  const r = sum ? sum.getBoundingClientRect() : null;
  const tr2 = tbl ? tbl.getBoundingClientRect() : null;
  return { hasSum: !!sum, line: line ? line.innerText.replace(/\\s+/g, ' ').trim() : '',
    note: ((document.querySelector('.wo-sum-note') || {}).innerText || '').trim(),
    help: ((document.querySelector('.wo-sum-help') || {}).innerText || '').replace(/\\s+/g, ' ').trim(),
    hasTable: !!tbl, ths, rows, open: !!tbl,
    btn: btn ? { text: btn.innerText.trim(), expanded: btn.getAttribute('aria-expanded'), controls: btn.getAttribute('aria-controls') } : null,
    splitTxt: tbl ? String(tbl.innerText) : '',
    box: r ? { w: Math.round(r.width), h: Math.round(r.height), l: Math.round(r.left), r: Math.round(r.right) } : null,
    tblBox: tr2 ? { w: Math.round(tr2.width), h: Math.round(tr2.height), l: Math.round(tr2.left), r: Math.round(tr2.right), t: Math.round(tr2.top) } : null,
    docW: document.documentElement.scrollWidth, vw: window.innerWidth,
    rowsAll: document.querySelectorAll('#woTable tbody tr').length };
}"""


def wo_dom(pg):
    return pg.evaluate(WO_DOM)


LOC_DOM = """() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map((tr, i) => {
  const tds = Array.from(tr.children); const cs = tds.map(td => getComputedStyle(td));
  const last = tds[tds.length - 1]; const btn = last.querySelector('.loc-miss-btn');
  const kids = Array.from(tr.querySelectorAll('td:not(:last-child) > *')).map(k => ({ tag: k.tagName, cls: String(k.className || ''), op: getComputedStyle(k).opacity }));
  const dt = tr.querySelector('.loc-day-tag'); const dc = dt ? getComputedStyle(dt) : null;
  const br = btn ? btn.getBoundingClientRect() : null; const lr = last.getBoundingClientRect();
  return { i: i + 1, cls: tr.className, miss: tr.classList.contains('loc-row-missing'), has5: tr.classList.contains('loc-row-5'),
    day: tr.classList.contains('d-mon') ? 'mon' : (tr.classList.contains('d-tue') ? 'tue' : (tr.classList.contains('d-wed') ? 'wed' : '')),
    bg: cs.map(c => c.backgroundColor), bl: cs[0].borderLeftColor + ' ' + cs[0].borderLeftWidth + ' ' + cs[0].borderLeftStyle,
    bw: cs[0].borderBottomWidth + ' ' + cs[0].borderBottomColor, bwLast: cs[cs.length - 1].borderBottomWidth + ' ' + cs[cs.length - 1].borderBottomColor,
    col: cs[0].color, kids: kids, lastOp: getComputedStyle(last).opacity, lastBg: cs[cs.length - 1].backgroundColor,
    btn: btn ? { text: btn.innerText.trim(), on: btn.classList.contains('on'), op: getComputedStyle(btn).opacity, bg: getComputedStyle(btn).backgroundColor,
      r: Math.round(br.right), l: Math.round(br.left) } : null,
    dayTag: dc ? { bg: dc.backgroundColor, col: dc.color, op: dc.opacity } : null,
    place: tds[2].innerText.replace(/\\s+/g, ' ').trim(), tdR: Math.round(lr.right) };
})"""


def loc_dom(pg):
    return pg.evaluate(LOC_DOM)


def route_maker(rowbox, blocked):
    def route_st(route):
        rq = route.request
        if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
            route.fulfill(status=200, content_type='application/json', body=json.dumps([rowbox['row']], ensure_ascii=False))
        elif rq.method != 'GET' and '/rest/v1/' in rq.url:
            blocked.append(rq.method + ' ' + rq.url.split('?')[0])
            route.fulfill(status=200, content_type='application/json', body='[]')
        else:
            route.continue_()
    return route_st


def new_page(browser, rowbox, blocked, viewport=(1440, 1000)):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
    ctx.route('**/rest/v1/**', route_maker(rowbox, blocked))
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    return ctx, pg, errs


def open_wo(pg, base):
    pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(600)


def split_checks(label, dom, sm_exp, tag=''):
    """분할표 DOM vs oracle — 행 12개 · 단계/퍼센트 · 칸 값 · 마지막 단계 = 요일 합계."""
    exp = split_oracle(sm_exp['assoc']['byDay'])
    rows = dom['rows']
    ok_n = len(rows) == 12
    bad = []
    for e, g in zip(exp, rows):
        if g['div'] != e['div'] or g['k'] != e['k']:
            bad.append(('key', e, g['div'], g['k']))
            continue
        if g['days'] != ['월', '화', '수']:
            bad.append(('days', g['days']))
        if g['v'] != e['v']:
            bad.append(('val', e['div'], e['k'], g['v'], e['v']))
        if ('%s단계' % g['k']) not in g['step'].replace(' ', '') or (e['pct'] + '%') not in g['step'].replace(' ', ''):
            bad.append(('step', g['div'], g['k'], g['step'], e['pct']))
    chk('%s묶음(박스) 분할표 %s — 12행(5등분 5 · 4등분 4 · 3등분 3) · 단계·%% 라벨 · 모든 칸 = oracle · 마지막 단계 = 요일 합계' % (label, tag), ok_n and not bad, bad[:6])
    last = {}
    for g in rows:
        if g['k'] == g['div']:
            last[g['div']] = g['v']
    want_full = [str(sm_exp['assoc']['byDay'][d]) for d in ('월', '화', '수')]
    chk('%s분할표 마지막 단계(100%%) = 협회설치 요일별 합계 %s · 5등분·4등분·3등분 모두 같은 합계' % (label, want_full),
        len(last) == 3 and all(last[n] == want_full for n in (5, 4, 3)), last)
    heads = dom['ths']
    chk('%s분할표 머리글 — 박스 나누기 · 단계 · 월/화/수 (매수) = %s' % (label, want_full),
        len(heads) == 5 and heads[0] == '박스 나누기' and heads[1] == '단계'
        and heads[2] == '월 ' + want_full[0] + '매' and heads[3] == '화 ' + want_full[1] + '매' and heads[4] == '수 ' + want_full[2] + '매', heads)


def main():
    static_checks()
    row = rest_state()
    STATE_ROW[0] = row
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 279)
    st = row['state']

    WK1 = '2026-12-28'
    WK2 = '2027-01-04'
    WK3 = '2026-12-21'
    sm1 = wo_oracle(st, WK1)
    sm2 = wo_oracle(st, WK2)
    sm3 = wo_oracle(st, WK3)
    print('oracle %s: %s' % (WK1, sum_line(sm1)))
    print('oracle %s: %s' % (WK2, sum_line(sm2)))
    print('oracle %s: %s' % (WK3, sum_line(sm3)))
    chk('기대값 준비 — 2026-12-28 주차 배정 있음(총 %d매 · 협회설치 %d · 직접설치 %d)' % (
        sm1['total'], sm1['assoc']['total'], sm1['direct']['total']), sm1['total'] > 0 and sm1['assoc']['total'] > 0)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    blocked = []
    box = {'row': copy.deepcopy(row)}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

            # ============ A. 작업지시서 ============
            ctx, pg, errs = new_page(browser, box, blocked)
            pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
            wait_sync(pg)
            sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
            src = pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")
            chk('admin-docs 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입 · online) · version %s' % (VER, V0[0]),
                (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0], (src, sync))
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(600)

            pg.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", WK1)
            pg.wait_for_timeout(400)
            d1 = wo_dom(pg)
            chk('작업지시서 2026-12-28 — 상단 요약 카드(#woSum · #woSumLine) · 문구 = 「%s」' % sum_line(sm1),
                d1['hasSum'] and d1['line'] == sum_line(sm1), d1['line'])
            chk('요약 문구 형식 — 총 N매 설치 / 협회설치 : A매 ( 월 ·, 화 ·, 수 · ) / 직접설치 : B매 ( 월 ·, 화 ·, 수 · ) · 숫자 굵게(b)',
                re.match(r'^총 \d+매 설치 / 협회설치 : \d+매 \( 월 \d+매, 화 \d+매, 수 \d+매 \) / 직접설치 : \d+매 \( 월 \d+매, 화 \d+매, 수 \d+매 \)$', d1['line'])
                is not None and 'id="woSumLine"' in pg.evaluate("document.querySelector('#woSum').innerHTML") and pg.evaluate("document.querySelectorAll('#woSumLine b').length") >= 3,
                d1['line'])

            js_sm1 = pg.evaluate("SEOSAN_VERIFY.woSummary()")
            chk('SEOSAN_VERIFY.woSummary() = oracle — 총 %d · 협회설치 %d(월 %d·화 %d·수 %d) · 직접설치 %d · 입고 전 %d' % (
                sm1['total'], sm1['assoc']['total'], sm1['assoc']['byDay']['월'], sm1['assoc']['byDay']['화'], sm1['assoc']['byDay']['수'],
                sm1['direct']['total'], sm1['pending']),
                js_sm1 == sm1, (js_sm1, sm1))
            wc = pg.evaluate("SEOSAN_VERIFY.woCounts(SEOSAN_VERIFY.woData().post)")
            chk('요약 합계 정합성 — 월+화+수 = 협회설치 %d매 · 협회설치+직접설치 = 총 %d매 = 기존 「설치(게시) 총 %d매」 · woCounts 요일(월 %d·화 %d·수 %d)' % (
                sm1['assoc']['total'], sm1['total'], wc['total'], wc['byDay']['월'], wc['byDay']['화'], wc['byDay']['수']),
                sum(js_sm1['assoc']['byDay'].values()) == js_sm1['assoc']['total']
                and js_sm1['assoc']['total'] + js_sm1['direct']['total'] == js_sm1['total'] == wc['total']
                and js_sm1['assoc']['byDay'] == wc['byDay']
                and ('설치(게시) : 총 <b>%d매</b> ( 월 %d매, 화 %d매, 수 %d매 )' % (sm1['total'], sm1['assoc']['byDay']['월'], sm1['assoc']['byDay']['화'], sm1['assoc']['byDay']['수'])) in pg.inner_html('#woLines'),
                (js_sm1, wc))

            chk('분할표 기본 펼침 — #woSplitTbl 보임 · 버튼 data-wosplit · aria-expanded=true · aria-controls=woSplit · 문구 「접기」 · 읽는 법 안내',
                d1['hasTable'] and d1['btn'] and d1['btn']['expanded'] == 'true' and d1['btn']['controls'] == 'woSplit'
                and ('접기' in d1['btn']['text']) and ('묶음(박스) 분할표' in d1['btn']['text']) and ('누적 매수' in d1['help'])
                and ('5 · 4 · 3개' in d1['help']) and ('누적 매수' in d1['help']), (d1['btn'], d1['help'][:80]))
            split_checks('2026-12-28 ', d1, sm1)

            # 분할표 단위 함수 — 184 예시 포함
            cases = [
                (184, 5, 1, '36.8'), (184, 5, 2, '73.6'), (184, 5, 3, '110.4'), (184, 5, 4, '147.2'), (184, 5, 5, '184'),
                (184, 4, 1, '46'), (184, 4, 2, '92'), (184, 4, 3, '138'), (184, 4, 4, '184'),
                (184, 3, 1, '61.3'), (184, 3, 2, '122.7'), (184, 3, 3, '184'),
                (155, 5, 1, '31'), (155, 5, 4, '124'), (155, 4, 1, '38.8'), (155, 4, 3, '116.3'), (155, 3, 1, '51.7'), (155, 3, 2, '103.3'),
                (90, 5, 1, '18'), (90, 4, 1, '22.5'), (90, 4, 3, '67.5'), (90, 3, 1, '30'), (90, 3, 2, '60'),
                (177, 5, 1, '35.4'), (177, 4, 1, '44.3'), (177, 4, 3, '132.8'), (177, 3, 1, '59'), (177, 3, 2, '118'),
                (156, 5, 3, '93.6'), (156, 4, 2, '78'), (156, 3, 2, '104'), (91, 4, 1, '22.8'), (91, 4, 3, '68.3'), (91, 3, 1, '30.3'), (91, 3, 2, '60.7'),
                (13, 4, 1, '3.3'), (13, 4, 3, '9.8'), (13, 3, 1, '4.3'), (13, 3, 2, '8.7'), (5, 4, 1, '1.3'), (0, 3, 1, '0'), (1, 5, 1, '0.2'),
            ]
            bad = []
            for total, n, k, want in cases:
                got = pg.evaluate("([t, n, k]) => SEOSAN_VERIFY.woSplitTxt(t, n, k)", [total, n, k])
                val = pg.evaluate("([t, n, k]) => SEOSAN_VERIFY.woSplit(t, n, k)", [total, n, k])
                o = split_fmt(total, n, k)
                if got != want or o != want or abs(val - float(want)) > 1e-9:
                    bad.append((total, n, k, got, want, o, val))
            chk('woSplitNum/woSplitTxt 단위 %d건 — 184 → 36.8/73.6/110.4/147.2/184 · 4등분(46·92·138·184) · 3등분(61.3·122.7·184) · 155/90/177/156/91 · 반올림 첫째 자리 · oracle 일치' % len(cases),
                not bad, bad[:5])

            # 접기 / 펴기
            pg.click('[data-wosplit]')
            pg.wait_for_timeout(250)
            d_fold = wo_dom(pg)
            chk('분할표 접기 — 클릭 → #woSplitTbl 사라짐 · aria-expanded=false · 문구 「펴기」 · 요약 문구(#woSumLine)는 그대로',
                (not d_fold['hasTable']) and d_fold['btn'] and d_fold['btn']['expanded'] == 'false' and ('펴기' in d_fold['btn']['text'])
                and d_fold['line'] == sum_line(sm1), d_fold['btn'])
            pg.click('[data-wosplit]')
            pg.wait_for_timeout(250)
            d_open = wo_dom(pg)
            chk('분할표 다시 펴기 — 클릭 → #woSplitTbl 복귀(12행) · aria-expanded=true · 문구 「접기」',
                d_open['hasTable'] and len(d_open['rows']) == 12 and d_open['btn']['expanded'] == 'true' and ('접기' in d_open['btn']['text']), d_open['btn'])

            # 요일 필터 — 요약은 주간 합계 그대로
            pg.click('#woChips [data-woday="화"]')
            pg.wait_for_timeout(300)
            d_f = wo_dom(pg)
            chk('요일 필터(화요일) — 표는 화요일 행만 · 요약 문구·분할표는 주간 합계 그대로 (월 %d·화 %d·수 %d)' % (
                sm1['assoc']['byDay']['월'], sm1['assoc']['byDay']['화'], sm1['assoc']['byDay']['수']),
                d_f['line'] == sum_line(sm1) and d_f['hasTable'] and len(d_f['rows']) == 12
                and d_f['rows'][0]['v'] == split_oracle(sm1['assoc']['byDay'])[0]['v']
                and d_f['rowsAll'] > 0 and d_f['rowsAll'] < d1['rowsAll'], (d_f['line'], d_f['rowsAll'], d1['rowsAll']))
            pg.click('#woChips [data-woday=""]')
            pg.wait_for_timeout(250)

            # 레이아웃 — 요약 왼쪽 · 분할표 오른쪽, 가로 넘침 없음
            d_lay = wo_dom(pg)
            chk('레이아웃 1440px — 요약 카드 폭 %dpx · 분할표 %dx%dpx 이 카드 안 오른쪽 · 가로 넘침 %d≤%d · 버튼·안내 보임' % (
                d_lay['box']['w'] if d_lay['box'] else 0, d_lay['tblBox']['w'] if d_lay['tblBox'] else 0, d_lay['tblBox']['h'] if d_lay['tblBox'] else 0,
                d_lay['docW'], d_lay['vw']),
                d_lay['box'] and d_lay['tblBox'] and d_lay['tblBox']['t'] < d_lay['box']['h'] + 600
                and d_lay['tblBox']['r'] <= d_lay['box']['r'] + 1 and d_lay['box']['l'] >= 0
                and d_lay['docW'] <= d_lay['vw'], (d_lay['box'], d_lay['tblBox']))
            shot(pg, 'local_admin-docs_r180_1228.png')
            try:
                pg.locator('#woSum').screenshot(path=os.path.join(SHOTS, 'local_admin-docs_r180_sum.png'))
            except Exception:
                pass

            # 인쇄 상태 — 요약·분할표 유지 · 버튼 숨김
            pg.emulate_media(media='print')
            pg.evaluate("document.body.classList.add('print-wo')")
            pg.wait_for_timeout(300)
            pr = pg.evaluate("""() => { const b = document.querySelector('[data-wosplit]'); const t = document.querySelector('#woSplitTbl'); const s = document.querySelector('#woSum');
              const c = b ? getComputedStyle(b) : null; const tc = t ? getComputedStyle(t) : null; const sc = getComputedStyle(s);
              return { btn: c ? c.display : 'none', tbl: tc ? tc.display : 'none', tblW: t ? Math.round(t.getBoundingClientRect().width) : 0,
                sum: sc.display, bg: sc.backgroundColor, rows: document.querySelectorAll('#woSplitTbl tbody tr').length,
                line: document.querySelector('#woSumLine').innerText.replace(/\\s+/g, ' ').trim() }; }""")
            chk('인쇄(print-wo) — 요약 카드·분할표(12행) 그대로 표시 · 접기 버튼 숨김 · 문구 유지',
                pr['sum'] != 'none' and pr['tbl'] != 'none' and pr['btn'] == 'none' and pr['rows'] == 12 and pr['tblW'] > 200
                and pr['line'] == sum_line(sm1), pr)
            pg.evaluate("document.body.classList.remove('print-wo')")
            pg.emulate_media(media='screen')
            pg.wait_for_timeout(150)

            # 다른 주차 oracle
            for wk, smx in ((WK2, sm2), (WK3, sm3)):
                pg.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", wk)
                pg.wait_for_timeout(350)
                dd = wo_dom(pg)
                jx = pg.evaluate("SEOSAN_VERIFY.woSummary()")
                good = (dd['line'] == sum_line(smx)) and jx == smx and dd['hasTable'] and len(dd['rows']) == 12
                split_checks('%s ' % wk, dd, smx)
                chk('%s 주차 — 요약 문구·woSummary = oracle(저단 게시대 포함) · 분할표 = 협회설치 기준' % wk, good, (dd['line'], sum_line(smx)))
            pg.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", WK1)
            pg.wait_for_timeout(300)
            chk('admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ---- 합성 상태: 직접설치 / 입고 전 (메모리 복사본만 수정, 서버에는 안 보냄) ----
            syn = copy.deepcopy(row)
            apps1 = [a for a in syn['state']['apps'] if a.get('status') in WO_STATUS and a.get('start') and week_of(a['start']) == WK1 and places_of(a)]
            apps1.sort(key=lambda a: str(a.get('id')))
            A, B, C = apps1[0], apps1[1], apps1[2]
            A['directInstall'] = True
            B['remainRule'] = True
            B['deliveredAt'] = '2026-12-24 17:30'      # 마감(목 12-24 18:00) 이전 입고 → 협회 설치
            C['remainRule'] = True
            C['deliveredAt'] = '2026-12-25 09:00'      # 마감 이후 입고 → 직접 설치
            sm_syn = wo_oracle(syn['state'], WK1)
            print('synthetic direct: A=%s(%d) directInstall · B=%s(%d) remain→협회 · C=%s(%d) remain→직접' % (
                A.get('company'), len(places_of(A)), B.get('company'), len(places_of(B)), C.get('company'), len(places_of(C))))
            box2 = {'row': syn}
            ctx2, pg2, errs2 = new_page(browser, box2, blocked)
            open_wo(pg2, base)
            pg2.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", WK1)
            pg2.wait_for_timeout(400)
            dd = wo_dom(pg2)
            jx = pg2.evaluate("SEOSAN_VERIFY.woSummary()")
            chk('합성 — 직접설치 분류(directInstall·마감 후 입고) %d매 → 협회설치 %d매 · 직접설치 매수 만큼 협회설치에서 빠짐 · 문구 「%s」' % (
                sm_syn['direct']['total'], sm_syn['assoc']['total'], sum_line(sm_syn)),
                sm_syn['direct']['total'] > 0 and jx == sm_syn and dd['line'] == sum_line(sm_syn)
                and jx['assoc']['total'] + jx['direct']['total'] == jx['total'] == sm1['total']
                and jx['assoc']['total'] == sm1['assoc']['total'] - sm_syn['direct']['total'], jx)
            split_checks('합성(직접설치 제외) ', dd, sm_syn)
            chk('합성 — 직접설치가 있으면 요약 「직접설치」 매수 > 0 · 입고 전 없음(안내줄 없음) · 표의 직접설치 표시와 모순 없음',
                ('직접설치 : <b>%d</b>매' % sm_syn['direct']['total']) in pg2.inner_html('#woSumLine') and dd['note'] == '', dd['note'])
            chk('합성(직접설치) 콘솔 오류 0', len(errs2) == 0, errs2[:3])
            ctx2.close()

            # ---- 합성 상태 2: 입고 전(pending) — 2027-01-04 주차(마감 12-31 18:00 전) ----
            syn2 = copy.deepcopy(row)
            apps2 = [a for a in syn2['state']['apps'] if a.get('status') in WO_STATUS and a.get('start') and week_of(a['start']) == WK2 and places_of(a)]
            apps2.sort(key=lambda a: str(a.get('id')))
            D = apps2[0]
            D['remainRule'] = True
            D['deliveredAt'] = None
            D['delivered'] = False
            D['appliedAt'] = '2026-12-20 10:00'
            if now_stamp() > '2026-12-31 18:00':
                print('WARN — 현재 시각이 2027-01-04 주차 마감 이후라 입고 전(pending) 합성 시험을 건너뜁니다')
            else:
                sm_syn2 = wo_oracle(syn2['state'], WK2)
                box3 = {'row': syn2}
                ctx3, pg3, errs3 = new_page(browser, box3, blocked)
                open_wo(pg3, base)
                pg3.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", WK2)
                pg3.wait_for_timeout(400)
                dd3 = wo_dom(pg3)
                jx3 = pg3.evaluate("SEOSAN_VERIFY.woSummary()")
                chk('합성 — 입고 전(remainRule · 마감 전) %d매 → 협회설치에 포함(pending %d) + 안내줄 「입고 전 %d매는 협회설치로 셌습니다」' % (
                    sm_syn2['pending'], sm_syn2['pending'], sm_syn2['pending']),
                    sm_syn2['pending'] == len(places_of(D)) and sm_syn2['pending'] > 0
                    and jx3 == sm_syn2 and dd3['line'] == sum_line(sm_syn2)
                    and ('입고 전 %d매' % sm_syn2['pending']) in dd3['note'], (dd3['line'], dd3['note'], jx3))
                chk('합성(입고 전) 콘솔 오류 0', len(errs3) == 0, errs3[:3])
                ctx3.close()

            # ============ B. 게시위치 부분미입고 행 ============
            ctx4, pgl, errsl = new_page(browser, box, blocked)
            pgl.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
            wait_sync(pgl)
            pgl.evaluate("SEOSAN_VERIFY.setRole('super')")
            pgl.wait_for_timeout(600)
            chk('admin-loc 로드 — app.js?v=%s · version %s · 기본 회차 2026-12-28' % (VER, V0[0]),
                VER in pgl.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")
                and pgl.evaluate("SEOSAN_VERIFY.locWeek()") == WK1, pgl.evaluate("SEOSAN_VERIFY.locWeek()"))

            ids = pgl.evaluate("SEOSAN_VERIFY.locBaseIds()")
            # 행이 10개 이상인 입고완료 건 고르기 (미입고 없는 건)
            best = None
            for aid in ids:
                stt = pgl.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", aid)
                if not stt or not stt['delivered'] or stt['missingSlots']:
                    continue
                pgl.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", aid)
                pgl.wait_for_timeout(90)
                n = pgl.evaluate("document.querySelectorAll('#locDetail table.loc-table tbody tr').length")
                if n >= 10:
                    best = (aid, n)
                    break
            chk('기대값 준비 — 입고완료 · 미입고 없는 10행 이상 광고건 있음(%s · %s행)' % (best[0] if best else '-', best[1] if best else 0),
                best is not None)
            pgl.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", best[0])
            pgl.wait_for_timeout(300)
            r0 = loc_dom(pgl)
            keys = pgl.evaluate("Array.from(document.querySelectorAll('#locDetail .loc-miss-btn')).map(b => b.getAttribute('data-locmissing'))")
            DAYBG = {'mon': 'rgb(251, 233, 220)', 'tue': 'rgb(231, 242, 222)', 'wed': 'rgb(225, 238, 249)'}
            chk('기준(미입고 전) — %d행 모두 요일 배경(월 rgb(251,233,220) · 화 rgb(231,242,222) · 수 rgb(225,238,249)) · 글씨 opacity 1 · 왼쪽 3px 요일색 · 5번째 행 loc-row-5 3px #0f172a' % len(r0),
                len(r0) >= 10 and all(set(r['bg']) == {DAYBG[r['day']]} for r in r0 if r['day'])
                and all(k['op'] == '1' for r in r0 for k in r['kids'])
                and r0[0]['bl'].endswith('3px solid') and r0[4]['has5'] and r0[4]['bw'] == '3px rgb(15, 23, 42)', (r0[0], r0[4]['bw']))

            # 미입고 켤 자리 — 1행 · 5행(loc-row-5) · 화요일 행 · 수요일 행
            idx_tue = next((i for i, r in enumerate(r0) if r['day'] == 'tue'), None)
            idx_wed = next((i for i, r in enumerate(r0) if r['day'] == 'wed'), None)
            picks = [0, 4] + ([idx_tue] if idx_tue is not None else []) + ([idx_wed] if idx_wed is not None else [])
            picks = sorted(set(picks))
            for i in picks:
                aid, key = keys[i].split('|', 1)
                ret = pgl.evaluate("([id, k]) => SEOSAN_VERIFY.locMissingToggle(id, k)", [aid, key])
                if ret is not True:
                    print('  toggle ret', i, ret)
                pgl.wait_for_timeout(120)
            pgl.wait_for_timeout(250)
            r1 = loc_dom(pgl)
            missrows = [r for r in r1 if r['miss']]
            chk('미입고 행 %d개(1행 · 5행(loc-row-5) · 화·수요일 행) — class 에 loc-row-missing (요일 클래스·loc-row-5 와 공존)' % len(missrows),
                len(missrows) == len(picks) and all(i + 1 in [r['i'] for r in missrows] for i in picks)
                and r1[4]['has5'] and r1[4]['miss'] and all(r['cls'] in ('d-mon loc-row-missing', 'd-tue loc-row-missing', 'd-wed loc-row-missing', 'd-mon loc-row-5 loc-row-missing', 'd-tue loc-row-5 loc-row-missing', 'd-wed loc-row-5 loc-row-missing') for r in missrows),
                [(r['i'], r['cls']) for r in r1[:6]])
            chk('미입고 행 — 요일 배경·주황 배경 사라지고 전 칸 흰 바탕 rgb(255,255,255) · 왼쪽 3px 요일선 → 연회색 점선 1px dashed rgb(203,213,225)',
                all(set(r['bg']) == {'rgb(255, 255, 255)'} for r in missrows)
                and all(r['bl'] == 'rgb(203, 213, 225) 1px dashed' for r in missrows), [(r['i'], sorted(set(r['bg'])), r['bl']) for r in missrows])
            chk('미입고 행 앞쪽 칸 글씨 흐리게 — 안쪽 요소 opacity 0.45(장소 b · 요일표 · 순번 ▸ · 기간 · 주소) · 숫자 칸 글자색 rgb(148,163,184) · 요일표 무채색(투명 바탕)',
                all(r['kids'] and all(k['op'] == '0.45' for k in r['kids']) for r in missrows)
                and all(r['col'] == 'rgb(148, 163, 184)' for r in missrows)
                and all(r['dayTag'] and r['dayTag']['bg'] == 'rgba(0, 0, 0, 0)' and r['dayTag']['op'] == '0.45' for r in missrows),
                [(r['i'], [k['op'] for k in r['kids']][:5], r['col']) for r in missrows[:2]])
            chk('미입고 행 마지막 칸(⚠️ 미입고(부족) 버튼)은 선명하게 — 칸 opacity 1 · 버튼 opacity 1 · 배지 rgb(253,234,234) · 「⚠️ 미입고(부족)」 · 칸 안에 들어감',
                all(r['lastOp'] == '1' and r['btn'] and r['btn']['op'] == '1' and r['btn']['text'] == '⚠️ 미입고(부족)' and r['btn']['on']
                    and r['btn']['bg'] == 'rgb(253, 234, 234)' and r['btn']['r'] <= r['tdR'] + 1 for r in missrows),
                [(r['i'], r['lastOp'], r['btn']) for r in missrows[:2]])
            chk('5줄 구분선 유지 — 5행(미입고) 아래 3px solid rgb(15,23,42) (마지막 칸 포함)',
                r1[4]['bw'] == '3px rgb(15, 23, 42)' and r1[4]['bwLast'] == '3px rgb(15, 23, 42)', (r1[4]['bw'], r1[4]['bwLast']))
            normal = [r for r in r1 if not r['miss']]
            chk('일반 행은 그대로 — 요일 배경 %s · 글씨 opacity 1 · 5줄 구분선(10행) 3px · 「⚠️ 미입고」 토글' % DAYBG['mon'],
                normal and all(set(r['bg']) == {DAYBG[r['day']]} for r in normal if r['day'])
                and all(k['op'] == '1' for r in normal for k in r['kids'])
                and (len(r1) < 10 or r1[9]['bw'] == '3px rgb(15, 23, 42)')
                and all(r['btn'] and r['btn']['text'] == '⚠️ 미입고' and not r['btn']['on'] for r in normal),
                [(r['i'], r['day'], r['bg'][0]) for r in normal[:3]])
            shot(pgl, 'local_admin-loc_r180_missing.png')
            try:
                pgl.locator('#locDetail').screenshot(path=os.path.join(SHOTS, 'local_admin-loc_r180_table.png'))
            except Exception:
                pass

            # 인쇄 상태
            pgl.emulate_media(media='print')
            pgl.evaluate("document.body.classList.add('print-loc')")
            pgl.wait_for_timeout(300)
            rp = loc_dom(pgl)
            mp = [r for r in rp if r['miss']]
            chk('인쇄(body.print-loc) — 미입고 행 흰 바탕 · 글씨 opacity 0.45 · 마지막 칸·버튼 선명 · 요일표 무채색 · 5줄 구분선 3px #0f172a · 일반 행 요일 배경 유지',
                len(mp) == len(missrows) and all(set(r['bg']) == {'rgb(255, 255, 255)'} for r in mp)
                and all(all(k['op'] == '0.45' for k in r['kids']) and r['lastOp'] == '1' and r['btn'] and r['btn']['op'] == '1' for r in mp)
                and all(r['dayTag'] and r['dayTag']['bg'] == 'rgba(0, 0, 0, 0)' for r in mp)
                and rp[4]['bw'] == '3px rgb(15, 23, 42)' and rp[4]['bwLast'] == '3px rgb(15, 23, 42)'
                and all(set(r['bg']) == {DAYBG[r['day']]} for r in rp if not r['miss'] and r['day']), [(r['i'], r['bg'][0], r['bw']) for r in rp[:5]])
            shot(pgl, 'local_admin-loc_r180_print.png')
            pgl.evaluate("document.body.classList.remove('print-loc')")
            pgl.emulate_media(media='screen')
            pgl.wait_for_timeout(200)

            # 해제 — 원복
            for i in picks:
                aid, key = keys[i].split('|', 1)
                pgl.evaluate("([id, k]) => SEOSAN_VERIFY.locMissingToggle(id, k)", [aid, key])
                pgl.wait_for_timeout(100)
            pgl.wait_for_timeout(250)
            r2 = loc_dom(pgl)
            chk('미입고 해제 — loc-row-missing 사라지고 요일 배경 · 글씨 opacity 1 · 왼쪽 3px 요일선 원복',
                not any(r['miss'] for r in r2) and all(set(r['bg']) == {DAYBG[r['day']]} for r in r2 if r['day'])
                and all(k['op'] == '1' for r in r2 for k in r['kids']), [(r['i'], r['miss'], r['bg'][0]) for r in r2[:3]])
            chk('admin-loc 콘솔 오류 0', len(errsl) == 0, errsl[:4])
            ctx4.close()

            # 모바일 390 — 작업지시서 요약 카드 가로 넘침 없음
            ctx5, pgm, errsm = new_page(browser, box, blocked, viewport=(390, 844))
            open_wo(pgm, base)
            pgm.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", WK1)
            pgm.wait_for_timeout(400)
            dm = wo_dom(pgm)
            chk('모바일 390px 작업지시서 — 가로 넘침 %d≤390 · 요약 카드·분할표 보임 · 문구 유지' % dm['docW'],
                dm['docW'] <= 390 and dm['hasSum'] and dm['hasTable'] and dm['line'] == sum_line(sm1), (dm['docW'], dm['tblBox']))
            chk('모바일 390px 콘솔 오류 0', len(errsm) == 0, errsm[:3])
            ctx5.close()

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
        import time
        time.sleep(4)
        row3 = rest_state()
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (사용자 쪽 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0 · 해시 %s→%s)' % (
            V0[0], row3['version'], nblock, H0[0][:12], state_hash(row3['state'])[:12]),
            row3['version'] >= row2['version'] and nblock > 0 and set(kinds) <= {'POST', 'PATCH'},
            (row2['version'], row3['version']))

    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r180 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
