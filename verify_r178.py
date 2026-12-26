# -*- coding: utf-8 -*-
"""r178 검증 — 게시위치(admin-loc) 자리별 미입고(부족) 체크 + 입고 화면(admin-deliver) 부분입고 표시.

    python3 seosan-banner-lottery/multipage/verify_r178.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261226r178 · 구버전(20261226r177/20261226r176) 잔존 0
 2) app.js — locSlotKeyOf(pid + ':' + slot) · locMissingKeysOf · locMissingRowsOf · locMissingN · toggleLocSlotMissing
    · audit('입고', … ' 자리 미입고 표시/해제') · 게시위치 권한(canSeePage('loc')) 가드
    · toggleLocDelivered 해제 시 delete a.missingSlots · confirmDeliver 때 delete a.missingSlots
    · 왼쪽 목록 「부분입고 · N매 미입고」 배지 · 「⚠️ 미입고」 필터(data-locmissfilter · ui.locMissOnly)
    · locProgress partial 차감 · 입고 화면(admin-deliver) 「부분입고 (N매 미입고: 자리명…)」 · 검증 훅
 3) style.css — tr.loc-row-missing 경고 배경 #fff0e4 · .loc-miss-btn(.on) · .btn.xs · .tag.partial · .loc-miss-mark
    · 입고확인 열 176px(모바일 112px) · 인쇄 미입고 버튼 숨김/배지·경고 배경 유지 · r177 5줄 구분선 3px #0f172a 유지
 4) README r178 절 · docs/releases-r178.md
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단 / 메모리 상태 테스트)]
 5) admin-loc 로드 — app.js?v=20261226r178 · 기본 회차 2026-12-28 · 기준 진행률이 독립 계산과 일치
 6) 입고완료 건의 모든 자리 행 — 입고완료 배지 + 「⚠️ 미입고」 토글(data-locmissing="appId|pid:slot") · 셀 안에 버튼이 넘치지 않음
 7) 첫 자리 미입고 클릭 — 상태 missingSlots=[key] · audit · 행 경고 배경 rgb(255,240,228)·왼쪽 3px #d97706 · 「⚠️ 미입고(부족)」 배지
    · 다른 행은 그대로 · locProgress 입고 매수 -1·건수 -1·부분입고 1건 1매 · #locProgress/#locFloatBar/#locInfo/#locCount
    · 왼쪽 목록 「부분입고 · 1매 미입고」 배지 + 자리명 · 칩 「⚠️ 미입고 N」
 8) 5번째 행(5줄 구분선)도 미입고 — loc-row-5 + loc-row-missing 공존 · 입고 매수 -2 · 「부분입고 · 2매 미입고」 · 다시 눌러 해제
 9) 「미입고」 필터 칩 — 입고 전 건 + 부분입고 건 노출 · 완전 입고 건 제외 · 해제 시 전체 목록 복귀
10) 다시 불러온 화면(상태 주입) — 부분입고 표시 유지 · 입고 화면(admin-deliver.html) 「부분입고 (1매 미입고: 자리명)」 + 안내 문구
11) 재클릭 해제 — missingSlots 삭제 · 진행률 원복 · 목록 배지 입고 · audit 해제
12) 입고 확인 해제 — missingSlots 정리 · 진행률에서 그 건 전체 빠짐 · 미입고 전 건은 미입고 표시 불가 가드
13) 권한 — 게시위치 권한 없는 직책은 표시 불가(변경 없음) · 복구 후 다시 가능
14) 입고 전 건 — 자리별 미입고 버튼 없음(📦 입고확인만)
15) 인쇄 상태 — 미입고 행 경고 배경 유지 · 「⚠️ 미입고(부족)」 배지 보임 · 일반 행 「⚠️ 미입고」 토글 숨김
16) 모바일 390px — 가로 넘침 없음 · 미입고 행 경고 배경·배지 표시
17) 콘솔 오류 0 · 비GET 차단 · 공용 DB version/state 해시 그대로
"""
import copy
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
VER = '20261226r178'
OLD = ['20261226r177', '20261226r176']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r178')
V0 = [None]
H0 = [None]

VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
SEAT = ['입고대기', '입고완료', '게시중', '잔여석확정']
RID = '2026-W51'
WK = '2026-12-28'
MISS_BG = 'rgb(255, 240, 228)'
MISS_LINE = 'rgb(217, 119, 6)'
DAY_BG = {'mon': 'rgb(251, 233, 220)', 'tue': 'rgb(231, 242, 222)', 'wed': 'rgb(225, 238, 249)'}
DAY_KOR = {'mon': '월', 'tue': '화', 'wed': '수'}


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


# ---------------- 독립 계산(oracle) — JS 와 따로 구현 ----------------
def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def week_apps(state):
    return [a for a in state['apps']
            if a.get('status') not in VOID and (a.get('round') == RID or (a.get('postStart') or '')[:10] == WK)]


def valid_pids(state):
    return set(p.get('id') for p in (state.get('placements') or []))


def rows_with_slots(a, vpids):
    """locRowsOf(a) 와 같은 순서·대상 — 게시대가 placements 에 있는 행만 (pid, slot)"""
    ap = a.get('assignedPlaces') or []
    out = []
    if ap:
        for x in ap:
            if x.get('pid') in vpids:
                out.append((x.get('pid'), x.get('slot') or ''))
        return out
    if a.get('assignedTo') and a['assignedTo'] in vpids:
        out.append((a['assignedTo'], ''))
    return out


def miss_keys(a):
    return set(a['missingSlots']) if (a.get('delivered') and isinstance(a.get('missingSlots'), list)) else set()


def oracle_progress(apps, vpids):
    out = {'apps': len(apps), 'rows': 0, 'prep': {'apps': 0, 'rows': 0}, 'deliv': {'apps': 0, 'rows': 0}, 'partial': {'apps': 0, 'rows': 0}}
    for a in apps:
        rs = rows_with_slots(a, vpids)
        if not rs:
            continue
        out['rows'] += len(rs)
        if a.get('locPrep'):
            out['prep']['apps'] += 1
            out['prep']['rows'] += len(rs)
        if a.get('delivered'):
            keys = miss_keys(a)
            m = sum(1 for pid, slot in rs if (pid + ':' + slot) in keys)
            ok = len(rs) - m
            out['deliv']['rows'] += ok
            if m > 0:
                out['partial']['apps'] += 1
                out['partial']['rows'] += m
            if ok >= len(rs):
                out['deliv']['apps'] += 1
    out['delivPct'] = round(out['deliv']['apps'] / out['apps'] * 1000) / 10 if out['apps'] else 0
    out['delivRowPct'] = round(out['deliv']['rows'] / out['rows'] * 1000) / 10 if out['rows'] else 0
    return out


def oracle_missed(apps, vpids):
    n = 0
    for a in apps:
        if not (a.get('assignedPlaces') or []):
            continue
        if a.get('status') not in SEAT:
            continue
        rs = rows_with_slots(a, vpids)
        keys = miss_keys(a)
        mn = sum(1 for pid, slot in rs if (pid + ':' + slot) in keys) if a.get('delivered') else 0
        if (not a.get('delivered')) or mn > 0:
            n += 1
    return n


