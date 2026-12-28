# -*- coding: utf-8 -*-
"""r186 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r186.py

  · 배포 파일 — app.js / style.css / admin-docs.html / admin-loc.html ?v=20261228r186 · r186 회수 요청 강조 코드·CSS
  · 라이브 작업지시서 2026-12-28 (https://tea100a-svg.github.io/seosan-banner-lottery/admin-docs.html)
    — 회수 요청 6행(운산나들목B1 · 코아루삼거리(후문)B4 · 고북농협창고4 · 옥거리교차로A4 · 희망공원입구4 · 부석정류소앞1)의
      회수 할 현수막 두 칸 강조(보라 #5b21b6 · 800 · 배경 #f3e8ff · 📦 회수요청 태그 · title '📦 회수요청 <원문>') ·
      한 줄 말줄임(r185) · 이어 게시 파랑 9행 · 미입고 빨강 · 두 줄 0 · 453줄 · title 불일치 0
  · 인쇄(@media print + body.print-wo · A4 가로 1062px) — 같은 보라 강조·태그 유지 · r185 fixed/nowrap/ellipsis 유지
  · 게시위치 admin-loc — 2026-12-21 회차 → 2026-W50-56 선택: 「📦 회수 요청 해제」 버튼(on) · 상세 머리·목록 배지 (읽기 전용)
  · 공용 DB — 2026-W50-56 만 returnRequested === true (version·해시 그대로 · 비GET 전부 차단)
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
VER = '20261228r186'
WEEK = '2026-12-28'
TARGET = '2026-W50-56'
TARGET_TEXT = '서산포도5년연속수출달성28톤'
TARGET_CO = '광고매니아'
SLOTS = ['코아루삼거리(후문)B4', '고북농협창고4', '옥거리교차로A4', '운산나들목B1', '희망공원입구4', '부석정류소앞1']
OUT = '/workspace/seosan-banner-lottery/evidence/r186'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
V0 = [None]
H0 = [None]
BLOCKED = []
PURPLE = 'rgb(91, 33, 182)'
PURPLE_BG = 'rgb(243, 232, 255)'
TAG_BG = 'rgb(237, 233, 254)'
TAG_BORDER = 'rgb(124, 58, 237)'


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest():
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=HDR)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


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
  const tr0 = trs[0];
  const colsW = tr0 ? Array.from(tr0.children).map(td => Math.round(td.getBoundingClientRect().width)) : [];
  return {
    layout: getComputedStyle(table).tableLayout, rows: trs.length, cells: cells.length, nonEmpty: nonEmpty.length, blankTitled: blankTitled,
    ws: cs0 ? cs0.whiteSpace : null, ov: cs0 ? cs0.overflow : null, to: cs0 ? cs0.textOverflow : null, maxW: cs0 ? cs0.maxWidth : null,
    styleBad: styleBad, titleMissing: titleMissing, titleBad: titleBad,
    nWrapped: wrapped.length, wrapped: wrapped.slice(0, 6), heights: heights, slotOver: slotOver, colsW: colsW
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

LOC_JS = """() => {
  const btn = document.querySelector('.loc-ret-btn');
  const item = document.querySelector('.loc-item[data-locpick="__TARGET__"]');
  return { btn: !!btn, btnTxt: btn ? btn.textContent.trim() : null, pressed: btn ? btn.getAttribute('aria-pressed') : null,
    btnCls: btn ? btn.className : null, btnBg: btn ? getComputedStyle(btn).backgroundColor : null,
    itemCls: item ? item.className : null, itemTxt: item ? item.innerText.replace(/\\s+/g, ' ').trim() : null,
    listRet: document.querySelectorAll('#locList .loc-item.is-ret').length,
    listLiRet: document.querySelectorAll('#locList .li-ret').length,
    headBadge: !!document.querySelector('#locDetail .loc-ret-head') };
}""".replace('__TARGET__', TARGET)


def ret_ok(x):
    ad, cm = x['rmAd'], x['rmCo']
    return (ad['color'] == PURPLE and ad['fw'] == '800' and ad['bg'] == PURPLE_BG
            and cm['color'] == PURPLE and cm['fw'] == '800' and cm['bg'] == PURPLE_BG
            and ad['tag'] == '📦 회수요청' and ad['tagInside'] and ad['tagBg'] == TAG_BG and ad['tagBorder'] == TAG_BORDER and ad['tagFw'] == '900'
            and ad['title'] == '📦 회수요청 ' + TARGET_TEXT and ad['normEq'] and ad['oneLine']
            and ad['ws'] == 'nowrap' and ad['ov'] == 'hidden' and ad['to'] == 'ellipsis'
            and cm['txt'] == TARGET_CO and cm['title'] == TARGET_CO and cm['normEq'] and cm['oneLine']
            and cm['coColor'] == PURPLE and cm['coFw'] == '800'
            and ad['h'] <= 30 and cm['h'] <= 30 and x['h'] <= 30
            and 'wo-ret-cell' in ad['cls'] and 'wo-ret-cell' in cm['cls']
            and 'inset' in x['slotShadow'] and '124, 58, 237' in x['slotShadow'])


def main():
    row0 = rest()
    V0[0] = row0['version']
    H0[0] = state_hash(row0['state'])
    print('server before: version %s · updated_at %s' % (row0['version'], row0.get('updated_at')))
    t0 = next((a for a in row0['state']['apps'] if a.get('id') == TARGET), None)
    chk('공용 DB — %s(광고매니아 · %s) 만 returnRequested === true · version %s' % (TARGET, TARGET_TEXT, row0['version']),
        t0 is not None and t0.get('returnRequested') is True and int(row0['version']) >= 312
        and sum(1 for a in row0['state']['apps'] if a.get('returnRequested') is True) == 1,
        t0 and {k: t0.get(k) for k in ('id', 'company', 'text', 'returnRequested')})

    # ---- 배포 파일 ----
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        chk('배포 app.js — r186: rmReq · wo-ret-cell · 📦 회수요청 태그 · title 📦 회수요청 · data-wo-ret · toggleReturnRequested · data-locreturn · SEOSAN_VERIFY 훅',
            "var rmReq = !!(ra && ra.returnRequested === true);" in js
            and "var rmRetCls = rmReq ? ' wo-ret-cell' : '';" in js
            and "var rmReqTag = rmReq ? '<span class=\"wo-ret-tag\">📦 회수요청</span>' : '';" in js
            and "esc((rmReq ? '📦 회수요청 ' : '') + rmTxt)" in js
            and "(r.ret ? ' data-wo-ret=\"1\"' : '')" in js
            and "function toggleReturnRequested(appId, on) {" in js
            and "if (next) a.returnRequested = true; else delete a.returnRequested;" in js
            and "data-locreturn=\"' + esc(a.id) + '\"" in js
            and "toggleReturn: function (id, on) { return toggleReturnRequested(id, on); }" in js)
        chk('배포 app.js — r185 표 구조·한 줄 말줄임·title · r184 플로팅·동 순서 코드 그대로',
            "'<table class=\"wo-main-tbl\"><colgroup>' +" in js
            and "class=\"wo-c-slot\"><col class=\"wo-c-ad\"><col class=\"wo-c-firm\"><col class=\"wo-c-ad\"><col class=\"wo-c-firm\"></colgroup>" in js
            and "var WO_SPLIT_OPEN_KEY = 'seosan.woSplitOpen';" in js and 'function renderWoFloat(d)' in js
            and "'운산나들목': ['A', 'B']" in js and "'테크노밸리': ['C', 'A', 'B']" in js and "'오사삼거리': ['A', 'B', 'C']" in js)
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            css = r.read().decode('utf-8', 'replace')
        chk('배포 style.css — r186 화면·인쇄 규칙(td.wo-ret-cell #5b21b6 · 800 · #f3e8ff · .wo-ret-tag · wo-row-ret 띠 · .loc-ret-btn) + r185 fixed/nowrap/ellipsis 규칙 그대로',
            '#woTable tbody tr td.wo-ret-cell{background:#f3e8ff !important;color:#5b21b6 !important;font-weight:800 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}' in css
            and 'body.print-wo #woTable tbody tr td.wo-ret-cell{background:#f3e8ff !important;color:#5b21b6 !important;font-weight:800 !important;' in css
            and '#woTable tbody tr td.wo-ret-cell .wo-ret-tag{display:inline-block;' in css
            and '#woTable tbody tr.wo-row-ret > td.wo-slot{box-shadow:inset 3px 0 0 #7c3aed}' in css
            and '.loc-ret-btn.on{border-color:#7c3aed;background:#7c3aed;color:#fff;font-weight:900}' in css
            and '#woTable table.wo-main-tbl{table-layout:fixed;width:100%}' in css
            and '#woTable table.wo-main-tbl td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}' in css)
        with urllib.request.urlopen(BASE + 'admin-docs.html?v=' + VER, timeout=60) as r:
            hd = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            loc = r.read().decode('utf-8', 'replace')
        chk('배포 admin-docs.html · admin-loc.html — ?v=%s · r186 안내 문구' % VER,
            ('assets/app.js?v=' + VER) in hd and ('assets/style.css?v=' + VER) in hd and '📦 회수요청</b> 강조' in hd
            and ('assets/app.js?v=' + VER) in loc and '상세 화면의 <b>📦 회수 요청</b> 버튼' in loc)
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
        chk('라이브 admin-docs — app.js?v=%s · 공용 서버 연결(v%s) · ready(%s)' % (VER, sync.get('version'), sync.get('ready')),
            VER in (app_src(pg) or '') and sync.get('online') and sync.get('ready') and sync.get('version') == V0[0], (app_src(pg), sync))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg.wait_for_timeout(800)

        t = pg.evaluate(TABLE_JS)
        chk('라이브 r185 회귀 — 표 fixed · 칸 폭 [%s] · 453줄 · 1812칸 · 두 줄 0 · title 불일치 0 · ellipsis 벗어남 0 · 게시대·단 잘림 0' % ', '.join(map(str, t['colsW'])) if t else 'table none',
            t and t['layout'] == 'fixed' and t['colsW'] == [156, 377, 120, 377, 120] and t['rows'] == 453 and t['cells'] == 1812
            and t['nonEmpty'] == 1676 and t['nWrapped'] == 0 and t['styleBad'] == 0 and t['titleMissing'] == 0 and t['titleBad'] == 0
            and t['ws'] == 'nowrap' and t['ov'] == 'hidden' and t['to'] == 'ellipsis' and t['slotOver'] == 0, t)

        r = pg.evaluate(RET_JS)
        slots = sorted(x['slot'] for x in r['rows'])
        chk('라이브 r186 회수 요청 강조 6행 — %s (광고매니아 · %s)' % (' · '.join(x['slot'] for x in r['rows']), TARGET_TEXT),
            r['n'] == 6 and slots == sorted(SLOTS) and r['dataRet'] == 6 and r['rowRetCls'] == 6
            and r['retCells'] == 12 and r['retTags'] == 6 and r['otherPurple'] == 0, (r['n'], slots, r['retCells'], r['retTags']))
        chk('라이브 r186 강조 스타일 — 회수 할 현수막 두 칸: color rgb(91,33,182) · font-weight 800 · 배경 rgb(243,232,255) · 📦 회수요청 태그 셀 안(배경 #ede9fe · 테두리 #7c3aed) · title "📦 회수요청 <원문>" / "광고매니아" · 한 줄 말줄임 · 왼쪽 보라 띠 · 게시 할 현수막 칸 강조 없음',
            all(ret_ok(x) for x in r['rows']) and all(not x['psHasTag'] and all(c != PURPLE for c in x['psColors']) for x in r['rows']),
            [x for x in r['rows'] if not ret_ok(x)][:1])
        chk('라이브 r184 회귀 — 🔁 이어 게시 %d행 파랑 rgb(29,78,216) · ⚠️ 미입고 %d행 빨강 rgb(220,38,38) 그대로' % (len(r['cont']), len(r['miss'])),
            len(r['cont']) == 9 and all(c == 'rgb(29, 78, 216)' for c in r['cont'])
            and len(r['miss']) >= 1 and all(c == 'rgb(220, 38, 38)' for c in r['miss']), (r['cont'][:2], r['miss']))
        o = pg.evaluate("""() => {
          const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
          const sm = SEOSAN_VERIFY.woSummary();
          return {rc: rc, pc: pc, sm: sm, continuing: d.continuing};
        }""")
        chk('라이브 r184 회귀 — 철거 417(월168·화156·수93) · 이어 게시 9 · 설치 424(월177·화156·수91) · 협회 424/직접 0',
            o['rc']['total'] == 417 and o['rc']['byDay'] == {'월': 168, '화': 156, '수': 93} and o['continuing'] == 9
            and o['pc']['total'] == 424 and o['pc']['byDay'] == {'월': 177, '화': 156, '수': 91}
            and o['sm']['assoc']['total'] == 424 and o['sm']['direct']['total'] == 0, o)
        shot(pg, 'live_admin-docs_r186_screen_top.png')
        pg.evaluate("() => { const tr = Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-ret=\"1\"]')).find(x => x.textContent.indexOf('운산나들목B1') >= 0); if (tr) tr.scrollIntoView({block: 'center'}); }")
        pg.wait_for_timeout(300)
        shot(pg, 'live_admin-docs_r186_ret_unsanB1.png')

        # ---- 인쇄 (A4 가로 1062px) ----
        pg.set_viewport_size({'width': 1062, 'height': 1000})
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('print-wo')")
        pg.wait_for_timeout(400)
        tp = pg.evaluate(TABLE_JS)
        rp = pg.evaluate(RET_JS)
        chk('라이브 인쇄(@media print + body.print-wo · A4 가로 1062px) — 고정 레이아웃 [%s] · 두 줄 0 · title 일치 · 회수 요청 6행 12칸 모두 보라 강조(rgb(91,33,182) · 800 · 배경 rgb(243,232,255) · 📦 회수요청 태그) 유지' % ', '.join(map(str, tp['colsW'])),
            tp['layout'] == 'fixed' and tp['colsW'] == [156, 333, 120, 333, 120] and tp['nWrapped'] == 0 and tp['titleBad'] == 0 and tp['styleBad'] == 0
            and rp['n'] == 6 and rp['retCells'] == 12 and rp['retTags'] == 6 and all(ret_ok(x) for x in rp['rows']),
            (tp['colsW'], tp['nWrapped'], [x for x in rp['rows'] if not ret_ok(x)][:1]))
        pr = pg.evaluate("""() => {
          const b = document.querySelector('#woSplitFloat');
          const tr = document.querySelector('#woTable tbody tr.wo-row-cont');
          const mc = document.querySelector('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell');
          const cs = e => e ? getComputedStyle(e) : null;
          return { float: cs(b) ? cs(b).display : null, blue: tr ? cs(tr.children[0]).color : null, red: mc ? cs(mc).color : null,
            bodyPad: getComputedStyle(document.body).paddingTop, mainPad: getComputedStyle(document.querySelector('main.main')).paddingTop };
        }""")
        chk('라이브 인쇄 r184·r185 회귀 — 플로팅 숨김 · body padding 0 · .main 26px · 이어 게시 파랑 · 미입고 빨강',
            pr['float'] == 'none' and pr['bodyPad'] == '0px' and pr['mainPad'] == '26px'
            and pr['blue'] == 'rgb(29, 78, 216)' and pr['red'] == 'rgb(220, 38, 38)', pr)
        shot(pg, 'live_admin-docs_r186_print.png')
        pg.evaluate("document.body.classList.remove('print-wo')")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(200)

        chk('라이브 admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()

        # ============ B. 게시위치 — 회수 요청 표시 확인 (읽기 전용) ============
        ctx2 = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx2.route(re.compile(r'/rest/v1/'), guard_route)
        pgl = ctx2.new_page()
        errsl = []
        pgl.on('console', lambda m: errsl.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pgl.on('pageerror', lambda e: errsl.append('pageerror: ' + str(e)))
        pgl.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pgl)
        pgl.evaluate("SEOSAN_VERIFY.setRole('super')")
        pgl.wait_for_timeout(500)
        pgl.evaluate("(w) => SEOSAN_VERIFY.locWeek(w)", '2026-12-21')
        pgl.wait_for_timeout(500)
        pgl.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", TARGET)
        pgl.wait_for_timeout(600)
        a = pgl.evaluate(LOC_JS)
        chk('라이브 admin-loc — 2026-12-21 회차 · %s: 「📦 회수 요청 해제」 버튼(on · aria-pressed true · 보라 바탕 %s) · 상세 머리 📦 회수 요청 · 목록 배지(is-ret 1 · li-ret 1)' % (TARGET, a['btnBg']),
            VER in (app_src(pgl) or '') and a['btn'] and a['btnTxt'] == '📦 회수 요청 해제' and a['pressed'] == 'true'
            and 'on' in (a['btnCls'] or '') and a['btnBg'] == TAG_BORDER and a['headBadge']
            and a['itemCls'] and 'is-ret' in a['itemCls'] and '📦 회수요청' in (a['itemTxt'] or '')
            and a['listRet'] == 1 and a['listLiRet'] == 1, a)
        shot(pgl, 'live_admin-loc_r186_ret_on.png')
        chk('라이브 admin-loc 콘솔 오류 0', len(errsl) == 0, errsl[:4])
        ctx2.close()
        br.close()

    nblock = len(BLOCKED)
    kinds = sorted(set(x.split(' ')[0] for x in BLOCKED))
    chk('라이브 읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (nblock, kinds))
    try:
        row2 = rest()
        if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0]:
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0], True)
        else:
            time.sleep(4)
            row3 = rest()
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (다른 기기 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], nblock),
                row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r186 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
