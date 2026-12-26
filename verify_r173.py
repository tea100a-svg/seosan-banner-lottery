# -*- coding: utf-8 -*-
"""r173 검증 — 게시위치 플로팅 바(#locFloatBar) · 작업 종료 예정시간 · 상단 요약 매수 기준 통일
 · 왼쪽 목록 누적 매수/퍼센트 · 오른쪽 표 게시장소(게시대+동+단) 붙임 · 월·화·수 요일별 행 배경색.

    python3 seosan-banner-lottery/multipage/verify_r173.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · 97곳) 20261226r173 · 구버전(20261226r172/20261225r171) 잔존 0
 2) app.js r173 — locEtaInfo(기본 120초·클램프 15초~900초·최소 1분 경과) · setLocPrep(Date.now()/delete) ·
    renderLocFloat(#locFloatBar) · 30초 타이머 · #locInfo/#locCount 매수 기준(locPrepSummary) ·
    왼쪽 목록 누적(li-cum) · 게시장소(locPlaceTxt/locDongTxt) · lp-eta
 3) admin-loc.html #locFloatBar (다른 32개 페이지에는 없음) · style.css .loc-float{position:fixed} ·
    @media print #locFloatBar display:none !important · 요일 행 배경색(tr.d-mon/d-tue/d-wed + print-color-adjust) ·
    README r173 절 · docs/releases-r173.md · WORK_ORDER_SEQ 108 · EXCEL_SEED_REV 9 유지
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단)]
 4) 2026-12-28 주차 — 플로팅 바 position:fixed·viewport 안, 스크롤 뒤에도 같은 자리, 머리말·맨위로와 안 겹침
    · 사전준비 21.3% (90/423매) · 입고 38.5% (163/423매) · ⏱️ 종료 예정 HH:MM + 예상(매당 2분) · 남은 333매
    · 종료 예정 시각 = now + 333 × 120초 (독립 계산과 일치, KST HH:MM) · #locProgEta 한 줄
 5) 상단 요약 #locInfo·#locCount — 게첨 완료 90/423매 (21.3%) · 10/67건 (건수 14.9% 아님)
 6) 플로팅 바 정순/역순 ↔ #locRevChips 양방향 동기화 (목록 순서·상세 행 순서 즉시 반영)
 7) 왼쪽 목록 누적 — 현재 순서대로 누적, 마지막 건 423매 (100.0%) · 역순 시 새 순서대로 다시 누적 · 요일 필터 시 목록 총 매수 기준
 8) 오른쪽 표 — 게시장소 붙임(잠홍삼거리B3 · 세무서사거리D1 · 국립농산물품질관리원5단) · 월/화/수 행 클래스·배경색
    · 괄호 부연은 주소 칸(.loc-addr-dong)으로 · 게시동/게시열 칸 없음
 9) 사전준비 체크(실제 클릭) — locPrepAt = 숫자(ms) 기록 · 퍼센트 28.4% (120/423매) 즉시 갱신 · 예정시간 rem 303 재계산
    · 해제 → locPrepAt 삭제 · 21.3% 원복
10) 실측 페이스 — 타임스탬프 2건(5분 간격, 1매×2) → 150초/매 · '실측 매당 2.5분' · 예정시각 = now + 331 × 150초
    · 클램프(15초/900초) · 100% 완료 → '⏱️ 완료!' · '100% 완료'
11) 인쇄(@media print) — #locFloatBar display:none · 요일 행 배경 유지(print-color-adjust exact)
12) 콘솔 오류 0 · 공용 DB 쓰기 차단 · version/state 해시 그대로
"""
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
from datetime import datetime, timedelta, timezone

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261226r173'
OLD = ['20261226r172', '20261225r171']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r173')
STATE_ROW = [None]
V0 = [None]
H0 = [None]
KST = timezone(timedelta(hours=9))

VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
COL_MON = 'rgb(251, 233, 220)'   # #fbe9dc
COL_TUE = 'rgb(231, 242, 222)'   # #e7f2de
COL_WED = 'rgb(225, 238, 249)'   # #e1eef9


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


def js1(x):
    """JS Math.round(x*10)/10 를 문자열로 (예: 2.5 → '2.5', 15 → '15')"""
    v = math.floor(x * 10 + 0.5) / 10
    return ('%.1f' % v).rstrip('0').rstrip('.')


def clock_txt(ms, now_ms):
    d = datetime.fromtimestamp(ms / 1000.0, KST)
    n = datetime.fromtimestamp(now_ms / 1000.0, KST)
    t = d.strftime('%H:%M')
    if d.date() == n.date():
        return t
    if (d.date() - n.date()).days == 1:
        return '익일 ' + t
    return '%d/%d %s' % (d.month, d.day, t)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def parse_low_boards(app):
    i = app.find('var LOW_BOARD_RAW = [')
    j = app.find('];', i)
    rows = re.findall(r"\[\s*'([^']*)'\s*,\s*'([^']*)'", app[i:j])
    return {('L%02d' % (k + 1)): (r[0], r[1]) for k, r in enumerate(rows)}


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