def oracle_filter_ids(apps, vpids):
    out = []
    for a in apps:
        rs = rows_with_slots(a, vpids)
        if not rs:
            continue
        if a.get('delivered'):
            keys = miss_keys(a)
            if any((pid + ':' + slot) in keys for pid, slot in rs):
                out.append(a['id'])
        else:
            if (a.get('assignedPlaces') or []) and a.get('status') in SEAT:
                out.append(a['id'])
    return out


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
    rel = os.path.join(ROOT, 'docs', 'releases-r178.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r178.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — 자리 키(pid + \':\' + slot) · 미입고 헬퍼(locMissingKeysOf · locMissingRowsOf · locMissingN · locMissingPlaceTxt)',
        "function locSlotKeyOf(r) { return (r.pid || '') + ':' + (r.slot || ''); }" in app
        and 'function locMissingKeysOf(a) { return (a && Array.isArray(a.missingSlots)) ? a.missingSlots : []; }' in app
        and 'function locMissingRowsOf(a) {' in app
        and 'function locMissingN(a) { return locMissingRowsOf(a).length; }' in app
        and 'function locMissingPlaceTxt(a) { return locMissingRowsOf(a).map(locPlaceTxt).join(\', \'); }' in app)
    chk('app.js — toggleLocSlotMissing: missingSlots 토글(있으면 제거·없으면 추가) · audit \'… 자리 미입고 표시/해제\' · save/renderLoc',
        'function toggleLocSlotMissing(appId, slotKey) {' in app
        and "var list = locMissingKeysOf(a).slice();" in app
        and "if (on) list.push(slotKey); else list.splice(at, 1);" in app
        and "if (list.length) a.missingSlots = list; else delete a.missingSlots;" in app
        and "audit('입고', a.id + ' ' + a.company + ' ' + slotLabel + ' 자리 미입고 ' + (on ? '표시' : '해제'));" in app
        and "var slotLabel = locPlaceTxt(row);" in app
        and "save(); renderLoc();" in app)
    chk('app.js — 권한(게시위치 canSeePage(\'loc\') · 마스터 허용) · 입고 전 건 가드',
        "if (!canSeePage('loc')) {" in app
        and "if (!a.delivered) {" in app and "먼저 📦 입고확인을 완료한 뒤 자리별 미입고를 표시할 수 있습니다." in app)
    chk('app.js — toggleLocDelivered 해제 시 delete a.missingSlots · confirmDeliver 때 delete a.missingSlots',
        "/* r178 — 입고 확인을 해제하면 자리별 미입고 표시도 깔끔히 지운다 */\n    if (!a.delivered) delete a.missingSlots;" in app
        and "/* r178 — 새로 입고확인한 건의 예전 자리별 미입고 표시는 깔끔히 지운다 */\n      delete a.missingSlots;" in app)
    chk('app.js — 오른쪽 표 자리별 토글: data-locmissing="appId|slotKey" · 「⚠️ 미입고」 버튼 · 「⚠️ 미입고(부족)」 배지 · tr.loc-row-missing',
        "data-locmissing=\"' + esc(a.id + '|' + slotKey) + '\"" in app
        and "aria-pressed=\"false\">⚠️ 미입고</button>" in app
        and "aria-pressed=\"true\">⚠️ 미입고(부족)</button>" in app
        and "var isMiss = a.delivered && missKeys.indexOf(slotKey) >= 0;" in app
        and "(isMiss ? ' loc-row-missing' : '')" in app
        and "if (el.hasAttribute('data-locmissing')) {" in app
        and "if (lmi > 0) toggleLocSlotMissing(lmk.slice(0, lmi), lmk.slice(lmi + 1));" in app)
    chk('app.js — locProgress 부분입고 차감: deliv.rows = rows - 미입고 · 완전 입고만 deliv.apps · partial 따로 집계',
        "partial: { apps: 0, rows: 0 }," in app
        and "var okRows = rows.length - missRows;" in app
        and "out.deliv.rows += okRows;" in app
        and "if (missRows > 0) { out.partial.apps += 1; out.partial.rows += missRows; }" in app
        and "if (okRows >= rows.length) out.deliv.apps += 1;" in app
        and "if (deliv && !isMiss) d.deliv += 1;" in app)
    chk('app.js — 왼쪽 목록 「부분입고 · N매 미입고」 배지(.tag.partial · .is-partial) · 자리명(.li-miss) · 「⚠️ 미입고」 필터(data-locmissfilter · ui.locMissOnly)',
        "var deliv = partial ? ('부분입고 · ' + missN + '매 미입고') : (a.delivered ? '입고' : (rows.length ? '미입고' : '—'));" in app
        and "var tagCls = partial ? 'tag partial' : (a.delivered ? 'tag' : 'tag broken');" in app
        and "(partial ? ' is-partial' : '')" in app
        and "data-locmissingn=\"' + missN + '\"" in app
        and "data-locmissfilter=\"1\"" in app
        and "if (el.hasAttribute('data-locmissfilter')) { ui.locMissOnly = !ui.locMissOnly; renderLoc(); return; }" in app
        and "if (ui.locMissOnly) {" in app
        and "if (!locMatchesWeek(a, wk, rid) || !awardedPlacesOf(a).length) return false;" in app
        and "return !a.delivered || locMissingN(a) > 0;" in app)
    chk('app.js — 진행률·플로팅 바·요약 부분입고 문구 · 입고 화면(admin-deliver) 「부분입고 (N매 미입고: 자리명…)」',
        "⚠️ 부분입고 ' + pg.partial.apps + '건 (' + pg.partial.rows + '매 미입고)</b>" in app
        and "⚠️ 부분입고 ' + pg.partial.apps + '건</span>" in app
        and "partialTxt = partialN ? ' (부분입고 ' + partialN + '건 · ' + pg.partial.rows + '매 미입고)' : '';" in app
        and "var partial = done.filter(function (a) { return locMissingN(a) > 0; });" in app
        and "'<span class=\"badge b-red\"><i></i>부분입고</span> <span class=\"dlv-miss\">(' + dlvMiss.length + '매 미입고: ' + esc(dlvMiss.map(locPlaceTxt).join(', ')) + ')</span>'" in app
        and "+ (partial.length ? ' · 부분입고 ' + partial.length + '건 (' + partialRows + '매 미입고)' : '')" in app)
    chk('app.js — 검증 훅(locMissingToggle · locMissingState · locMissFilter · locMissedCount · locDeliverToggle · locSlotKeyOf) · r177 기능 유지',
        'locMissingToggle: function (id, key) { return toggleLocSlotMissing(id, key); }' in app
        and 'locMissingState: function (id) {' in app and 'locMissFilter: function (on)' in app
        and 'locMissedCount: function () { return locMissedCount(); }' in app
        and 'locDeliverToggle: function (id) { return toggleLocDelivered(id); }' in app
        and 'function locMixPlan(rows, doneRows) {' in app and 'function locEtaInfo(pg, nowMs) {' in app
        and 'var row5 = ((i + 1) % 5 === 0);' in app)

    chk('style.css — r178: .btn.xs · .loc-miss-btn(.on) · tr.loc-row-missing 경고 배경 #fff0e4(왼쪽 3px #d97706) · .loc-miss-mark · .tag.partial · .li-miss · .lp-partial · .lfb-p-miss · .dlv-miss',
        '.btn.xs{padding:3px 7px;font-size:10.5px;border-radius:7px;line-height:1.25;gap:3px;box-shadow:none}' in css
        and '.loc-miss-btn{border:1px solid #f0b27a;background:#fff7ee;color:#b3420a;font-weight:800}' in css
        and '.loc-miss-btn.on{border-color:#e59a9a;background:#fdeaea;color:#b3261e;font-weight:900}' in css
        and '.loc-table tr.loc-row-missing td{background:#fff0e4 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}' in css
        and '.loc-table tr.loc-row-missing td:first-child{border-left:3px solid #d97706}' in css
        and '.loc-miss-mark{display:inline-block;font-size:10px;font-weight:900;color:#b3261e;background:#fdeaea;border:1px solid #f3c9c9;border-radius:999px;padding:1px 6px;margin-left:4px;vertical-align:middle;white-space:nowrap}' in css
        and '.tag.partial{background:#ffefe2;color:#b3420a;border:1px solid #f2c79e;font-weight:900}' in css
        and '.loc-item.is-partial:not(.is-prep){border-left:4px solid #d97706}' in css
        and '.loc-item .li-sub b.li-miss{color:#b3420a;font-weight:900}' in css
        and '.lp-sub .lp-partial{color:#b3420a;font-weight:900}' in css
        and '.loc-float .lfb-p-miss{color:#ffd9a8;font-weight:900}' in css
        and '#deliverTable .dlv-miss{display:inline-block;color:#b3261e;font-weight:800;font-size:11px;line-height:1.35;white-space:normal}' in css)
    chk('style.css — 입고확인 열 176px(모바일 112px) · 인쇄: 일반 「⚠️ 미입고」 토글 숨김 · 미입고 배지·경고 배경 유지 · r177 5줄 구분선/요일 배경 유지',
        '.loc-table .loc-deliver-th{width:176px}' in css
        and '.loc-table .loc-deliver-th{width:112px !important}' in css
        and 'body.print-loc .loc-miss-btn:not(.on){display:none !important}' in css
        and 'body.print-loc .loc-table tr.loc-row-missing td{background:#fff0e4 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}' in css
        and '.loc-table tr.loc-row-5 td{border-bottom:3px solid #0f172a !important;' in css
        and '.loc-table tr.d-mon td{background:#fbe9dc}' in css
        and '.loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}' in css)
    chk('README r178 절 · docs/releases-r178.md · missingSlots·toggleLocSlotMissing·부분입고 안내',
        ('r178 개정' in readme) and (VER in readme) and ('releases-r178.md' in readme)
        and ('missingSlots' in reldoc) and ('toggleLocSlotMissing' in reldoc) and ('부분입고' in reldoc) and ('loc-row-missing' in reldoc))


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


