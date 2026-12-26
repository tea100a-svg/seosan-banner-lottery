# -*- coding: utf-8 -*-
"""r172 검증 — 게시위치 작업진행도(#locProgress)를 건수 대비 → 설치현수막 수량(매수) 대비로 변경.

    python3 seosan-banner-lottery/multipage/verify_r172.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · 97곳) 20261226r172 · 구버전(20261225r171) 잔존 0
 2) app.js r172 — renderLocProgress: 막대 width=pg.prepRowPct/pg.delivRowPct · .lp-num=rows/rows매(매수 %) ·
    .lp-sub=apps/apps건 · .lp-head .sm "설치현수막 수량(매수) 기준" · 옛 건수 기준 막대/주숫자 없음
 3) locRowsOf(a) 본문에 ui.locDay·ui.locq 없음 · locProgress는 locBaseApps()/locRowsOf(a)만 사용
 4) admin-loc.html #locProgress · style.css .lp-num/.lp-sub · README r172 절 · docs/releases-r172.md
    · r168 WORK_ORDER_SEQ 108 · EXCEL_SEED_REV 9 그대로
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단)]
 5) 2026-12-21 주차 — 76건 426매 · 입고 426/426매 (100.0%) · .lp-sub 76/76건 · 막대 0%/100%
 6) 2026-12-28 주차 — 67건 423매 · 사전준비 90/423매 (21.3%) ≠ 건수 10/67건 (14.9%)
    · 입고 163/423매 (38.5%) ≠ 건수 23/67건 (34.3%) — 막대·주 숫자가 매수 비율과 일치
 7) 요일 필터(ui.locDay)·검색어와 무관 — 요일 칩 클릭·검색 필터 뒤에도 진행률 수치·막대 그대로 (그 주 전체 기준)
 8) locRowsOf(a) 전체 배정 게시대 수량 — 합계 = 매수 423 · awardedQty 합계 423과 일치 (요일 필터로 잘리지 않음)
 9) 사전준비 체크(locPrep) 30매 건 1건 → 120/423매 (28.4%) · .lp-sub 11/67건 (16.4% 아님)
10) 입고확인 클릭 30매 건 → 193/423매 (45.6%) · 해제 → 원복
11) 콘솔 오류 0 · 공용 DB version/state 변경 없음(읽기 전용)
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
VER = '20261226r172'
OLD = '20261225r171'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r172')
STATE_ROW = [None]
V0 = [None]
H0 = [None]

VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
WEEKS = [('2026-12-21', '2026-W50'), ('2026-12-28', '2026-W51')]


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


def pct(n, d):
    return round(n / d * 1000) / 10 if d else 0


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def parse_low_boards(app):
    i = app.find('var LOW_BOARD_RAW = [')
    j = app.find('];', i)
    rows = re.findall(r"\[\s*'([^']*)'\s*,\s*'([^']*)'", app[i:j])
    return {('L%02d' % (k + 1)): (r[0], r[1]) for k, r in enumerate(rows)}


def expected_progress(state, rid, wk, app):
    """게시위치 진행률을 state에서 독립 계산 — locBaseApps()/locRowsOf() 기준."""
    places = {p['id']: p for p in state['placements']}
    low = parse_low_boards(app)

    def dayof(pid):
        if pid in places:
            return places[pid].get('day') or '?'
        if pid in low:
            return low[pid][0]
        return '?'

    def rows_of(a):
        ap = a.get('assignedPlaces') or []
        if ap:
            return [x.get('pid') for x in ap]
        if a.get('assignedTo'):
            return [a['assignedTo']]
        # locRowsOf 폴백 — 아직 배정 전이면 요청한 1·2·3지망 게시대
        out = []
        if a.get('designatedOnly'):
            keys = ['priority1']
        else:
            keys = ['priority1', 'priority2', 'priority3']
        for k in keys:
            arr = a.get(k)
            if not isinstance(arr, list):
                arr = [a.get('p1'), a.get('p2'), a.get('p3')] if k == 'priority1' else []
            for x in arr:
                if x and x not in out:
                    out.append(x)
        return out

    apps = [a for a in state['apps']
            if a.get('status') not in VOID and (a.get('round') == rid or (a.get('postStart') or '')[:10] == wk)]
    out = {'apps': len(apps), 'rows': 0, 'prepApps': 0, 'prepRows': 0, 'delivApps': 0, 'delivRows': 0,
           'awQty': 0, 'withRows': 0,
           'byDay': {d: {'rows': 0, 'prep': 0, 'deliv': 0} for d in ('월', '화', '수')}}
    for a in apps:
        rp = rows_of(a)
        aw = a.get('awardedQty')
        if aw is not None:
            out['awQty'] += int(aw or 0)
        elif a.get('assignedPlaces') or a.get('assignedTo'):
            out['awQty'] += len(rp)
        if not rp:
            continue
        out['withRows'] += 1
        out['rows'] += len(rp)
        prep = bool(a.get('locPrep'))
        deliv = bool(a.get('delivered'))
        if prep:
            out['prepApps'] += 1
            out['prepRows'] += len(rp)
        if deliv:
            out['delivApps'] += 1
            out['delivRows'] += len(rp)
        for pid in rp:
            d = dayof(pid)
            if d in out['byDay']:
                out['byDay'][d]['rows'] += 1
                if prep:
                    out['byDay'][d]['prep'] += 1
                if deliv:
                    out['byDay'][d]['deliv'] += 1
    out['prepPct'] = pct(out['prepRows'], out['rows'])
    out['prepAppsPct'] = pct(out['prepApps'], out['apps'])
    out['delivPct'] = pct(out['delivRows'], out['rows'])
    out['delivAppsPct'] = pct(out['delivApps'], out['apps'])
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
    rel = os.path.join(ROOT, 'docs', 'releases-r172.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r172.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — r172 막대 width: 사전준비 pg.prepRowPct · 입고 pg.delivRowPct (건수 pct 아님)',
        "'<div class=\"lp-bar lp-prep\"><i style=\"width:' + pg.prepRowPct + '%\"></i></div>'" in app
        and "'<div class=\"lp-bar lp-deliv\"><i style=\"width:' + pg.delivRowPct + '%\"></i></div>'" in app
        and "width:' + pg.prepPct" not in app and "width:' + pg.delivPct" not in app)
    chk('app.js — r172 .lp-num: 설치현수막 수량(매수) 기준 rows/rows매 (매수 %) · 건수는 .lp-sub',
        "pg.prep.rows + ' / ' + pg.rows + '매 (' + pg.prepRowPct.toFixed(1) + '%)" in app
        and "pg.deliv.rows + ' / ' + pg.rows + '매 (' + pg.delivRowPct.toFixed(1) + '%)" in app
        and "'<span class=\"lp-sub\">' + pg.prep.apps + ' / ' + pg.apps + '건</span></div>'" in app
        and "'<span class=\"lp-sub\">' + pg.deliv.apps + ' / ' + pg.apps + '건</span></div>'" in app
        and "pg.prep.apps + ' / ' + pg.apps + '건 (' + pg.prepPct.toFixed(1) + '%)</span>" not in app
        and "pg.deliv.apps + ' / ' + pg.apps + '건 (' + pg.delivPct.toFixed(1) + '%)</span>" not in app)
    chk('app.js — .lp-head .sm "진행률은 설치현수막 수량(매수) 기준" · r172 주석',
        '대상 ' + "' + pg.apps + '건 · ' + pg.rows + '매 — 진행률은 설치현수막 수량(매수) 기준 · ✓ 게첨 사전준비 완료 체크 · 📦 입고확인" in app
        and 'r172 — 진행률(막대·굵은 숫자)은 설치현수막 수량(매수) 기준' in app)
    m = re.search(r'function locRowsOf\(a\) \{.*?\n  function ', app, re.S)
    body = m.group(0) if m else ''
    chk('locRowsOf(a) 본문에 ui.locDay·ui.locq 없음 (해당 건 전체 배정 게시대 수량)',
        len(body) > 500 and 'ui.locDay' not in body and 'ui.locq' not in body
        and 'awardedPlacesOf(a)' in body)
    m2 = re.search(r'function locProgress\(\) \{.*?\n  function ', app, re.S)
    body2 = m2.group(0) if m2 else ''
    m3 = re.search(r'function locBaseApps\(\) \{.*?\n  function ', app, re.S)
    body3 = m3.group(0) if m3 else ''
    chk('locProgress()/locBaseApps() — 요일·검색 필터 없이 해당 주 전체(locBaseApps · locRowsOf)만 사용',
        'var list = locBaseApps();' in body2 and 'locRowsOf(a)' in body2 and 'ui.locDay' not in body2 and 'ui.locq' not in body2
        and 'ui.locDay' not in body3 and 'ui.locq' not in body3 and 'locMatchesWeek' in body3
        and 'out.prepRowPct = locPct(out.prep.rows, out.rows);' in body2
        and 'out.delivRowPct = locPct(out.deliv.rows, out.rows);' in body2)
    chk('admin-loc.html — #locProgress · ?v=%s · style.css .lp-num/.lp-sub/.lp-bar 유지' % VER,
        'id="locProgress"' in al and VER in al and '.lp-num{' in css and '.lp-sub{' in css and '.lp-bar{' in css)
    wseq = re.findall(r"'([^']+)'", app[app.find('var WORK_ORDER_SEQ = ['):app.find('];', app.find('var WORK_ORDER_SEQ = ['))])
    chk('r168 작업지시서 순서 유지 — WORK_ORDER_SEQ 108개 · EXCEL_SEED_REV 9 그대로',
        len(wseq) == 108 and 'var EXCEL_SEED_REV = 9;' in app, len(wseq))
    chk('README r172 절 · docs/releases-r172.md · 매수 기준 안내',
        ('r172 개정' in readme) and (VER in readme) and ('releases-r172.md' in readme)
        and ('r172' in reldoc) and ('매수' in reldoc) and ('설치현수막' in reldoc))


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


def dom_prog(pg):
    return pg.evaluate("""() => {
      const box = document.querySelector('#locProgress');
      if (!box) return null;
      const nums = Array.from(box.querySelectorAll('.lp-num')).map(e => e.textContent.trim());
      const subs = Array.from(box.querySelectorAll('.lp-sub')).map(e => e.textContent.trim());
      const widths = Array.from(box.querySelectorAll('.lp-bar i')).map(e => e.style.width);
      const head = box.querySelector('.lp-head') ? box.querySelector('.lp-head').innerText.replace(/\\s+/g, ' ').trim() : '';
      const rows = Array.from(box.querySelectorAll('.lp-row')).map(e => e.innerText.replace(/\\s+/g, ' ').trim());
      return { nums: nums, subs: subs, widths: widths, head: head, rows: rows };
    }""")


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

    st0 = row['state']
    app_src = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    e50 = expected_progress(st0, '2026-W50', '2026-12-21', app_src)
    e51 = expected_progress(st0, '2026-W51', '2026-12-28', app_src)
    print('expected 12-21:', e50)
    print('expected 12-28:', e51)

    pg.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
    wait_sync(pg)
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
    chk('admin-loc 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, V0[0]),
        (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0], (src, sync.get('version')))
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(600)

    # ---------- 5) 2026-12-21 ----------
    def check_week(wk, exp, tag):
        pg.evaluate("(wk) => SEOSAN_VERIFY.locWeek(wk)", wk)
        pg.wait_for_timeout(500)
        pr = pg.evaluate("SEOSAN_VERIFY.locProgress()")
        d = dom_prog(pg)
        ok_num = (pr['apps'] == exp['apps'] and pr['rows'] == exp['rows']
                  and pr['prep']['apps'] == exp['prepApps'] and pr['prep']['rows'] == exp['prepRows']
                  and pr['deliv']['apps'] == exp['delivApps'] and pr['deliv']['rows'] == exp['delivRows']
                  and abs(pr['prepRowPct'] - exp['prepPct']) < 1e-9 and abs(pr['delivRowPct'] - exp['delivPct']) < 1e-9
                  and abs(pr['prepPct'] - exp['prepAppsPct']) < 1e-9 and abs(pr['delivPct'] - exp['delivAppsPct']) < 1e-9)
        chk('%s locProgress() — %d건 · %d매 · 사전준비 %d/%d매 (%.1f%%) · 입고 %d/%d매 (%.1f%%) 독립 계산과 일치' % (
            tag, exp['apps'], exp['rows'], exp['prepRows'], exp['rows'], exp['prepPct'], exp['delivRows'], exp['rows'], exp['delivPct']),
            ok_num, (pr, exp))
        exp_nums = ['%d / %d매 (%.1f%%)' % (exp['prepRows'], exp['rows'], exp['prepPct']),
                    '%d / %d매 (%.1f%%)' % (exp['delivRows'], exp['rows'], exp['delivPct'])]
        exp_subs = ['%d / %d건' % (exp['prepApps'], exp['apps']), '%d / %d건' % (exp['delivApps'], exp['apps'])]
        exp_widths = ['%s%%' % (int(exp['prepPct']) if exp['prepPct'] == int(exp['prepPct']) else exp['prepPct']),
                      '%s%%' % (int(exp['delivPct']) if exp['delivPct'] == int(exp['delivPct']) else exp['delivPct'])]
        chk('%s #locProgress .lp-num = %s · .lp-sub = %s · 막대 width = %s' % (tag, exp_nums, exp_subs, exp_widths),
            d and d['nums'] == exp_nums and d['subs'] == exp_subs and d['widths'] == exp_widths,
            (d['nums'] if d else None, d['subs'] if d else None, d['widths'] if d else None))
        chk('%s #locProgress 설명문 — 대상 %d건 · %d매 · "진행률은 설치현수막 수량(매수) 기준"' % (tag, exp['apps'], exp['rows']),
            d and ('대상 %d건 · %d매' % (exp['apps'], exp['rows'])) in d['head'] and '설치현수막 수량(매수) 기준' in d['head'], d['head'] if d else None)
        return pr, d

    pr50, d50 = check_week('2026-12-21', e50, '2026-12-21(12월 4주차)')
    shot(pg, 'local_admin-loc_r172_w50.png')

    pr51, d51 = check_week('2026-12-28', e51, '2026-12-28(12월 5주차)')
    shot(pg, 'local_admin-loc_r172_w51.png')

    # ---------- 6) 건수 비율 vs 매수 비율이 다른 테스트 케이스 ----------
    chk('건수 비율 ≠ 매수 비율 케이스 (2026-12-28) — 사전준비 건수 %.1f%% vs 매수 %.1f%% · 입고 건수 %.1f%% vs 매수 %.1f%%' % (
        e51['prepAppsPct'], e51['prepPct'], e51['delivAppsPct'], e51['delivPct']),
        e51['prepPct'] != e51['prepAppsPct'] and e51['delivPct'] != e51['delivAppsPct']
        and abs(e51['prepPct'] - e51['prepAppsPct']) >= 1 and abs(e51['delivPct'] - e51['delivAppsPct']) >= 1,
        (e51['prepAppsPct'], e51['prepPct'], e51['delivAppsPct'], e51['delivPct']))
    chk('화면 막대·주 숫자가 건수 비율이 아니라 매수 비율을 보여 줌 — 건수 %% (%s·%s) 가 .lp-num에 없음 · 매수 %% 막대 일치' % (
        '%.1f%%' % e51['prepAppsPct'], '%.1f%%' % e51['delivAppsPct']),
        d51['widths'] == ['%s%%' % (e51['prepPct'] if e51['prepPct'] != int(e51['prepPct']) else int(e51['prepPct'])),
                          '%s%%' % (e51['delivPct'] if e51['delivPct'] != int(e51['delivPct']) else int(e51['delivPct']))]
        and ('%.1f%%' % e51['prepAppsPct']) not in d51['nums'][0]
        and ('%.1f%%' % e51['delivAppsPct']) not in d51['nums'][1]
        and ('%.1f%%' % e51['prepPct']) in d51['nums'][0]
        and ('%.1f%%' % e51['delivPct']) in d51['nums'][1], (d51['nums'], d51['widths']))

    # ---------- 7) 요일 필터·검색어와 무관 ----------
    base_pr = pg.evaluate("SEOSAN_VERIFY.locProgress()")
    base_d = dom_prog(pg)
    pg.click('#locProgDays [data-locday="월"]')
    pg.wait_for_timeout(400)
    pr_day = pg.evaluate("SEOSAN_VERIFY.locProgress()")
    d_day = dom_prog(pg)
    n_list_day = pg.evaluate("document.querySelectorAll('#locList [data-locpick]').length")
    chk('요일 칩(월요일) 클릭 — 목록은 월요일만(%d건)으로 줄어도 진행률은 그 주 전체 그대로 (%d매 · 사전준비 %d매 · 입고 %d매)' % (
        n_list_day, base_pr['rows'], base_pr['prep']['rows'], base_pr['deliv']['rows']),
        n_list_day < base_pr['apps'] and pr_day == base_pr and d_day['nums'] == base_d['nums']
        and d_day['subs'] == base_d['subs'] and d_day['widths'] == base_d['widths'], (n_list_day, pr_day == base_pr))
    pg.evaluate("SEOSAN_VERIFY.locFilter('', 'zzz없는검색어zzz')")
    pg.wait_for_timeout(300)
    pr_q = pg.evaluate("SEOSAN_VERIFY.locProgress()")
    d_q = dom_prog(pg)
    n_list_q = pg.evaluate("document.querySelectorAll('#locList [data-locpick]').length")
    chk('검색어 필터 — 목록 0건이어도 진행률 수치·막대는 그 주 전체 그대로', n_list_q == 0 and pr_q == base_pr
        and d_q['nums'] == base_d['nums'] and d_q['widths'] == base_d['widths'], (n_list_q, pr_q['rows']))
    pg.evaluate("SEOSAN_VERIFY.locFilter('', '')")
    pg.wait_for_timeout(300)
    chk('필터 해제 — 목록·진행률 원래대로', pg.evaluate("document.querySelectorAll('#locList [data-locpick]').length") == base_pr['apps']
        and pg.evaluate("SEOSAN_VERIFY.locProgress()") == base_pr)

    # ---------- 8) locRowsOf(a) = 해당 건 전체 배정 게시대 수량 ----------
    rows_check = pg.evaluate("""() => {
      const V = SEOSAN_VERIFY, st = V.state(), ids = V.locBaseIds();
      const byId = {}; st.apps.forEach(a => { byId[a.id] = a; });
      let sum = 0, aw = 0, bad = [], multiDay = 0, maxRows = 0;
      ids.forEach(function (id) {
        const a = byId[id], n = V.locRows(id).length;
        sum += n;
        const w = (a && a.awardedQty != null) ? Number(a.awardedQty) : ((a && (a.assignedPlaces || []).length) || (a && a.assignedTo ? 1 : 0));
        aw += w;
        if (a && (a.assignedPlaces || []).length && n !== (a.assignedPlaces || []).length) bad.push([id, n, a.assignedPlaces.length]);
        if (n > maxRows) maxRows = n;
        const ds = new Set(V.locRows(id).map(r => r.day)); if (ds.size >= 2) multiDay++;
      });
      return { n: ids.length, sum: sum, aw: aw, bad: bad, multiDay: multiDay, maxRows: maxRows };
    }""")
    chk('locRowsOf(a) 합계 = 매수 %d · awardedQty 합계 %d와 일치 · 건별 rows = assignedPlaces 수 (요일 필터로 잘리지 않음)' % (
        e51['rows'], e51['awQty']),
        rows_check['sum'] == base_pr['rows'] == e51['rows'] and rows_check['aw'] == e51['awQty'] == rows_check['sum']
        and not rows_check['bad'] and rows_check['multiDay'] >= 1 and rows_check['maxRows'] == 30, rows_check)

    # ---------- 9) 사전준비 체크 30매 건 ----------
    cand30 = pg.evaluate("""() => { const V = SEOSAN_VERIFY, st = V.state(); let best = '';
      V.locBaseIds().forEach(function (id) { const a = st.apps.filter(x => x.id === id)[0];
        if (a && !a.locPrep && !a.delivered && V.locRows(id).length === 30) best = id; });
      return best; }""")
    r30 = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).length", cand30) if cand30 else 0
    if cand30:
        pg.evaluate("(id) => SEOSAN_VERIFY.locPrep(id, true)", cand30)
        pg.wait_for_timeout(450)
        p_after = pg.evaluate("SEOSAN_VERIFY.locProgress()")
        d_after = dom_prog(pg)
        exp_p = pct(e51['prepRows'] + r30, e51['rows'])
        exp_a = pct(e51['prepApps'] + 1, e51['apps'])
        exp_num = '%d / %d매 (%.1f%%)' % (e51['prepRows'] + r30, e51['rows'], exp_p)
        chk('사전준비 체크(locPrep) 1건(%s · %d매) → 주 숫자 "%s" (건수 %.1f%%가 아니라 매수 %.1f%%) · .lp-sub "%d / %d건"' % (
            cand30, r30, exp_num, exp_a, exp_p, e51['prepApps'] + 1, e51['apps']),
            r30 == 30 and p_after['prep']['apps'] == e51['prepApps'] + 1 and p_after['prep']['rows'] == e51['prepRows'] + 30
            and p_after['prepRowPct'] == exp_p and d_after['nums'][0] == exp_num
            and d_after['subs'][0] == '%d / %d건' % (e51['prepApps'] + 1, e51['apps'])
            and d_after['widths'][0] == '%s%%' % (exp_p if exp_p != int(exp_p) else int(exp_p))
            and exp_p != exp_a,
            (cand30, r30, p_after['prep'], exp_p, exp_a, d_after))
        shot(pg, 'local_admin-loc_r172_prep.png')
        pg.evaluate("(id) => SEOSAN_VERIFY.locPrep(id, false)", cand30)
        pg.wait_for_timeout(450)
        back = pg.evaluate("SEOSAN_VERIFY.locProgress()")
        dbck = dom_prog(pg)
        chk('사전준비 체크 해제 → "%d / %d매 (%.1f%%)" 로 원복' % (e51['prepRows'], e51['rows'], e51['prepPct']),
            back['prep']['rows'] == e51['prepRows'] and dbck['nums'] == d51['nums'] and dbck['widths'] == d51['widths'],
            (back['prep'], dbck['nums']))
    else:
        chk('사전준비 체크 30매 건 테스트 케이스 확보', False, '30매 미입고·미준비 건 없음')

    # ---------- 10) 입고확인 클릭 ----------
    if cand30:
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", cand30)
        pg.wait_for_timeout(300)
        pg.click('#locDetail [data-locdeliver]')
        pg.wait_for_timeout(450)
        p_d = pg.evaluate("SEOSAN_VERIFY.locProgress()")
        d_d = dom_prog(pg)
        exp_dr = pct(e51['delivRows'] + r30, e51['rows'])
        exp_da = pct(e51['delivApps'] + 1, e51['apps'])
        exp_dnum = '%d / %d매 (%.1f%%)' % (e51['delivRows'] + r30, e51['rows'], exp_dr)
        chk('입고확인 클릭(%s · 30매) → 입고 주 숫자 "%s" (건수 %.1f%% 아님) · .lp-sub "%d / %d건" · 막대 %s' % (
            cand30, exp_dnum, exp_da, e51['delivApps'] + 1, e51['apps'], exp_dr),
            p_d['deliv']['apps'] == e51['delivApps'] + 1 and p_d['deliv']['rows'] == e51['delivRows'] + 30
            and p_d['delivRowPct'] == exp_dr and d_d['nums'][1] == exp_dnum
            and d_d['subs'][1] == '%d / %d건' % (e51['delivApps'] + 1, e51['apps'])
            and d_d['widths'][1] == '%s%%' % (exp_dr if exp_dr != int(exp_dr) else int(exp_dr))
            and exp_dr != exp_da,
            (p_d['deliv'], exp_dr, exp_da, d_d['nums'], d_d['subs'], d_d['widths']))
        pg.click('#locDetail [data-locdeliver]')
        pg.wait_for_timeout(450)
        p_b = pg.evaluate("SEOSAN_VERIFY.locProgress()")
        d_b = dom_prog(pg)
        chk('입고확인 한 번 더 클릭(해제) → 입고 "%d / %d매 (%.1f%%)" 로 원복' % (e51['delivRows'], e51['rows'], e51['delivPct']),
            p_b['deliv']['rows'] == e51['delivRows'] and d_b['nums'] == d51['nums'] and d_b['widths'] == d51['widths'],
            (p_b['deliv'], d_b['nums']))

    # ---------- 11) 요일별 칩 문구(기존 r170 그대로 매수 기준) ----------
    day_chips = pg.evaluate("""() => Array.from(document.querySelectorAll('#locProgDays .lp-day')).map(b => b.innerText.replace(/\\s+/g, ' ').trim())""")
    chk('요일별 게첨 칩 — 월/화/수 매수 기준 표시 그대로',
        len(day_chips) == 3 and all(re.search(r'\d+/\d+매 \(\d+\.\d%\)', t) for t in day_chips), day_chips)

    chk('동작 중 콘솔 오류 0', len(errs) == 0, errs[:4])

    nblock = len(blocked)
    kinds = sorted(set(x.split(' ')[0] for x in blocked))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (nblock, kinds))
    ctx.close()


def main():
    static_checks()
    row = None
    try:
        row = rest_state()
        STATE_ROW[0] = row
        V0[0] = row['version']
        H0[0] = state_hash(row['state'])
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 191)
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
    print('\n=== r172 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