def expected_progress(state, rid, wk):
    places = {p['id']: p for p in state['placements']}
    apps = [a for a in state['apps']
            if a.get('status') not in VOID and (a.get('round') == rid or (a.get('postStart') or '')[:10] == wk)]
    out = {'ids': [a['id'] for a in apps], 'apps': len(apps), 'rows': 0,
           'prepApps': 0, 'prepRows': 0, 'delivApps': 0, 'delivRows': 0, 'awQty': 0, 'rowsById': {}}
    for a in apps:
        rp = rows_of(a)
        out['rowsById'][a['id']] = len(rp)
        aw = a.get('awardedQty')
        if aw is not None:
            out['awQty'] += int(aw or 0)
        elif a.get('assignedPlaces') or a.get('assignedTo'):
            out['awQty'] += len(rp)
        if not rp:
            continue
        out['rows'] += len(rp)
        prep = bool(a.get('locPrep'))
        deliv = bool(a.get('delivered'))
        if prep:
            out['prepApps'] += 1
            out['prepRows'] += len(rp)
        if deliv:
            out['delivApps'] += 1
            out['delivRows'] += len(rp)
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
        for oi in OLD:
            if oi in s:
                old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개 · ?v= %d곳) %s' % (nv, VER), len(pages) == 33 and nv == 97 and not bad, (len(pages), nv, bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % '/'.join(OLD), not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    al = open(os.path.join(ROOT, 'admin-loc.html'), encoding='utf-8').read()
    others = [os.path.basename(f) for f in pages if os.path.basename(f) != 'admin-loc.html' and 'locFloatBar' in open(f, encoding='utf-8').read()]
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r173.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r173.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — r173 종료 예정시간 상수: 기본 120초 · 클램프 15~900초 · 최소 경과 1분',
        'var LOC_ETA_DEFAULT_SEC = 120;' in app and 'var LOC_ETA_MIN_SEC = 15;' in app
        and 'var LOC_ETA_MAX_SEC = 900;' in app and 'var LOC_ETA_MIN_SPAN_MS = 60000;' in app
        and 'var rem = pg.rows - pg.prep.rows;' in app
        and 'function locEtaInfo(pg, nowMs)' in app)
    chk("app.js — 종료 예정 문구: '⏱️ 종료 예정 ' + hhmm · '실측 매당 N분' · '예상(매당 2분)' · '⏱️ 완료!'/'100% 완료'",
        "out.main = '⏱️ 종료 예정 ' + out.hhmm;" in app
        and "? ('실측 매당 ' + (Math.round((out.secPerRow / 60) * 10) / 10) + '분')" in app
        and ": '예상(매당 2분)';" in app
        and "out.main = '⏱️ 완료!'; out.sub = '100% 완료';" in app
        and 'if (ts.length >= 2 && span >= LOC_ETA_MIN_SPAN_MS && doneRows > 0)' in app
        and 'out.secPerRow = Math.max(LOC_ETA_MIN_SEC, Math.min(LOC_ETA_MAX_SEC, sec));' in app)
    chk('app.js — setLocPrep: 체크 시 a.locPrepAt = Date.now() · 해제 시 delete a.locPrepAt',
        'if (a.locPrep) a.locPrepAt = Date.now();' in app and 'else delete a.locPrepAt;' in app
        and 'a.locPrepAt = a.locPrep ? nowStamp() : null;' not in app and 'function locPrepAtTxt(v)' in app)
    chk('app.js — renderLocFloat(#locFloatBar) · 광고건/설치지역 정순·역순(data-locapprev/data-locrowrev) · 매수 기준 퍼센트 · 종료 예정시간',
        'function renderLocFloat(pg, wkLabel)' in app and "var box = $('#locFloatBar');" in app
        and "locFloatRevBtns('data-locapprev', ui.locAppRev)" in app and "locFloatRevBtns('data-locrowrev', ui.locRowRev)" in app
        and "pg.prepRowPct.toFixed(1) + '%</b> <span class=\"lfb-p-s\">(' + pg.prep.rows + '/' + pg.rows + '매)</span>" in app
        and "pg.delivRowPct.toFixed(1) + '%</b> <span class=\"lfb-p-s\">(' + pg.deliv.rows + '/' + pg.rows + '매)</span>" in app
        and 'id="locFloatEta"' in app and 'renderLocFloat(pg, wkLabel);' in app)
    chk('app.js — 30초마다 종료 예정시간 갱신(setInterval 30000 · refreshLocEta) · #locProgress 안 lp-eta 한 줄',
        '}, 30000);' in app and 'function refreshLocEta()' in app and "if ($('#locFloatEta')) $('#locFloatEta').innerHTML = locFloatEtaHTML(e);" in app
        and "if ($('#locProgEta')) $('#locProgEta').innerHTML = locProgEtaHTML(e);" in app
        and 'id="locProgEta"' in app and 'locProgEtaHTML(locEtaInfo(pg))' in app)
    chk('app.js — #locInfo·#locCount 매수 기준 통일: 게첨 완료 {rows}/{rows}매 ({prepRowPct}%) · {apps}/{apps}건 (건수 퍼센트 없음)',
        "var locPrepSummary = pg.prep.rows + '/' + pg.rows + '매 (' + pg.prepRowPct.toFixed(1) + '%) · ' + pg.prep.apps + '/' + pg.apps + '건';" in app
        and "'건 · 배정 완료 ' + assignedN + '건 · 미입고 ' + locMissedCount() + '건 · 게첨 완료 ' + locPrepSummary;" in app
        and "' · 게첨 완료 ' + locPrepSummary;" in app
        and "pg.prep.apps + '/' + pg.apps + '건 (' + pg.prepPct.toFixed(1) + '%)';" not in app)
    chk('app.js — 왼쪽 목록 누적 매수·퍼센트(li-cum · locListRows · locCum) · 게시장소(locPlaceTxt/locDongTxt) · 게시동/게시열 칸 제거',
        'var locListRows = 0;' in app and 'locCum += rows.length;' in app
        and "class=\"li-sub\"><b>' + rows.length + '매</b> · <b class=\"li-cum\">누적 ' + locCum + '매 (' + cumPct.toFixed(1) + '%)</b>" in app
        and 'function locPlaceTxt(r)' in app and 'function locDongTxt(r)' in app
        and '<th class="loc-place-th">게시장소</th>' in app and '>게시동</th>' not in app and '>게시열</th>' not in app
        and "class=\"loc-addr-dong\">' + esc(locDongTxt(r))" in app and 'colspan="6"' in app)
    chk('admin-loc.html — #locFloatBar · ?v=%s · 다른 페이지에는 없음(%d개)' % (VER, len(others)),
        'id="locFloatBar"' in al and VER in al and not others, others)
    chk('style.css — .loc-float{position:fixed} · @media print #locFloatBar display:none !important · .li-cum · .loc-place · lp-eta',
        '.loc-float{position:fixed;' in css and '#locFloatBar,.loc-float{display:none !important;visibility:hidden !important}' in css
        and '.loc-item .li-sub b.li-cum{' in css and '.loc-table td.loc-place b{' in css and '.loc-progress .lp-eta{' in css
        and 'body[data-page="admin-loc"] main.main{padding-bottom:128px}' in css)
    chk('style.css — 월/화/수 요일별 행 배경(#fbe9dc/#e7f2de/#e1eef9) · print-color-adjust:exact',
        '.loc-table tr.d-mon td{background:#fbe9dc}' in css and '.loc-table tr.d-tue td{background:#e7f2de}' in css
        and '.loc-table tr.d-wed td{background:#e1eef9}' in css
        and '.loc-table tr.d-mon td,.loc-table tr.d-tue td,.loc-table tr.d-wed td{-webkit-print-color-adjust:exact;print-color-adjust:exact}' in css)
    wseq = re.findall(r"'([^']+)'", app[app.find('var WORK_ORDER_SEQ = ['):app.find('];', app.find('var WORK_ORDER_SEQ = ['))])
    chk('r168 작업지시서 순서 유지 — WORK_ORDER_SEQ 108개 · EXCEL_SEED_REV 9 그대로',
        len(wseq) == 108 and 'var EXCEL_SEED_REV = 9;' in app, len(wseq))
    chk('README r173 절 · docs/releases-r173.md · 플로팅 바/종료 예정시간/누적/게시장소 안내',
        ('r173 개정' in readme) and (VER in readme) and ('releases-r173.md' in readme)
        and ('locFloatBar' in reldoc) and ('종료 예정' in reldoc) and ('누적' in reldoc) and ('게시장소' in reldoc))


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