DOM_ROWS = """() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map((tr, i) => {
  const tds = Array.from(tr.children);
  const cs = tds.map(td => getComputedStyle(td));
  const last = tds[tds.length - 1];
  const btn = last.querySelector('.loc-miss-btn');
  const badge = last.querySelector('[data-locdeliver]');
  const br = btn ? btn.getBoundingClientRect() : null;
  const dr = badge ? badge.getBoundingClientRect() : null;
  const lr = last.getBoundingClientRect();
  return { idx: i + 1, cls: tr.className, ntd: tds.length,
    miss: tr.classList.contains('loc-row-missing'), has5: tr.classList.contains('loc-row-5'),
    day: tr.classList.contains('d-mon') ? 'mon' : (tr.classList.contains('d-tue') ? 'tue' : (tr.classList.contains('d-wed') ? 'wed' : '')),
    bg: cs.map(c => c.backgroundColor), bl: cs[0].borderLeftColor, blw: parseFloat(cs[0].borderLeftWidth),
    bw: parseFloat(cs[0].borderBottomWidth), bc: cs[0].borderBottomColor,
    lastText: last.innerText.trim().replace(/\\s+/g, ' '),
    btn: btn ? { text: btn.innerText.trim(), on: btn.classList.contains('on'), pressed: btn.getAttribute('aria-pressed'),
      data: btn.getAttribute('data-locmissing'), tp: btn.getAttribute('type'), l: Math.round(br.left), r: Math.round(br.right),
      w: Math.round(br.width), h: Math.round(br.height), top: Math.round(br.top) } : null,
    badge: badge ? { text: badge.innerText.trim(), data: badge.getAttribute('data-locdeliver'), l: Math.round(dr.left), r: Math.round(dr.right) } : null,
    mark: !!tr.querySelector('.loc-miss-mark'), markTxt: (tr.querySelector('.loc-miss-mark') || {}).innerText || '',
    place: tds[2].innerText.trim().replace(/\\s+/g, ' '),
    td: { l: Math.round(lr.left), r: Math.round(lr.right), w: Math.round(lr.width) } };
})"""


def dom_rows(pg):
    return pg.evaluate(DOM_ROWS)


def pick(pg, app_id, settle=300):
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", app_id)
    pg.wait_for_timeout(settle)


def card_of(pg, app_id):
    return pg.evaluate("""(id) => { const b = document.querySelector('#locList [data-locpick="' + id + '"]');
      if (!b) return null; const tag = b.querySelector('.tag'); const sub = b.querySelector('.li-sub');
      return { cls: b.className, tag: tag ? tag.innerText.trim() : '', tagCls: tag ? tag.className : '',
        sub: sub ? sub.innerText.replace(/\\s+/g, ' ').trim() : '', missN: b.getAttribute('data-locmissingn') }; }""", app_id)


def texts_of(pg):
    return pg.evaluate("""() => ({
      info: (document.querySelector('#locInfo') || {}).textContent || '',
      count: (document.querySelector('#locCount') || {}).textContent || '',
      prog: ((document.querySelector('#locProgress') || {}).innerText || '').replace(/\\s+/g, ' '),
      floatBar: ((document.querySelector('#locFloatBar') || {}).innerText || '').replace(/\\s+/g, ' '),
      lpPartial: (document.querySelector('#locProgress .lp-partial') || {}).innerText || '',
      lfbMiss: (document.querySelector('#locFloatBar .lfb-p-miss') || {}).innerText || '',
      chip: (() => { const c = document.querySelector('[data-locmissfilter]'); return c ? { text: c.innerText.trim(), active: c.classList.contains('active'), pressed: c.getAttribute('aria-pressed') } : null; })(),
      listN: document.querySelectorAll('#locList [data-locpick]').length,
      head: ((document.querySelector('#locDetail .loc-detail-head') || {}).innerText || '').replace(/\\s+/g, ' ')
    })""")


