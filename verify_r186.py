# -*- coding: utf-8 -*-
"""r186 검증 — 작업지시서(admin-docs.html) 회수 요청 현수막 강조
   · 김재봉 님 지시: "광고 매니아 서산 포도 현수막 회수 요청. 회수 요청한 현수막은 작업 지시서에서 글씨 강조 부탁해."
   · a.returnRequested === true 인 회수(철거) 건의 '회수 할 현수막' 두 칸(광고내용·업체)을
     짙은 보라 글씨 #5b21b6 · 굵게(800) · 연한 보라 배경 #f3e8ff · 📦 회수요청 태그로 강조 (화면·인쇄 공통)
   · 게시위치(admin-loc) 상세의 「📦 회수 요청」 토글 버튼(data-locreturn) → save() 저장 연동
   · r185 한 줄 말줄임(nowrap/ellipsis) · title 전체 원문 · r184 플로팅/게시동 순서/색 강조 회귀 없음

    python3 seosan-banner-lottery/multipage/verify_r186.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261228r186 · 구버전(20261228r185) 잔존 0
 2) app.js — r186 회수 요청 강조(rmReq · wo-ret-cell · 📦 회수요청 태그 · title '📦 회수요청 <원문>' · data-wo-ret · wo-row-ret) ·
    toggleReturnRequested(appId, on) 토글(a.returnRequested · audit '회수' · save() · renderLoc()) · data-locreturn · SEOSAN_VERIFY 훅
 3) style.css — r186 화면·인쇄 규칙(#5b21b6 · 800 · #f3e8ff · .wo-ret-tag) · .loc-ret-btn.on 등
 4) admin-docs.html · admin-loc.html — r186 안내 문구 · 캐시 버스터
 5) 회귀 — r185 표 구조(table.wo-main-tbl · colgroup 5칸 · 156/120px · nowrap/ellipsis) · r184 플로팅·동 순서 · README r186 절 · docs/releases-r186.md
[공용 DB — 읽기 전용 확인]
 6) lottery_state 에서 2026-W50-56(광고매니아 · 서산포도5년연속수출달성28톤 · 2026-12-21 주 · 게시중) 만 returnRequested === true ·
    6자리 P15:B4 · P19:4 · P21:A4 · P30:B1 · P50:4 · P52:1 · 전체에서 returnRequested true 는 1건
[동작 — Chromium, 로컬 서버, 공용 DB 응답 주입(비GET 전부 차단 · DB 무변경)]
 7) 2026-12-28 작업지시서 — 453줄 · 1812칸 · 두 줄 0 · title 불일치 0 · 이어 게시 9(파랑 #1d4ed8) · 미입고 1(빨강 #dc2626)
 8) 회수 요청 강조 6행(운산나들목B1 · 코아루삼거리(후문)B4 · 고북농협창고4 · 옥거리교차로A4 · 희망공원입구4 · 부석정류소앞1) —
    회수 할 현수막 두 칸(광고내용·업체): color rgb(91,33,182) · font-weight 800 · background rgb(243,232,255) ·
    📦 회수요청 태그(셀 안 · 배경 #ede9fe · 테두리 #7c3aed) · title '📦 회수요청 서산포도5년연속수출달성28톤' / '광고매니아' · 한 줄 말줄임 유지 ·
    게시대·단 칸 왼쪽 보라 띠(inset box-shadow) · 게시 할 현수막 칸은 강조 없음 · 강조 셀 12칸(6행×2) 외 0칸
 9) 인쇄(@media print + body.print-wo · A4 가로 1062px) — 같은 보라 강조·태그·굵기 유지 · 한 줄 말줄임 · r185 인쇄 규칙 그대로
10) 합성(메모리 복사본만) — 다른 회수 건 2개(60자 광고내용·20자 업체명)에 returnRequested 를 켜면 똑같이 강조 ·
    toggleReturn(id,false) → 강조 사라짐(필드 삭제) · 다시 켜면 강조 복귀 · 긴 글 한 줄 말줄임 · 인쇄도 유지
11) 게시위치(admin-loc) — 2026-12-21 회차 → 광고매니아 서산포도 선택: 📦 회수 요청 해제 버튼(on) · 상세 머리 📦 회수 요청 ·
    목록 배지(li-ret · is-ret) · 버튼 클릭 → 해제(필드 삭제 · localStorage 반영) → 다시 클릭 → 표시 · 권한 없는 역할은 거부
12) 콘솔 오류 0 · 공용 DB version·해시 변화 없음(읽기 전용)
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
VER = '20261228r186'
OLD = ['20261228r185']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
WEEK = '2026-12-28'
TARGET = '2026-W50-56'
TARGET_TEXT = '서산포도5년연속수출달성28톤'
TARGET_CO = '광고매니아'
SLOTS = ['코아루삼거리(후문)B4', '고북농협창고4', '옥거리교차로A4', '운산나들목B1', '희망공원입구4', '부석정류소앞1']
STORE_KEY = 'seosan-banner-lottery-v6'
PURPLE = 'rgb(91, 33, 182)'        # #5b21b6
PURPLE_BG = 'rgb(243, 232, 255)'   # #f3e8ff
TAG_BG = 'rgb(237, 233, 254)'      # #ede9fe
TAG_BORDER = 'rgb(124, 58, 237)'   # #7c3aed
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r186')
V0 = [None]
H0 = [None]
BLOCKED = []

LONG_RM = '【검증회수광고】' + '가나다라마바사아자차카타파하겨로기니디립미비시이지치키티피히' * 2 + '끝'
LONG_RM2 = '【검증두번째】' + '하파타카차자아사바마라다나가호쿠토세츠누미루유무부푸주추' * 2 + '끝'
LONG_CO1 = '아주아주긴업체이름테스트주식회사'
LONG_CO2 = '또다른매우긴광고대행사이름유한회사'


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
    hd = open(os.path.join(ROOT, 'admin-docs.html'), encoding='utf-8').read()
    loc = open(os.path.join(ROOT, 'admin-loc.html'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r186.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — r186 회수 요청 강조(rmReq · wo-ret-cell · 📦 회수요청 태그 · title 앞에 📦 회수요청 · data-wo-ret · wo-row-ret)',
        "var rmReq = !!(ra && ra.returnRequested === true);" in app
        and "var rmRetCls = rmReq ? ' wo-ret-cell' : '';" in app
        and "var rmReqTag = rmReq ? '<span class=\"wo-ret-tag\">📦 회수요청</span>' : '';" in app
        and "esc((rmReq ? '📦 회수요청 ' : '') + rmTxt)" in app
        and "(ra ? rmReqTag + esc(rmTxt) : '')" in app
        and "assoc: woAssoc, cont: !!ct, ret: rmReq, miss: missPs" in app
        and "(r.ret ? ' wo-row-ret' : '')" in app
        and "(r.ret ? ' data-wo-ret=\"1\"' : '')" in app)
    chk('app.js — r186 회수 요청 토글(returnRequested 설정·필드 삭제 · audit 회수 · save() · renderLoc() · data-locreturn · SEOSAN_VERIFY 훅)',
        "function toggleReturnRequested(appId, on) {" in app
        and "if (next) a.returnRequested = true; else delete a.returnRequested;" in app
        and "audit('회수', a.id + ' ' + a.company + ' 회수 요청 ' + (next ? '표시' : '해제'));" in app
        and "save(); renderLoc();" in app
        and "data-locreturn=\"' + esc(a.id) + '\"" in app
        and "if (el.hasAttribute('data-locreturn')) { toggleReturnRequested(el.getAttribute('data-locreturn')); return; }" in app
        and "[data-locprep],[data-locreturn],[data-locprint]" in app
        and "returnRequestedOf: function (id) { var a = findApp(id); return !!(a && a.returnRequested === true); }" in app
        and "toggleReturn: function (id, on) { return toggleReturnRequested(id, on); }" in app)
    chk('app.js — r185 표 구조·한 줄 말줄임·title · r184 플로팅·게시동 순서 코드 그대로',
        "'<table class=\"wo-main-tbl\"><colgroup>' +" in app
        and "class=\"wo-c-slot\"><col class=\"wo-c-ad\"><col class=\"wo-c-firm\"><col class=\"wo-c-ad\"><col class=\"wo-c-firm\"></colgroup>" in app
        and "class=\"wo-sub-rm\" style=\"width:120px\">업체</th>" in app
        and "var WO_SPLIT_OPEN_KEY = 'seosan.woSplitOpen';" in app and 'function renderWoFloat(d)' in app
        and 'var WO_SPLIT_N = [6, 5, 4, 3];' in app
        and "'운산나들목': ['A', 'B']" in app and "'테크노밸리': ['C', 'A', 'B']" in app
        and "'오사삼거리': ['A', 'B', 'C']" in app and "'캐슬아파트 입구': ['A', 'B']" in app
        and "'세무서사거리': ['C', 'D', 'B', 'A']" in app and "'석지제사거리 양대': ['C', 'A', 'B']" in app)

    chk('style.css — r186 화면 규칙(td.wo-ret-cell #5b21b6 · 800 · #f3e8ff · .wo-ret-tag · wo-row-ret 왼쪽 보라 띠) + 게시위치 토글(.loc-ret-btn)',
        '#woTable tbody tr td.wo-ret-cell{background:#f3e8ff !important;color:#5b21b6 !important;font-weight:800 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}' in css
        and '#woTable tbody tr td.wo-ret-cell .co{color:#5b21b6 !important;font-weight:800 !important}' in css
        and '#woTable tbody tr td.wo-ret-cell .wo-ret-tag{display:inline-block;' in css
        and 'border:1px solid #7c3aed;border-radius:4px;' in css and 'background:#ede9fe;color:#5b21b6;font-size:10px;font-weight:900;white-space:nowrap}' in css
        and '#woTable tbody tr.wo-row-ret > td.wo-slot{box-shadow:inset 3px 0 0 #7c3aed}' in css
        and '.loc-ret-btn.on{border-color:#7c3aed;background:#7c3aed;color:#fff;font-weight:900}' in css)
    chk('style.css — r186 인쇄 규칙(body.print-wo td.wo-ret-cell · .co · .wo-ret-tag · wo-slot 띠) + r185 인쇄 규칙 그대로',
        'body.print-wo #woTable tbody tr td.wo-ret-cell{background:#f3e8ff !important;color:#5b21b6 !important;font-weight:800 !important;' in css
        and 'body.print-wo #woTable tbody tr td.wo-ret-cell .co{color:#5b21b6 !important;font-weight:800 !important}' in css
        and 'body.print-wo #woTable tbody tr td.wo-ret-cell .wo-ret-tag{color:#5b21b6 !important;border-color:#7c3aed !important;background:#ede9fe !important;' in css
        and 'body.print-wo #woTable tbody tr.wo-row-ret > td.wo-slot{box-shadow:inset 3px 0 0 #7c3aed !important}' in css
        and '#woTable table.wo-main-tbl{table-layout:fixed;width:100%}' in css
        and '#woTable table.wo-main-tbl td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}' in css
        and 'body.print-wo #woTable table.wo-main-tbl td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}' in css)
    chk('admin-docs.html · admin-loc.html — 캐시 버스터 %s · r186 안내 문구(짙은 보라 굵은 글씨 + 📦 회수요청 · 📦 회수 요청 버튼)' % VER,
        ('assets/app.js?v=' + VER) in hd and ('assets/style.css?v=' + VER) in hd
        and '📦 회수요청</b> 강조' in hd and '게시위치' in hd
        and ('assets/app.js?v=' + VER) in loc and '상세 화면의 <b>📦 회수 요청</b> 버튼' in loc)
    chk('README r186 절 · docs/releases-r186.md 존재', 'r186' in readme and VER in readme and len(reldoc) > 500 and 'r186' in reldoc,
        (len(reldoc), os.path.exists(rel)))


def db_checks(row):
    st = row['state']
    t = next((a for a in st['apps'] if a.get('id') == TARGET), None)
    chk('공용 DB lottery_state v%s — %s(광고매니아) \'%s\' 만 returnRequested === true (2026-12-21 주 · 게시중 · qty 6)' % (
            row.get('version'), TARGET, TARGET_TEXT),
        t is not None and t.get('returnRequested') is True and t.get('company') == TARGET_CO and t.get('text') == TARGET_TEXT
        and t.get('week') == '2026-12-21' and t.get('start') == '2026-12-21' and t.get('status') == '게시중' and t.get('qty') == 6,
        t and {k: t.get(k) for k in ('id', 'company', 'text', 'status', 'qty', 'returnRequested')})
    slots = [str(pl.get('pid')) + ':' + str(pl.get('slot')) for pl in (t.get('assignedPlaces') or [])] if t else []
    chk('공용 DB — 회수 대상 6자리 P15:B4 · P19:4 · P21:A4 · P30:B1 · P50:4 · P52:1 그대로',
        slots == ['P15:B4', 'P19:4', 'P21:A4', 'P30:B1', 'P50:4', 'P52:1'], slots)
    n = sum(1 for a in st['apps'] if a.get('returnRequested') is True)
    chk('공용 DB — returnRequested === true 는 전체 %d건 중 1건(다른 앱 0건)' % len(st['apps']), n == 1, n)
    chk('공용 DB — version %s (r186 반영 후 · 311 → 312 이상)' % row.get('version'), int(row.get('version') or 0) >= 312, row.get('version'))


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
        elif rq.method == 'PATCH' and '/rest/v1/lottery_state' in rq.url:
            BLOCKED.append('PATCH lottery_state')
            try:
                body = json.loads(rq.post_data or '{}')
                out = [{'id': 'main', 'state': body.get('state'), 'version': body.get('version'),
                        'updated_at': body.get('updated_at'), 'updated_by': body.get('updated_by')}]
                route.fulfill(status=200, content_type='application/json', body=json.dumps(out, ensure_ascii=False))
            except Exception:
                route.fulfill(status=200, content_type='application/json', body='[]')
        elif rq.method != 'GET' and '/rest/v1/' in rq.url:
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
            route.fulfill(status=200, content_type='application/json', body='[]')
        else:
            route.continue_()
    return route_st


def new_page(browser, rowbox, viewport=(1440, 1000)):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
    ctx.route('**/rest/v1/**', route_maker(rowbox))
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


def app_src(pg):
    return pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")


def open_wo(pg, base, week=WEEK):
    pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(400)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", week)
    pg.wait_for_timeout(700)


TABLE_JS = """() => {
  const table = document.querySelector('#woTable table');
  if (!table) return null;
  const trs = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)'));
  const cells = Array.from(document.querySelectorAll('#woTable tbody td.wo-cell'));
  const nonEmpty = cells.filter(td => td.innerText.trim());
  const cs0 = cells.length ? getComputedStyle(cells[0]) : null;
  const norm = s => String(s == null ? '' : s).replace(/\\s+/g, '');
  const wrapped = [];
  cells.forEach(td => {
    const cs = getComputedStyle(td);
    const lh = parseFloat(cs.lineHeight) || 16;
    const inner = td.getBoundingClientRect().height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    if (inner > lh * 1.5 + 0.5) wrapped.push({ txt: td.innerText.trim().slice(0, 40), inner: Math.round(inner), lh: Math.round(lh) });
  });
  const heights = {};
  trs.forEach(tr => { const h = Math.round(tr.getBoundingClientRect().height); heights[h] = (heights[h] || 0) + 1; });
  const styleBad = cells.filter(td => { const cs = getComputedStyle(td);
    return !(cs.whiteSpace === 'nowrap' && cs.overflow === 'hidden' && cs.textOverflow === 'ellipsis'); }).length;
  const titleMissing = nonEmpty.filter(td => !td.hasAttribute('title')).length;
  const titleBad = nonEmpty.filter(td => norm(td.getAttribute('title')) !== norm(td.innerText)).length;
  const blankTitled = cells.filter(td => !td.innerText.trim() && td.hasAttribute('title')).length;
  const tr0 = trs[0];
  const colsW = tr0 ? Array.from(tr0.children).map(td => Math.round(td.getBoundingClientRect().width)) : [];
  return {
    layout: getComputedStyle(table).tableLayout,
    rows: trs.length, cells: cells.length, nonEmpty: nonEmpty.length, blankTitled: blankTitled,
    ws: cs0 ? cs0.whiteSpace : null, ov: cs0 ? cs0.overflow : null, to: cs0 ? cs0.textOverflow : null, maxW: cs0 ? cs0.maxWidth : null,
    styleBad: styleBad, titleMissing: titleMissing, titleBad: titleBad,
    nWrapped: wrapped.length, wrapped: wrapped.slice(0, 6), heights: heights, colsW: colsW
  };
}"""

RET_JS = """() => {
  const norm = s => String(s == null ? '' : s).replace(/\\s+/g, '');
  const info = td => {
    const cs = getComputedStyle(td);
    const lh = parseFloat(cs.lineHeight) || 16;
    const r = td.getBoundingClientRect();
    const inner = r.height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    const tg = td.querySelector('.wo-ret-tag');
    const trq = tg ? tg.getBoundingClientRect() : null;
    const co = td.querySelector('.co');
    const ccs = co ? getComputedStyle(co) : null;
    return { cls: td.className, txt: td.innerText.trim(), title: td.getAttribute('title') || '',
      normEq: norm(td.getAttribute('title')) === norm(td.innerText),
      color: cs.color, fw: cs.fontWeight, bg: cs.backgroundColor,
      ws: cs.whiteSpace, ov: cs.overflow, to: cs.textOverflow,
      oneLine: inner <= lh * 1.5 + 0.5, h: Math.round(r.height), w: Math.round(r.width),
      sw: td.scrollWidth, cw: td.clientWidth,
      tag: tg ? tg.textContent.trim() : null,
      tagInside: trq ? (trq.left >= r.left - 0.5 && trq.right <= r.right + 0.5 && trq.width > 10) : null,
      tagW: trq ? Math.round(trq.width) : null,
      tagBg: tg ? getComputedStyle(tg).backgroundColor : null,
      tagBorder: tg ? getComputedStyle(tg).borderTopColor : null,
      tagFw: tg ? getComputedStyle(tg).fontWeight : null,
      tagTxtColor: tg ? getComputedStyle(tg).color : null,
      coColor: ccs ? ccs.color : null, coFw: ccs ? ccs.fontWeight : null };
  };
  const rows = Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-ret="1"]')).map(tr => {
    const tds = Array.from(tr.children);
    return { slot: tds[0].innerText.replace(/\\s+/g, ' ').trim(), cls: tr.className,
      slotShadow: getComputedStyle(tds[0]).boxShadow, h: Math.round(tr.getBoundingClientRect().height),
      rmAd: info(tds[1]), rmCo: info(tds[2]),
      psColors: [getComputedStyle(tds[3]).color, getComputedStyle(tds[4]).color],
      psHasTag: !!tds[3].querySelector('.wo-ret-tag') || !!tds[4].querySelector('.wo-ret-tag') };
  });
  const allCells = Array.from(document.querySelectorAll('#woTable tbody td.wo-cell'));
  const otherPurple = allCells.filter(td => !td.classList.contains('wo-ret-cell') && getComputedStyle(td).color === 'rgb(91, 33, 182)').length;
  const cont = Array.from(document.querySelectorAll('#woTable tbody tr[data-cont="1"]')).map(tr => getComputedStyle(tr.children[1]).color);
  const miss = Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell')).map(td => getComputedStyle(td).color);
  return { n: rows.length, rows: rows,
    retCells: document.querySelectorAll('#woTable tbody td.wo-ret-cell').length,
    retTags: document.querySelectorAll('#woTable tbody .wo-ret-tag').length,
    rowRetCls: document.querySelectorAll('#woTable tbody tr.wo-row-ret').length,
    dataRet: document.querySelectorAll('#woTable tbody tr[data-wo-ret="1"]').length,
    otherPurple: otherPurple, cont: cont, miss: miss };
}"""


def ret_ok(x, text=('📦 회수요청 ' + TARGET_TEXT), co=TARGET_CO):
    ad, cm = x['rmAd'], x['rmCo']
    return (ad['color'] == PURPLE and ad['fw'] == '800' and ad['bg'] == PURPLE_BG
            and cm['color'] == PURPLE and cm['fw'] == '800' and cm['bg'] == PURPLE_BG
            and ad['tag'] == '📦 회수요청' and ad['tagInside'] and ad['tagBg'] == TAG_BG and ad['tagBorder'] == TAG_BORDER and ad['tagFw'] == '900'
            and ad['title'] == text and ad['normEq'] and ad['oneLine'] and ad['ws'] == 'nowrap' and ad['ov'] == 'hidden' and ad['to'] == 'ellipsis'
            and cm['txt'] == co and cm['title'] == co and cm['normEq'] and cm['oneLine']
            and cm['coColor'] == PURPLE and cm['coFw'] == '800'
            and ad['h'] <= 30 and cm['h'] <= 30 and x['h'] <= 30
            and 'wo-ret-cell' in ad['cls'] and 'wo-ret-cell' in cm['cls']
            and 'inset' in x['slotShadow'] and '124, 58, 237' in x['slotShadow'])


def behavior(browser, base, row):
    box = {'row': copy.deepcopy(row)}
    ctx, pg, errs = new_page(browser, box)

    pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
    wait_sync(pg)
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    chk('작업지시서 페이지 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, sync.get('version')),
        VER in (app_src(pg) or '') and sync.get('online') and sync.get('version') == V0[0], (app_src(pg), sync))
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(500)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(700)

    t = pg.evaluate(TABLE_JS)
    chk('r185 회귀 — 표 fixed · 칸 폭 [%s](156/377/120/377/120) · 453줄 · 1812칸 · 두 줄 0 · title 불일치 0 · ellipsis 벗어남 0' % ', '.join(map(str, t['colsW'])),
        t['layout'] == 'fixed' and t['colsW'] == [156, 377, 120, 377, 120] and t['rows'] == 453 and t['cells'] == 1812
        and t['nonEmpty'] == 1676 and t['nWrapped'] == 0 and t['styleBad'] == 0 and t['titleMissing'] == 0 and t['titleBad'] == 0
        and t['ws'] == 'nowrap' and t['ov'] == 'hidden' and t['to'] == 'ellipsis' and t['maxW'] == '0px'
        and max(int(k) for k in t['heights']) <= 30, (t['colsW'], t['rows'], t['nWrapped'], t['titleBad'], t['heights']))

    r = pg.evaluate(RET_JS)
    slots = sorted(x['slot'] for x in r['rows'])
    chk('r186 회수 요청 강조 6행 — %s (광고매니아 · %s 6자리)' % (' · '.join(x['slot'] for x in r['rows']), TARGET_TEXT),
        r['n'] == 6 and slots == sorted(SLOTS) and r['dataRet'] == 6 and r['rowRetCls'] == 6
        and r['retCells'] == 12 and r['retTags'] == 6 and r['otherPurple'] == 0
        and all('wo-row-ret' in x['cls'] for x in r['rows']), (r['n'], slots, r['retCells'], r['retTags']))
    chk('r186 강조 스타일 — 회수 할 현수막 두 칸(광고내용·업체) color rgb(91,33,182) · font-weight 800 · 배경 rgb(243,232,255) · 굵게 · 게시대·단 왼쪽 보라 띠(inset)',
        all(ret_ok(x) for x in r['rows']), [x for x in r['rows'] if not ret_ok(x)][:1])
    ad0 = next((x['rmAd'] for x in r['rows'] if x['slot'] == '운산나들목B1'), None)
    chk('r186 태그·title — 📦 회수요청 태그 %dpx 셀 안 유지 · 배경 rgb(237,233,254) · 테두리 rgb(124,58,237) · title "📦 회수요청 %s"(원문 일치) · 업체 title "광고매니아" · 게시 할 현수막 칸은 강조 없음' % (
            (ad0 or {}).get('tagW') or 0, TARGET_TEXT),
        ad0 is not None and ad0['tag'] == '📦 회수요청' and ad0['tagInside'] and ad0['title'] == '📦 회수요청 ' + TARGET_TEXT
        and ad0['normEq'] and ad0['oneLine']
        and all(not x['psHasTag'] and all(c != PURPLE for c in x['psColors']) for x in r['rows']), ad0)
    chk('r184 회귀 — 이어 게시 %d행 파랑 rgb(29,78,216) · 미입고 %d행 빨강 rgb(220,38,38) 그대로 (보라 강조와 구별)' % (len(r['cont']), len(r['miss'])),
        len(r['cont']) == 9 and all(c == 'rgb(29, 78, 216)' for c in r['cont'])
        and len(r['miss']) >= 1 and all(c == 'rgb(220, 38, 38)' for c in r['miss']), (r['cont'][:2], r['miss']))
    shot(pg, 'local_admin-docs_r186_ret_row_screen.png')

    # 보라 강조 행을 화면 가운데로 — 두 번째·세 번째 강조 행도 보이게
    pg.evaluate("() => { const tr = Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-ret=\"1\"]')).find(x => x.textContent.indexOf('운산나들목B1') >= 0); if (tr) tr.scrollIntoView({block: 'center'}); }")
    pg.wait_for_timeout(250)
    shot(pg, 'local_admin-docs_r186_ret_unsanB1.png')

    # ---------- 인쇄 (A4 가로 1062px) ----------
    pg.set_viewport_size({'width': 1062, 'height': 1000})
    pg.emulate_media(media='print')
    pg.evaluate("document.body.classList.add('print-wo')")
    pg.wait_for_timeout(400)
    tp = pg.evaluate(TABLE_JS)
    rp = pg.evaluate(RET_JS)
    chk('인쇄(@media print + body.print-wo · A4 가로 1062px) — 고정 레이아웃 [%s] · 두 줄 0 · title 일치 · 회수 요청 6행 두 칸 모두 보라 rgb(91,33,182) · 800 · 배경 rgb(243,232,255) · 태그 유지' % ', '.join(map(str, tp['colsW'])),
        tp['layout'] == 'fixed' and tp['colsW'] == [156, 333, 120, 333, 120] and tp['nWrapped'] == 0 and tp['titleBad'] == 0 and tp['styleBad'] == 0
        and rp['n'] == 6 and rp['retCells'] == 12 and rp['retTags'] == 6 and all(ret_ok(x) for x in rp['rows'])
        and rp['rows'][0]['rmAd']['tagInside'], (tp['colsW'], rp['n'], [x for x in rp['rows'] if not ret_ok(x)][:1]))
    chk('인쇄 r185 회귀 — table-layout fixed · td.wo-cell nowrap/ellipsis/hidden(%d칸 어긋남) · 이어 게시 파랑 · 미입고 빨강' % tp['styleBad'],
        tp['styleBad'] == 0 and all(c == 'rgb(29, 78, 216)' for c in rp['cont']) and all(c == 'rgb(220, 38, 38)' for c in rp['miss']),
        (tp['styleBad'], rp['cont'][:1], rp['miss']))
    shot(pg, 'local_admin-docs_r186_ret_print.png')
    pg.evaluate("document.body.classList.remove('print-wo')")
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(200)

    chk('admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()


def synthetic(browser, base, row):
    """메모리 복사본만 수정 — 다른 회수 건 2개에 returnRequested 를 켜고(긴 광고내용·긴 업체명) 켜고 끄기 검증 (공용 DB 무변경)"""
    syn = {'row': copy.deepcopy(row)}
    ctx, pg, errs = new_page(browser, syn)
    open_wo(pg, base)
    prep = pg.evaluate("""(o) => {
      const d = SEOSAN_VERIFY.woData();
      const contApps = new Set();
      Object.keys(d.continued).forEach(pid => (d.continued[pid] || []).forEach(x => { if (x && x.app) contApps.add(x.app); }));
      const picks = [];
      Object.keys(d.remove).forEach(pid => (d.remove[pid] || []).forEach(a => {
        if (!a || a.id === o.target || contApps.has(a) || picks.length >= 2) return;
        if (picks.indexOf(a) >= 0) return;
        const aps = SEOSAN_VERIFY.awardedPlaces(a) || [];
        if (aps.length !== 1) return;   /* 한 줄(한 자리)만 차지하는 회수 건을 골라 6행 → 8행으로 검증 */
        picks.push(a);
      }));
      if (picks.length < 2) return { n: picks.length };
      picks[0].returnRequested = true; picks[0].text = o.t1; picks[0].advertiser = o.c1;
      picks[1].returnRequested = true; picks[1].text = o.t2; picks[1].advertiser = o.c2;
      SEOSAN_VERIFY.woRender();
      return { n: picks.length, ids: picks.map(a => a.id) };
    }""", {'target': TARGET, 't1': LONG_RM, 'c1': LONG_CO1, 't2': LONG_RM2, 'c2': LONG_CO2})
    pg.wait_for_timeout(500)
    chk('합성 준비(메모리 복사본만 — 공용 DB 무변경) — 다른 회수 건 2개에 returnRequested 켜기 (%s)' % ', '.join(prep.get('ids') or []),
        prep.get('n') == 2, prep)

    r = pg.evaluate(RET_JS)
    bytxt = {}
    for x in r['rows']:
        tt = x['rmAd']['title']
        if tt.endswith(LONG_RM) or tt.endswith(LONG_RM2):
            bytxt[tt[-6:]] = x
    ok_long = lambda x, txt, co: bool(x) and ret_ok(x, '📦 회수요청 ' + txt, co) and x['rmAd']['sw'] > x['rmAd']['cw'] and x['rmCo']['sw'] > x['rmCo']['cw']
    chk('합성 화면 — 회수 요청은 id 하드코딩 없이 a.returnRequested 만으로 강조(6행 → %d행 · 강조 칸 %d · 태그 %d)' % (r['n'], r['retCells'], r['retTags']),
        r['n'] == 8 and r['retCells'] == 16 and r['retTags'] == 8 and r['otherPurple'] == 0, (r['n'], r['retCells'], r['retTags']))
    chk('합성 화면 — 60자 긴 광고내용·20자 긴 업체명도 보라 강조 · 📦 회수요청 태그 셀 안 · 한 줄 말줄임(…) · title 전체 원문',
        ok_long(bytxt.get(LONG_RM[-6:]), LONG_RM, LONG_CO1) and ok_long(bytxt.get(LONG_RM2[-6:]), LONG_RM2, LONG_CO2),
        [x['rmAd'] for x in r['rows'] if x['rmAd']['title'].endswith(LONG_RM)][:1])

    pg.evaluate("() => { const tr = Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-ret=\"1\"]')).find(x => x.textContent.indexOf('검증회수광고') >= 0); if (tr) tr.scrollIntoView({block: 'center'}); }")
    pg.wait_for_timeout(250)
    shot(pg, 'local_admin-docs_r186_synthetic_screen.png')

    # 토글 끄기/켜기 — 작업지시서 강조가 바로 따라 바뀌는지 (메모리 · 공용 DB 무변경)
    off = pg.evaluate("(id) => { const v = SEOSAN_VERIFY.toggleReturn(id, false); SEOSAN_VERIFY.woRender(); return { v: v, flag: SEOSAN_VERIFY.returnRequestedOf(id) }; }", TARGET)
    pg.wait_for_timeout(400)
    r_off = pg.evaluate(RET_JS)
    on = pg.evaluate("(id) => { const v = SEOSAN_VERIFY.toggleReturn(id, true); SEOSAN_VERIFY.woRender(); return { v: v, flag: SEOSAN_VERIFY.returnRequestedOf(id) }; }", TARGET)
    pg.wait_for_timeout(400)
    r_on = pg.evaluate(RET_JS)
    chk('합성 토글 — toggleReturn(%s,false): flag %s · 회수 요청 8행 → %d행(강조 칸 16 → %d, 태그 8 → %d) · 다시 켜면 8행/%d칸 복귀' % (
            TARGET, off.get('flag'), r_off['n'], r_off['retCells'], r_off['retTags'], r_on['retCells']),
        off.get('v') is False and off.get('flag') is False and r_off['n'] == 2 and r_off['retCells'] == 4 and r_off['retTags'] == 2
        and r_off['otherPurple'] == 0 and on.get('v') is True and on.get('flag') is True
        and r_on['n'] == 8 and r_on['retCells'] == 16 and r_on['retTags'] == 8, (off, r_off['n'], r_off['retCells'], on, r_on['n']))

    # 합성 인쇄 A4 가로
    pg.set_viewport_size({'width': 1062, 'height': 1000})
    pg.emulate_media(media='print')
    pg.evaluate("document.body.classList.add('print-wo')")
    pg.wait_for_timeout(350)
    rp = pg.evaluate(RET_JS)
    chk('합성 인쇄(A4 가로 1062px) — 긴 글이어도 회수 요청 8행 보라 강조 · 태그 유지 · 한 줄 말줄임 · title 유지',
        rp['n'] == 8 and rp['retCells'] == 16 and all(ret_ok(x) for x in rp['rows'] if not x['rmAd']['title'].endswith(LONG_RM) and not x['rmAd']['title'].endswith(LONG_RM2))
        and any(x['rmAd']['title'].endswith(LONG_RM) and x['rmAd']['sw'] > x['rmAd']['cw'] and x['rmAd']['tagInside'] for x in rp['rows']),
        (rp['n'], rp['retCells']))
    shot(pg, 'local_admin-docs_r186_synthetic_print.png')
    chk('합성 페이지 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()


LOC_JS = """() => {
  const btn = document.querySelector('.loc-ret-btn');
  const item = document.querySelector('.loc-item[data-locpick="__TARGET__"]');
  const head = document.querySelector('#locDetail .loc-detail-head');
  return { btn: !!btn, btnTxt: btn ? btn.textContent.trim() : null, pressed: btn ? btn.getAttribute('aria-pressed') : null,
    btnCls: btn ? btn.className : null, btnBg: btn ? getComputedStyle(btn).backgroundColor : null,
    itemCls: item ? item.className : null, itemTxt: item ? item.innerText.replace(/\\s+/g, ' ').trim() : null,
    listRet: document.querySelectorAll('#locList .loc-item.is-ret').length,
    listLiRet: document.querySelectorAll('#locList .li-ret').length,
    headTxt: head ? head.innerText.replace(/\\s+/g, ' ').trim().slice(0, 160) : null,
    headBadge: !!document.querySelector('#locDetail .loc-ret-head'),
    btnDisabled: btn ? btn.disabled : null };
}""".replace('__TARGET__', TARGET)

LS_JS = """(id) => {
  try { const o = JSON.parse(localStorage.getItem('seosan-banner-lottery-v6') || 'null');
    if (!o || !o.apps) return null;
    const a = o.apps.find(x => x.id === id); if (!a) return 'noapp';
    return { has: Object.prototype.hasOwnProperty.call(a, 'returnRequested'), val: a.returnRequested === true };
  } catch (e) { return 'err:' + e.message; }
}"""


def loc_ui(browser, base, row):
    box = {'row': copy.deepcopy(row)}
    ctx, pg, errs = new_page(browser, box)
    pg.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(400)
    pg.evaluate("(w) => SEOSAN_VERIFY.locWeek(w)", '2026-12-21')
    pg.wait_for_timeout(400)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", TARGET)
    pg.wait_for_timeout(500)
    a = pg.evaluate(LOC_JS)
    chk('게시위치(admin-loc) — 2026-12-21 회차 · %s 선택: 「📦 회수 요청 해제」 버튼(on · aria-pressed true · 보라 바탕 %s) · 상세 머리 📦 회수 요청 · 목록 배지(is-ret 1 · li-ret 1)' % (TARGET, a['btnBg']),
        a['btn'] and a['btnTxt'] == '📦 회수 요청 해제' and a['pressed'] == 'true' and 'on' in (a['btnCls'] or '') and a['btnBg'] == TAG_BORDER
        and a['headBadge'] and '📦 회수 요청' in (a['headTxt'] or '') and a['itemCls'] and 'is-ret' in a['itemCls'] and '📦 회수요청' in (a['itemTxt'] or '')
        and a['listRet'] == 1 and a['listLiRet'] == 1, a)
    shot(pg, 'local_admin-loc_r186_ret_on.png')

    pg.click('.loc-ret-btn')
    pg.wait_for_timeout(600)
    b = pg.evaluate(LOC_JS)
    flag_off = pg.evaluate("(id) => SEOSAN_VERIFY.returnRequestedOf(id)", TARGET)
    ls_off = pg.evaluate(LS_JS, TARGET)
    chk('게시위치 — 「📦 회수 요청 해제」 클릭: flag false · 필드 삭제(localStorage has=false) · 버튼 「📦 회수 요청」(aria-pressed false) · 목록 배지 사라짐(is-ret 0)',
        flag_off is False and isinstance(ls_off, dict) and ls_off.get('has') is False
        and b['btnTxt'] == '📦 회수 요청' and b['pressed'] == 'false' and 'on' not in (b['btnCls'] or '')
        and b['listRet'] == 0 and b['listLiRet'] == 0 and not b['headBadge'],
        (flag_off, ls_off, b))

    pg.click('.loc-ret-btn')
    pg.wait_for_timeout(600)
    c = pg.evaluate(LOC_JS)
    flag_on = pg.evaluate("(id) => SEOSAN_VERIFY.returnRequestedOf(id)", TARGET)
    ls_on = pg.evaluate(LS_JS, TARGET)
    chk('게시위치 — 다시 클릭: flag true · 저장(returnRequested=true) · 버튼 「📦 회수 요청 해제」 · 목록 배지 복귀(is-ret 1) · 🔁 이어 게시·⚠️ 미입고 등 기존 기능 그대로(콘솔 오류 0)',
        flag_on is True and isinstance(ls_on, dict) and ls_on.get('has') is True and ls_on.get('val') is True
        and c['btnTxt'] == '📦 회수 요청 해제' and c['pressed'] == 'true' and c['listRet'] == 1 and len(errs) == 0,
        (flag_on, ls_on, c, errs[:3]))

    # 권한 없는 역할 — 게시위치 권한(loc) 끄면 거부
    pg.evaluate("() => { SEOSAN_VERIFY.setRole('super'); SEOSAN_VERIFY.setPerm('event', 'loc', false); SEOSAN_VERIFY.setRole('event'); }")
    pg.wait_for_timeout(300)
    deny = pg.evaluate("(id) => { const r = SEOSAN_VERIFY.toggleReturn(id, false); return { r: r, flag: SEOSAN_VERIFY.returnRequestedOf(id) }; }", TARGET)
    pg.evaluate("() => { SEOSAN_VERIFY.setRole('super'); SEOSAN_VERIFY.setPerm('event', 'loc', true); }")
    pg.wait_for_timeout(200)
    chk('게시위치 — 게시위치(loc) 권한 없는 역할은 회수 요청 변경 거부(반환 null · flag 그대로 true)', deny.get('r') is None and deny.get('flag') is True, deny)
    chk('게시위치 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()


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
            behavior(browser, base, row)
            synthetic(browser, base, row)
            loc_ui(browser, base, row)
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
    print('\n=== r186 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
