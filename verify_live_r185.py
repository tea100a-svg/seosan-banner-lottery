# -*- coding: utf-8 -*-
"""r185 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r185.py

  · 배포 파일 — app.js / style.css / admin-docs.html ?v=20261228r185 · r185 표 구조(wo-main-tbl · colgroup) ·
    r185 CSS(fixed · nowrap/ellipsis/hidden · @media print) · r184 플로팅 코드 그대로
  · 라이브 작업지시서 2026-12-28 (https://tea100a-svg.github.io/seosan-banner-lottery/admin-docs.html)
    — 453줄 · 칸 폭 [156, 377, 120, 377, 120] · td.wo-cell 1812칸 전부 nowrap/ellipsis/hidden · 두 줄 셀 0 ·
      긴 업체명 오스카55플란트치과의원 25칸 scrollWidth>clientWidth 한 줄 · title 전체 원문 · 🔁 이어 게시 9행 · ⚠️ 미입고 1행 배지 유지
  · r184 회귀 — 철거 417 · 이어 게시 9 · 설치 424 · 운산나들목 A→B 7줄 · 다른 게시동 순서 5개 · 플로팅 접힘→펼침→6등분 18경계→접기→스크롤→새로고침→인쇄
  · 인쇄 — 플로팅 숨김 · 18경계 · 파란/빨간 글씨 · r185 fixed/nowrap/ellipsis · 두 줄 0
  · 게시위치 admin-loc — 이번 주 67건 설치코스 순서 회귀 없음 (동 순서 공통)
  · 콘솔 오류 0 · 공용 DB version·해시·감사 로그 최신 id 그대로(읽기 전용 — 비GET 전부 차단)
"""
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
VER = '20261228r185'
WEEK = '2026-12-28'
OUT = '/workspace/seosan-banner-lottery/evidence/r185'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
V0 = [None]
H0 = [None]
A0 = [None]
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
WQ = ['석림주공사거리', '의료원사거리', '석림육교', '의료원담장', '애향삼거리', '잠홍야구장입구사거리', '국립농산물품질관리원',
      '중앙병원앞', '음암교차로', '운산나들목', '용장리', '개나리@입구', '동서간선도로입구', '잠홍삼거리', '온석교차로', '서령고앞',
      '코아루삼거리(후문)', '동문우체국삼거리', '나라사랑공원사거리', '먹거리골입구', '서산중앙고사거리', '언암초입구', '고북농협창고',
      '한서대입구', '원터삼거리', '해미파출소', '해미휴암교', '옥거리교차로', '억대리B', '동암보건소', '저)국가데이터처(통계청)',
      '저)석림중사거리A', '저)먹거리골사거리B', '저)중앙고사거리', '저)애향삼거리B', '저)동문근린공원', '저)신주공사거리',
      '저)삼일상가사거리A', '저)동문동사거리', '저)코아루아파트앞사거리', '저)서동사거리', '저)향교오거리A', '저)제2청사옆공영주차장A',
      '석지제사거리 증흥', '서령건축사사무소삼거리', '성우가든앞', '석지제사거리 양대', '세무서사거리', '영진크로바@', '예천주공사거리',
      '정치행정)호수공원사거리', '호수공원사거리', '캐슬아파트 입구', '부영아파트삼거리', '맛이나가든앞', '대산목삼거리', '세창@입구',
      '정치행정)롯데마트사거리', '예천사거리', '아진@앞', '당율저수지입구', '애정1교차로', '희망공원입구', '취평리입구삼거리', '부석중학교',
      '부석정류소앞', '고잠교차로', '창리사거리', '간월도', '죽성삼성@', '저)석남동다이소앞', '저)예천주공사거리A', '저)예천사거리A',
      '저)예천서희아파트', '저)보건소입구A', '저)호수공원주차장앞', '저)서산문화회관앞', '저)부춘동주민센터A',
      '저)호수공원초록마을사거리', '저)예천주공1단지앞', '저)석남하나로마트', '저)석남행복센터앞', '저)안흥꽃게장앞A', '명천삼거리',
      '무장고가교', '다이모스삼거리', '평리교삼거리', '오사삼거리', '경인유치원', '테크노밸리', '오스카빌후문', '오토밸리입구',
      '서일고정류소앞', '화천리육교', '지곡농협앞', '무장리입구', '영탑리', '하나로마트삼거리', '대산읍커뮤니티센터앞',
      '대산SK주유소사거리', '대산종합시장', '명지사거리', '화곡삼거리', '삼길포', '독곶사거리', '기은LG@입구', '양길주차장',
      '오목내사거리', '저)테크노밸리']


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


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
        pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.className = 'toast'; }")
        pg.wait_for_timeout(120)
        os.makedirs(OUT, exist_ok=True)
        pg.screenshot(path=os.path.join(OUT, name))
    except Exception:
        pass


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


