# -*- coding: utf-8 -*-
"""r180 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r180.py

  · 배포 app.js — woInstallSummary · woInstallSumLine · woSplitNum/Txt/Pct · woSplitTableHTML · woInstallSumHTML
    · data-wosplit 토글 · 검증 훅(woSummary · woSplit · woSplitTxt · woSplitToggle) · r177~r179 기능 유지
  · 배포 style.css — r180 작업지시서 요약·분할표·인쇄 규칙 · 부분미입고 행 흰 바탕 · opacity .45 · 마지막 칸 선명 · r177 5줄 구분선 유지
  · 배포 admin-docs.html — ?v=20261226r180 · 설치 요약 · 📦 묶음(박스) 분할표 안내
  · 라이브 작업지시서 — 2026-12-28 주차 요약 문구 = 독립 계산(oracle) · 월+화+수 = 협회설치 · 분할표 12행 = oracle · 접기/펴기 · 인쇄
  · 라이브 게시위치 — 부분미입고 행 요일색 제거(흰 바탕) · 앞쪽 글씨 흐리게(opacity .45) · 마지막 칸 ⚠️ 미입고(부족) 버튼 선명 · 5줄 구분선 유지 · 인쇄 동일
  · 콘솔 오류 0 · 공용 DB version·audit·state 해시 변화 없음
"""
import copy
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
VER = '20261226r180'
OUT = '/workspace/seosan-banner-lottery/evidence/r180'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
WO_STATUS = ['입고대기', '입고완료', '게시중', '잔여석확정']
KST = datetime.timezone(datetime.timedelta(hours=9))
V0 = [None]
H0 = [None]
A0 = [None]
APP_SRC = ['']


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


# ---------------- 독립 계산(oracle) ----------------
def low_board_days(src):
    i = src.index('var LOW_BOARD_RAW = [')
    seg = src[i:src.index('];', i)]
    days = re.findall(r"\[\s*'([월화수])'", seg)
    return {'L%02d' % (n + 1): d for n, d in enumerate(days)}


LOW_DAYS = {}


def week_of(s):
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
    return datetime.datetime.now(KST).strftime('%Y-%m-%d %H:%M')


def classify(a, now=None):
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
    num = total * k * 10
    den = n
    r = (2 * num + den) // (2 * den)
    return str(r // 10) if r % 10 == 0 else '%.1f' % (r / 10.0)


def split_oracle(by_day):
    rows = []
    for n in (5, 4, 3):
        for k in range(1, n + 1):
            rows.append({'div': n, 'k': k, 'pct': ('%g' % (round(k / n * 1000) / 10.0)),
                         'v': [split_fmt(by_day[d], n, k) for d in ('월', '화', '수')]})
    return rows


# ---------------- REST(읽기 전용) ----------------
def rest():
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=HDR)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def rest_audit_top():
    req = urllib.request.Request(SB + '/rest/v1/lottery_audit?select=id,created_at&order=id.desc&limit=1', headers=HDR)
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['id'] if rows else None


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def shot(pg, name):
    try:
        os.makedirs(OUT, exist_ok=True)
        pg.screenshot(path=os.path.join(OUT, name))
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
    box: r ? { w: Math.round(r.width), h: Math.round(r.height), l: Math.round(r.left), r: Math.round(r.right) } : null,
    tblBox: tr2 ? { w: Math.round(tr2.width), h: Math.round(tr2.height), l: Math.round(tr2.left), r: Math.round(tr2.right), t: Math.round(tr2.top) } : null,
    docW: document.documentElement.scrollWidth, vw: window.innerWidth };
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


DAYBG = {'mon': 'rgb(251, 233, 220)', 'tue': 'rgb(231, 242, 222)', 'wed': 'rgb(225, 238, 249)'}