def J(js, *args):
    return lambda pg: pg.evaluate(js, *args)


def dom_float(pg):
    return pg.evaluate("""() => {
      const box = document.querySelector('#locFloatBar');
      if (!box) return null;
      const cs = getComputedStyle(box), r = box.getBoundingClientRect();
      const top = document.elementFromPoint(Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2));
      return { pos: cs.position, display: cs.display, z: Number(cs.zIndex) || 0,
        rect: { left: r.left, top: r.top, right: r.right, bottom: r.bottom, height: r.height, width: r.width },
        vw: window.innerWidth, vh: window.innerHeight, scrollY: window.scrollY,
        txt: box.innerText.replace(/\\s+/g, ' ').trim(),
        inBar: !!(top && top.closest && top.closest('#locFloatBar')),
        revApp: Array.from(box.querySelectorAll('[data-locapprev]')).map(b => b.getAttribute('data-locapprev') + ':' + b.className),
        revRow: Array.from(box.querySelectorAll('[data-locrowrev]')).map(b => b.getAttribute('data-locrowrev') + ':' + b.className),
        eta: (box.querySelector('#locFloatEta') ? box.querySelector('#locFloatEta').innerText.replace(/\\s+/g, ' ').trim() : ''),
        etaMain: (box.querySelector('.lfb-eta-m') ? box.querySelector('.lfb-eta-m').textContent : ''),
        etaSub: (box.querySelector('.lfb-eta-s') ? box.querySelector('.lfb-eta-s').textContent : '') };
    }""")


def dom_chips(pg):
    return pg.evaluate("""() => ({
      app: Array.from(document.querySelectorAll('#locRevChips [data-locapprev]')).map(b => b.getAttribute('data-locapprev') + ':' + b.className),
      row: Array.from(document.querySelectorAll('#locRevChips [data-locrowrev]')).map(b => b.getAttribute('data-locrowrev') + ':' + b.className),
      txt: (document.querySelector('#locRevChips') ? document.querySelector('#locRevChips').innerText.replace(/\\s+/g, ' ').trim() : '')
    })""")