def guard_route(route):
    rq = route.request
    if rq.method == 'GET':
        route.continue_()
    else:
        BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0])
        route.fulfill(status=200, content_type='application/json', body='[]')


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
    except Exception:
        pass


def app_src(pg):
    return pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")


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
  return {
    tableW: Math.round(table.getBoundingClientRect().width), layout: getComputedStyle(table).tableLayout,
    tableClass: table.className, colN: table.querySelectorAll('colgroup col').length, cols: cols, colsW: colsW, head2: head2,
    rows: trs.length, cells: cells.length, nonEmpty: nonEmpty.length, blankTitled: blankTitled,
    ws: cs0 ? cs0.whiteSpace : null, ov: cs0 ? cs0.overflow : null, to: cs0 ? cs0.textOverflow : null, maxW: cs0 ? cs0.maxWidth : null,
    styleBad: styleBad, titleMissing: titleMissing, titleBad: titleBad,
    nWrapped: wrapped.length, wrapped: wrapped.slice(0, 6), heights: heights, slotOver: slotOver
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
      marks.push({day: day, k: +tr.dataset.bundleK, t: t, cum: +tr.dataset.bundleCum,
        txt: tr.innerText.replace(/\\s+/g, ' ').trim()});
      if (cum[day] !== t) bad.push([day, tr.dataset.bundleK, t, cum[day]]);
      continue;
    }
    if (tr.dataset.woAssoc === '1') { cum[tr.dataset.woDay] += 1; nAssoc += 1; }
    if (tr.dataset.bundleEnd === '1') nEnd += 1;
  }
  return {marks: marks, bad: bad, cum: cum, nEnd: nEnd, nAssoc: nAssoc, rows: trs.length};
}"""


def anchor_js(pg):
    return pg.evaluate("""() => { const el = document.elementFromPoint(500, 520);
      const tr = el && el.closest ? el.closest('#woTable tbody tr') : null;
      return { y: Math.round(window.pageYOffset), row: tr ? tr.children[0].innerText.replace(/\\s+/g, ' ').trim() : (el ? el.innerText.slice(0, 30) : null) }; }""")


def main():
    row0 = rest()
    V0[0] = row0['version']
    H0[0] = state_hash(row0['state'])
    A0[0] = rest_audit_top()
    print('server before: version %s · updated_at %s · audit top %s' % (row0['version'], row0.get('updated_at'), A0[0]))

    # ---- 배포 파일 ----
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        chk('배포 app.js — r185: table.wo-main-tbl · colgroup 5칸(wo-c-slot/wo-c-ad/wo-c-firm/wo-c-ad/wo-c-firm) · 게시대·단 156px · 업체 120px · 네 칸 title 전체 원문',
            "'<table class=\"wo-main-tbl\"><colgroup>' +" in js
            and "'<col class=\"wo-c-slot\"><col class=\"wo-c-ad\"><col class=\"wo-c-firm\"><col class=\"wo-c-ad\"><col class=\"wo-c-firm\"></colgroup>' +" in js
            and 'class=\"wo-th-slot\" style=\"width:156px;text-align:center\">게시대 · 단</th>' in js
            and "title=\"' + esc(rmTxt) + '\"" in js and "title=\"' + esc(psTitle) + '\"" in js
            and "var psTitle = pa ? (psTagTxt + (missPs ? '⚠️ 미입고 ' : '') + psTxt) : '';" in js)
        chk('배포 app.js — r184 플로팅·동 순서 코드 그대로 (WO_DONG_ORDER 운산나들목 A→B · renderWoFloat/woFloatApplyOpen/setWoFloatOpen/woFloatSync · wo-folder 없음)',
            "'운산나들목': ['A', 'B']" in js and "'테크노밸리': ['C', 'A', 'B']" in js and "'오사삼거리': ['A', 'B', 'C']" in js
            and 'function renderWoFloat(d)' in js and 'function woFloatApplyOpen()' in js and 'function setWoFloatOpen(on)' in js
            and 'function woFloatSync()' in js and "var WO_SPLIT_OPEN_KEY = 'seosan.woSplitOpen';" in js and 'wo-folder' not in js)
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            css = r.read().decode('utf-8', 'replace')
        chk('배포 style.css — r185: fixed 레이아웃·col 폭 156/120px·td.wo-cell nowrap/ellipsis/hidden(화면 + @media print) · r184 규칙 그대로',
            '#woTable table.wo-main-tbl{table-layout:fixed;width:100%}' in css
            and '#woTable col.wo-c-slot{width:156px}' in css and '#woTable col.wo-c-firm{width:120px}' in css
            and '#woTable table.wo-main-tbl td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}' in css
            and 'body.print-wo #woTable table.wo-main-tbl td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}' in css
            and '.wo-float{position:fixed;left:auto;right:12px;top:8px;transform:none;z-index:66;' in css
            and 'transform-origin:right top' in css and '#1d4ed8' in css and '#dc2626' in css)
        with urllib.request.urlopen(BASE + 'admin-docs.html?v=' + VER, timeout=60) as r:
            hd = r.read().decode('utf-8', 'replace')
        chk('배포 admin-docs.html — ?v=%s · r184 안내 문구(화면 최상단 우측 · 우측에서 좌측으로 펼쳐지고 · ▶ 접기) 그대로' % VER,
            ('assets/app.js?v=' + VER) in hd and ('assets/style.css?v=' + VER) in hd
            and '화면 최상단 우측' in hd and '우측에서 좌측으로 펼쳐지고' in hd and '▶ 접기' in hd)
    except Exception as e:
        chk('배포 파일 확인', False, e)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

        # ============ A. 작업지시서 ============
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route(re.compile(r'/rest/v1/'), guard_route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        # 주의: 월요일 10:00 이후 첫 관리자 페이지 로드에서는 '시스템 자동 추첨(월 10:00)' 저장이 대기해 saving/pending 이 True 일 수 있다.
        #       이 스크립트는 모든 비GET 을 차단하므로 그 저장은 공용 DB 에 나가지 않는다(끝에서 version·해시 그대로 확인).
        chk('라이브 admin-docs — app.js?v=%s · 공용 서버 연결(v%s) · ready(%s) · saving=%s(pending=%s · 월 10:00 자동 추첨 저장은 비GET 차단으로 DB 무변경)' % (
                VER, sync.get('version'), sync.get('ready'), sync.get('saving'), sync.get('pending')),
            VER in (app_src(pg) or '') and sync.get('online') and sync.get('ready') and sync.get('version') == V0[0], (app_src(pg), sync))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg.wait_for_timeout(800)

        t = pg.evaluate(TABLE_JS)
        chk('라이브 r185 표 구조 — table.wo-main-tbl · table-layout fixed · colgroup 5칸 · 칸 폭 [%s] (게시대·단 156 · 업체 120 · 광고내용 균등) · 헤더 폭 일치' % ', '.join(map(str, t['colsW'])),
            t and t['tableClass'] == 'wo-main-tbl' and t['layout'] == 'fixed' and t['colN'] == 5
            and t['cols'] == ['wo-c-slot', 'wo-c-ad', 'wo-c-firm', 'wo-c-ad', 'wo-c-firm']
            and t['colsW'][0] == 156 and t['colsW'][2] == 120 and t['colsW'][4] == 120
            and t['colsW'][1] == t['colsW'][3] and t['colsW'][1] >= 300 and t['head2'] == t['colsW'][1:], t)
        chk('라이브 r185 셀 스타일 — td.wo-cell %d칸 전부 white-space:%s · overflow:%s · text-overflow:%s · max-width:%s (어긋남 %d칸)' % (
                t['cells'], t['ws'], t['ov'], t['to'], t['maxW'], t['styleBad']),
            t['ws'] == 'nowrap' and t['ov'] == 'hidden' and t['to'] == 'ellipsis' and t['maxW'] == '0px' and t['styleBad'] == 0, t)
        chk('라이브 r185 셀 — 표 %d줄 · td.wo-cell %d칸(빈 칸 제외 %d칸) · 빈 칸 title 없음(%d) · title 전체 원문 일치(누락 %d · 불일치 %d)' % (
                t['rows'], t['cells'], t['nonEmpty'], t['blankTitled'], t['titleMissing'], t['titleBad']),
            t['rows'] == 453 and t['cells'] == 1812 and t['nonEmpty'] == 1676 and t['blankTitled'] == 0
            and t['titleMissing'] == 0 and t['titleBad'] == 0, t)
        chk('라이브 r185 한 줄 말줄임 — 두 줄로 넘어간 셀 %d칸 · 행 높이 분포 %s · 게시대·단 칸 글자 잘림 %d칸' % (
                t['nWrapped'], t['heights'], t['slotOver']),
            t['nWrapped'] == 0 and not t['wrapped'] and max(int(k) for k in t['heights']) <= 30 and t['slotOver'] == 0,
            (t['wrapped'], t['heights'], t['slotOver']))

        tr = pg.evaluate(TRUNC_JS)
        chk('라이브 r185 긴 업체명 — "오스카55플란트치과의원" %d칸 전부 scrollWidth>clientWidth 한 줄 말줄임 · title 전체 원문' % len(tr['ofirm']),
            len(tr['ofirm']) == 25 and all(x['over'] and x['oneLine'] and x['title'] == '오스카55플란트치과의원' and x['normEq']
                                          and x['ws'] == 'nowrap' and x['to'] == 'ellipsis' and x['ov'] == 'hidden' for x in tr['ofirm']),
            tr['ofirm'][:2])
        chk('라이브 r185 🔁 이어 게시 %d행 — 배지 셀 안에 그대로 · 한 줄 · title "🔁 이어 게시 <원문>" · 업체 칸 한 줄 · 원문 일치 (불량 %d)' % (
                len(tr['cont']), len(tr['badCont'])),
            len(tr['cont']) == 9 and all(x['badge'] and x['badgeInside'] and x['oneLine'] and x['titlePrefix'] and x['normEq'] for x in tr['cont'])
            and not tr['badCont'], (tr['cont'][:1], tr['badCont'][:1]))
        chk('라이브 r185 ⚠️ 미입고 %d행 — 배지 셀 안에 그대로 · 한 줄 · title "⚠️ 미입고 <원문>" · 원문 일치' % len(tr['miss']),
            len(tr['miss']) == 1 and all(x['oneLine'] and x['badgeInside'] and x['titlePrefix'] and x['normEq'] for x in tr['miss']), tr['miss'])
        shot(pg, 'live_admin-docs_r185_screen_top.png')

        # ---- r184 회귀: 순서·매수 ----
        rows = pg.evaluate(ROWS_JS)
        data_rows = [r for r in rows if not r['bundle']]
        unsan = block_codes(data_rows, ['운산나들목'])
        chk('라이브 r184 회귀 — 2026-12-28 운산나들목 7줄 A1~A4 → B1~B3 (A→B) · 테크노밸리 C→A→B · 오사 A→B→C · 캐슬 A→B · 세무서 C→D→B→A · 양대 C→A→B',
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
        chk('라이브 r184 회귀 — 철거 417(월168·화156·수93) · 이어 게시 9 · 설치 424(월177·화156·수91) · 협회 424/직접 0 · 표 453줄 · 이어 게시 9행 · 미입고 1행',
            o['rc']['total'] == 417 and o['rc']['byDay'] == {'월': 168, '화': 156, '수': 93} and o['continuing'] == 9
            and o['pc']['total'] == 424 and o['pc']['byDay'] == {'월': 177, '화': 156, '수': 91}
            and o['sm']['assoc']['total'] == 424 and o['sm']['direct']['total'] == 0
            and o['rows'] == 453 and o['cont'] == 9 and o['miss'] == 1, o)

        # ---- r184 회귀: 플로팅 접힘 → 펼침 → 6등분 → 접기 → 스크롤 → 새로고침 ----
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        f0 = pg.evaluate(FLOAT_JS)
        tp0 = pg.evaluate("""() => { const tg = document.querySelector('#woSplitFloat .wof-toggle'); const r = tg.getBoundingClientRect();
          const hit = document.elementFromPoint(Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2));
          const login = document.querySelector('#btnLogin'); const lr = login.getBoundingClientRect();
          const hit2 = document.elementFromPoint(Math.round(lr.left + lr.width / 2), Math.round(lr.top + lr.height / 2));
          const mayCover = (el) => !!(el && el.closest && el.closest('#woSplitFloat'));
          return {hitToggle: !!(hit && hit.closest && hit.closest('.wof-toggle')), loginCovered: mayCover(hit2), loginTop: Math.round(lr.top)};
        }""")
        chk('라이브 r184 회귀 — 플로팅 기본 접힘: 최상단 우측(top 8 · right 12 · z 66 · box.right = vw−12 = %d · 폭 %d · 높이 %d) · 토글 "%s" · 패널 hidden/scaleX0/absolute · localStorage 비어 있음' % (
                f0['vw'] - 12, f0['box']['w'], f0['box']['h'], f0['toggleTxt']),
            f0['cls'] == 'wo-float collapsed' and not f0['hidden'] and f0['pos'] == 'fixed' and f0['top'] == '8px' and f0['right'] == '12px' and f0['z'] == '66'
            and f0['box']['t'] == 8 and f0['box']['r'] == f0['vw'] - 12 and f0['box']['w'] <= 140 and f0['box']['h'] <= 44
            and f0['toggleTxt'] == '◀ 📦 묶음 분할' and f0['toggleExp'] == 'false'
            and f0['panelVis'] == 'hidden' and f0['panelOp'] == '0' and f0['panelTr'] == 'matrix(0, 0, 0, 1, 0, 0)' and f0['panelPos'] == 'absolute'
            and f0['lsOpen'] is None and f0['lsSel'] is None and f0['rows'] == 0, f0)
        chk('라이브 r184 회귀 — 접힘 배치: 머리말 relative · 머리말 top %d = 플로팅 bottom %d + 6 · body padding %s = --wof-space %s · .main 26px · 토글 가리지 않음(토글 hit=%s · 로그인 안 가림=%s)' % (
                f0['hdrTop'], f0['box']['b'], f0['bodyPad'], f0['wofSpace'], tp0['hitToggle'], not tp0['loginCovered']),
            f0['hdrPos'] == 'relative' and f0['hdrTop'] == f0['box']['b'] + 6 and f0['bodyPad'] == '%dpx' % (f0['box']['h'] + 14)
            and f0['wofSpace'] == '%dpx' % (f0['box']['h'] + 14) and f0['mainPad'] == '26px'
            and tp0['hitToggle'] and not tp0['loginCovered'], (f0, tp0))
        shot(pg, 'live_admin-docs_r185_collapsed_top.png')

        pg.click('#woSplitFloat .wof-toggle')
        pg.wait_for_timeout(500)
        f1 = pg.evaluate(FLOAT_JS)
        chk('라이브 r184 회귀 — 펼침: 패널 폭 %d · top %d · right %d(우측 고정) · 좌측 방향 확장(left %d < 토글 left %d) · origin %s · 칩 5개 · "▶ 접기" · localStorage \'1\' · 머리말 겹침 0' % (
                f1['panel']['w'], f1['panel']['t'], f1['panel']['r'], f1['panel']['l'], f0['toggle']['l'], f1['panelOrigin']),
            f1['cls'] == 'wo-float open' and f1['panelVis'] == 'visible' and f1['panelPos'] == 'static'
            and f1['panel']['w'] == 560 and f1['panel']['t'] == 8 and f1['panel']['r'] == f1['vw'] - 12
            and f1['panel']['r'] == f0['toggle']['r'] and f1['panel']['l'] == f1['panel']['r'] - 560 and f1['panel']['l'] < f0['toggle']['l']
            and f1['panelOrigin'] == '%dpx 0px' % f1['panel']['w'] and f1['toggleDisp'] == 'none' and f1['closeTxt'] == '▶ 접기'
            and f1['chips'] == ['해제||true', '6등분|6|false', '5등분|5|false', '4등분|4|false', '3등분|3|false']
            and f1['lsOpen'] == '1' and f1['hdrTop'] >= f1['panel']['b'] and f1['bodyPad'] == '%dpx' % (f1['panel']['h'] + 14), f1)

        pg.click('#woSplitFloat [data-wosplitn="6"]')
        pg.wait_for_timeout(500)
        mk6 = pg.evaluate(MARKS_JS)
        fl6 = pg.evaluate(FLOAT_JS)
        want6 = [30, 59, 89, 118, 148, 177, 26, 52, 78, 104, 130, 156, 15, 30, 46, 61, 76, 91]
        chk('라이브 r184 회귀 — 6등분: 표 안 📦 경계 18행 · 목표 일치(어긋남 %d) · 플로팅 표 6행 강조 · localStorage sel \'6\' · 토글 "◀ 📦 6등분" · 묶음 경계 행 한 줄 · 두 줄 셀 0' % len(mk6['bad']),
            [m['t'] for m in mk6['marks']] == want6 and not mk6['bad'] and mk6['nEnd'] == 18
            and fl6['rows'] == 6 and fl6['sel'] == 6 and fl6['lsSel'] == '6' and fl6['toggleTxt'] == '◀ 📦 6등분'
            and fl6['hdrTop'] >= fl6['panel']['b']
            and pg.evaluate("() => { const td = document.querySelector('#woTable tr.wo-bundle-mark td'); const tb = document.querySelector('#woTable table'); return !!td && td.getAttribute('colspan') === '5' && Math.round(td.getBoundingClientRect().width) >= Math.round(tb.getBoundingClientRect().width) - 4; }"),
            ([m['t'] for m in mk6['marks']], mk6['bad'], fl6['rows'], fl6['toggleTxt']))
        shot(pg, 'live_admin-docs_r185_expanded_sel6.png')

        pg.click('#woSplitFloat .wof-close')
        pg.wait_for_timeout(500)
        f2 = pg.evaluate(FLOAT_JS)
        mk2 = pg.evaluate(MARKS_JS)
        chk('라이브 r184 회귀 — "▶ 접기": 컴팩트 토글 복귀(폭 %d · 높이 %d) · 패널 hidden/scaleX0 · localStorage \'0\' · 토글 "◀ 📦 6등분" · 경계 18행 유지 · 머리말 top %d = 토글 bottom %d + 6' % (
                f2['box']['w'], f2['box']['h'], f2['hdrTop'], f2['box']['b']),
            f2['cls'] == 'wo-float collapsed' and f2['panelVis'] == 'hidden' and f2['lsOpen'] == '0' and f2['toggleTxt'] == '◀ 📦 6등분'
            and f2['lsSel'] == '6' and len(mk2['marks']) == 18 and mk2['nEnd'] == 18
            and f2['hdrTop'] == f2['box']['b'] + 6 and f2['box']['r'] == f2['vw'] - 12 and f2['box']['t'] == 8, (f2, len(mk2['marks'])))
        shot(pg, 'live_admin-docs_r185_collapsed_sel6.png')

        # 스크롤 보정
        pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); for (const t of trs) { if (t.textContent.indexOf('운산나들목A1') >= 0) { t.scrollIntoView({block: 'center'}); break; } } }")
        pg.wait_for_timeout(400)
        a0 = anchor_js(pg)
        pg.click('#woSplitFloat .wof-toggle')
        pg.wait_for_timeout(500)
        a1 = anchor_js(pg)
        f3 = pg.evaluate(FLOAT_JS)
        dH = fl6['panel']['h'] - f2['box']['h']
        chk('라이브 r184 회귀 — 스크롤 보정: 보던 자리(%s) 그대로 · scrollY %d → %d (차이 %d = 펼침높이−접힘높이) · 패널 화면 최상단 고정 · 머리말 화면 밖' % (
                a0['row'], a0['y'], a1['y'], a1['y'] - a0['y']),
            a0['row'] == a1['row'] and a0['row'].startswith('운산나들목') and (a1['y'] - a0['y']) == dH
            and f3['panel']['t'] == 8 and f3['panel']['r'] == f3['vw'] - 12 and f3['hdrBottom'] < 0, (a0, a1, dH))
        shot(pg, 'live_admin-docs_r185_scrolled_expanded.png')
        pg.click('#woSplitFloat .wof-close')
        pg.wait_for_timeout(500)
        a2 = anchor_js(pg)
        chk('라이브 r184 회귀 — 접으면 보던 자리 복귀: %s · scrollY %d → %d' % (a2['row'], a1['y'], a2['y']),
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
        chk('라이브 r184 회귀 — 새로고침 후 펼침·6등분 유지: open · 폭 560 · 표 6행 강조 · 경계 18행 · localStorage \'1\'/\'6\' · 한 줄 말줄임 유지',
            f4['cls'] == 'wo-float open' and f4['panel']['w'] == 560 and f4['rows'] == 6 and f4['sel'] == 6
            and f4['lsOpen'] == '1' and f4['lsSel'] == '6' and len(mk4['marks']) == 18 and f4['panel']['t'] == 8, f4)

        # ---- 인쇄 ----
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
            hdrPos: getComputedStyle(document.querySelector('.site-header')).position};
        }""")
        chk('라이브 인쇄 — 플로팅 숨김 · body padding 0 · .main 26px · 머리말 static · 📦 경계 18행(#fff7e6 · 점선 #b45309) · 파란 글씨 rgb(29,78,216) · 빨간 글씨 rgb(220,38,38) 유지',
            pr['float'] == 'none' and pr['floatVis'] == 'hidden' and pr['marks'] == 18
            and pr['markBg'] == 'rgb(255, 247, 230)' and pr['markBorder'] == 'rgb(180, 83, 9) dashed'
            and pr['endBorder'] == 'rgb(180, 83, 9) solid'
            and pr['blue'] == 'rgb(29, 78, 216)' and pr['red'] == 'rgb(220, 38, 38)'
            and pr['bodyPad'] == '0px' and pr['mainPad'] == '26px' and pr['hdrPos'] == 'static', pr)
        chk('라이브 인쇄 r185 — table-layout fixed · td.wo-cell nowrap/ellipsis/hidden(어긋남 %d칸) · 두 줄 셀 %d칸 · 긴 업체명 %d칸 말줄임 유지 · title 불일치 %d' % (
                tp_['styleBad'], tp_['nWrapped'], len(trp['ofirm']), tp_['titleBad']),
            tp_['layout'] == 'fixed' and tp_['styleBad'] == 0 and tp_['nWrapped'] == 0 and tp_['titleBad'] == 0
            and len(trp['ofirm']) == 25 and all(x['over'] and x['oneLine'] for x in trp['ofirm'])
            and tp_['ws'] == 'nowrap' and tp_['ov'] == 'hidden' and tp_['to'] == 'ellipsis',
            (tp_['layout'], tp_['styleBad'], tp_['nWrapped'], trp['ofirm'][:1]))
        shot(pg, 'live_admin-docs_r185_print6.png')
        pg.evaluate("document.body.classList.remove('print-wo')")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(200)

        # 전체 보기 — 운산 A→B + 동 순서 회귀
        pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
        pg.wait_for_timeout(800)
        t_all = pg.evaluate(TABLE_JS)
        rows_all = pg.evaluate(ROWS_JS)
        data_all = [r for r in rows_all if not r['bundle']]
        chk("라이브 r184 회귀 — '빈 게시대 포함(전체)' %d줄 · 운산나들목 10줄 A1~A5 → B1~B5 · 테크노밸리 C→A→B · 오사 A→B→C · 캐슬 A→B · 세무서 C→D→B→A · 양대 C→A→B · 한 줄 말줄임 유지(두 줄 %d)" % (
                len(data_all), t_all['nWrapped']),
            len(data_all) == 580 and block_codes(data_all, ['운산나들목']) == UNSAN_ORDER
            and block_codes(data_all, ['테크노밸리 주거지역', '테크노밸리 상업지역']) == TECHNO_ORDER
            and block_codes(data_all, ['오사삼거리']) == OSA_ORDER and block_codes(data_all, ['캐슬아파트 입구']) == CASTLE_ORDER
            and block_codes(data_all, ['세무서사거리 석남', '세무서사거리 수석']) == TAX_ORDER
            and block_codes(data_all, ['석지제사거리 양대']) == YANGDAE_ORDER and t_all['nWrapped'] == 0,
            (len(data_all), block_codes(data_all, ['운산나들목']), t_all['nWrapped']))
        pg.evaluate("SEOSAN_VERIFY.woSetAll(false)")
        pg.wait_for_timeout(300)

        chk('라이브 admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()

        # ============ B. 게시위치 — 동 순서 회귀 ============
        ctx2 = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx2.route(re.compile(r'/rest/v1/'), guard_route)
        pgl = ctx2.new_page()
        errsl = []
        pgl.on('console', lambda m: errsl.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pgl.on('pageerror', lambda e: errsl.append('pageerror: ' + str(e)))
        pgl.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pgl)
        locw = pgl.evaluate("SEOSAN_VERIFY.locWeek()")
        chk('라이브 admin-loc — app.js?v=%s · 기본 회차 %s(월 10:00 추첨 후면 다음 주차가 열린다)' % (VER, locw),
            VER in (app_src(pgl) or '') and bool(re.match(r'^\d{4}-\d{2}-\d{2}$', str(locw))), locw)
        pgl.evaluate("SEOSAN_VERIFY.setRole('super')")
        pgl.wait_for_timeout(500)
        ids = pgl.evaluate("SEOSAN_VERIFY.locBaseIds()")
        wq_pos = {n: i for i, n in enumerate(WQ)}
        grp = {'테크노밸리 주거지역': '테크노밸리', '테크노밸리 상업지역': '테크노밸리',
               '세무서사거리 석남': '세무서사거리', '세무서사거리 수석': '세무서사거리'}
        bad = []
        for aid in ids:
            rr = pgl.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", aid)
            idx = [wq_pos.get(grp.get(x['name'], x['name'])) for x in rr]
            if not (all(v is not None for v in idx) and all(idx[i] <= idx[i + 1] for i in range(len(idx) - 1))):
                bad.append(aid)
        chk('라이브 게시위치 이번 주 대상 %d건 전부 — 각 건 설치코스 행 오름차순 (역전 %d건)' % (len(ids), len(bad)),
            len(ids) >= 60 and not bad, bad[:6])
        chk('라이브 admin-loc 콘솔 오류 0', len(errsl) == 0, errsl[:4])
        ctx2.close()
        br.close()

    nblock = len(BLOCKED)
    kinds = sorted(set(x.split(' ')[0] for x in BLOCKED))
    chk('라이브 읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (nblock, kinds))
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
                row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r185 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