def main():
    static_checks()
    row = rest_state()
    row = copy.deepcopy(row)
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 240)

    st = row['state']
    vpids = valid_pids(st)
    wk = week_apps(st)
    prog_exp = oracle_progress(wk, vpids)
    missed_exp = oracle_missed(wk, vpids)
    deliv = sorted([a for a in wk if a.get('delivered')], key=lambda a: (-len(rows_with_slots(a, vpids)), str(a.get('id'))))
    tgt = next(a for a in deliv if len(rows_with_slots(a, vpids)) >= 10 and not miss_keys(a))
    tgt_n = len(rows_with_slots(tgt, vpids))
    full = next((a for a in deliv if a['id'] != tgt['id'] and not miss_keys(a) and len(rows_with_slots(a, vpids)) >= 2), None)
    und = next((a for a in wk if not a.get('delivered') and (a.get('assignedPlaces') or []) and a.get('status') in SEAT), None)
    print('state: version %s · week apps %d · rows %d · deliv %d/%d · partial %d/%d · missed %d' % (
        V0[0], len(wk), prog_exp['rows'], prog_exp['deliv']['apps'], prog_exp['deliv']['rows'],
        prog_exp['partial']['apps'], prog_exp['partial']['rows'], missed_exp))
    print('target: %s %s %d행 · full: %s · undelivered: %s' % (
        tgt['id'], tgt.get('company'), tgt_n, (full or {}).get('company'), (und or {}).get('company')))
    chk('기대값 준비 — 입고완료 10행 이상(부분입고 없는) 광고건 있음(%s %d행) · 완전 입고 건 · 입고 전 건(%s)' % (
        tgt.get('company'), tgt_n, (und or {}).get('company') or '없음(모두 입고완료)'), tgt_n >= 10 and full is not None)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]

    blocked = []
    mem = {'row': copy.deepcopy(row)}
    st_mark = [None]

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})

            def route_st(route):
                rq = route.request
                if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
                    route.fulfill(status=200, content_type='application/json', body=json.dumps([mem['row']], ensure_ascii=False))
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

            # ---------- 5) 기준 진행률 = 독립 계산 ----------
            base_pg = pg.evaluate("SEOSAN_VERIFY.locProgress()")
            base_missed = pg.evaluate("SEOSAN_VERIFY.locMissedCount()")
            chk('기준 진행률 — locProgress 독립 계산과 일치(대상 %d건 · %d매 · 입고 %d/%d매 · %d/%d건 · 부분입고 %d/%d · 미입고 %d건)' % (
                prog_exp['apps'], prog_exp['rows'], prog_exp['deliv']['rows'], prog_exp['rows'], prog_exp['deliv']['apps'], prog_exp['apps'],
                prog_exp['partial']['apps'], prog_exp['partial']['rows'], missed_exp),
                base_pg['rows'] == prog_exp['rows'] and base_pg['apps'] == prog_exp['apps']
                and base_pg['prep']['rows'] == prog_exp['prep']['rows']
                and base_pg['deliv']['rows'] == prog_exp['deliv']['rows'] and base_pg['deliv']['apps'] == prog_exp['deliv']['apps']
                and base_pg['partial']['apps'] == prog_exp['partial']['apps'] and base_pg['partial']['rows'] == prog_exp['partial']['rows']
                and base_pg['delivRowPct'] == prog_exp['delivRowPct'] and base_pg['delivPct'] == prog_exp['delivPct']
                and base_missed == missed_exp,
                (base_pg['deliv'], base_pg['partial'], prog_exp['deliv'], prog_exp['partial'], base_missed, missed_exp))
            tx0 = texts_of(pg)
            partial_txt0 = ('부분입고' in tx0['info']) or ('부분입고' in tx0['prog']) or ('부분입고' in tx0['floatBar'])
            chk('기준 화면 — 부분입고 없음(또는 현재 상태 그대로) · 「⚠️ 미입고 %d」 필터 칩 · 왼쪽 목록 %d건' % (base_missed, tx0['listN']),
                tx0['chip'] is not None and tx0['chip']['text'] == ('⚠️ 미입고 %d' % base_missed) and not tx0['chip']['active']
                and (partial_txt0 == (prog_exp['partial']['apps'] > 0))
                and tx0['listN'] == len([a for a in wk if rows_with_slots(a, vpids)]),
                (tx0['chip'], tx0['listN'], partial_txt0, prog_exp['partial']))
            c_full0 = card_of(pg, full['id'])
            chk('기준 목록 — 완전 입고 건(%s) 「입고」 태그 · is-partial 없음' % full.get('company'),
                c_full0 is not None and c_full0['tag'] == '입고' and c_full0['tagCls'] == 'tag'
                and 'is-partial' not in c_full0['cls'] and c_full0['missN'] == '0', c_full0)
            # 기준 입고 화면(마킹 전)
            pgD0 = ctx.new_page()
            errsD0 = []
            pgD0.on('console', lambda m: errsD0.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pgD0.on('pageerror', lambda e: errsD0.append('pageerror: ' + str(e)))
            pgD0.goto(base + 'admin-deliver.html', wait_until='domcontentloaded')
            wait_sync(pgD0)
            pgD0.evaluate("SEOSAN_VERIFY.setRole('super')")
            pgD0.wait_for_timeout(500)
            dinfo0 = pgD0.evaluate("document.querySelector('#deliverInfo').textContent")
            m0 = re.search(r'입고 확인 (\d+)건', dinfo0)
            done_n0 = int(m0.group(1)) if m0 else -1
            drow0 = pgD0.evaluate("""(id) => { const tr = Array.from(document.querySelectorAll('#deliverTable tbody tr')).find(t => t.children[1] && t.children[1].innerText.trim() === id);
              return tr ? { dlv: tr.children[9].innerText.trim().replace(/\\s+/g, ' '), html: tr.children[9].innerHTML } : null; }""", tgt['id'])
            pgD0.close()

            # ---------- 6) 입고완료 건 자리 행 — 「⚠️ 미입고」 토글 ----------
            pick(pg, tgt['id'], 400)
            rb = dom_rows(pg)
            keys_exp = set(pid + ':' + slot for pid, slot in rows_with_slots(tgt, vpids))
            btn_data = [r['btn']['data'] for r in rb if r['btn']]
            btn_keys = [d.split('|', 1)[1] for d in btn_data if '|' in d]
            fit_ok = all(r['btn'] and r['badge'] and r['btn']['l'] >= r['td']['l'] and r['btn']['r'] <= r['td']['r']
                         and r['badge']['l'] >= r['td']['l'] and r['badge']['r'] <= r['btn']['l'] for r in rb)
            chk('입고완료 건(%s · %d행) — 모든 행에 「입고완료」 배지 + 「⚠️ 미입고」 토글 · 키 %d개 모두 pid:slot · 버튼이 칸 안에 한 줄로 들어감' % (
                tgt.get('company'), tgt_n, len(set(btn_keys))),
                len(rb) == tgt_n and all(r['ntd'] == 6 and not r['miss'] and r['btn'] and not r['btn']['on'] and r['btn']['pressed'] == 'false'
                                        and r['btn']['text'] == '⚠️ 미입고' and r['badge'] and r['badge']['text'] == '입고완료'
                                        and r['lastText'] == '입고완료 ⚠️ 미입고' and not r['mark'] for r in rb)
                and all(d.startswith(tgt['id'] + '|') for d in btn_data) and set(btn_keys) == keys_exp
                and fit_ok, (len(rb), btn_data[:2], keys_exp, fit_ok, [((r['btn'] or {}).get('r'), r['td']['r']) for r in rb[:3]]))
            row5 = rb[4]
            chk('5번째 행 — r177 5줄 구분선 loc-row-5 유지(3px #0f172a) · 일반 행 1px #e2e8f2 · 요일 배경 유지',
                row5['has5'] and row5['bw'] == 3 and row5['bc'] == 'rgb(15, 23, 42)' and not rb[0]['has5']
                and rb[0]['bw'] == 1 and rb[0]['bc'] == 'rgb(226, 232, 242)'
                and all(x == DAY_BG.get(r['day']) for r in rb[:5] if r['day'] in DAY_BG for x in r['bg']),
                (row5['has5'], row5['bw'], row5['bc'], rb[0]['bw'], rb[0]['bc']))

            # ---------- 7) 첫 자리 미입고 클릭 ----------
            place0 = rb[0]['place']
            day0 = rb[0]['day']
            key0 = btn_keys[0]
            pg.click('#locDetail table.loc-table tbody tr:nth-child(1) .loc-miss-btn')
            pg.wait_for_timeout(450)
            ms1 = pg.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            audit1 = pg.evaluate("SEOSAN_VERIFY.state().audit[0]")
            p1 = pg.evaluate("SEOSAN_VERIFY.locProgress()")
            ra = dom_rows(pg)
            tx1 = texts_of(pg)
            chk('클릭 — a.missingSlots=[%s] · audit 「%s %s %s 자리 미입고 표시」' % (key0, tgt['id'], tgt.get('company'), place0),
                ms1['delivered'] and ms1['has'] and ms1['missingSlots'] == [key0]
                and len(ms1['missing']) == 1 and ms1['missing'][0]['key'] == key0 and ms1['missing'][0]['place'] == place0
                and audit1['type'] == '입고' and audit1['text'] == ('%s %s %s 자리 미입고 표시' % (tgt['id'], tgt.get('company'), place0)),
                (ms1, audit1))
            c_kor = DAY_KOR.get(day0, '')
            deliv_m = {k: (base_pg['deliv'][k] - v) for k, v in (('rows', 1), ('apps', 1))}
            chk('진행률 — 입고 매수 -1(%d→%d) · 입고 건수 -1(%d→%d) · 부분입고 1건·1매 · 요일(%s) 입고 -1 · 퍼센트 독립 계산 일치(%.1f%% · %.1f%%)' % (
                base_pg['deliv']['rows'], p1['deliv']['rows'], base_pg['deliv']['apps'], p1['deliv']['apps'], c_kor, p1['delivRowPct'], p1['delivPct']),
                p1['deliv']['rows'] == base_pg['deliv']['rows'] - 1 and p1['deliv']['apps'] == base_pg['deliv']['apps'] - 1
                and p1['partial']['apps'] == base_pg['partial']['apps'] + 1 and p1['partial']['rows'] == base_pg['partial']['rows'] + 1
                and p1['rows'] == base_pg['rows'] and p1['apps'] == base_pg['apps']
                and p1['byDay'][c_kor]['deliv'] == base_pg['byDay'][c_kor]['deliv'] - 1
                and p1['delivRowPct'] == round(p1['deliv']['rows'] / p1['rows'] * 1000) / 10
                and p1['delivPct'] == round(p1['deliv']['apps'] / p1['apps'] * 1000) / 10
                and p1['partial']['apps'] == base_pg['partial']['apps'] + 1 and p1['partial']['rows'] == base_pg['partial']['rows'] + 1,
                (p1['deliv'], p1['partial'], base_pg['deliv'], p1['byDay'][c_kor], p1['delivRowPct'], p1['delivPct']))
            chk('행 경고 — 1번 행 loc-row-missing(요일 클래스 유지) · 모든 칸 배경 %s · 왼쪽 3px #d97706 · 「⚠️ 미입고(부족)」 빨간 배지 · ⚠️ 미입고 글자 · 입고완료 배지·토글 없음' % MISS_BG,
                ra[0]['miss'] and ('d-' + day0) in ra[0]['cls'] and ra[0]['has5'] == False
                and all(bg == MISS_BG for bg in ra[0]['bg']) and ra[0]['bl'] == MISS_LINE and ra[0]['blw'] == 3
                and ra[0]['lastText'] == '⚠️ 미입고(부족)' and ra[0]['btn'] and ra[0]['btn']['on'] and ra[0]['btn']['pressed'] == 'true'
                and ra[0]['btn']['text'] == '⚠️ 미입고(부족)' and ra[0]['badge'] is None and ra[0]['mark'] and '미입고' in ra[0]['markTxt']
                and ra[0]['btn']['tp'] == 'button',
                (ra[0]['cls'], ra[0]['bg'][:2], ra[0]['bl'], ra[0]['blw'], ra[0]['lastText'], ra[0]['btn'], ra[0]['badge'], ra[0]['mark']))
            chk('다른 행은 그대로 — 일반 행 경고 없음 · 「입고완료」 + 「⚠️ 미입고」 토글 유지 · 5n 행 loc-row-5 유지',
                all((not r['miss']) and r['btn'] and not r['btn']['on'] and r['badge'] and r['badge']['text'] == '입고완료'
                    and r['lastText'] == '입고완료 ⚠️ 미입고' and not r['mark'] for r in ra[1:])
                and all(r['has5'] for r in ra[1:] if r['idx'] % 5 == 0),
                [r['lastText'] for r in ra[1:4]])
            pa1, pr1 = base_pg['partial']['apps'] + 1, base_pg['partial']['rows'] + 1
            ptxt1 = '⚠️ 부분입고 %d건 (%d매 미입고)' % (pa1, pr1)
            chk('#locProgress — 「입고 %d / %d매 (%.1f%%)」 · 「%d / %d건 · %s」' % (
                p1['deliv']['rows'], p1['rows'], p1['delivRowPct'], p1['deliv']['apps'], p1['apps'], ptxt1),
                ('입고 확인' in tx1['prog'])
                and ('%d / %d매 (%.1f%%)' % (p1['deliv']['rows'], p1['rows'], p1['delivRowPct'])) in tx1['prog']
                and ('%d / %d건' % (p1['deliv']['apps'], p1['apps'])) in tx1['prog']
                and (ptxt1 in tx1['prog']) and ('부분입고 %d건 (%d매 미입고)' % (pa1, pr1) in tx1['lpPartial']),
                (tx1['prog'][:400], tx1['lpPartial']))
            chk('#locFloatBar — 「입고 %.1f%% (%d/%d매)」 + 「⚠️ 부분입고 %d건」 · #locInfo「미입고 %d건 (부분입고 %d건 · %d매 미입고)」 · #locCount「미입고 현수막 %d건 (부분입고 %d건)」 · 칩 「⚠️ 미입고 %d」' % (
                p1['delivRowPct'], p1['deliv']['rows'], p1['rows'], pa1, base_missed + 1, pa1, pr1, base_missed + 1, pa1, base_missed + 1),
                ('입고 %.1f%%' % p1['delivRowPct']) in tx1['floatBar']
                and ('(%d/%d매)' % (p1['deliv']['rows'], p1['rows'])) in tx1['floatBar']
                and ('⚠️ 부분입고 %d건' % pa1) in tx1['floatBar'] and ('⚠️ 부분입고 %d건' % pa1) in tx1['lfbMiss']
                and ('미입고 %d건 (부분입고 %d건 · %d매 미입고)' % (base_missed + 1, pa1, pr1)) in tx1['info']
                and ('미입고 현수막 %d건 (부분입고 %d건)' % (base_missed + 1, pa1)) in tx1['count']
                and tx1['chip']['text'] == ('⚠️ 미입고 %d' % (base_missed + 1))
                and pg.evaluate("SEOSAN_VERIFY.locMissedCount()") == base_missed + 1,
                (tx1['floatBar'][:200], tx1['info'], tx1['count'], tx1['chip']))
            ct1 = card_of(pg, tgt['id'])
            chk('왼쪽 목록 — 대상 카드 「부분입고 · %d매 미입고」 배지(.tag.partial · is-partial) · ⚠️ %s · data-locmissingn=%d' % (pr1, place0, pr1),
                ct1 is not None and 'is-partial' in ct1['cls'] and ct1['tag'] == ('부분입고 · %d매 미입고' % pr1) and ct1['tagCls'] == 'tag partial'
                and ('⚠️ ' + place0) in ct1['sub'] and ct1['missN'] == str(pr1),
                ct1)
            chk('상세 머리말 — 「⚠️ 미입고 %d매」 표시' % pr1, ('⚠️ 미입고 %d매' % pr1) in tx1['head'], tx1['head'])
            shot(pg, 'local_admin-loc_r178_miss1.png')

            # ---------- 8) 5번째 행도 미입고 (5줄 구분선 공존) → 해제 ----------
            place5 = rb[4]['place']
            pg.click('#locDetail table.loc-table tbody tr:nth-child(5) .loc-miss-btn')
            pg.wait_for_timeout(450)
            ms2 = pg.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            p2 = pg.evaluate("SEOSAN_VERIFY.locProgress()")
            rc = dom_rows(pg)
            tx2 = texts_of(pg)
            ct2 = card_of(pg, tgt['id'])
            key5 = rc[4]['btn']['data'].split('|', 1)[1]
            chk('5번째 행 미입고 — missingSlots 2개 · 입고 매수 -2(%d) · 부분입고 1건 2매 · 행에 loc-row-5 + loc-row-missing 공존(구분선 3px #0f172a 유지 · 배경 경고)' % p2['deliv']['rows'],
                len(ms2['missingSlots']) == 2 and key0 in ms2['missingSlots'] and key5 in ms2['missingSlots']
                and p2['deliv']['rows'] == base_pg['deliv']['rows'] - 2 and p2['deliv']['apps'] == base_pg['deliv']['apps'] - 1
                and p2['partial']['apps'] == base_pg['partial']['apps'] + 1 and p2['partial']['rows'] == base_pg['partial']['rows'] + 2
                and rc[4]['miss'] and rc[4]['has5'] and ('loc-row-5' in rc[4]['cls']) and ('loc-row-missing' in rc[4]['cls'])
                and rc[4]['bw'] == 3 and rc[4]['bc'] == 'rgb(15, 23, 42)' and all(bg == MISS_BG for bg in rc[4]['bg'])
                and rc[4]['lastText'] == '⚠️ 미입고(부족)'
                and ct2['tag'] == ('부분입고 · %d매 미입고' % (base_pg['partial']['rows'] + 2)) and ('⚠️ ' in ct2['sub']) and place5 in ct2['sub'] and place0 in ct2['sub'] and ct2['missN'] == str(base_pg['partial']['rows'] + 2)
                and (('⚠️ 부분입고 %d건 (%d매 미입고)' % (base_pg['partial']['apps'] + 1, base_pg['partial']['rows'] + 2)) in tx2['prog']),
                (ms2, p2['deliv'], p2['partial'], rc[4]['cls'], rc[4]['bw'], rc[4]['bc'], ct2, tx2['prog'][:300]))
            pg.click('#locDetail table.loc-table tbody tr:nth-child(5) .loc-miss-btn.on')
            pg.wait_for_timeout(450)
            ms3 = pg.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            p3 = pg.evaluate("SEOSAN_VERIFY.locProgress()")
            rd = dom_rows(pg)
            chk('5번째 행 재클릭 해제 — missingSlots 1개([%s]) · 입고 매수 -1(%d) · 5번째 행 경고 사라짐(구분선 그대로)' % (key0, p3['deliv']['rows']),
                ms3['missingSlots'] == [key0] and p3['deliv']['rows'] == base_pg['deliv']['rows'] - 1
                and p3['partial']['rows'] == base_pg['partial']['rows'] + 1 and not rd[4]['miss'] and rd[4]['has5'] and rd[4]['bw'] == 3
                and rd[4]['lastText'] == '입고완료 ⚠️ 미입고' and rd[0]['miss'],
                (ms3, p3['deliv'], rd[4]['cls'], rd[4]['lastText']))

            # ---------- 9) 「미입고」 필터 ----------
            filt_exp = oracle_filter_ids(wk, vpids)
            st_now = pg.evaluate("SEOSAN_VERIFY.state()")
            filt_exp2 = oracle_filter_ids(week_apps(st_now), valid_pids(st_now))
            pg.click('[data-locmissfilter]')
            pg.wait_for_timeout(400)
            txF = texts_of(pg)
            ids_in = pg.evaluate("() => Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
            chk('「미입고」 필터 켜기 — 목록 %d건(독립 계산 %d건) · 부분입고 건(%s) 포함 · 입고 전 건 포함 · 완전 입고 건(%s) 제외 · 칩 active' % (
                len(ids_in), len(filt_exp2), tgt.get('company'), full.get('company')),
                len(ids_in) == len(filt_exp2) and set(ids_in) == set(filt_exp2) and tgt['id'] in ids_in
                and full['id'] not in ids_in and (und is None or und['id'] in ids_in)
                and txF['chip']['active'] and txF['chip']['pressed'] == 'true'
                and ('미입고만' in txF['count']) and (set(filt_exp2) == (set(filt_exp) | {tgt['id']})),
                (len(ids_in), len(filt_exp2), tgt['id'] in ids_in, full['id'] in ids_in, (und or {}).get('id') in ids_in, txF['chip'], txF['count']))
            pg.click('[data-locmissfilter]')
            pg.wait_for_timeout(400)
            txF2 = texts_of(pg)
            chk('「미입고」 필터 끄기 — 전체 목록 %d건 복귀 · 칩 비활성' % txF2['listN'],
                txF2['listN'] == tx0['listN'] and not txF2['chip']['active'] and txF2['chip']['pressed'] == 'false'
                and ('미입고만' not in txF2['count']), (txF2['listN'], txF2['chip'], txF2['count']))

            # ---------- 15) 인쇄 상태 ----------
            pg.evaluate("document.body.classList.add('print-loc')")
            pg.emulate_media(media='print')
            pg.wait_for_timeout(200)
            prm = pg.evaluate("""() => { const trs = Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr'));
              const m = trs[0], n = trs[1]; const mb = m.lastElementChild.querySelector('.loc-miss-btn'), nb = n.lastElementChild.querySelector('.loc-miss-btn');
              const mk = m.querySelector('.loc-miss-mark');
              return { mbg: getComputedStyle(m.children[0]).backgroundColor, mDisp: getComputedStyle(mb).display, mText: mb.innerText.trim(),
                nDisp: getComputedStyle(nb).display, nText: nb.innerText.trim(), mark: mk ? getComputedStyle(mk).display : 'none',
                nBadge: (n.lastElementChild.querySelector('.badge') || {}).innerText || '' }; }""")
            chk('인쇄 상태 — 미입고 행 경고 배경 %s 유지 · 「⚠️ 미입고(부족)」 배지 보임 · ⚠️ 미입고 글자 보임 · 일반 행 「⚠️ 미입고」 토글 숨김(입고완료 배지 유지)' % MISS_BG,
                prm['mbg'] == MISS_BG and prm['mDisp'] != 'none' and prm['mText'] == '⚠️ 미입고(부족)'
                and prm['nDisp'] == 'none' and prm['nText'] == '⚠️ 미입고' and prm['mark'] != 'none' and prm['nBadge'] == '입고완료', prm)
            pg.emulate_media(media='screen')
            pg.evaluate("document.body.classList.remove('print-loc')")
            pg.wait_for_timeout(300)

            # ---------- 10) 다시 불러온 화면(메모리 상태 주입) — 부분입고 유지 ----------
            st_mark[0] = copy.deepcopy(pg.evaluate("SEOSAN_VERIFY.state()"))
            mem['row'] = dict(mem['row'])
            mem['row']['state'] = st_mark[0]
            pg2 = ctx.new_page()
            errs2 = []
            pg2.on('console', lambda m: errs2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pg2.on('pageerror', lambda e: errs2.append('pageerror: ' + str(e)))
            pg2.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
            wait_sync(pg2)
            pg2.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg2.wait_for_timeout(600)
            pR = pg2.evaluate("SEOSAN_VERIFY.locProgress()")
            pick(pg2, tgt['id'], 400)
            rR = dom_rows(pg2)
            cR = card_of(pg2, tgt['id'])
            txR = texts_of(pg2)
            chk('다시 불러온 화면 — 상태의 missingSlots 로 부분입고 표시 재현(입고 %d매 · 부분입고 %d건 %d매 · 1번 행 경고·배지 · 목록 배지 · 칩 %s)' % (
                pR['deliv']['rows'], pR['partial']['apps'], pR['partial']['rows'], txR['chip']['text'] if txR['chip'] else ''),
                pR['deliv']['rows'] == base_pg['deliv']['rows'] - 1 and pR['partial']['apps'] == base_pg['partial']['apps'] + 1 and pR['partial']['rows'] == base_pg['partial']['rows'] + 1
                and rR[0]['miss'] and rR[0]['lastText'] == '⚠️ 미입고(부족)' and all(bg == MISS_BG for bg in rR[0]['bg'])
                and cR['tag'] == ('부분입고 · %d매 미입고' % pr1) and ('⚠️ ' + place0) in cR['sub']
                and txR['chip']['text'] == ('⚠️ 미입고 %d' % (base_missed + 1)),
                (pR['deliv'], pR['partial'], rR[0]['lastText'], cR, txR['chip']))
            shot(pg2, 'local_admin-loc_r178_reload.png')
            chk('다시 불러온 화면 콘솔 오류 0', len(errs2) == 0, errs2[:3])

            # ---------- 입고 화면(admin-deliver.html) 부분입고 표시 ----------
            pg3 = ctx.new_page()
            errs3 = []
            pg3.on('console', lambda m: errs3.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pg3.on('pageerror', lambda e: errs3.append('pageerror: ' + str(e)))
            pg3.goto(base + 'admin-deliver.html', wait_until='domcontentloaded')
            wait_sync(pg3)
            pg3.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg3.wait_for_timeout(600)
            dinfo1 = pg3.evaluate("document.querySelector('#deliverInfo').textContent")
            m1 = re.search(r'입고 확인 (\d+)건', dinfo1)
            done_n1 = int(m1.group(1)) if m1 else -1
            drow1 = pg3.evaluate("""(id) => { const tr = Array.from(document.querySelectorAll('#deliverTable tbody tr')).find(t => t.children[1] && t.children[1].innerText.trim() === id);
              return tr ? { dlv: tr.children[9].innerText.trim().replace(/\\s+/g, ' '), html: tr.children[9].innerHTML } : null; }""", tgt['id'])
            drow_full = pg3.evaluate("""(id) => { const tr = Array.from(document.querySelectorAll('#deliverTable tbody tr')).find(t => t.children[1] && t.children[1].innerText.trim() === id);
              return tr ? tr.children[9].innerText.trim().replace(/\\s+/g, ' ') : null; }""", full['id'])
            mp0 = re.search(r'부분입고 (\d+)건 \((\d+)매 미입고\)', dinfo0)
            dpa0, dpr0 = (int(mp0.group(1)), int(mp0.group(2))) if mp0 else (0, 0)
            chk('입고 화면(admin-deliver.html) — 안내 「%s」(기준 입고 확인 %d건 → %d건) · 「부분입고 %d건 (%d매 미입고)」' % (
                dinfo1, done_n0, done_n1, dpa0 + 1, dpr0 + 1),
                done_n0 > 0 and ('부분입고 %d건 (%d매 미입고)' % (dpa0 + 1, dpr0 + 1)) in dinfo1 and done_n1 == done_n0 - 1,
                (dinfo0, dinfo1))
            chk('입고 화면 대상 행(%s) — 「부분입고 (1매 미입고: %s)」 빨간 배지(b-red) · 다른 입고 건(%s)은 「입고 확인」 그대로' % (
                tgt.get('company'), place0, full.get('company')),
                drow1 is not None and drow1['dlv'] == ('부분입고 (1매 미입고: %s)' % place0)
                and 'badge b-red' in drow1['html'] and 'dlv-miss' in drow1['html']
                and drow0 is not None and drow0['dlv'] == '입고 확인'
                and drow_full == '입고 확인',
                (drow1, drow0, drow_full))
            try:
                pg3.evaluate("""(id) => { const tr = Array.from(document.querySelectorAll('#deliverTable tbody tr')).find(t => t.children[1] && t.children[1].innerText.trim() === id); if (tr) tr.scrollIntoView({ block: 'center' }); }""", tgt['id'])
                pg3.wait_for_timeout(200)
            except Exception:
                pass
            shot(pg3, 'local_admin-deliver_r178_partial.png')
            chk('입고 화면 콘솔 오류 0', len(errs3) == 0, errs3[:3])
            pg3.close()

            # ---------- 11) 재클릭 해제 ----------
            pick(pg2, tgt['id'], 400)
            pg2.click('#locDetail table.loc-table tbody tr:nth-child(1) .loc-miss-btn.on')
            pg2.wait_for_timeout(450)
            msU = pg2.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            pU = pg2.evaluate("SEOSAN_VERIFY.locProgress()")
            rU = dom_rows(pg2)
            cU = card_of(pg2, tgt['id'])
            txU = texts_of(pg2)
            auU = pg2.evaluate("SEOSAN_VERIFY.state().audit[0]")
            chk('재클릭 해제 — missingSlots 삭제(has %s) · audit「… %s 자리 미입고 해제」 · 입고 매수·건수·부분입고 원복(%d/%d · %d/%d · 부분 %d)' % (
                msU['has'], place0, pU['deliv']['rows'], pU['deliv']['apps'], base_pg['deliv']['rows'], base_pg['deliv']['apps'], pU['partial']['apps']),
                msU['delivered'] and not msU['has'] and msU['missingSlots'] == []
                and auU['type'] == '입고' and auU['text'] == ('%s %s %s 자리 미입고 해제' % (tgt['id'], tgt.get('company'), place0))
                and pU['deliv']['rows'] == base_pg['deliv']['rows'] and pU['deliv']['apps'] == base_pg['deliv']['apps']
                and pU['partial']['apps'] == base_pg['partial']['apps'] and pU['partial']['rows'] == base_pg['partial']['rows'],
                (msU, auU, pU['deliv'], pU['partial']))
            chk('해제 후 화면 — 1번 행 경고·배지 사라짐(입고완료 + ⚠️ 미입고 토글) · 목록 배지 「입고」 · 부분입고 문구 사라짐·칩 원복',
                (not rU[0]['miss']) and rU[0]['lastText'] == '입고완료 ⚠️ 미입고' and rU[0]['badge'] and rU[0]['badge']['text'] == '입고완료'
                and cU['tag'] == '입고' and cU['tagCls'] == 'tag' and 'is-partial' not in cU['cls'] and cU['missN'] == '0'
                and ((base_pg['partial']['apps'] == 0 and ('부분입고' not in txU['prog']) and txU['lpPartial'] == '' and txU['lfbMiss'] == '' and ('부분입고' not in txU['info']))
                     or (base_pg['partial']['apps'] > 0 and ('부분입고 %d건' % base_pg['partial']['apps']) in txU['prog']))
                and txU['chip']['text'] == ('⚠️ 미입고 %d' % base_missed),
                (rU[0]['lastText'], cU, txU['prog'][:200], txU['chip']))

            # ---------- 12) 입고 확인 해제 → missingSlots 정리 ----------
            pg2.click('#locDetail table.loc-table tbody tr:nth-child(1) .loc-miss-btn')
            pg2.wait_for_timeout(450)
            msM = pg2.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            pg2.evaluate("(id) => SEOSAN_VERIFY.locDeliverToggle(id)", tgt['id'])
            pg2.wait_for_timeout(500)
            msD = pg2.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            pD = pg2.evaluate("SEOSAN_VERIFY.locProgress()")
            rD = dom_rows(pg2)
            chk('입고 확인 해제 — delivered=false · missingSlots 정리(has %s) · 진행률에서 그 건 %d매 통째로 빠짐(입고 %d매 · 건수 %d · 부분 0) · 행은 📦 입고확인만' % (
                msD['has'], tgt_n, pD['deliv']['rows'], pD['deliv']['apps']),
                msM['has'] and msM['missingSlots'] == [key0]
                and not msD['delivered'] and not msD['has'] and msD['missingSlots'] == []
                and pD['deliv']['rows'] == base_pg['deliv']['rows'] - tgt_n
                and pD['deliv']['apps'] == base_pg['deliv']['apps'] - 1
                and pD['partial']['apps'] == 0 and pD['partial']['rows'] == 0
                and all(r['btn'] is None and r['badge'] is not None and r['badge']['text'] == '📦 입고확인' and not r['miss'] for r in rD),
                (msM, msD, pD['deliv'], pD['partial'], [r['lastText'] for r in rD[:2]]))
            # 입고 전 건은 자리별 미입고 표시 불가 가드
            key_t = sorted(keys_exp)[0]
            g = pg2.evaluate("([id, k]) => SEOSAN_VERIFY.locMissingToggle(id, k)", [tgt['id'], key_t])
            msG = pg2.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            chk('입고 전 건 자리별 미입고 — 거부(null) · 상태 변경 없음(missingSlots 없음)', g is None and not msG['has'], (g, msG))
            # 다시 입고 확인 → 상태 깨끗하게 원복
            pg2.evaluate("(id) => SEOSAN_VERIFY.locDeliverToggle(id)", tgt['id'])
            pg2.wait_for_timeout(500)
            msB = pg2.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            pB = pg2.evaluate("SEOSAN_VERIFY.locProgress()")
            chk('다시 입고 확인 — delivered=true · missingSlots 없음 · 진행률 기준대로 복귀(입고 %d매 · %d건 · 부분 0)' % (pB['deliv']['rows'], pB['deliv']['apps']),
                msB['delivered'] and not msB['has'] and msB['missingSlots'] == []
                and pB['deliv']['rows'] == base_pg['deliv']['rows'] and pB['deliv']['apps'] == base_pg['deliv']['apps']
                and pB['partial']['apps'] == 0, (msB, pB['deliv'], pB['partial']))

            # ---------- 13) 권한 — 게시위치 권한 없는 직책 ----------
            pick(pg2, tgt['id'], 300)
            pg2.evaluate("() => { SEOSAN_VERIFY.state().rolePermissions = { proxy_staff: { loc: false } }; SEOSAN_VERIFY.setRole('proxy_staff'); }")
            pg2.wait_for_timeout(500)
            gP = pg2.evaluate("([id, k]) => SEOSAN_VERIFY.locMissingToggle(id, k)", [tgt['id'], key0])
            msP = pg2.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            roleP = pg2.evaluate("SEOSAN_VERIFY.role()")
            pg2.evaluate("() => { delete SEOSAN_VERIFY.state().rolePermissions; SEOSAN_VERIFY.setRole('super'); }")
            pg2.wait_for_timeout(600)
            gS = pg2.evaluate("([id, k]) => SEOSAN_VERIFY.locMissingToggle(id, k)", [tgt['id'], key0])
            msS = pg2.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])
            pg2.evaluate("([id, k]) => SEOSAN_VERIFY.locMissingToggle(id, k)", [tgt['id'], key0])
            pg2.wait_for_timeout(400)
            chk('권한 — 게시위치 권한 없는 협회직원(%s)은 미입고 표시 거부(null · 변경 없음) · 마스터 복귀 후 허용(%s) → 원복' % (roleP, gS),
                roleP == 'proxy_staff' and gP is None and not msP['has'] and gS is True and msS['missingSlots'] == [key0]
                and not pg2.evaluate("(id) => SEOSAN_VERIFY.locMissingState(id)", tgt['id'])['has'],
                (roleP, gP, msP, gS, msS))
            chk('데스크톱 콘솔 오류 0', len(errs) == 0 and len(errsD0) == 0, (errs[:3], errsD0[:3]))

            # ---------- 14) 입고 전 건 — 자리별 미입고 버튼 없음 ----------
            if und is not None:
                pick(pg2, und['id'], 400)
                rUnd = dom_rows(pg2)
                txUnd = texts_of(pg2)
                chk('입고 전 건(%s · %d행) — 📦 입고확인 버튼만 · ⚠️ 미입고 토글·경고 행 없음 · 머리말 미입고 없음' % (und.get('company'), len(rUnd)),
                    len(rUnd) >= 1 and all(r['btn'] is None and r['badge'] is not None and r['badge']['text'] == '📦 입고확인' and not r['miss'] for r in rUnd)
                    and ('⚠️ 미입고' not in txUnd['head']),
                    ([r['lastText'] for r in rUnd[:3]], txUnd['head']))
            else:
                chk('입고 전 건 — 이번 회차에 입고 전 건이 없음(모두 입고완료) · 입고 전 건 화면은 위 입고 확인 해제 단계에서 확인 → 건너뜀', True)

            ctx.close()
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass

    # ---------- 16) 모바일 390px (미입고 표시 상태 주입) ----------
    httpd2 = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd2.serve_forever, daemon=True).start()
    base_m = 'http://127.0.0.1:%d/' % httpd2.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width': 390, 'height': 844})
            memM = {'row': dict(row)}
            if st_mark[0] is not None:
                memM['row']['state'] = st_mark[0]

            def route_m(route):
                rq = route.request
                if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
                    route.fulfill(status=200, content_type='application/json', body=json.dumps([memM['row']], ensure_ascii=False))
                elif rq.method != 'GET' and '/rest/v1/' in rq.url:
                    blocked.append(rq.method + ' ' + rq.url.split('?')[0])
                    route.fulfill(status=200, content_type='application/json', body='[]')
                else:
                    route.continue_()
            ctx.route('**/rest/v1/**', route_m)
            pgM = ctx.new_page()
            errsM = []
            pgM.on('console', lambda m: errsM.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pgM.on('pageerror', lambda e: errsM.append('pageerror: ' + str(e)))
            pgM.goto(base_m + 'admin-loc.html', wait_until='domcontentloaded')
            wait_sync(pgM)
            pgM.evaluate("SEOSAN_VERIFY.setRole('super')")
            pgM.wait_for_timeout(600)
            pick(pgM, tgt['id'], 450)
            rM = dom_rows(pgM)
            sw = pgM.evaluate("document.documentElement.scrollWidth")
            mfit = rM[0]['btn'] and rM[0]['btn']['r'] <= rM[0]['td']['r'] + 1 and rM[1]['btn'] and rM[1]['btn']['r'] <= rM[1]['td']['r'] + 1
            chk('모바일 390px — %d행 · 미입고 1번 행 경고 배경 %s · 「⚠️ 미입고(부족)」 배지 · 버튼이 칸 안에 들어감 · 가로 넘침 %d' % (
                len(rM), MISS_BG, sw),
                len(rM) == tgt_n and rM[0]['miss'] and all(bg == MISS_BG for bg in rM[0]['bg'])
                and rM[0]['lastText'] == '⚠️ 미입고(부족)' and mfit and sw <= 390,
                (len(rM), rM[0]['bg'][:2], rM[0]['lastText'], (rM[0]['btn'] or {}).get('r'), rM[0]['td']['r'], sw))
            shot(pgM, 'local_admin-loc_r178_mobile.png')
            chk('모바일 390px 콘솔 오류 0', len(errsM) == 0, errsM[:3])
            ctx.close()
            browser.close()
    except Exception as e:
        chk('모바일 390px 검증', False, e)
    finally:
        try:
            httpd2.shutdown()
        except Exception:
            pass

    # ---------- 17) 읽기 전용 회귀 ----------
    nblock = len(blocked)
    kinds = sorted(set(x.split(' ')[0] for x in blocked))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (nblock, kinds))
    try:
        row2 = rest_state()
        if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0]:
            chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0], True)
        else:
            import time
            time.sleep(4)
            row3 = rest_state()
            chk('읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (사용자 쪽 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0 · 해시 %s→%s · 마지막 저장 %s %s)' % (
                V0[0], row3['version'], nblock, H0[0][:12], state_hash(row3['state'])[:12], row3.get('updated_by'), row3.get('updated_at')),
                row3['version'] >= row2['version'] and nblock > 0 and set(kinds) <= {'POST', 'PATCH'},
                (row2['version'], row3['version'], H0[0][:12], state_hash(row3['state'])[:12]))
    except Exception as e:
        chk('읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r178 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