def main():
    row = rest()
    row = copy.deepcopy(row)
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    A0[0] = rest_audit_top()
    print('server before: version %s · audit top %s' % (V0[0], A0[0]))

    # ---------- 배포 정적 파일 ----------
    try:
        app = ''
        for attempt in range(20):
            app = urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=90).read().decode('utf-8', 'replace')
            if 'woInstallSummary' in app:
                break
            print('배포 대기 중… (app.js 에 woInstallSummary 아직 없음 · %d)' % (attempt + 1))
            time.sleep(6)
        APP_SRC[0] = app
        css = urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=90).read().decode('utf-8', 'replace')
        docs = urllib.request.urlopen(BASE + 'admin-docs.html?v=' + VER, timeout=60).read().decode('utf-8', 'replace')
        LOW_DAYS.update(low_board_days(app))
        chk('배포 app.js — r180 작업지시서 설치 요약·분할표(woInstallSummary · woInstallSumLine · woSplitNum/Txt/Pct · woSplitTableHTML · woInstallSumHTML · WO_SPLIT_N · data-wosplit · ui.woSplit · 검증 훅) · r177~r179 유지',
            'var WO_SPLIT_N = [5, 4, 3];' in app
            and 'function woSplitNum(total, n, k) {' in app and 'function woSplitTxt(v) {' in app
            and 'function woSplitPct(n, k) { return Math.round(k / n * 1000) / 10; }' in app
            and 'function woInstallSummary(d) {' in app and 'var m = installModeOf(a);' in app
            and 'function woInstallSumLine(sm) {' in app and 'function woSplitTableHTML(byDay) {' in app
            and 'function woInstallSumHTML(d) {' in app and 'data-wosplit="1"' in app
            and "if (el.hasAttribute('data-wosplit')) { ui.woSplit = !(ui.woSplit !== false); renderWorkOrder(); return; }" in app
            and 'woSummary: function () { return woInstallSummary(woData()); },' in app
            and 'function locSlotKeyOf(r) {' in app and 'function toggleLocSlotMissing(appId, slotKey) {' in app
            and 'function locAddWorkMs(startMs, needMs, mode) {' in app and 'function locEtaInfo(pg, nowMs) {' in app,
            len(app))
        chk('배포 style.css — r180 작업지시서 요약·분할표·인쇄 규칙 · 부분미입고 행 흰 바탕 · opacity .45 · 마지막 칸 선명 · r178 #fff0e4 규칙 제거 · r177 5줄 구분선·요일 배경 유지',
            '.wo-sum{display:flex;flex-wrap:wrap;align-items:flex-start;gap:8px 18px;' in css
            and '.wo-sheet .wo-split-tbl{min-width:0 !important;width:auto;border-collapse:collapse;' in css
            and '.loc-table tr.loc-row-missing td,\n.loc-table tr.loc-row-missing.d-mon td,\n.loc-table tr.loc-row-missing.d-tue td,\n.loc-table tr.loc-row-missing.d-wed td{background:#ffffff !important;' in css
            and '.loc-table tr.loc-row-missing td:not(:last-child) > *{opacity:.45}' in css
            and '.loc-table tr.loc-row-missing td:last-child{opacity:1}' in css
            and 'background:#fff0e4' not in css
            and '.loc-table tr.loc-row-5 td{border-bottom:3px solid #0f172a !important;' in css
            and '.loc-table tr.d-mon td{background:#fbe9dc}' in css
            and 'body.print-loc .loc-table tr.loc-row-missing.loc-row-5 td{border-bottom:3px solid #0f172a !important;' in css,
            (len(css),))
        chk('배포 admin-docs.html · admin-loc.html — ?v=%s · 설치 요약 · 📦 묶음(박스) 분할표 안내' % VER,
            ('assets/app.js?v=' + VER) in docs and ('assets/style.css?v=' + VER) in docs
            and '상단에는 설치(게시)만 요약한 <b>설치 요약</b>과 협회설치 매수를 5·4·3등분 한 <b>📦 묶음(박스) 분할표</b>가 나옵니다.' in docs
            and 'id="woSheet"' in docs and 'id="woLines"' in docs,
            len(docs))
    except Exception as e:
        chk('배포 파일 확인', False, e)

    st = row['state']
    WK1, WK2, WK3 = '2026-12-28', '2027-01-04', '2026-12-21'
    sm1, sm2, sm3 = wo_oracle(st, WK1), wo_oracle(st, WK2), wo_oracle(st, WK3)
    print('oracle %s: %s' % (WK1, sum_line(sm1)))
    print('oracle %s: %s' % (WK2, sum_line(sm2)))
    print('oracle %s: %s' % (WK3, sum_line(sm3)))
    chk('기대값 준비 — 2026-12-28 주차 배정 있음(총 %d매 · 협회설치 %d · 직접설치 %d)' % (sm1['total'], sm1['assoc']['total'], sm1['direct']['total']),
        sm1['total'] > 0 and sm1['assoc']['total'] > 0)

    blocked = []
    box = {'row': row}

    def route_st(route):
        rq = route.request
        if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
            route.fulfill(status=200, content_type='application/json', body=json.dumps([box['row']], ensure_ascii=False))
        elif rq.method != 'GET' and '/rest/v1/' in rq.url:
            blocked.append(rq.method + ' ' + rq.url.split('?')[0])
            route.fulfill(status=200, content_type='application/json', body='[]')
        else:
            route.continue_()

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route('**/rest/v1/**', route_st)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        # ============ A. 라이브 작업지시서 ============
        pg.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")
        chk('라이브 admin-docs — app.js?v=%s · 공용 서버 연결(읽기 전용 주입 · online) · version %s' % (VER, V0[0]),
            (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0], (src, sync))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(600)

        pg.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", WK1)
        pg.wait_for_timeout(450)
        d1 = wo_dom(pg)
        chk('라이브 작업지시서 2026-12-28 — #woSumLine 「%s」 = oracle' % sum_line(sm1), d1['hasSum'] and d1['line'] == sum_line(sm1), d1['line'])
        js_sm1 = pg.evaluate("SEOSAN_VERIFY.woSummary()")
        wc = pg.evaluate("SEOSAN_VERIFY.woCounts(SEOSAN_VERIFY.woData().post)")
        chk('라이브 합계 정합성 — woSummary = oracle · 월+화+수 = 협회설치 %d매 · 협회설치+직접설치 = 총 %d매 = woCounts 총 %d매(월 %d·화 %d·수 %d)' % (
            sm1['assoc']['total'], sm1['total'], wc['total'], wc['byDay']['월'], wc['byDay']['화'], wc['byDay']['수']),
            js_sm1 == sm1 and sum(js_sm1['assoc']['byDay'].values()) == js_sm1['assoc']['total']
            and js_sm1['assoc']['total'] + js_sm1['direct']['total'] == js_sm1['total'] == wc['total']
            and js_sm1['assoc']['byDay'] == wc['byDay'], (js_sm1, wc))

        exp = split_oracle(sm1['assoc']['byDay'])
        bad = [(e['div'], e['k'], g['v'], e['v']) for e, g in zip(exp, d1['rows']) if g['div'] != e['div'] or g['k'] != e['k'] or g['v'] != e['v']]
        chk('라이브 묶음(박스) 분할표 — 12행(5등분 5 · 4등분 4 · 3등분 3) · 모든 칸 = oracle · 버튼 「접기」 · aria-expanded=true · 읽는 법 안내',
            len(d1['rows']) == 12 and not bad and d1['btn'] and d1['btn']['expanded'] == 'true' and d1['btn']['controls'] == 'woSplit'
            and '접기' in d1['btn']['text'] and '5 · 4 · 3개' in d1['help'], bad[:5])
        last = {}
        for g in d1['rows']:
            if g['k'] == g['div']:
                last[g['div']] = g['v']
        want_full = [str(sm1['assoc']['byDay'][d]) for d in ('월', '화', '수')]
        chk('라이브 분할표 마지막 단계 = 협회설치 요일별 합계 %s (5등분·4등분·3등분 모두) · 머리글 월·화·수 매수' % want_full,
            all(last.get(n) == want_full for n in (5, 4, 3))
            and d1['ths'][2:] == ['월 ' + want_full[0] + '매', '화 ' + want_full[1] + '매', '수 ' + want_full[2] + '매'], (last, d1['ths']))

        bad = []
        for total, n, k, want in [(184, 5, 1, '36.8'), (184, 5, 2, '73.6'), (184, 5, 3, '110.4'), (184, 5, 4, '147.2'), (184, 5, 5, '184'),
                                  (184, 4, 1, '46'), (184, 4, 3, '138'), (184, 3, 1, '61.3'), (184, 3, 2, '122.7'),
                                  (155, 4, 1, '38.8'), (155, 3, 1, '51.7'), (90, 4, 1, '22.5'), (91, 3, 2, '60.7'), (177, 4, 3, '132.8'), (13, 4, 1, '3.3')]:
            got = pg.evaluate("([t, n, k]) => SEOSAN_VERIFY.woSplitTxt(t, n, k)", [total, n, k])
            if got != want or split_fmt(total, n, k) != want:
                bad.append((total, n, k, got, want))
        chk('라이브 woSplitTxt 단위 15건 — 184 → 36.8/73.6/110.4/147.2/184 · 4등분 46/138 · 3등분 61.3/122.7 · 반올림 첫째 자리', not bad, bad[:4])

        pg.click('[data-wosplit]')
        pg.wait_for_timeout(250)
        df = wo_dom(pg)
        chk('라이브 분할표 접기/펴기 — 클릭 → 표 사라짐(aria-expanded=false · 「펴기」 · 요약 문구 유지) → 다시 클릭 → 12행 복귀',
            (not df['hasTable']) and df['btn']['expanded'] == 'false' and '펴기' in df['btn']['text'] and df['line'] == sum_line(sm1), df['btn'])
        pg.click('[data-wosplit]')
        pg.wait_for_timeout(250)
        do = wo_dom(pg)
        chk('라이브 분할표 다시 펼침 — 12행 복귀 · aria-expanded=true · 「접기」', do['hasTable'] and len(do['rows']) == 12 and do['btn']['expanded'] == 'true', do['btn'])

        # 다른 주차 oracle
        okw, detw = True, []
        for wk, smx in ((WK2, sm2), (WK3, sm3)):
            pg.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", wk)
            pg.wait_for_timeout(350)
            dd = wo_dom(pg)
            jx = pg.evaluate("SEOSAN_VERIFY.woSummary()")
            ex = split_oracle(smx['assoc']['byDay'])
            good = dd['line'] == sum_line(smx) and jx == smx and len(dd['rows']) == 12 and all(
                g['v'] == e['v'] for e, g in zip(ex, dd['rows']))
            detw.append((wk, dd['line']))
            okw = okw and good
        chk('라이브 다른 주차(2027-01-04 · 2026-12-21) — 요약 문구·woSummary·분할표 모두 oracle 일치(저단 게시대 포함)', okw, detw)

        pg.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", WK1)
        pg.wait_for_timeout(350)
        d_lay = wo_dom(pg)
        chk('라이브 레이아웃 1440px — 요약 카드 폭 %dpx 안 오른쪽에 분할표 %dx%dpx · 가로 넘침 %d≤%d' % (
            d_lay['box']['w'] if d_lay['box'] else 0, d_lay['tblBox']['w'] if d_lay['tblBox'] else 0, d_lay['tblBox']['h'] if d_lay['tblBox'] else 0,
            d_lay['docW'], d_lay['vw']),
            d_lay['box'] and d_lay['tblBox'] and d_lay['tblBox']['r'] <= d_lay['box']['r'] + 1 and d_lay['docW'] <= d_lay['vw']
            and d_lay['tblBox']['w'] > 200, (d_lay['box'], d_lay['tblBox']))
        shot(pg, 'live_admin-docs_r180_1228.png')
        try:
            pg.locator('#woSum').screenshot(path=os.path.join(OUT, 'live_admin-docs_r180_sum.png'))
        except Exception:
            pass

        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('print-wo')")
        pg.wait_for_timeout(300)
        pr = pg.evaluate("""() => { const b = document.querySelector('[data-wosplit]'); const t = document.querySelector('#woSplitTbl'); const s = document.querySelector('#woSum');
          return { btn: b ? getComputedStyle(b).display : 'none', tbl: t ? getComputedStyle(t).display : 'none', sum: getComputedStyle(s).display,
            rows: document.querySelectorAll('#woSplitTbl tbody tr').length, line: document.querySelector('#woSumLine').innerText.replace(/\\s+/g, ' ').trim() }; }""")
        chk('라이브 인쇄(print-wo) — 요약 카드·분할표(12행) 그대로 · 접기 버튼 숨김 · 문구 유지',
            pr['sum'] != 'none' and pr['tbl'] != 'none' and pr['btn'] == 'none' and pr['rows'] == 12 and pr['line'] == sum_line(sm1), pr)
        pg.evaluate("document.body.classList.remove('print-wo')")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(150)
        chk('라이브 admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()

        # ============ B. 라이브 게시위치 부분미입고 행 ============
        ctx4 = browser.new_context(viewport={'width': 1440, 'height': 1000})
        ctx4.route('**/rest/v1/**', route_st)
        pgl = ctx4.new_page()
        errsl = []
        pgl.on('console', lambda m: errsl.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pgl.on('pageerror', lambda e: errsl.append('pageerror: ' + str(e)))
        pgl.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pgl)
        pgl.evaluate("SEOSAN_VERIFY.setRole('super')")
        pgl.wait_for_timeout(600)
        chk('라이브 admin-loc — app.js?v=%s · version %s · 기본 회차 2026-12-28' % (VER, V0[0]),
            VER in pgl.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")
            and pgl.evaluate("SEOSAN_VERIFY.locWeek()") == WK1, pgl.evaluate("SEOSAN_VERIFY.locWeek()"))

        ids = pgl.evaluate("SEOSAN_VERIFY.locBaseIds()")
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
        chk('라이브 기대값 준비 — 입고완료 · 미입고 없는 10행 이상 광고건 있음(%s · %s행)' % (best[0] if best else '-', best[1] if best else 0), best is not None)
        pgl.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", best[0])
        pgl.wait_for_timeout(300)
        r0 = loc_dom(pgl)
        keys = pgl.evaluate("Array.from(document.querySelectorAll('#locDetail .loc-miss-btn')).map(b => b.getAttribute('data-locmissing'))")
        chk('라이브 기준(미입고 전) — %d행 요일 배경 · 글씨 opacity 1 · 5번째 행 loc-row-5 3px #0f172a' % len(r0),
            len(r0) >= 10 and all(set(r['bg']) == {DAYBG[r['day']]} for r in r0 if r['day'])
            and all(k['op'] == '1' for r in r0 for k in r['kids']) and r0[4]['has5'] and r0[4]['bw'] == '3px rgb(15, 23, 42)', r0[0])

        idx_tue = next((i for i, r in enumerate(r0) if r['day'] == 'tue'), None)
        idx_wed = next((i for i, r in enumerate(r0) if r['day'] == 'wed'), None)
        picks = sorted(set([0, 4] + ([idx_tue] if idx_tue is not None else []) + ([idx_wed] if idx_wed is not None else [])))
        for i in picks:
            aid, key = keys[i].split('|', 1)
            pgl.evaluate("([id, k]) => SEOSAN_VERIFY.locMissingToggle(id, k)", [aid, key])
            pgl.wait_for_timeout(120)
        pgl.wait_for_timeout(250)
        r1 = loc_dom(pgl)
        missrows = [r for r in r1 if r['miss']]
        chk('라이브 미입고 행 %d개(1행 · 5행 · 화·수요일 행) — loc-row-missing (요일 클래스·loc-row-5 공존)' % len(missrows),
            len(missrows) == len(picks) and r1[4]['has5'] and r1[4]['miss'] and all('loc-row-missing' in r['cls'] for r in missrows), [r['cls'] for r in r1[:5]])
        chk('라이브 미입고 행 — 요일 배경·주황 배경 사라지고 전 칸 흰 바탕 rgb(255,255,255) · 왼쪽 연회색 점선 1px dashed rgb(203,213,225)',
            all(set(r['bg']) == {'rgb(255, 255, 255)'} for r in missrows) and all(r['bl'] == 'rgb(203, 213, 225) 1px dashed' for r in missrows),
            [(r['i'], sorted(set(r['bg'])), r['bl']) for r in missrows])
        chk('라이브 미입고 행 앞쪽 칸 글씨 흐리게 — 안쪽 요소 opacity 0.45 · 숫자 글자색 rgb(148,163,184) · 요일표 투명·0.45',
            all(r['kids'] and all(k['op'] == '0.45' for k in r['kids']) for r in missrows)
            and all(r['col'] == 'rgb(148, 163, 184)' for r in missrows)
            and all(r['dayTag'] and r['dayTag']['bg'] == 'rgba(0, 0, 0, 0)' and r['dayTag']['op'] == '0.45' for r in missrows),
            [(r['i'], [k['op'] for k in r['kids']][:4]) for r in missrows[:2]])
        chk('라이브 미입고 행 마지막 칸 ⚠️ 미입고(부족) 버튼 선명 — 칸·버튼 opacity 1 · 배지 rgb(253,234,234) · 칸 안에 들어감',
            all(r['lastOp'] == '1' and r['btn'] and r['btn']['op'] == '1' and r['btn']['text'] == '⚠️ 미입고(부족)' and r['btn']['on']
                and r['btn']['bg'] == 'rgb(253, 234, 234)' and r['btn']['r'] <= r['tdR'] + 1 for r in missrows), [(r['i'], r['btn']) for r in missrows[:2]])
        chk('라이브 5줄 구분선 유지 — 5행(미입고) 아래 3px solid rgb(15,23,42) (마지막 칸 포함)',
            r1[4]['bw'] == '3px rgb(15, 23, 42)' and r1[4]['bwLast'] == '3px rgb(15, 23, 42)', (r1[4]['bw'], r1[4]['bwLast']))
        normal = [r for r in r1 if not r['miss']]
        chk('라이브 일반 행 그대로 — 요일 배경 · 글씨 opacity 1 · 「⚠️ 미입고」 토글',
            normal and all(set(r['bg']) == {DAYBG[r['day']]} for r in normal if r['day'])
            and all(k['op'] == '1' for r in normal for k in r['kids'])
            and all(r['btn'] and r['btn']['text'] == '⚠️ 미입고' and not r['btn']['on'] for r in normal), normal[:1])
        shot(pgl, 'live_admin-loc_r180_missing.png')
        try:
            pgl.locator('#locDetail').screenshot(path=os.path.join(OUT, 'live_admin-loc_r180_table.png'))
        except Exception:
            pass

        pgl.emulate_media(media='print')
        pgl.evaluate("document.body.classList.add('print-loc')")
        pgl.wait_for_timeout(300)
        rp = loc_dom(pgl)
        mp = [r for r in rp if r['miss']]
        chk('라이브 인쇄(body.print-loc) — 미입고 행 흰 바탕 · 글씨 opacity 0.45 · 마지막 칸·버튼 선명 · 5줄 구분선 3px #0f172a · 일반 행 요일 배경 유지',
            len(mp) == len(missrows) and all(set(r['bg']) == {'rgb(255, 255, 255)'} for r in mp)
            and all(all(k['op'] == '0.45' for k in r['kids']) and r['lastOp'] == '1' and r['btn'] and r['btn']['op'] == '1' for r in mp)
            and rp[4]['bw'] == '3px rgb(15, 23, 42)' and any(set(r['bg']) == {DAYBG[r['day']]} for r in rp if not r['miss'] and r['day']),
            [(r['i'], r['bg'][0], r['bw']) for r in rp[:5]])
        shot(pgl, 'live_admin-loc_r180_print.png')
        pgl.evaluate("document.body.classList.remove('print-loc')")
        pgl.emulate_media(media='screen')
        pgl.wait_for_timeout(200)

        for i in picks:
            aid, key = keys[i].split('|', 1)
            pgl.evaluate("([id, k]) => SEOSAN_VERIFY.locMissingToggle(id, k)", [aid, key])
            pgl.wait_for_timeout(100)
        pgl.wait_for_timeout(250)
        r2 = loc_dom(pgl)
        chk('라이브 미입고 해제 — 요일 배경 · 글씨 opacity 1 · 왼쪽 3px 요일선 원복',
            not any(r['miss'] for r in r2) and all(set(r['bg']) == {DAYBG[r['day']]} for r in r2 if r['day'])
            and all(k['op'] == '1' for r in r2 for k in r['kids']), [(r['i'], r['miss'], r['bg'][0]) for r in r2[:2]])
        chk('라이브 admin-loc 콘솔 오류 0', len(errsl) == 0, errsl[:4])
        ctx4.close()

        # 모바일 390 — 작은 화면 넘침 없음 (작업지시서)
        ctx5 = browser.new_context(viewport={'width': 390, 'height': 844})
        ctx5.route('**/rest/v1/**', route_st)
        pgm = ctx5.new_page()
        errsm = []
        pgm.on('console', lambda m: errsm.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pgm.on('pageerror', lambda e: errsm.append('pageerror: ' + str(e)))
        pgm.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pgm)
        pgm.evaluate("SEOSAN_VERIFY.setRole('super')")
        pgm.wait_for_timeout(600)
        pgm.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", WK1)
        pgm.wait_for_timeout(400)
        dm = wo_dom(pgm)
        chk('라이브 모바일 390px 작업지시서 — 가로 넘침 %d≤390 · 요약 카드·분할표 보임 · 문구 유지' % dm['docW'],
            dm['docW'] <= 390 and dm['hasSum'] and dm['hasTable'] and dm['line'] == sum_line(sm1), (dm['docW'], dm['tblBox']))
        chk('라이브 모바일 콘솔 오류 0', len(errsm) == 0, errsm[:3])
        ctx5.close()
        browser.close()

    nblock = len(blocked)
    kinds = sorted(set(x.split(' ')[0] for x in blocked))
    chk('라이브 읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (nblock, kinds))
    try:
        row2 = rest()
        aud = rest_audit_top()
        if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0] and aud == A0[0]:
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로 · audit 최신 %s 그대로' % (V0[0], A0[0]), True)
        else:
            time.sleep(4)
            row3 = rest()
            aud3 = rest_audit_top()
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (사용자 쪽 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0 · 해시 %s→%s · audit %s→%s · 마지막 저장 %s %s)' % (
                V0[0], row3['version'], nblock, H0[0][:12], state_hash(row3['state'])[:12], A0[0], aud3, row3.get('updated_by'), row3.get('updated_at')),
                row3['version'] >= row2['version'] and nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (row2['version'], row3['version']))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r180 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
