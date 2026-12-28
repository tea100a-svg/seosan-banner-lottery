# -*- coding: utf-8 -*-
"""r185 검증 — 작업지시서(admin-docs.html) 업체명·광고내용 한 줄 말줄임(…)
   · 김재봉 님 지시: 긴 광고내용·업체명이 두 줄로 줄바꿈되지 않고 한 줄 잘림(white-space:nowrap; overflow:hidden; text-overflow:ellipsis)
   · 화면·인쇄(@media print) 공통 · 배지(🔁 이어 게시 · 직접설치 · ⚠️ 미입고) 안 밀림 · title 로 전체 원문 · r184 기능 회귀 없음

    python3 seosan-banner-lottery/multipage/verify_r185.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261228r185 · 구버전(20261227r184) 잔존 0
 2) app.js — r185 표(table.wo-main-tbl · colgroup 5칸 : wo-c-slot/wo-c-ad/wo-c-firm/wo-c-ad/wo-c-firm) ·
    게시대·단 156px · 업체 120px · 광고내용·업체 셀 4곳 전부 title(전체 원문) · r184 플로팅·동 순서 코드 그대로
 3) style.css — #woTable table.wo-main-tbl{table-layout:fixed;width:100%} · col.wo-c-slot 156px · col.wo-c-firm 120px ·
    td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0} (화면 + @media print 둘 다)
 4) admin-docs.html — app.js?v=20261228r185 · r184 안내 문구 그대로
 5) 회귀 — WORK_ORDER_SEQ 109개 · WO_DONG_ORDER 6개(운산나들목 A→B 포함) · PHOTO_FOLDERS · DONG_PRIORITY 그대로 ·
    README r185 절 · docs/releases-r185.md
[동작 — Chromium, 로컬 서버, 공용 DB 읽기 전용(응답 라우트 주입 · 비GET 전부 차단)]
 6) 2026-12-28 작업지시서 — 453줄 · 셀 1812개(빈 칸 제외 1676개 전부 title) · table-layout fixed · 칸 폭 [156, 377, 120, 377, 120]
 7) 모든 td.wo-cell — computed white-space:nowrap · overflow:hidden · text-overflow:ellipsis · max-width:0px(화면)
 8) 두 줄로 넘어가는 셀 0개 — 셀 안쪽 높이 ≤ 줄높이×1.5 · 행 높이 24~25px(묶음 경계 행 제외) · 게시대·단 칸 글자 잘림 0
 9) 긴 업체명(오스카55플란트치과의원 25칸) — scrollWidth > clientWidth(… 말줄임 실제 동작) · 한 줄 · title 전체 원문
10) 🔁 이어 게시 9행 — 배지가 셀 안에 그대로 · 한 줄 · title '🔁 이어 게시 <원문>' · ⚠️ 미입고 1행 — 배지 안 밀림 · 한 줄 · title '⚠️ 미입고 <원문>'
11) r184 회귀 — 운산나들목 7줄 A1~A4→B1~B3 · 테크노밸리 C→A→B · 오사 A→B→C · 캐슬 A→B · 세무서 C→D→B→A · 양대 C→A→B ·
    철거 417/이어 게시 9/설치 424/표 453줄 · '빈 게시대 포함(전체)' 580줄/82곳 · 운산 10줄 A1~A5→B1~B5
12) r184 플로팅 — 기본 접힘(최상단 우측 top 8 right 12 · 컴팩트 토글) · 펼침(560px · 우측 기준 좌측 확장 · 칩 5개) ·
    6등분 18경계 · ▶ 접기 후 18경계 유지 · 스크롤 보정 · 새로고침 유지 · 인쇄 숨김
13) 인쇄(@media print + body.print-wo) — float 숨김 · 18경계(#fff7e6 · 점선 #b45309) · 파란/빨간 글씨 유지 ·
    table-layout fixed · td.wo-cell nowrap/ellipsis/hidden · 두 줄 0 · 오스카… 말줄임 유지
14) 합성(메모리 복사본만 — 공용 DB 무변경) — 60자 긴 광고내용·20자 긴 업체명·직접설치 배지·이어 게시 배지 ·
    화면 + 인쇄(A4 가로 1062px) 모두 한 줄 말줄임 · 배지 셀 안에 유지 · title 전체 원문
15) 콘솔 오류 0 · 공용 DB version·해시 변화 없음(읽기 전용)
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
VER = '20261228r185'
OLD = ['20261227r184']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
WEEK = '2026-12-28'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r185')
V0 = [None]
H0 = [None]
BLOCKED = []

TECHNO_ORDER = ['테크노밸리 주거지역C%d' % i for i in range(1, 6)] + ['테크노밸리 주거지역A%d' % i for i in range(1, 6)] + \
               ['테크노밸리 상업지역B%d' % i for i in range(1, 6)]
OSA_ORDER = ['오사삼거리A%d' % i for i in range(1, 6)] + ['오사삼거리B%d' % i for i in range(1, 6)] + \
            ['오사삼거리C%d' % i for i in range(1, 6)]
CASTLE_ORDER = ['캐슬아파트 입구A%d' % i for i in range(1, 6)] + ['캐슬아파트 입구B%d' % i for i in range(1, 6)]
TAX_ORDER = ['세무서사거리 석남C%d' % i for i in range(1, 6)] + ['세무서사거리 석남D%d' % i for i in range(1, 6)] + \
            ['세무서사거리 수석B%d' % i for i in range(1, 6)] + ['세무서사거리 수석A%d' % i for i in range(1, 6)]
YANGDAE_ORDER = ['석지제사거리 양대C%d' % i for i in range(1, 6)] + ['석지제사거리 양대A%d' % i for i in range(1, 6)] + \
                ['석지제사거리 양대B%d' % i for i in range(1, 6)]
UNSAN_ORDER = ['운산나들목A%d' % i for i in range(1, 6)] + ['운산나들목B%d' % i for i in range(1, 6)]
UNSAN_WEEK = ['운산나들목A1', '운산나들목A2', '운산나들목A3', '운산나들목A4', '운산나들목B1', '운산나들목B2', '운산나들목B3']

LONG_RM = '【검증회수광고】' + '가나다라마바사아자차카타파하겨로기니디립미비시이지치키티피히' * 2 + '끝'
LONG_PS = '【검증설치광고】' + '아자차카타파하가나다라마바사겨로기니디립미비시이지치키티피히' * 2 + '끝'
LONG_CT = '【검증이어게시】' + '다라마바사아자차카타파하가나겨로기니디립미비시이지치키티피히' * 2 + '끝'
LONG_CO1 = '아주아주긴업체이름테스트주식회사'
LONG_CO2 = '또다른매우긴광고대행사이름유한회사'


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


def wq_list():
    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    a = app.find('var WORK_ORDER_SEQ = [')
    b = app.find('];', a)
    return re.findall(r"'([^']+)'", app[a:b])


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
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r185.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — r185 표(table.wo-main-tbl · colgroup 5칸 wo-c-slot/wo-c-ad/wo-c-firm/wo-c-ad/wo-c-firm) · 게시대·단 156px · 업체 120px',
        "'<table class=\"wo-main-tbl\"><colgroup>' +" in app
        and "'<col class=\"wo-c-slot\"><col class=\"wo-c-ad\"><col class=\"wo-c-firm\"><col class=\"wo-c-ad\"><col class=\"wo-c-firm\"></colgroup>' +" in app
        and 'class=\"wo-th-slot\" style=\"width:156px;text-align:center\">게시대 · 단</th>' in app
        and app.count('class=\"wo-sub-rm\" style=\"width:120px\">업체</th>') == 1
        and app.count('class=\"wo-sub-ps\" style=\"width:120px\">업체</th>') == 1)
    chk('app.js — r185 업체명·광고내용 4칸(회수 광고내용/업체 · 게시 광고내용/업체) 모두 title=전체 원문 (esc 처리)',
        "title=\"' + esc(rmTxt) + '\"" in app and "title=\"' + esc(rmNmTxt) + '\"" in app
        and "title=\"' + esc('🔁 이어 게시 ' + rmTxt) + '\"" in app
        and "title=\"' + esc(psTitle) + '\"" in app and "title=\"' + esc(psNmTxt) + '\"" in app
        and "var psTitle = pa ? (psTagTxt + (missPs ? '⚠️ 미입고 ' : '') + psTxt) : '';" in app
        and "var rmTxt = ct ? ((ct.app && ct.app.text) || '') : (ra ? (ra.text || '') : '');" in app
        and app.count('esc(rmTxt)') >= 3 and app.count('esc(psTxt)') >= 1)
    chk('app.js — r184 플로팅·동 순서 코드 그대로 (r185 는 renderWorkOrder 표 부분만 수정)',
        "var WO_SPLIT_OPEN_KEY = 'seosan.woSplitOpen';" in app and 'function renderWoFloat(d)' in app
        and 'function woFloatApplyOpen()' in app and 'function setWoFloatOpen(on)' in app and 'function woFloatSync()' in app
        and "[data-wosplitn],[data-woftoggle],[data-woday]" in app and 'var WO_SPLIT_N = [6, 5, 4, 3];' in app
        and "'운산나들목': ['A', 'B']" in app and "'테크노밸리': ['C', 'A', 'B']" in app and "'오사삼거리': ['A', 'B', 'C']" in app
        and "'캐슬아파트 입구': ['A', 'B']" in app and "'세무서사거리': ['C', 'D', 'B', 'A']" in app
        and "'석지제사거리 양대': ['C', 'A', 'B']" in app and 'wo-folder' not in app)
    a = app.find('var WORK_ORDER_SEQ = [')
    b = app.find('];', a)
    wq = re.findall(r"'([^']+)'", app[a:b])
    chk('회귀 — WORK_ORDER_SEQ 109개(r181) 그대로 · PHOTO_FOLDERS · DONG_PRIORITY 그대로',
        len(wq) == 109 and len(set(wq)) == 109 and wq[0] == '석림주공사거리' and wq[-1] == '저)테크노밸리'
        and "'운산나들목B','운산나들목A'" in app and "'테크노밸리C,A','테크노밸리B'" in app
        and "var DONG_PRIORITY = { '오토밸리입구': ['B', 'A'], '테크노밸리 주거지역': ['C', 'A'] };" in app,
        (len(wq), wq[:2], wq[-2:]))

    chk('style.css — r185: #woTable table.wo-main-tbl{table-layout:fixed;width:100%} · col.wo-c-slot 156px · col.wo-c-firm 120px · td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}',
        '#woTable table.wo-main-tbl{table-layout:fixed;width:100%}' in css
        and '#woTable col.wo-c-slot{width:156px}' in css
        and '#woTable col.wo-c-firm{width:120px}' in css
        and '#woTable table.wo-main-tbl td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}' in css)
    chk('style.css — r185 @media print 규칙(인쇄에서도 fixed · nowrap · ellipsis · hidden) + r184 플로팅/색 규칙 그대로',
        'body.print-wo #woTable table.wo-main-tbl{table-layout:fixed;width:100%}' in css
        and 'body.print-wo #woTable table.wo-main-tbl td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}' in css
        and '.wo-float{position:fixed;left:auto;right:12px;top:8px;transform:none;z-index:66;' in css
        and 'transform-origin:right top' in css
        and 'body[data-page="admin-docs"]{padding-top:var(--wof-space,0px)}' in css
        and '#1d4ed8' in css and '#dc2626' in css)
    chk('admin-docs.html — assets/app.js?v=%s · r184 안내 문구(화면 최상단 우측 · 우측에서 좌측으로 펼쳐지고 · ▶ 접기) 그대로' % VER,
        ('assets/app.js?v=' + VER) in hd and ('assets/style.css?v=' + VER) in hd
        and '화면 최상단 우측' in hd and '우측에서 좌측으로 펼쳐지고' in hd and '▶ 접기' in hd
        and '6등분 · 5등분 · 4등분 · 3등분' in hd)
    chk('README r185 절 · docs/releases-r185.md 존재', 'r185' in readme and VER in readme and len(reldoc) > 500 and 'r185' in reldoc,
        (len(reldoc), os.path.exists(rel)))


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
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0])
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


ROWS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr')).map(r => {
  const td = r.querySelector('td');
  return { txt: td ? td.textContent.replace(/\\s+/g, ' ').trim() : '', cls: r.className, day: r.dataset.woDay || '',
    assoc: r.dataset.woAssoc === '1', cont: r.dataset.cont === '1', miss: r.dataset.woMiss === '1',
    bundle: r.classList.contains('wo-bundle-mark') };
})"""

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
  const slots = Array.from(document.querySelectorAll('#woTable tbody td.wo-slot'));
  const slotOver = slots.filter(td => td.scrollWidth > td.clientWidth + 1).length;
  const cols = Array.from(table.querySelectorAll('colgroup col')).map(c => c.className);
  const tr0 = trs[0];
  const colsW = tr0 ? Array.from(tr0.children).map(td => Math.round(td.getBoundingClientRect().width)) : [];
  const head2 = Array.from(document.querySelectorAll('#woTable thead tr:nth-child(2) th')).map(th => Math.round(th.getBoundingClientRect().width));
  const bundleRow = document.querySelector('#woTable tr.wo-bundle-mark td');
  return {
    tableW: Math.round(table.getBoundingClientRect().width), layout: getComputedStyle(table).tableLayout,
    tableClass: table.className, colN: table.querySelectorAll('colgroup col').length, cols: cols, colsW: colsW, head2: head2,
    rows: trs.length, cells: cells.length, nonEmpty: nonEmpty.length, blankTitled: blankTitled,
    ws: cs0 ? cs0.whiteSpace : null, ov: cs0 ? cs0.overflow : null, to: cs0 ? cs0.textOverflow : null, maxW: cs0 ? cs0.maxWidth : null,
    styleBad: styleBad, titleMissing: titleMissing, titleBad: titleBad,
    nWrapped: wrapped.length, wrapped: wrapped.slice(0, 6), heights: heights, slotOver: slotOver,
    bundleCols: bundleRow ? bundleRow.getAttribute('colspan') : null,
    bundleW: bundleRow ? Math.round(bundleRow.getBoundingClientRect().width) : 0
  };
}"""

TRUNC_JS = """() => {
  const norm = s => String(s == null ? '' : s).replace(/\\s+/g, '');
  const trunc = td => { const cs = getComputedStyle(td); const lh = parseFloat(cs.lineHeight) || 16;
    const inner = td.getBoundingClientRect().height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    return { txt: td.innerText.trim().slice(0, 60), title: td.getAttribute('title') || '', sw: td.scrollWidth, cw: td.clientWidth,
      over: td.scrollWidth > td.clientWidth + 1, oneLine: inner <= lh * 1.5 + 0.5,
      ws: cs.whiteSpace, ov: cs.overflow, to: cs.textOverflow, h: Math.round(td.getBoundingClientRect().height),
      w: Math.round(td.getBoundingClientRect().width), normEq: norm(td.getAttribute('title')) === norm(td.innerText) }; };
  const out = { ofirm: [], cont: [], miss: [], badCont: [] };
  document.querySelectorAll('#woTable tbody td.wo-cell').forEach(td => {
    if (td.innerText.trim() === '오스카55플란트치과의원') out.ofirm.push(trunc(td));
  });
  document.querySelectorAll('#woTable tbody tr[data-cont="1"]').forEach(tr => {
    const td = tr.children[1]; const badge = td.querySelector('.wo-cont-badge');
    const br = badge ? badge.getBoundingClientRect() : null, cr = td.getBoundingClientRect();
    const o = trunc(td); o.badge = !!badge; o.badgeTxt = badge ? badge.textContent.trim() : '';
    o.badgeInside = !!(br && br.left >= cr.left - 0.5 && br.right <= cr.right + 0.5 && br.width > 10);
    o.titlePrefix = (td.getAttribute('title') || '').indexOf('🔁 이어 게시 ') === 0;
    out.cont.push(o);
    const t2 = tr.children[2]; const o2 = trunc(t2); o2.isCo = !!t2.querySelector('.co.wo-cont-t');
    if (!(o2.oneLine && o2.title === t2.innerText.trim() && o2.isCo)) out.badCont.push(o2);
  });
  document.querySelectorAll('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell').forEach(td => {
    const badge = td.querySelector('.wo-miss-tag'); if (!badge) return;
    const br = badge.getBoundingClientRect(), cr = td.getBoundingClientRect();
    const o = trunc(td); o.badge = true; o.badgeInside = br.left >= cr.left - 0.5 && br.right <= cr.right + 0.5 && br.width > 10;
    o.titlePrefix = (td.getAttribute('title') || '').indexOf('⚠️ 미입고 ') === 0;
    out.miss.push(o);
  });
  return out;
}"""

FLOAT_JS = """() => {
  const b = document.querySelector('#woSplitFloat'); if (!b) return null;
  const br = b.getBoundingClientRect();
  const pn = b.querySelector('.wof-panel');
  const pr = pn ? pn.getBoundingClientRect() : null;
  const tg = b.querySelector('.wof-toggle');
  const tr2 = tg ? tg.getBoundingClientRect() : null;
  const cl = b.querySelector('.wof-close');
  const hd = document.querySelector('.site-header');
  const hr = hd.getBoundingClientRect();
  const pcs = pn ? getComputedStyle(pn) : null;
  const bcs = getComputedStyle(b);
  const R = r => r ? {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height)} : null;
  return {
    cls: b.className, hidden: b.hidden, box: R(br), panel: R(pr), toggle: R(tr2),
    panelVis: pcs ? pcs.visibility : null, panelOp: pcs ? pcs.opacity : null, panelTr: pcs ? pcs.transform : null,
    panelOrigin: pcs ? pcs.transformOrigin : null, panelPos: pcs ? pcs.position : null,
    toggleDisp: tg ? getComputedStyle(tg).display : null, toggleTxt: tg ? tg.textContent.trim() : null,
    toggleExp: tg ? tg.getAttribute('aria-expanded') : null, closeTxt: cl ? cl.textContent.trim() : null,
    hdrPos: getComputedStyle(hd).position, hdrTop: Math.round(hr.top), hdrBottom: Math.round(hr.bottom),
    pos: bcs.position, top: bcs.top, right: bcs.right, z: bcs.zIndex,
    wofSpace: getComputedStyle(document.documentElement).getPropertyValue('--wof-space').trim(),
    bodyPad: getComputedStyle(document.body).paddingTop, mainPad: getComputedStyle(document.querySelector('main.main')).paddingTop,
    scrollY: Math.round(window.pageYOffset), vw: window.innerWidth,
    rows: b.querySelectorAll('tbody tr').length, sel: b.querySelectorAll('tbody tr.ws-sel').length,
    chips: Array.from(b.querySelectorAll('[data-wosplitn]')).map(x => x.textContent + '|' + x.getAttribute('data-wosplitn') + '|' + x.getAttribute('aria-pressed')),
    lsOpen: localStorage.getItem('seosan.woSplitOpen'), lsSel: localStorage.getItem('seosan.woSplitSel')
  };
}"""

MARKS_JS = """() => {
  const trs = Array.from(document.querySelectorAll('#woTable tbody tr'));
  let cum = {'월':0,'화':0,'수':0}, bad = [], marks = [], nEnd = 0, nAssoc = 0;
  for (let i = 0; i < trs.length; i++) {
    const tr = trs[i];
    if (tr.classList.contains('wo-bundle-mark')) {
      const day = tr.dataset.bundleDay, t = +tr.dataset.bundleTarget;
      marks.push({day: day, k: +tr.dataset.bundleK, t: t, v: tr.dataset.bundleVal, cum: +tr.dataset.bundleCum,
        txt: tr.innerText.replace(/\\s+/g, ' ').trim()});
      if (cum[day] !== t) bad.push([day, tr.dataset.bundleK, t, cum[day]]);
      continue;
    }
    if (tr.dataset.woAssoc === '1') { cum[tr.dataset.woDay] += 1; nAssoc += 1; }
    if (tr.dataset.bundleEnd === '1') nEnd += 1;
  }
  return {marks: marks, bad: bad, cum: cum, nEnd: nEnd, nAssoc: nAssoc, rows: trs.length};
}"""


def block_codes(rows, prefix_list):
    out = []
    for r in rows:
        t = r['txt']
        hit = None
        for nm in prefix_list:
            if t.startswith(nm):
                hit = nm
                break
        if hit:
            rest = t[len(hit):]
            mc = re.match(r'^([A-Z]?\d+)', rest)
            out.append(hit + (mc.group(1) if mc else ''))
    return out


def anchor_js(pg):
    return pg.evaluate("""() => { const el = document.elementFromPoint(500, 520);
      const tr = el && el.closest ? el.closest('#woTable tbody tr') : null;
      return { y: Math.round(window.pageYOffset), row: tr ? tr.children[0].innerText.replace(/\\s+/g, ' ').trim() : (el ? el.innerText.slice(0, 30) : null) }; }""")


def behavior(browser, base, row):
    box = {'row': copy.deepcopy(row)}
    ctx, pg, errs = new_page(browser, box)

    # ---------- 1) 로드 · 표 구조 · 한 줄 말줄임 ----------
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
    chk('r185 표 구조 — table.wo-main-tbl · table-layout fixed · colgroup 5칸(wo-c-slot/wo-c-ad/wo-c-firm/wo-c-ad/wo-c-firm) · 칸 폭 [%s] (게시대·단 156 · 업체 120 · 광고내용 균등)' % ', '.join(map(str, t['colsW'])),
        t and t['tableClass'] == 'wo-main-tbl' and t['layout'] == 'fixed' and t['colN'] == 5
        and t['cols'] == ['wo-c-slot', 'wo-c-ad', 'wo-c-firm', 'wo-c-ad', 'wo-c-firm']
        and t['colsW'][0] == 156 and t['colsW'][2] == 120 and t['colsW'][4] == 120
        and t['colsW'][1] == t['colsW'][3] and t['colsW'][1] >= 300
        and t['head2'] == t['colsW'][1:], t)
    chk('r185 셀 스타일 — 모든 td.wo-cell computed white-space:%s · overflow:%s · text-overflow:%s · max-width:%s (어긋남 %d칸)' % (
            t['ws'], t['ov'], t['to'], t['maxW'], t['styleBad']),
        t['ws'] == 'nowrap' and t['ov'] == 'hidden' and t['to'] == 'ellipsis' and t['maxW'] == '0px' and t['styleBad'] == 0, t)
    chk('r185 셀 개수 — 2026-12-28 표 %d줄 · td.wo-cell %d칸(빈 칸 제외 %d칸) · 빈 칸 title 없음(%d) · title 전체 원문 일치(누락 %d · 불일치 %d)' % (
            t['rows'], t['cells'], t['nonEmpty'], t['blankTitled'], t['titleMissing'], t['titleBad']),
        t['rows'] == 453 and t['cells'] == 1812 and t['nonEmpty'] == 1676 and t['blankTitled'] == 0
        and t['titleMissing'] == 0 and t['titleBad'] == 0, t)
    chk('r185 한 줄 말줄임 — 두 줄로 넘어간 셀 %d칸 · 행 높이 분포 %s (묶음 경계 행 제외) · 게시대·단 칸 글자 잘림 %d칸' % (
            t['nWrapped'], t['heights'], t['slotOver']),
        t['nWrapped'] == 0 and not t['wrapped'] and max(int(k) for k in t['heights']) <= 30
        and t['slotOver'] == 0, (t['wrapped'], t['heights'], t['slotOver']))
    chk('r185 묶음 경계 행 — 화면 상단 표 안에서는 묶음 경계 행이 아직 없음(등분 선택 전) · 표 폭 %d' % t['tableW'],
        t['bundleCols'] is None and t['tableW'] >= 1100, t)

    tr = pg.evaluate(TRUNC_JS)
    chk('r185 긴 업체명 말줄임 — "오스카55플란트치과의원" 칸 %d개 전부 scrollWidth>clientWidth(… 실제 잘림) · 한 줄 · title 전체 원문' % len(tr['ofirm']),
        len(tr['ofirm']) == 25 and all(x['over'] and x['oneLine'] and x['title'] == '오스카55플란트치과의원' and x['normEq']
                                      and x['ws'] == 'nowrap' and x['to'] == 'ellipsis' and x['ov'] == 'hidden' for x in tr['ofirm']),
        tr['ofirm'][:2])
    chk('r185 🔁 이어 게시 %d행 — 배지 셀 안에 그대로(%s) · 한 줄 · title "🔁 이어 게시 <원문>" · 업체 칸도 한 줄 · 원문 title 일치 (불량 %d)' % (
            len(tr['cont']), all(x['badgeInside'] and x['badgeTxt'] == '🔁 이어 게시' for x in tr['cont']), len(tr['badCont'])),
        len(tr['cont']) == 9 and all(x['badge'] and x['badgeInside'] and x['oneLine'] and x['titlePrefix'] and x['normEq'] for x in tr['cont'])
        and not tr['badCont'], (tr['cont'][:1], tr['badCont'][:1]))
    chk('r185 ⚠️ 미입고 %d행 — 배지 셀 안에 그대로 · 한 줄 · title "⚠️ 미입고 <원문>" · 원문 title 일치' % len(tr['miss']),
        len(tr['miss']) == 1 and all(x['oneLine'] and x['badgeInside'] and x['titlePrefix'] and x['normEq'] for x in tr['miss']), tr['miss'])
    shot(pg, 'local_admin-docs_r185_screen_top.png')

    # ---------- 2) r184 회귀 — 순서·매수 ----------
    rows = pg.evaluate(ROWS_JS)
    data_rows = [r for r in rows if not r['bundle']]
    unsan = block_codes(data_rows, ['운산나들목'])
    chk('r184 회귀 — 2026-12-28 작업지시서 운산나들목 7줄 A1~A4 → B1~B3 (A→B) · 테크노밸리 C→A→B · 오사 A→B→C · 캐슬 A→B · 세무서 C→D→B→A · 양대 C→A→B',
        unsan == UNSAN_WEEK and block_codes(data_rows, ['테크노밸리 주거지역', '테크노밸리 상업지역']) == TECHNO_ORDER
        and block_codes(data_rows, ['오사삼거리']) == OSA_ORDER and block_codes(data_rows, ['캐슬아파트 입구']) == CASTLE_ORDER
        and block_codes(data_rows, ['세무서사거리 석남', '세무서사거리 수석']) == TAX_ORDER
        and block_codes(data_rows, ['석지제사거리 양대']) == YANGDAE_ORDER,
        (unsan, block_codes(data_rows, ['테크노밸리 주거지역'])[:3]))
    o = pg.evaluate("""() => {
      const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
      const sm = SEOSAN_VERIFY.woSummary();
      const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)'));
      return {rc: rc, pc: pc, sm: sm, continuing: d.continuing, rows: rows.length,
        cont: rows.filter(tr => tr.dataset.cont === '1').length, miss: rows.filter(tr => tr.dataset.woMiss === '1').length};
    }""")
    chk('r184 회귀 — 철거 417(월168·화156·수93) · 이어 게시 9 · 설치 424(월177·화156·수91) · 협회 424/직접 0 · 표 453줄 · 이어 게시 9행 · 미입고 1행',
        o['rc']['total'] == 417 and o['rc']['byDay'] == {'월': 168, '화': 156, '수': 93} and o['continuing'] == 9
        and o['pc']['total'] == 424 and o['pc']['byDay'] == {'월': 177, '화': 156, '수': 91}
        and o['sm']['assoc']['total'] == 424 and o['sm']['direct']['total'] == 0
        and o['rows'] == 453 and o['cont'] == 9 and o['miss'] == 1, o)

    pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
    pg.wait_for_timeout(800)
    t_all = pg.evaluate(TABLE_JS)
    rows_all = pg.evaluate(ROWS_JS)
    data_all = [r for r in rows_all if not r['bundle']]
    pnames = sorted(set(pg.evaluate("window.SEOSAN_VERIFY.placements().map(p => p.name)")), key=len, reverse=True)
    blocks = []
    for r in data_all:
        tt = r['txt'].strip()
        nm = next((x for x in pnames if tt.startswith(x)), tt)
        if not blocks or blocks[-1][0] != nm:
            blocks.append([nm, 1])
        else:
            blocks[-1][1] += 1
    names_all = [b[0] for b in blocks]
    wq_idx = {n: i for i, n in enumerate(wq_list())}
    GRP = {'테크노밸리 주거지역': '테크노밸리', '테크노밸리 상업지역': '테크노밸리',
           '세무서사거리 석남': '세무서사거리', '세무서사거리 수석': '세무서사거리'}
    eidx = [wq_idx.get(nm, wq_idx.get(GRP.get(nm, ''))) for nm in names_all]
    chk("r184 회귀 — '빈 게시대 포함(전체)' %d줄 · 게시대 %d곳 · 운산나들목 10줄 A1~A5→B1~B5 · 게시대 블록 WORK_ORDER_SEQ 오름차순 · 한 줄 말줄임 유지(두 줄 0)" % (
            len(data_all), len(names_all)),
        len(data_all) == 580 and len(names_all) == 82 and block_codes(data_all, ['운산나들목']) == UNSAN_ORDER
        and all(x is not None for x in eidx) and all(eidx[i] <= eidx[i + 1] for i in range(len(eidx) - 1))
        and names_all.index('음암교차로') + 1 == names_all.index('운산나들목')
        and t_all['rows'] == 580 and t_all['nWrapped'] == 0, (len(data_all), len(names_all), t_all['nWrapped']))
    pg.evaluate("SEOSAN_VERIFY.woSetAll(false)")
    pg.wait_for_timeout(500)

    # ---------- 3) r184 회귀 — 플로팅 접힘/펼침/등분/접기/스크롤/새로고침 ----------
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(300)
    f0 = pg.evaluate(FLOAT_JS)
    tp = pg.evaluate("""() => { const tg = document.querySelector('#woSplitFloat .wof-toggle'); const r = tg.getBoundingClientRect();
      const hit = document.elementFromPoint(Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2));
      const login = document.querySelector('#btnLogin'); const lr = login.getBoundingClientRect();
      const hit2 = document.elementFromPoint(Math.round(lr.left + lr.width / 2), Math.round(lr.top + lr.height / 2));
      const mayCover = (el) => !!(el && el.closest && el.closest('#woSplitFloat'));
      return {hitToggle: !!(hit && hit.closest && hit.closest('.wof-toggle')), loginCovered: mayCover(hit2), loginTop: Math.round(lr.top)};
    }""")
    chk('r184 회귀 — 플로팅 기본 접힘: 최상단 우측(top 8 · right 12 · z 66 · box.right = vw−12 = %d · 폭 %d · 높이 %d) · 토글 "%s" · 패널 hidden/scaleX0/absolute · localStorage 비어 있음' % (
            f0['vw'] - 12, f0['box']['w'], f0['box']['h'], f0['toggleTxt']),
        f0['cls'] == 'wo-float collapsed' and not f0['hidden'] and f0['pos'] == 'fixed' and f0['top'] == '8px' and f0['right'] == '12px' and f0['z'] == '66'
        and f0['box']['t'] == 8 and f0['box']['r'] == f0['vw'] - 12 and f0['box']['w'] <= 140 and f0['box']['h'] <= 44
        and f0['toggleTxt'] == '◀ 📦 묶음 분할' and f0['toggleExp'] == 'false'
        and f0['panelVis'] == 'hidden' and f0['panelOp'] == '0' and f0['panelTr'] == 'matrix(0, 0, 0, 1, 0, 0)' and f0['panelPos'] == 'absolute'
        and f0['lsOpen'] is None and f0['lsSel'] is None and f0['rows'] == 0, f0)
    chk('r184 회귀 — 접힘 배치: 머리말 relative · 머리말 top %d = 플로팅 bottom %d + 6 · body padding %s = --wof-space %s(=높이+14) · .main 26px · 토글 가리지 않음(토글 hit=%s · 로그인 안 가림=%s)' % (
            f0['hdrTop'], f0['box']['b'], f0['bodyPad'], f0['wofSpace'], tp['hitToggle'], not tp['loginCovered']),
        f0['hdrPos'] == 'relative' and f0['hdrTop'] == f0['box']['b'] + 6 and f0['bodyPad'] == '%dpx' % (f0['box']['h'] + 14)
        and f0['wofSpace'] == '%dpx' % (f0['box']['h'] + 14) and f0['mainPad'] == '26px'
        and tp['hitToggle'] and not tp['loginCovered'], (f0, tp))

    pg.click('#woSplitFloat .wof-toggle')
    pg.wait_for_timeout(500)
    f1 = pg.evaluate(FLOAT_JS)
    chk('r184 회귀 — 펼침: 패널 폭 %d · top %d · right %d(우측 고정) · 좌측 방향 확장(left %d < 토글 left %d) · origin %s · 칩 5개 · "▶ 접기" · localStorage \'1\' · 머리말 겹침 0' % (
            f1['panel']['w'], f1['panel']['t'], f1['panel']['r'], f1['panel']['l'], f0['toggle']['l'], f1['panelOrigin']),
        f1['cls'] == 'wo-float open' and f1['panelVis'] == 'visible' and f1['panelPos'] == 'static'
        and f1['panel']['w'] == 560 and f1['panel']['t'] == 8 and f1['panel']['r'] == f1['vw'] - 12
        and f1['panel']['r'] == f0['toggle']['r'] and f1['panel']['l'] == f1['panel']['r'] - 560 and f1['panel']['l'] < f0['toggle']['l']
        and f1['panelOrigin'] == '%dpx 0px' % f1['panel']['w'] and f1['toggleDisp'] == 'none' and f1['closeTxt'] == '▶ 접기'
        and f1['chips'] == ['해제||true', '6등분|6|false', '5등분|5|false', '4등분|4|false', '3등분|3|false']
        and f1['lsOpen'] == '1' and f1['hdrTop'] >= f1['panel']['b']
        and f1['bodyPad'] == '%dpx' % (f1['panel']['h'] + 14), f1)

    pg.click('#woSplitFloat [data-wosplitn="6"]')
    pg.wait_for_timeout(500)
    mk6 = pg.evaluate(MARKS_JS)
    fl6 = pg.evaluate(FLOAT_JS)
    bmk = pg.evaluate("""() => { const td = document.querySelector('#woTable tr.wo-bundle-mark td'); const tb = document.querySelector('#woTable table');
      return {cs: td ? td.getAttribute('colspan') : null, w: td ? Math.round(td.getBoundingClientRect().width) : 0, tw: Math.round(tb.getBoundingClientRect().width)}; }""")
    want6 = [30, 59, 89, 118, 148, 177, 26, 52, 78, 104, 130, 156, 15, 30, 46, 61, 76, 91]
    chk('r184 회귀 — 6등분(6묶음): 표 안 📦 경계 18행 · 목표 %s 일치(어긋남 %d) · 플로팅 표 6행 강조 · localStorage sel \'6\' · 토글 "◀ 📦 6등분" · 묶음 경계 행 <td colspan="5">가 표 폭 전체 차지', 
        [m['t'] for m in mk6['marks']] == want6 and not mk6['bad'] and mk6['nEnd'] == 18
        and fl6['rows'] == 6 and fl6['sel'] == 6 and fl6['lsSel'] == '6' and fl6['toggleTxt'] == '◀ 📦 6등분'
        and fl6['hdrTop'] >= fl6['panel']['b'] and t['nWrapped'] == 0
        and bmk['cs'] == '5' and bmk['w'] >= bmk['tw'] - 4,
        ([m['t'] for m in mk6['marks']], mk6['bad'], fl6['rows'], fl6['toggleTxt'], bmk))

    # 접기 → 경계 유지
    pg.click('#woSplitFloat .wof-close')
    pg.wait_for_timeout(500)
    f2 = pg.evaluate(FLOAT_JS)
    mk2 = pg.evaluate(MARKS_JS)
    chk('r184 회귀 — "▶ 접기": 컴팩트 토글 복귀(폭 %d · 높이 %d) · 패널 hidden/scaleX0 · localStorage \'0\' · 토글 "◀ 📦 6등분" · 경계 18행 유지 · 머리말 top %d = 토글 bottom %d + 6' % (
            f2['box']['w'], f2['box']['h'], f2['hdrTop'], f2['box']['b']),
        f2['cls'] == 'wo-float collapsed' and f2['panelVis'] == 'hidden' and f2['lsOpen'] == '0' and f2['toggleTxt'] == '◀ 📦 6등분'
        and f2['lsSel'] == '6' and len(mk2['marks']) == 18 and mk2['nEnd'] == 18
        and f2['hdrTop'] == f2['box']['b'] + 6 and f2['box']['r'] == f2['vw'] - 12 and f2['box']['t'] == 8, (f2, len(mk2['marks'])))

    # 스크롤 보정
    pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); for (const t of trs) { if (t.textContent.indexOf('운산나들목A1') >= 0) { t.scrollIntoView({block: 'center'}); break; } } }")
    pg.wait_for_timeout(400)
    a0 = anchor_js(pg)
    pg.click('#woSplitFloat .wof-toggle')
    pg.wait_for_timeout(500)
    a1 = anchor_js(pg)
    f3 = pg.evaluate(FLOAT_JS)
    dH = fl6['panel']['h'] - f2['box']['h']
    chk('r184 회귀 — 스크롤 보정: 보던 자리(%s) 그대로 · scrollY %d → %d (차이 %d = 펼침높이−접힘높이) · 패널 화면 최상단 고정 · 머리말 화면 밖' % (
            a0['row'], a0['y'], a1['y'], a1['y'] - a0['y']),
        a0['row'] == a1['row'] and a0['row'].startswith('운산나들목') and (a1['y'] - a0['y']) == dH
        and f3['panel']['t'] == 8 and f3['panel']['r'] == f3['vw'] - 12 and f3['hdrBottom'] < 0, (a0, a1, dH))
    pg.click('#woSplitFloat .wof-close')
    pg.wait_for_timeout(500)
    a2 = anchor_js(pg)
    chk('r184 회귀 — 접으면 보던 자리 복귀: %s · scrollY %d → %d' % (a2['row'], a1['y'], a2['y']),
        a2['row'] == a0['row'] and a2['y'] == a0['y'], (a0, a2))

    # 새로고침 유지
    pg.evaluate("window.scrollTo(0,0)")
    pg.click('#woSplitFloat .wof-toggle')
    pg.wait_for_timeout(450)
    pg.reload(wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(400)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(700)
    f4 = pg.evaluate(FLOAT_JS)
    mk4 = pg.evaluate(MARKS_JS)
    chk('r184 회귀 — 새로고침 후 펼침·6등분 유지: open · 폭 560 · 표 6행 강조 · 경계 18행 · localStorage \'1\'/\'6\' · 한 줄 말줄임 유지',
        f4['cls'] == 'wo-float open' and f4['panel']['w'] == 560 and f4['rows'] == 6 and f4['sel'] == 6
        and f4['lsOpen'] == '1' and f4['lsSel'] == '6' and len(mk4['marks']) == 18 and f4['panel']['t'] == 8, f4)

    # ---------- 4) 인쇄 ----------
    pg.emulate_media(media='print')
    pg.evaluate("document.body.classList.add('print-wo')")
    pg.wait_for_timeout(300)
    tp_ = pg.evaluate(TABLE_JS)
    trp = pg.evaluate(TRUNC_JS)
    pr = pg.evaluate("""() => {
      const b = document.querySelector('#woSplitFloat');
      const mk = document.querySelector('#woTable tr.wo-bundle-mark td');
      const en = document.querySelector('#woTable tr.wo-bundle-end td');
      const tr = document.querySelector('#woTable tbody tr.wo-row-cont');
      const mc = document.querySelector('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell');
      const cs = e => e ? getComputedStyle(e) : null;
      return {float: cs(b).display, floatVis: cs(b).visibility,
        markBg: mk ? cs(mk).backgroundColor : null, markBorder: mk ? cs(mk).borderTopColor + ' ' + cs(mk).borderTopStyle : null,
        endBorder: en ? cs(en).borderBottomColor + ' ' + cs(en).borderBottomStyle : null,
        blue: tr ? cs(tr.children[0]).color : null, red: mc ? cs(mc).color : null,
        marks: document.querySelectorAll('#woTable tr.wo-bundle-mark').length,
        bodyPad: getComputedStyle(document.body).paddingTop, mainPad: getComputedStyle(document.querySelector('main.main')).paddingTop,
        hdrPos: getComputedStyle(document.querySelector('.site-header')).position, sheetVis: cs(document.querySelector('#woSheet')).visibility};
    }""")
    chk('인쇄(@media print + body.print-wo) — 플로팅 숨김 · body padding 0 · .main 26px · 머리말 static · 📦 경계 18행(#fff7e6 · 점선 #b45309) · 파란 글씨 rgb(29,78,216) · 빨간 글씨 rgb(220,38,38) 유지',
        pr['float'] == 'none' and pr['floatVis'] == 'hidden' and pr['marks'] == 18
        and pr['markBg'] == 'rgb(255, 247, 230)' and pr['markBorder'] == 'rgb(180, 83, 9) dashed'
        and pr['endBorder'] == 'rgb(180, 83, 9) solid'
        and pr['blue'] == 'rgb(29, 78, 216)' and pr['red'] == 'rgb(220, 38, 38)'
        and pr['bodyPad'] == '0px' and pr['mainPad'] == '26px' and pr['hdrPos'] == 'static' and pr['sheetVis'] == 'visible', pr)
    chk('인쇄 r185 — table-layout fixed · td.wo-cell nowrap/ellipsis/hidden(%d칸) · 두 줄 셀 %d칸 · 긴 업체명 %d칸 말줄임 유지 · title 유지(불일치 %d)' % (
            tp_['styleBad'], tp_['nWrapped'], len(trp['ofirm']), tp_['titleBad']),
        tp_['layout'] == 'fixed' and tp_['styleBad'] == 0 and tp_['nWrapped'] == 0 and tp_['titleBad'] == 0
        and len(trp['ofirm']) == 25 and all(x['over'] and x['oneLine'] for x in trp['ofirm'])
        and tp_['ws'] == 'nowrap' and tp_['ov'] == 'hidden' and tp_['to'] == 'ellipsis', (tp_['styleBad'], tp_['nWrapped'], trp['ofirm'][:1]))
    shot(pg, 'local_admin-docs_r185_print6.png')
    pg.evaluate("document.body.classList.remove('print-wo')")
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(200)

    chk('admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()


def synthetic(browser, base, row):
    """메모리 복사본만 수정 — 60자 긴 광고내용 · 20자 긴 업체명 · 직접설치/이어 게시 배지를 합성해 말줄임 검증 (공용 DB 무변경)"""
    syn = {'row': copy.deepcopy(row)}
    ctx, pg, errs = new_page(browser, syn)
    open_wo(pg, base)
    cnt = pg.evaluate("""(o) => {
      const d = SEOSAN_VERIFY.woData();
      const norm = s => String(s == null ? '' : s).replace(/\\s+/g, '').trim();
      const same = (a, b) => norm(a.text) === norm(b.text) && norm(a.company || a.advertiser) === norm(b.company || b.advertiser);
      let nRm = 0, nPs = 0, nCt = 0;
      const contApps = new Set(), contPartners = new Set();
      let ctEntry = null, ctPid = null;
      Object.keys(d.continued).forEach(pid => (d.continued[pid] || []).forEach(x => {
        if (!x || !x.app) return; contApps.add(x.app);
        if (!ctEntry && x.slot) { ctEntry = x; ctPid = pid; }
      }));
      Object.keys(d.continued).forEach(pid => (d.continued[pid] || []).forEach(x => {
        if (!x || !x.app) return;
        (d.post[pid] || []).forEach(b => { if (b && b !== x.app && same(x.app, b)) contPartners.add(b); });
      }));
      if (ctEntry) {
        const ctApp = ctEntry.app, oldTxt = ctApp.text;
        ctApp.text = o.ct;
        (d.post[ctPid] || []).forEach(b => { if (b && b !== ctApp && norm(b.text) === norm(oldTxt)) b.text = o.ct; });
        nCt++;
      }
      Object.keys(d.remove).forEach(pid => (d.remove[pid] || []).forEach(a => {
        if (a && nRm === 0 && !contApps.has(a) && !contPartners.has(a)) { a.text = o.rm; a.advertiser = o.co1; nRm++; }
      }));
      Object.keys(d.post).forEach(pid => (d.post[pid] || []).forEach(a => {
        if (a && a.id && nPs === 0 && !contPartners.has(a) && !contApps.has(a)) {
          delete a.remainRule; a.directInstall = true; a.text = o.ps; a.advertiser = o.co2; nPs++;
        }
      }));
      SEOSAN_VERIFY.woRender();
      return {nRm: nRm, nPs: nPs, nCt: nCt};
    }""", {'rm': LONG_RM, 'ps': LONG_PS, 'ct': LONG_CT, 'co1': LONG_CO1, 'co2': LONG_CO2})
    pg.wait_for_timeout(500)
    chk('합성 준비(메모리 복사본만 — 공용 DB 무변경) — 회수 %d · 게시(직접설치) %d · 이어 게시 %d 건에 60자 광고내용·20자 업체명 주입' % (cnt['nRm'], cnt['nPs'], cnt['nCt']),
        cnt['nRm'] == 1 and cnt['nPs'] == 1 and cnt['nCt'] == 1, cnt)

    SYN_JS = """(o) => {
      const norm = s => String(s == null ? '' : s).replace(/\\s+/g, '');
      const info = td => { const cs = getComputedStyle(td); const lh = parseFloat(cs.lineHeight) || 16;
        const r = td.getBoundingClientRect();
        const inner = r.height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
        const badge = td.querySelector('.wo-cont-badge, .wo-inst, .wo-miss-tag');
        const br = badge ? badge.getBoundingClientRect() : null;
        return { txt: td.innerText.trim().slice(0, 70), title: td.getAttribute('title') || '', full: norm(td.getAttribute('title')) === norm(td.innerText),
          sw: td.scrollWidth, cw: td.clientWidth, over: td.scrollWidth > td.clientWidth + 1, oneLine: inner <= lh * 1.5 + 0.5,
          ws: cs.whiteSpace, ov: cs.overflow, to: cs.textOverflow, h: Math.round(r.height), w: Math.round(r.width),
          badge: badge ? badge.textContent.trim() : null,
          badgeInside: br ? (br.left >= r.left - 0.5 && br.right <= r.right + 0.5 && br.width > 10) : null,
          badgeW: br ? Math.round(br.width) : 0 };
      };
      const pick = (title) => { const arr = Array.from(document.querySelectorAll('#woTable tbody td.wo-cell')).filter(td => (td.getAttribute('title') || '') === title);
        return {n: arr.length, first: arr.length ? info(arr[0]) : null}; };
      const table = document.querySelector('#woTable table');
      const tr0 = document.querySelector('#woTable tbody tr:not(.wo-bundle-mark)');
      return {
        rm: pick(o.rm), ps: pick('직접설치 ' + o.ps), ct: pick('🔁 이어 게시 ' + o.ct), co1: pick(o.co1), co2: pick(o.co2),
        layout: getComputedStyle(table).tableLayout,
        colsW: tr0 ? Array.from(tr0.children).map(td => Math.round(td.getBoundingClientRect().width)) : []
      };
    }"""

    s = pg.evaluate(SYN_JS, {'rm': LONG_RM, 'ps': LONG_PS, 'ct': LONG_CT, 'co1': LONG_CO1, 'co2': LONG_CO2})
    ok_one = lambda x: bool(x and x['oneLine'] and x['over'] and x['ws'] == 'nowrap' and x['ov'] == 'hidden' and x['to'] == 'ellipsis')
    chk('합성 화면 — 60자 회수 광고내용·게시 광고내용·이어 게시 광고내용 모두 한 줄 · scrollWidth>clientWidth(… 잘림) · title 전체 원문 유지 · 긴 업체명(20자) 2칸 말줄임',
        ok_one(s['rm']['first']) and ok_one(s['ps']['first']) and ok_one(s['ct']['first'])
        and ok_one(s['co1']['first']) and ok_one(s['co2']['first'])
        and s['rm']['first']['title'] == LONG_RM and s['ps']['first']['title'] == '직접설치 ' + LONG_PS
        and s['ct']['first']['title'] == '🔁 이어 게시 ' + LONG_CT
        and s['co1']['first']['title'] == LONG_CO1 and s['co2']['first']['title'] == LONG_CO2
        and s['layout'] == 'fixed' and s['colsW'][0] == 156 and s['colsW'][2] == 120 and s['colsW'][4] == 120,
        s)
    chk('합성 화면 — 배지 안 밀림: 직접설치(%s · 셀 안 %s · 폭 %dpx) · 🔁 이어 게시(%s · 셀 안 %s) · 두 줄로 커진 행 없음' % (
            s['ps']['first']['badge'] if s['ps']['first'] else None, s['ps']['first']['badgeInside'] if s['ps']['first'] else None,
            s['ps']['first']['badgeW'] if s['ps']['first'] else 0,
            s['ct']['first']['badge'] if s['ct']['first'] else None, s['ct']['first']['badgeInside'] if s['ct']['first'] else None),
        s['ps']['first'] and s['ps']['first']['badge'] == '직접설치' and s['ps']['first']['badgeInside']
        and s['ct']['first'] and s['ct']['first']['badge'] == '🔁 이어 게시' and s['ct']['first']['badgeInside']
        and s['ps']['first']['h'] <= 30 and s['ct']['first']['h'] <= 30, s)
    pg.evaluate("""(t) => { const td = Array.from(document.querySelectorAll('#woTable tbody td.wo-cell')).find(x => (x.getAttribute('title') || '') === t);
      if (td) td.scrollIntoView({block: 'center'}); }""", '직접설치 ' + LONG_PS)
    pg.wait_for_timeout(250)
    shot(pg, 'local_admin-docs_r185_synthetic_screen.png')

    # 인쇄 — A4 가로 인쇄 폭(297mm − 좌우 8mm = 281mm ≈ 1062px)에서도 한 줄 말줄임
    pg.set_viewport_size({'width': 1062, 'height': 1000})
    pg.emulate_media(media='print')
    pg.evaluate("document.body.classList.add('print-wo')")
    pg.wait_for_timeout(350)
    sp = pg.evaluate(SYN_JS, {'rm': LONG_RM, 'ps': LONG_PS, 'ct': LONG_CT, 'co1': LONG_CO1, 'co2': LONG_CO2})
    chk('합성 인쇄(A4 가로 1062px) — 고정 레이아웃 [%s] · 60자 광고내용 3칸 + 20자 업체명 2칸 모두 한 줄 말줄임 · 배지 안 밀림 · title 유지' % ', '.join(map(str, sp['colsW'])),
        ok_one(sp['rm']['first']) and ok_one(sp['ps']['first']) and ok_one(sp['ct']['first'])
        and ok_one(sp['co1']['first']) and ok_one(sp['co2']['first'])
        and sp['layout'] == 'fixed' and sp['colsW'][0] == 156 and sp['colsW'][2] == 120 and sp['colsW'][4] == 120
        and sp['ps']['first']['badgeInside'] and sp['ct']['first']['badgeInside']
        and sp['rm']['first']['title'] == LONG_RM, sp)
    shot(pg, 'local_admin-docs_r185_synthetic_print.png')
    chk('합성 페이지 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()


def main():
    static_checks()
    row = rest_state()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 290)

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
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (사용자 쪽 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0 · 해시 %s→%s)' % (
            V0[0], row3['version'], nblock, H0[0][:12], state_hash(row3['state'])[:12]),
            row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'},
            (row2['version'], row3['version']))
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r185 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