def dom_items(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#locList .loc-item')).map(e => ({
      id: e.getAttribute('data-locpick'), rows: Number(e.getAttribute('data-locrows')),
      cum: Number(e.getAttribute('data-loccum')), pct: e.getAttribute('data-loccumpct'),
      sub: (e.querySelector('.li-sub') ? e.querySelector('.li-sub').innerText.replace(/\\s+/g, ' ').trim() : ''),
      txt: e.innerText.replace(/\\s+/g, ' ').trim() }))""")


def dom_rows(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#locDetail table tbody tr')).map(tr => {
      const b = tr.querySelector('td.loc-place b');
      const day = tr.querySelector('.loc-day-tag');
      const td = tr.querySelector('td');
      return { cls: tr.className, place: b ? b.textContent.trim() : '', day: day ? day.textContent.trim() : '',
        bg: td ? getComputedStyle(td).backgroundColor : '', pca: td ? getComputedStyle(td).printColorAdjust : '',
        addrDong: (tr.querySelector('.loc-addr-dong') ? tr.querySelector('.loc-addr-dong').textContent.trim() : ''),
        cells: tr.children.length };
    })""")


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
    e51 = expected_progress(st0, '2026-W51', '2026-12-28')

    pg.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
    wait_sync(pg)
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
    chk('admin-loc 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, V0[0]),
        (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0], (src, sync.get('version')))
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(600)
    pg.evaluate("(wk) => SEOSAN_VERIFY.locWeek(wk)", '2026-12-28')
    pg.wait_for_timeout(600)

    # ---------- 4) 플로팅 바 — fixed · viewport · 스크롤 ----------
    f0 = dom_float(pg)
    chk('플로팅 바 #locFloatBar — position:fixed · display 유지 · z-index 65 · viewport 하단 안에 떠 있음',
        f0 and f0['pos'] == 'fixed' and f0['display'] != 'none' and f0['z'] >= 60
        and f0['rect']['top'] >= 0 and f0['rect']['bottom'] <= f0['vh'] and f0['rect']['height'] >= 30
        and f0['rect']['bottom'] >= f0['vh'] - 60 and f0['inBar'], f0)
    pg.evaluate("window.scrollTo(0, 1100)")
    pg.wait_for_timeout(300)
    f1 = dom_float(pg)
    hdr = pg.evaluate("(() => { const h = document.querySelector('header.site-header'); if (!h) return null; const r = h.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, pos: getComputedStyle(h).position }; })()")
    topbtn = pg.evaluate("""() => { const b = document.querySelector('#btnTop'); if (!b) return null; const r = b.getBoundingClientRect(); const cs = getComputedStyle(b);
      return { hidden: b.hasAttribute('hidden') || cs.display === 'none', left: r.left, top: r.top, right: r.right, bottom: r.bottom }; }""")
    def overlap(a, b):
        return not (a['right'] <= b['left'] or b['right'] <= a['left'] or a['bottom'] <= b['top'] or b['bottom'] <= a['top'])
    chk('스크롤(scrollY=%d) 뒤에도 플로팅 바는 같은 자리·viewport 안 (fixed) · 화면 가운데가 바 자체' % f1['scrollY'],
        f1['pos'] == 'fixed' and abs(f1['rect']['top'] - f0['rect']['top']) < 1 and abs(f1['rect']['bottom'] - f0['rect']['bottom']) < 1
        and f1['rect']['top'] >= 0 and f1['rect']['bottom'] <= f1['vh'] and f1['inBar'] and f1['scrollY'] >= 1000,
        (f0['rect'], f1['rect'], f1['scrollY'], f1['inBar']))
    chk('플로팅 바가 머리말(.site-header)·「맨 위로」(#btnTop)와 겹치지 않음',
        hdr is not None and (hdr['bottom'] <= f1['rect']['top'] or hdr['top'] >= f1['rect']['bottom'])
        and (topbtn is None or topbtn['hidden'] or not overlap(topbtn, f1['rect'])), (hdr, topbtn, f1['rect']))
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(200)

    # ---------- 4) 플로팅 바 텍스트 — 퍼센트(매수) · 종료 예정시간 ----------
    p_float = '사전준비 %.1f%% (%d/%d매)' % (e51['prepPct'], e51['prepRows'], e51['rows'])
    d_float = '입고 %.1f%% (%d/%d매)' % (e51['delivPct'], e51['delivRows'], e51['rows'])
    now0 = pg.evaluate("Date.now()")
    e0 = pg.evaluate("(n) => SEOSAN_VERIFY.locEta(n)", now0)
    exp_at0 = now0 + (e51['rows'] - e51['prepRows']) * 120 * 1000
    exp_hhmm0 = clock_txt(exp_at0, now0)
    chk('플로팅 바 문구 — 광고건/설치지역 [↕ 정순][↕ 역순] · %s · %s' % (p_float, d_float),
        all(x in f0['txt'] for x in ['광고건', '설치지역', '↕ 정순', '↕ 역순', p_float, d_float]),
        f0['txt'][:300])
    chk('종료 예정시간(기본 매당 2분) — rem %d매 · secPerRow 120초 · at = now + %d×120초 · %s (독립 계산 KST HH:MM 일치)' % (
        e51['rows'] - e51['prepRows'], e51['rows'] - e51['prepRows'], exp_hhmm0),
        e0['mode'] == 'base' and e0['rem'] == e51['rows'] - e51['prepRows'] and e0['secPerRow'] == 120
        and e0['at'] == exp_at0 and e0['hhmm'] == exp_hhmm0 and e0['main'] == '⏱️ 종료 예정 ' + exp_hhmm0
        and e0['sub'] == '예상(매당 2분)' and e0['tsCount'] == 0, e0)
    chk('플로팅 바 종료 예정 칸 — "%s" + "예상(매당 2분) · 남은 %d매" (옛 문자열 locPrepAt 10건은 타임스탬프로 세지 않음)' % (
        '⏱️ 종료 예정 ' + exp_hhmm0, e51['rows'] - e51['prepRows']),
        ('⏱️ 종료 예정 ' + exp_hhmm0) in f0['eta'] and '예상(매당 2분)' in f0['eta'] and ('남은 %d매' % (e51['rows'] - e51['prepRows'])) in f0['eta'],
        f0['eta'])
    prog_eta = pg.evaluate("(document.querySelector('#locProgEta') ? document.querySelector('#locProgEta').innerText.replace(/\\s+/g, ' ').trim() : '')")
    chk('#locProgress 안 lp-eta 한 줄 — 같은 종료 예정 시각 · 예상(매당 2분) · 남은 매수',
        ('⏱️ 종료 예정 ' + exp_hhmm0) in prog_eta and '예상(매당 2분)' in prog_eta
        and ('남은 %d매' % (e51['rows'] - e51['prepRows'])) in prog_eta, prog_eta)

    # ---------- 5) 상단 요약 매수 기준 통일 ----------
    info = pg.evaluate("document.querySelector('#locInfo').textContent")
    cnt = pg.evaluate("document.querySelector('#locCount').textContent")
    want_sum = '게첨 완료 %d/%d매 (%.1f%%) · %d/%d건' % (e51['prepRows'], e51['rows'], e51['prepPct'], e51['prepApps'], e51['apps'])
    chk('#locInfo·#locCount — "%s" (건수 %% %.1f%% 아님) · #locProgress·플로팅 바와 같은 %%' % (want_sum, e51['prepAppsPct']),
        want_sum in info and want_sum in cnt and ('%.1f%%' % e51['prepAppsPct']) not in info and ('%.1f%%' % e51['prepAppsPct']) not in cnt,
        (info, cnt))

    # ---------- 7) 왼쪽 목록 누적 매수·퍼센트 ----------
    it = dom_items(pg)
    ids_exp = [i for i in e51['ids'] if e51['rowsById'].get(i, 0) > 0]
    rows_seq = [i['rows'] for i in it]
    cum = 0
    cum_ok = True
    for k, x in enumerate(it):
        cum += x['rows']
        if x['cum'] != cum or abs(float(x['pct']) - pct(cum, e51['rows'])) > 1e-9:
            cum_ok = False
        if ('누적 %d매 (%.1f%%)' % (cum, pct(cum, e51['rows']))) not in x['sub']:
            cum_ok = False
    chk('왼쪽 목록 누적 — %d건 · 건별 매수 합 %d매 = %d매 · 순서대로 누적 · 마지막 건 "누적 %d매 (100.0%%)"' % (
        len(it), sum(rows_seq), e51['rows'], e51['rows']),
        len(it) == e51['apps'] and sum(rows_seq) == e51['rows'] and cum_ok
        and it[-1]['cum'] == e51['rows'] and it[-1]['pct'] == '100.0' and ('누적 %d매 (100.0%%)' % e51['rows']) in it[-1]['txt'],
        (len(it), sum(rows_seq), it[-1]['txt'] if it else None))
    chk('왼쪽 목록 — 처음 몇 건 독립 계산과 일치 (1번 %d매 누적 %d매 %.1f%% · 2번 %d매 누적 %d매 %.1f%%)' % (
        it[0]['rows'], it[0]['rows'], pct(it[0]['rows'], e51['rows']), it[1]['rows'], it[0]['rows'] + it[1]['rows'],
        pct(it[0]['rows'] + it[1]['rows'], e51['rows'])),
        it[0]['cum'] == it[0]['rows'] and it[1]['cum'] == it[0]['rows'] + it[1]['rows']
        and abs(float(it[1]['pct']) - pct(it[1]['cum'], e51['rows'])) < 1e-9
        and '누적 %d매 (%.1f%%)' % (it[1]['cum'], pct(it[1]['cum'], e51['rows'])) in it[1]['sub'], it[:2])

    # ---------- 6) 정순/역순 양방향 동기화 (플로팅 바 → #locRevChips) ----------
    d0 = dom_rows(pg)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
    pg.wait_for_timeout(300)
    d_base = dom_rows(pg)
    pg.click('#locFloatBar [data-locapprev="1"]')
    pg.wait_for_timeout(350)
    it_rev = dom_items(pg)
    chips1 = dom_chips(pg)
    f_rev = dom_float(pg)
    chk('플로팅 바 [광고건 ↕ 역순] 클릭 → ui.locAppRev=true · 목록 역순 · #locRevChips·플로팅 바 모두 역순 활성',
        pg.evaluate("SEOSAN_VERIFY.locAppRev()") is True
        and [x['id'] for x in it_rev] == [x['id'] for x in reversed(it)]
        and any(x.startswith('1:') and 'active' in x for x in chips1['app'])
        and any(x.startswith('1:') and 'lfb-btn on' in x for x in f_rev['revApp'])
        and any(x.startswith('0:') and 'active' not in x for x in chips1['app'])
        and '(광고건 ↕ 역순)' in pg.evaluate("document.querySelector('#locCount').textContent"),
        (chips1['app'], f_rev['revApp']))
    chk('광고건 역순 — 목록 순서가 뒤집히고 누적도 새 순서대로 다시 계산 (마지막 건 그대로 100.0%)',
        [x['rows'] for x in it_rev] == list(reversed(rows_seq))
        and all(it_rev[k]['cum'] == sum(x['rows'] for x in it_rev[:k + 1]) for k in range(len(it_rev)))
        and it_rev[-1]['cum'] == e51['rows'] and it_rev[-1]['pct'] == '100.0',
        (it_rev[:3], it_rev[-1] if it_rev else None))
    pg.click('#locFloatBar [data-locrowrev="1"]')
    pg.wait_for_timeout(350)
    d_rowrev = dom_rows(pg)
    chips2 = dom_chips(pg)
    f_rowrev = dom_float(pg)
    chk('플로팅 바 [설치지역 ↕ 역순] 클릭 → 상세 표 행 역순 · #locRevChips·플로팅 바 모두 활성 · 광고건 역순과 독립',
        pg.evaluate("SEOSAN_VERIFY.locRowRev()") is True
        and [r['place'] for r in d_rowrev] == [r['place'] for r in reversed(d_base)]
        and any(x.startswith('1:') and 'active' in x for x in chips2['row'])
        and any(x.startswith('1:') and 'lfb-btn on' in x for x in f_rowrev['revRow'])
        and pg.evaluate("SEOSAN_VERIFY.locAppRev()") is True,
        (chips2['row'], f_rowrev['revRow']))
    pg.click('#locRevChips [data-locapprev="0"]')
    pg.wait_for_timeout(350)
    f_back = dom_float(pg)
    chips3 = dom_chips(pg)
    chk('#locRevChips [광고건 ↕ 정순] 클릭 → 플로팅 바 광고건도 정순으로 활성 · 목록 원래 순서 (양방향 동기화)',
        pg.evaluate("SEOSAN_VERIFY.locAppRev()") is False
        and any(x.startswith('0:') and 'lfb-btn on' in x for x in f_back['revApp'])
        and any(x.startswith('0:') and 'active' in x for x in chips3['app'])
        and [x['id'] for x in dom_items(pg)] == [x['id'] for x in it],
        (f_back['revApp'], chips3['app']))
    pg.click('#locRevChips [data-locrowrev="0"]')
    pg.wait_for_timeout(350)
    f_back2 = dom_float(pg)
    chk('#locRevChips [설치지역 ↕ 정순] 클릭 → 플로팅 바 설치지역도 정순 · 상세 표 원래 행 순서',
        pg.evaluate("SEOSAN_VERIFY.locRowRev()") is False
        and any(x.startswith('0:') and 'lfb-btn on' in x for x in f_back2['revRow'])
        and [r['place'] for r in dom_rows(pg)] == [r['place'] for r in d_base]
        and f_back2['pos'] == 'fixed', (f_back2['revRow'],))

    # ---------- 7-2) 요일 필터 — 목록 총 매수 기준 누적 ----------
    pg.click('#locDayChips [data-locday="월"]')
    pg.wait_for_timeout(400)
    it_mon = dom_items(pg)
    mon_total = sum(x['rows'] for x in it_mon)
    mon_ok = all(it_mon[k]['cum'] == sum(x['rows'] for x in it_mon[:k + 1]) for k in range(len(it_mon)))
    chk('요일 필터(월요일) — 목록 %d건 총 %d매 기준으로 누적 · 마지막 건 "누적 %d매 (100.0%%)" · #locProgress 는 그대로 423매' % (
        len(it_mon), mon_total, mon_total),
        len(it_mon) < len(it) and mon_total == sum(x['rows'] for x in it_mon) and mon_total < e51['rows'] and mon_ok
        and it_mon[-1]['cum'] == mon_total and it_mon[-1]['pct'] == '100.0'
        and pg.evaluate("SEOSAN_VERIFY.locProgress()")['rows'] == e51['rows'],
        (len(it_mon), mon_total, it_mon[-1] if it_mon else None))
    pg.click('#locDayChips [data-locday=""]')
    pg.wait_for_timeout(350)
    chk('요일 필터 해제 — 목록·누적 원래대로 (%d건 · 마지막 누적 %d매 100.0%%)' % (len(it), e51['rows']),
        len(dom_items(pg)) == len(it) and dom_items(pg)[-1]['cum'] == e51['rows'])

    # ---------- 8) 오른쪽 표 — 게시장소 붙임 · 요일 행 색 ----------
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
    pg.wait_for_timeout(300)
    d138 = dom_rows(pg)
    chk('설치코스 표 — 게시장소가 게시대+동+단 붙은 한 칸: 잠홍삼거리B3 · 코아루삼거리(후문)B2 · 세무서사거리D1 · 캐슬아파트 입구B3 · 예천사거리B3',
        [r['place'] for r in d138] == ['잠홍삼거리B3', '코아루삼거리(후문)B2', '세무서사거리D1', '캐슬아파트 입구B3', '예천사거리B3']
        and all(r['cells'] == 6 for r in d138) and [r['day'] for r in d138] == ['월', '월', '화', '화', '화'],
        [r['place'] for r in d138])
    thead = pg.evaluate("document.querySelector('#locDetail table thead').innerText.replace(/\\s+/g, ' ').trim()")
    chk('표 머리글 — 순번 · 설치요일 · 게시장소 · 게시기간 · 입고확인 (게시동/게시열 칸 없음 · 주소 칸은 접힘)',
        all(x in thead for x in ['순번', '설치요일', '게시장소', '게시기간', '입고확인'])
        and '게시동' not in thead and '게시열' not in thead, thead)
    chk('요일별 행 클래스 d-mon/d-mon/d-tue/d-tue/d-tue · 배경색 월 %s · 화 %s (서로 다름)' % (COL_MON, COL_TUE),
        [r['cls'].split()[0] for r in d138] == ['d-mon', 'd-mon', 'd-tue', 'd-tue', 'd-tue']
        and d138[0]['bg'] == COL_MON and d138[1]['bg'] == COL_MON and d138[2]['bg'] == COL_TUE
        and d138[0]['bg'] != d138[2]['bg'] and d138[2]['pca'] == 'exact', [(r['cls'], r['bg'], r['pca']) for r in d138])
    chk('괄호 부연은 주소·위치설명 칸(.loc-addr-dong)으로 — 세무서사거리 (세무서사거리 석남) D동 · D1 1단',
        any('세무서사거리 (세무서사거리 석남) D동' in r['addrDong'] and 'D1 1단' in r['addrDong'] for r in d138),
        [r['addrDong'] for r in d138])
    # 수요일 행이 있는 건 — 수요일 클래스·배경 확인
    wed = pg.evaluate("""() => { const V = SEOSAN_VERIFY; let hit = '';
      V.locBaseIds().some(function (id) { if (V.locRows(id).some(r => r.day === '수')) { hit = id; return true; } return false; });
      return hit; }""")
    if wed:
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", wed)
        pg.wait_for_timeout(300)
        dw = dom_rows(pg)
        weds = [r for r in dw if r['cls'].split()[0] == 'd-wed']
        chk('수요일 행 — d-wed 클래스 · 배경색 %s · 화요일 행과 구분' % COL_WED,
            len(weds) >= 1 and all(r['bg'] == COL_WED and r['pca'] == 'exact' for r in weds)
            and all(r['bg'] in (COL_MON, COL_TUE, COL_WED) for r in dw), dw[:4])
    else:
        chk('수요일 행 테스트 케이스 확보', False, '2026-12-28 주차 수요일 행 없음')
    # 단일 동 게시대 표기 — 게시대명 + N단
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-132')
    pg.wait_for_timeout(300)
    d132 = dom_rows(pg)
    chk('동 구분 없는 1동짜리 게시대 — 게시대명 + N단: 국립농산물품질관리원5단',
        any(r['place'] == '국립농산물품질관리원5단' for r in d132), [r['place'] for r in d132])
    chk('붙여 쓴 게시장소에 괄호 부연·B동 표기가 본 칸에 없음 (잠홍삼거리B3 등) — 부연은 주소 칸에만',
        all(' (' not in r['place'] and '동' not in r['place'] and '단' not in r['place'] for r in d138),
        [r['place'] for r in d138])
    shot(pg, 'local_admin-loc_r173_w51_table.png')

    # ---------- 9) 사전준비 체크 — locPrepAt 기록 · 즉시 갱신 ----------
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
    pg.wait_for_timeout(200)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
    cand = pg.evaluate("""() => { const V = SEOSAN_VERIFY, st = V.state(); let best = '';
      V.locBaseIds().forEach(function (id) { const a = st.apps.filter(x => x.id === id)[0];
        if (a && !a.locPrep && !a.delivered && V.locRows(id).length === 30) best = id; });
      return best; }""")
    r30 = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).length", cand) if cand else 0
    if cand:
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", cand)
        pg.wait_for_timeout(300)
        t_click = pg.evaluate("Date.now()")
        pg.click('#locDetail .loc-prep input[data-locprep]')
        pg.wait_for_timeout(500)
        a_after = pg.evaluate("""(id) => { const a = SEOSAN_VERIFY.state().apps.filter(x => x.id === id)[0];
          return { locPrep: !!a.locPrep, ts: a.locPrepAt, type: typeof a.locPrepAt }; }""", cand)
        pg_after = pg.evaluate("SEOSAN_VERIFY.locProgress()")
        f_prep = dom_float(pg)
        info2 = pg.evaluate("document.querySelector('#locInfo').textContent")
        now2 = pg.evaluate("Date.now()")
        e2 = pg.evaluate("(n) => SEOSAN_VERIFY.locEta(n)", now2)
        exp_p = pct(e51['prepRows'] + r30, e51['rows'])
        exp_rem2 = e51['rows'] - (e51['prepRows'] + r30)
        chk('사전준비 체크(%s · %d매) — locPrep=true · locPrepAt 숫자(ms) 기록 (클릭 시각과 5초 이내)' % (cand, r30),
            a_after['locPrep'] is True and a_after['type'] == 'number'
            and abs(a_after['ts'] - t_click) <= 5000 and a_after['ts'] > 1e12, a_after)
        chk('체크 직후 — 플로팅 바 "사전준비 %.1f%% (%d/%d매)" · #locInfo "%s" 즉시 갱신' % (
            exp_p, e51['prepRows'] + r30, e51['rows'], '게첨 완료 %d/%d매 (%.1f%%) · %d/%d건' % (
                e51['prepRows'] + r30, e51['rows'], exp_p, e51['prepApps'] + 1, e51['apps'])),
            ('사전준비 %.1f%% (%d/%d매)' % (exp_p, e51['prepRows'] + r30, e51['rows'])) in f_prep['txt']
            and ('게첨 완료 %d/%d매 (%.1f%%) · %d/%d건' % (e51['prepRows'] + r30, e51['rows'], exp_p, e51['prepApps'] + 1, e51['apps'])) in info2
            and pg_after['prep']['rows'] == e51['prepRows'] + r30, (f_prep['txt'][:200], info2))
        chk('체크 직후 — 타임스탬프 1건이라 아직 실측 아님(기본 매당 2분) · 남은 %d매로 예정시각 재계산' % exp_rem2,
            e2['tsCount'] == 1 and e2['mode'] == 'base' and e2['rem'] == exp_rem2 and e2['secPerRow'] == 120
            and e2['at'] == now2 + exp_rem2 * 120 * 1000 and e2['hhmm'] == clock_txt(e2['at'], now2)
            and e2['main'] in f_prep['eta'] and ('남은 %d매' % exp_rem2) in f_prep['eta'], e2)
        prep_txt = pg.evaluate("document.querySelector('#locDetail .loc-prep').innerText.replace(/\\s+/g, ' ').trim()")
        chk('상세 사전준비 칸 — 숫자 타임스탬프를 "YYYY-MM-DD HH:MM"으로 표시 (원시 숫자 아님)',
            bool(re.search(r'사무국 확인 \d{4}-\d{2}-\d{2} \d{2}:\d{2}', prep_txt)) and str(a_after['ts']) not in prep_txt, prep_txt[:120])
        shot(pg, 'local_admin-loc_r173_prep.png')
        pg.click('#locDetail .loc-prep input[data-locprep]')
        pg.wait_for_timeout(500)
        a_reset = pg.evaluate("""(id) => { const a = SEOSAN_VERIFY.state().apps.filter(x => x.id === id)[0];
          return { locPrep: !!a.locPrep, has: ('locPrepAt' in a), ts: a.locPrepAt }; }""", cand)
        f_back3 = dom_float(pg)
        chk('사전준비 해제 — locPrep=false · locPrepAt 삭제(키 없음) · 플로팅 바 %.1f%% (%d/%d매) · 원래 종료 예정시각 복귀' % (e51['prepPct'], e51['prepRows'], e51['rows']),
            a_reset['locPrep'] is False and a_reset['has'] is False
            and ('사전준비 %.1f%% (%d/%d매)' % (e51['prepPct'], e51['prepRows'], e51['rows'])) in f_back3['txt']
            and ('남은 %d매' % (e51['rows'] - e51['prepRows'])) in f_back3['eta'], (a_reset, f_back3['eta']))
    else:
        chk('사전준비 체크 30매 건 테스트 케이스 확보', False, '30매 미입고·미준비 건 없음')

    # ---------- 10) 실측 페이스 · 클램프 · 완료 ----------
    ones = pg.evaluate("""() => { const V = SEOSAN_VERIFY, st = V.state(); const out = [];
      V.locBaseIds().forEach(function (id) { const a = st.apps.filter(x => x.id === id)[0];
        if (a && !a.locPrep && !a.delivered && V.locRows(id).length === 1) out.push(id); });
      return out.slice(0, 3); }""")
    if len(ones) >= 2 and cand:
        a1, a2 = ones[0], ones[1]
        t0 = pg.evaluate("Date.now()") - 600000
        pg.evaluate("""([a1, a2, t0]) => { const V = SEOSAN_VERIFY, st = V.state();
          const f = id => st.apps.filter(x => x.id === id)[0];
          f(a1).locPrep = true; f(a1).locPrepAt = t0;
          f(a2).locPrep = true; f(a2).locPrepAt = t0 + 300000;
          V.locHtml(); return true; }""", [a1, a2, t0])
        pg.wait_for_timeout(300)
        now3 = pg.evaluate("Date.now()")
        e3 = pg.evaluate("(n) => SEOSAN_VERIFY.locEta(n)", now3)
        rem3 = e51['rows'] - (e51['prepRows'] + 2)
        f3 = dom_float(pg)
        chk('실측 페이스 — 타임스탬프 2건(5분 간격) · 완료 2매 · 300초 ÷ 2매 = 150초/매 → "실측 매당 2.5분" · 예정시각 = now + %d×150초 (%s)' % (
            rem3, clock_txt(now3 + rem3 * 150 * 1000, now3)),
            e3['mode'] == 'measured' and e3['tsCount'] == 2 and e3['doneWithTs'] == 2 and e3['spanMs'] == 300000
            and e3['secPerRow'] == 150 and e3['rem'] == rem3
            and e3['sub'] == '실측 매당 2.5분' and e3['at'] == now3 + rem3 * 150 * 1000
            and e3['hhmm'] == clock_txt(e3['at'], now3) and e3['main'] == '⏱️ 종료 예정 ' + e3['hhmm']
            and e3['main'] in f3['eta'] and '실측 매당 2.5분' in f3['eta'], e3)
        # 낮은 쪽 클램프 — 30매 + 1매 + 1매, 90초 간격 → 2.8초/매 → 15초/매로 클램프
        t1 = now3 - 120000
        pg.evaluate("""([a0, a1, a2, t1]) => { const V = SEOSAN_VERIFY, st = V.state();
          const f = id => st.apps.filter(x => x.id === id)[0];
          f(a0).locPrep = true; f(a0).locPrepAt = t1;
          f(a1).locPrep = true; f(a1).locPrepAt = t1 + 60000;
          f(a2).locPrep = true; f(a2).locPrepAt = t1 + 90000;
          V.locHtml(); return true; }""", [cand, a1, a2, t1])
        pg.wait_for_timeout(300)
        e4 = pg.evaluate("(n) => SEOSAN_VERIFY.locEta(n)", pg.evaluate("Date.now()"))
        chk('클램프(낮음) — 90초 ÷ 32매 = 2.8초/매 → 15초/매 · 실측 매당 %s분' % js1(15 / 60),
            e4['mode'] == 'measured' and e4['doneWithTs'] == 32 and e4['spanMs'] == 90000
            and e4['secPerRow'] == 15 and e4['sub'] == '실측 매당 %s분' % js1(15 / 60), e4)
        # 높은 쪽 클램프 — 1매 × 2, 1시간 간격 → 1800초/매 → 900초/매
        t2 = pg.evaluate("Date.now()") - 3600000
        pg.evaluate("""([a0, a1, a2, t2]) => { const V = SEOSAN_VERIFY, st = V.state();
          const f = id => st.apps.filter(x => x.id === id)[0];
          f(a0).locPrep = false; delete f(a0).locPrepAt;
          f(a1).locPrep = true; f(a1).locPrepAt = t2;
          f(a2).locPrep = true; f(a2).locPrepAt = t2 + 3600000;
          V.locHtml(); return true; }""", [cand, a1, a2, t2])
        pg.wait_for_timeout(300)
        e5 = pg.evaluate("(n) => SEOSAN_VERIFY.locEta(n)", pg.evaluate("Date.now()"))
        chk('클램프(높음) — 3600초 ÷ 2매 = 1800초/매 → 900초/매 · 실측 매당 %s분' % js1(900 / 60),
            e5['mode'] == 'measured' and e5['doneWithTs'] == 2 and e5['spanMs'] == 3600000
            and e5['secPerRow'] == 900 and e5['sub'] == '실측 매당 %s분' % js1(900 / 60), e5)
        # 원복
        pg.evaluate("""([a1, a2]) => { const V = SEOSAN_VERIFY, st = V.state();
          [a1, a2].forEach(function (id) { const a = st.apps.filter(x => x.id === id)[0]; a.locPrep = false; delete a.locPrepAt; });
          V.locHtml(); return true; }""", [a1, a2])
        pg.wait_for_timeout(300)
        chk('실측 테스트 원복 — 사전준비 %d/%d매 (%.1f%%) · 기본(예상) 모드로 복귀' % (e51['prepRows'], e51['rows'], e51['prepPct']),
            pg.evaluate("SEOSAN_VERIFY.locProgress().prep.rows") == e51['prepRows']
            and pg.evaluate("SEOSAN_VERIFY.locEta().mode") == 'base')
    else:
        chk('실측 페이스 테스트 케이스(1매 건 2개) 확보', False, (len(ones), cand))

    # 100% 완료
    pg.evaluate("""() => { const V = SEOSAN_VERIFY, st = V.state(); window.__locOrig = {};
      V.locBaseIds().forEach(function (id) { const a = st.apps.filter(x => x.id === id)[0];
        window.__locOrig[id] = [!!a.locPrep, a.locPrepAt]; a.locPrep = true; a.locPrepAt = Date.now(); });
      V.locHtml(); return true; }""")
    pg.wait_for_timeout(300)
    e_done = pg.evaluate("(n) => SEOSAN_VERIFY.locEta(n)", pg.evaluate("Date.now()"))
    f_done = dom_float(pg)
    prog_done = pg.evaluate("document.querySelector('#locProgEta').innerText.replace(/\\s+/g, ' ').trim()")
    chk('100% 완료 — rem 0 → "⏱️ 완료!" · "100% 완료" · 사전준비 100.0% (423/423매) · #locProgress 한 줄도 "⏱️ 완료!"',
        e_done['mode'] == 'done' and e_done['rem'] == 0 and e_done['main'] == '⏱️ 완료!' and e_done['sub'] == '100% 완료'
        and '⏱️ 완료!' in f_done['txt'] and '100% 완료' in f_done['txt']
        and ('사전준비 100.0%% (%d/%d매)' % (e51['rows'], e51['rows'])) in f_done['txt']
        and '⏱️ 완료!' in prog_done, (e_done, f_done['txt'][:200], prog_done))
    pg.evaluate("""() => { const V = SEOSAN_VERIFY, st = V.state();
      V.locBaseIds().forEach(function (id) { const a = st.apps.filter(x => x.id === id)[0]; const o = window.__locOrig[id];
        if (o[0]) { a.locPrep = true; a.locPrepAt = o[1]; } else { a.locPrep = false; delete a.locPrepAt; } });
      delete window.__locOrig; V.locHtml(); return true; }""")
    pg.wait_for_timeout(300)
    chk('완료 테스트 원복 — 사전준비 %d/%d매 (%.1f%%) · 예상(매당 2분)으로 복귀' % (e51['prepRows'], e51['rows'], e51['prepPct']),
        pg.evaluate("SEOSAN_VERIFY.locProgress().prep.rows") == e51['prepRows']
        and ('사전준비 %.1f%% (%d/%d매)' % (e51['prepPct'], e51['prepRows'], e51['rows'])) in dom_float(pg)['txt']
        and '예상(매당 2분)' in dom_float(pg)['eta'])

    # ---------- 11) 인쇄 ----------
    pg.evaluate("window.scrollTo(0, 300)")
    pg.emulate_media(media='print')
    pg.wait_for_timeout(200)
    pr_float = pg.evaluate("(() => { const b = document.querySelector('#locFloatBar'); const cs = getComputedStyle(b); return { display: cs.display, vis: cs.visibility }; })()")
    pg.evaluate("document.body.classList.add('print-loc')")
    pr_float2 = pg.evaluate("getComputedStyle(document.querySelector('#locFloatBar')).display")
    pr_rows = dom_rows(pg)
    pg.evaluate("document.body.classList.remove('print-loc')")
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(200)
    chk('인쇄(@media print · body.print-loc)에서 플로팅 바는 display:none !important — 종이에 나오지 않음',
        pr_float['display'] == 'none' and pr_float2 == 'none', (pr_float, pr_float2))
    scr_float = dom_float(pg)
    chk('인쇄 미리보기 해제(media=screen) — 플로팅 바 다시 fixed로 표시',
        scr_float['display'] != 'none' and scr_float['pos'] == 'fixed', scr_float['display'])

    # ---------- 12) 타이머 갱신 함수 · 콘솔 오류 · 공용 DB ----------
    hook = pg.evaluate("""() => { const before = document.querySelector('#locFloatEta').innerText.replace(/\\s+/g, ' ').trim();
      const ok = SEOSAN_VERIFY.locRefreshEta(); const after = document.querySelector('#locFloatEta').innerText.replace(/\\s+/g, ' ').trim();
      return { ok, before, after }; }""")
    e_now = pg.evaluate("SEOSAN_VERIFY.locEta()")
    chk('종료 예정시간 갱신 함수(refreshLocEta) — 호출 시 플로팅 바 종료 예정 칸을 지금 기준으로 다시 그림',
        hook['ok'] is True and ('⏱️ 종료 예정 ' in hook['after'] or '⏱️ 완료!' in hook['after'])
        and hook['after'] == (hook['before'] if '⏱️ 종료 예정 ' not in hook['after'] else hook['after'])
        and e_now['main'] in hook['after'], hook)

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
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 199)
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
    print('\n=== r173 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
