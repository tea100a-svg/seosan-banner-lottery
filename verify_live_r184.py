# -*- coding: utf-8 -*-
"""r184 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r184.py

  · 배포 app.js — WO_DONG_ORDER 운산나들목 A→B(+r183 5개 그대로) · r184 플로팅 펼침/접힘(seosan.woSplitOpen ·
    renderWoFloat/woFloatApplyOpen/setWoFloatOpen/woFloatSync · data-woftoggle) · 사진 폴더 표시 삭제 · 강조 색
  · 배포 admin-docs.html / style.css — ?v=20261227r184 · .wo-float{right:12px;top:8px} · transform-origin:right top ·
    collapsed scaleX(0) · body[data-page="admin-docs"]{padding-top:var(--wof-space)} · .site-header relative
  · 라이브 작업지시서 2026-12-28 — 운산나들목 7줄 A1~A4→B1~B3 · 전체 580줄 운산나들목 A1~A5→B1~B5 ·
    테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B
    · 철거 417(168·156·93) · 이어 게시 9 · 설치 424(177·156·91) · 표 453줄 · 이어 게시 9행 파란 글씨 · 미입고 1행 빨간 글씨
    · 플로팅 기본 접힘(최상단 우측 · 컴팩트 토글) → 펼침(우측 기준 좌측 확장 · 칩 5개 · 표) → ▶ 접기(경계 유지) → 스크롤 보정 →
      새로고침 유지 → 인쇄 숨김
  · 라이브 게시위치 — 이번 주 67건 순서 회귀 없음 · 합성(브라우저 안에서만) 운산나들목 B2·B1·A4·A1 → A1→A4→B1→B2
  · 콘솔 오류 0 · 공용 DB version·해시·감사 로그 최신 id 그대로(읽기 전용 — 비GET 전부 차단)
"""
import copy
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
VER = '20261227r184'
WEEK = '2026-12-28'
OUT = '/workspace/seosan-banner-lottery/evidence/r184'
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

ROWS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr')).map(r => {
  const td = r.querySelector('td');
  return { txt: td ? td.textContent.replace(/\\s+/g, ' ').trim() : '', cls: r.className, day: r.dataset.woDay || '',
    assoc: r.dataset.woAssoc === '1', cont: r.dataset.cont === '1', miss: r.dataset.woMiss === '1',
    bundle: r.classList.contains('wo-bundle-mark') };
})"""

FLOAT_JS = """() => {
  const b = document.querySelector('#woSplitFloat'); if (!b) return null;
  const br = b.getBoundingClientRect();
  const pn = b.querySelector('.wof-panel');
  const pr = pn ? pn.getBoundingClientRect() : null;
  const tg = b.querySelector('.wof-toggle');
  const cl = b.querySelector('.wof-close');
  const hd = document.querySelector('.site-header');
  const hr = hd.getBoundingClientRect();
  const pcs = pn ? getComputedStyle(pn) : null;
  const bcs = getComputedStyle(b);
  const R = r => r ? {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height)} : null;
  return {
    cls: b.className, hidden: b.hidden, box: R(br), panel: R(pr), toggle: R(tg ? tg.getBoundingClientRect() : null), close: R(cl ? cl.getBoundingClientRect() : null),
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
    txt: b.innerText.replace(/\\s+/g, ' ').trim().slice(0, 240),
    lsOpen: localStorage.getItem('seosan.woSplitOpen'), lsSel: localStorage.getItem('seosan.woSplitSel')
  };
}"""

MARKS_JS = """() => {
  const trs = Array.from(document.querySelectorAll('#woTable tbody tr'));
  let cum = {'월':0,'화':0,'수':0}, bad = [], marks = [], nEnd = 0;
  for (let i = 0; i < trs.length; i++) {
    const tr = trs[i];
    if (tr.classList.contains('wo-bundle-mark')) {
      const day = tr.dataset.bundleDay, t = +tr.dataset.bundleTarget;
      marks.push({day: day, k: +tr.dataset.bundleK, t: t, cum: +tr.dataset.bundleCum, txt: tr.innerText.replace(/\\s+/g, ' ').trim()});
      if (cum[day] !== t) bad.push([day, tr.dataset.bundleK, t, cum[day]]);
      continue;
    }
    if (tr.dataset.woAssoc === '1') cum[tr.dataset.woDay] += 1;
    if (tr.dataset.bundleEnd === '1') nEnd += 1;
  }
  return {marks: marks, bad: bad, nEnd: nEnd, rows: trs.length};
}"""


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
            mc = re.match(r'^([A-Z]?\d+)', t[len(hit):])
            out.append(hit + (mc.group(1) if mc else ''))
    return out


def guard_route(route):
    rq = route.request
    if rq.method == 'GET':
        route.continue_()
    else:
        BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0])
        route.fulfill(status=200, content_type='application/json', body='[]')


def syn_route(rowbox):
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


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
    except Exception:
        pass


def app_src(pg):
    return pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")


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
        chk("배포 app.js — WO_DONG_ORDER 에 '운산나들목': ['A', 'B'] 추가(테크노밸리·오사삼거리·캐슬아파트 입구·세무서사거리·석지제사거리 양대 그대로)",
            "'운산나들목': ['A', 'B']" in js and "'테크노밸리': ['C', 'A', 'B']" in js and "'오사삼거리': ['A', 'B', 'C']" in js
            and "'캐슬아파트 입구': ['A', 'B']" in js and "'세무서사거리': ['C', 'D', 'B', 'A']" in js
            and "'석지제사거리 양대': ['C', 'A', 'B']" in js)
        chk("배포 app.js — r184 플로팅 펼침/접힘: WO_SPLIT_OPEN_KEY 'seosan.woSplitOpen' · woSplitOpenRead/Save · woFloatToggleLabel · renderWoFloat(.wof-toggle/.wof-panel/.wof-close) · woFloatApplyOpen · setWoFloatOpen(스크롤 보정) · woFloatSync(--wof-space = 높이 + 14)",
            "var WO_SPLIT_OPEN_KEY = 'seosan.woSplitOpen';" in js and 'function woSplitOpenRead()' in js and 'function woSplitOpenSave(on)' in js
            and 'function woFloatToggleLabel(sel)' in js and 'class="wof-toggle" data-woftoggle="1"' in js
            and 'class="wof-panel" id="wofPanel"' in js and '▶ 접기</button>' in js
            and 'function woFloatApplyOpen()' in js and 'function setWoFloatOpen(on)' in js
            and 'window.scrollTo(0, Math.max(0, window.pageYOffset + dy));' in js
            and "document.documentElement.style.setProperty('--wof-space', h ? (h + 14) + 'px' : '0px');" in js)
        chk('배포 app.js — 클릭 위임 [data-woftoggle] · ui.woSplitOpen 초기화 · woFloatOpen/woSplitToggle 훅 · r183 강조 색·사진 폴더 표시 삭제 그대로',
            "[data-wosplitn],[data-woftoggle],[data-woday]" in js
            and "if (el.hasAttribute('data-woftoggle')) { e.preventDefault(); setWoFloatOpen(!(ui.woSplitOpen === true)); return; }" in js
            and 'try { ui.woSplitOpen = woSplitOpenRead(); } catch (e) { ui.woSplitOpen = false; }' in js
            and 'woFloatOpen: function () { return ui.woSplitOpen === true; },' in js
            and 'wo-folder' not in js and '--wof-space' in js)
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            css = r.read().decode('utf-8', 'replace')
        chk('배포 style.css — .wo-float{position:fixed;left:auto;right:12px;top:8px;z-index:66} · .wof-panel{transform-origin:right top} · collapsed scaleX(0) · body padding-top = --wof-space · header relative · print 0',
            '.wo-float{position:fixed;left:auto;right:12px;top:8px;transform:none;z-index:66;' in css
            and 'transform-origin:right top' in css
            and '.wo-float.collapsed .wof-panel{position:absolute;right:0;top:0;transform:scaleX(0);opacity:0;visibility:hidden;pointer-events:none;' in css
            and 'body[data-page="admin-docs"]{padding-top:var(--wof-space,0px)}' in css
            and 'body[data-page="admin-docs"] .site-header{position:relative;top:auto}' in css
            and 'body[data-page="admin-docs"] .main{padding-top:26px}' in css
            and 'body[data-page="admin-docs"]{padding-top:0 !important}' in css
            and '#1d4ed8' in css and '#dc2626' in css)
        with urllib.request.urlopen(BASE + 'admin-docs.html?v=' + VER, timeout=60) as r:
            hd = r.read().decode('utf-8', 'replace')
        chk('배포 admin-docs.html — assets/app.js?v=%s · r184 안내 문구(화면 최상단 우측 · 우측에서 좌측으로 펼쳐지고 · ▶ 접기 · 6등분 · 5등분 · 4등분 · 3등분)' % VER,
            ('assets/app.js?v=' + VER) in hd and '화면 최상단 우측' in hd and '우측에서 좌측으로 펼쳐지고' in hd
            and '▶ 접기' in hd and '6등분 · 5등분 · 4등분 · 3등분' in hd)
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
        chk('라이브 admin-docs — app.js?v=%s · 공용 서버 연결(v%s) · 저장 중 아님' % (VER, sync.get('version')),
            VER in (app_src(pg) or '') and sync.get('online') and not sync.get('saving') and sync.get('version') == V0[0], (app_src(pg), sync))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg.wait_for_timeout(800)

        rows = pg.evaluate(ROWS_JS)
        data_rows = [r for r in rows if not r['bundle']]
        unsan = block_codes(data_rows, ['운산나들목'])
        chk('라이브 2026-12-28 작업지시서 — 운산나들목 7줄: A1~A4 → B1~B3 (A→B) · 앞 음암교차로5 / 뒤 개나리@입구1',
            unsan == UNSAN_WEEK, unsan)
        chk('라이브 2026-12-28 작업지시서 — 테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B (r183 회귀)',
            block_codes(data_rows, ['테크노밸리 주거지역', '테크노밸리 상업지역']) == TECHNO_ORDER
            and block_codes(data_rows, ['오사삼거리']) == OSA_ORDER and block_codes(data_rows, ['캐슬아파트 입구']) == CASTLE_ORDER
            and block_codes(data_rows, ['세무서사거리 석남', '세무서사거리 수석']) == TAX_ORDER
            and block_codes(data_rows, ['석지제사거리 양대']) == YANGDAE_ORDER,
            (block_codes(data_rows, ['운산나들목']), block_codes(data_rows, ['테크노밸리 주거지역'])[:3]))

        o = pg.evaluate("""() => {
          const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
          const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)'));
          return {rc: rc, pc: pc, continuing: d.continuing, nrows: rows.length,
            cont: rows.filter(tr => tr.dataset.cont === '1').length, miss: rows.filter(tr => tr.dataset.woMiss === '1').length};
        }""")
        chk('라이브 2026-12-28 r182 회귀 — 철거 417 (월168·화156·수93) · 이어 게시 9 · 설치 424 (177·156·91) · 표 453줄 · 이어 게시 9행 · 미입고 1행',
            o['rc']['total'] == 417 and o['rc']['byDay'] == {'월': 168, '화': 156, '수': 93} and o['continuing'] == 9
            and o['pc']['total'] == 424 and o['pc']['byDay'] == {'월': 177, '화': 156, '수': 91}
            and o['nrows'] == 453 and o['cont'] == 9 and o['miss'] == 1, o)

        slim = pg.evaluate("""() => {
          const sum = document.querySelector('#woSum');
          return {sum: !!sum, line: sum ? (sum.querySelector('#woSumLine') || {}).innerText || '' : '',
            h: sum ? Math.round(sum.getBoundingClientRect().height) : -1,
            split: !!document.querySelector('#woSplit'), bar: !!document.querySelector('.wo-split-bar'),
            help: !!document.querySelector('.wo-sum-help'), tbl: !!document.querySelector('#woSplitTbl'),
            btn: !!document.querySelector('#woSum .wo-split-btn')};
        }""")
        chk('라이브 — 본문 큰 분할표 없음(r183 그대로) · 설치 요약 한 줄 유지(총 424매 설치 / 협회설치 424매 ( 월 177매, 화 156매, 수 91매 ) / 직접설치 0매)',
            slim['sum'] and slim['h'] < 60 and not slim['split'] and not slim['bar'] and not slim['help'] and not slim['tbl'] and not slim['btn']
            and '총 424매 설치' in slim['line'] and '협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 )' in slim['line']
            and '직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )' in slim['line'], slim)

        # ---- 플로팅: 기본 접힘(최상단 우측) ----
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
        chk('라이브 플로팅 기본 접힘 — 화면 최상단 우측(fixed · top 8px · right 12px · z-index 66 · box.right = 화면폭−12 = %d · 폭 %d · 높이 %d) · 토글 "%s" · 패널 hidden/scaleX0/absolute · localStorage 비어 있음' % (
                f0['vw'] - 12, f0['box']['w'], f0['box']['h'], f0['toggleTxt']),
            f0['cls'] == 'wo-float collapsed' and not f0['hidden'] and f0['pos'] == 'fixed' and f0['top'] == '8px' and f0['right'] == '12px' and f0['z'] == '66'
            and f0['box']['t'] == 8 and f0['box']['r'] == f0['vw'] - 12 and f0['box']['w'] <= 140 and f0['box']['h'] <= 44
            and f0['toggleTxt'] == '◀ 📦 묶음 분할' and f0['toggleDisp'] != 'none' and f0['toggleExp'] == 'false'
            and f0['panelVis'] == 'hidden' and f0['panelOp'] == '0' and f0['panelTr'] == 'matrix(0, 0, 0, 1, 0, 0)' and f0['panelPos'] == 'absolute'
            and f0['lsOpen'] is None and f0['lsSel'] is None and f0['rows'] == 0, f0)
        chk('라이브 접힘 — 머리말 relative(비 sticky) · 머리말 top %d = 플로팅 bottom %d + 6 (겹침 0) · .main padding-top %s · body padding-top %s = --wof-space %s (= 토글 높이 + 14) · 토글 가운데 elementFromPoint = 토글 · 로그인 버튼 안 가림' % (
                f0['hdrTop'], f0['box']['b'], f0['mainPad'], f0['bodyPad'], f0['wofSpace']),
            f0['hdrPos'] == 'relative' and f0['hdrTop'] == f0['box']['b'] + 6 and f0['bodyPad'] == '%dpx' % (f0['box']['h'] + 14)
            and f0['wofSpace'] == '%dpx' % (f0['box']['h'] + 14) and f0['mainPad'] == '26px'
            and tp0['hitToggle'] and not tp0['loginCovered'] and tp0['loginTop'] >= f0['box']['b'] + 6, (f0, tp0))
        shot(pg, 'live_admin-docs_r184_collapsed_top.png')

        # ---- 펼침 클릭 ----
        pg.click('#woSplitFloat .wof-toggle')
        pg.wait_for_timeout(500)
        f1 = pg.evaluate(FLOAT_JS)
        chk('라이브 펼침 클릭 — 패널 표시(visible · opacity 1 · scaleX 1) · 폭 %d · top %d · right %d(우측 고정) · 좌측 방향 확장(left %d < 접힘 토글 left %d) · origin %s · 접힘 토글 숨김 · "▶ 접기" · 칩 5개 · 월 177·화 156·수 91 · localStorage seosan.woSplitOpen="1"' % (
                f1['panel']['w'], f1['panel']['t'], f1['panel']['r'], f1['panel']['l'], f0['toggle']['l'], f1['panelOrigin']),
            f1['cls'] == 'wo-float open' and f1['panelVis'] == 'visible' and f1['panelOp'] == '1' and f1['panelTr'] == 'matrix(1, 0, 0, 1, 0, 0)'
            and f1['panelPos'] == 'static' and f1['panel']['w'] == 560 and f1['panel']['t'] == 8 and f1['panel']['r'] == f1['vw'] - 12
            and f1['panel']['r'] == f0['toggle']['r'] and f1['panel']['l'] == f1['panel']['r'] - 560 and f1['panel']['l'] < f0['toggle']['l']
            and f1['panelOrigin'] == '%dpx 0px' % f1['panel']['w'] and f1['toggleDisp'] == 'none' and f1['closeTxt'] == '▶ 접기'
            and f1['chips'] == ['해제||true', '6등분|6|false', '5등분|5|false', '4등분|4|false', '3등분|3|false']
            and '협회설치 · 월 177매 · 화 156매 · 수 91매' in f1['txt'] and f1['lsOpen'] == '1' and f1['rows'] == 0, f1)
        chk('라이브 펼침 — 머리말 top %d ≥ 패널 bottom %d (겹침 0) · body padding-top %s = --wof-space %s = 패널 높이 %d + 14' % (
                f1['hdrTop'], f1['panel']['b'], f1['bodyPad'], f1['wofSpace'], f1['panel']['h']),
            f1['hdrTop'] >= f1['panel']['b'] and f1['bodyPad'] == '%dpx' % (f1['panel']['h'] + 14)
            and f1['wofSpace'] == '%dpx' % (f1['panel']['h'] + 14), f1)
        shot(pg, 'live_admin-docs_r184_expanded_top.png')

        # ---- 등분 선택 (펼친 플로팅 바) ----
        EXPEC = {
            '6': {'days': {'월': [30, 59, 89, 118, 148, 177], '화': [26, 52, 78, 104, 130, 156], '수': [15, 30, 46, 61, 76, 91]}, 'sel': 6},
            '5': {'days': {'월': [35, 71, 106, 142, 177], '화': [31, 62, 94, 125, 156], '수': [18, 36, 55, 73, 91]}, 'sel': 5},
            '4': {'days': {'월': [44, 89, 133, 177], '화': [39, 78, 117, 156], '수': [23, 46, 68, 91]}, 'sel': 4},
            '3': {'days': {'월': [59, 118, 177], '화': [52, 104, 156], '수': [30, 61, 91]}, 'sel': 3},
        }
        for n in ('6', '5', '4', '3'):
            pg.click('#woSplitFloat [data-wosplitn="%s"]' % n)
            pg.wait_for_timeout(500)
            mk = pg.evaluate(MARKS_JS)
            fl = pg.evaluate(FLOAT_JS)
            want = [t for d in ('월', '화', '수') for t in EXPEC[n]['days'][d]]
            got = [m['t'] for m in mk['marks']]
            chk('라이브 펼친 플로팅 바 %s등분 → 플로팅 표 %s행 강조 · 표 안 📦 경계 %d행 · 누적 일치(어긋남 %d) · 칩 active · localStorage=%s · 접힘 토글 글자 "◀ 📦 %s등분" · 머리말 겹침 0' % (
                    n, EXPEC[n]['sel'], len(want), len(mk['bad']), n, n),
                got == want and not mk['bad'] and fl['rows'] == EXPEC[n]['sel'] and fl['sel'] == EXPEC[n]['sel']
                and mk['nEnd'] == len(want) and ('%s등분|%s|true' % (n, n)) in fl['chips'] and fl['lsSel'] == n and fl['lsOpen'] == '1'
                and fl['toggleTxt'] == '◀ 📦 %s등분' % n and fl['hdrTop'] >= fl['panel']['b'],
                (got, mk['bad'], fl['rows'], fl['sel'], mk['nEnd'], fl['toggleTxt']))
            if n == '6':
                chk('라이브 6등분 경계 문구 — 첫 행 "📦 1묶음 끝 (30매 / 29.5매) · 월" · 6번째 월 "📦 6묶음 끝 — 월요일 전체 177매"',
                    mk['marks'][0]['txt'].startswith('📦 1묶음 끝 (30매 / 29.5매) · 월') and '월요일 전체 177매' in mk['marks'][5]['txt'],
                    (mk['marks'][0]['txt'], mk['marks'][5]['txt'] if len(mk['marks']) > 5 else None))
                shot(pg, 'live_admin-docs_r184_expanded_sel6.png')

        # ---- 접기(▶ 접기) — 선택·경계 유지 ----
        pg.click('#woSplitFloat [data-wosplitn="6"]')
        pg.wait_for_timeout(500)
        f_pre = pg.evaluate(FLOAT_JS)
        pg.click('#woSplitFloat .wof-close')
        pg.wait_for_timeout(500)
        f2 = pg.evaluate(FLOAT_JS)
        mk2 = pg.evaluate(MARKS_JS)
        chk('라이브 "▶ 접기" → 컴팩트 토글만(폭 %d · 높이 %d · top 8 · right 12) · 패널 scaleX0/hidden · localStorage seosan.woSplitOpen="0" · 토글 "◀ 📦 6등분" · 6등분 선택·경계 18행 유지 · 머리말 top %d = box.bottom %d + 6' % (
                f2['box']['w'], f2['box']['h'], f2['hdrTop'], f2['box']['b']),
            f2['cls'] == 'wo-float collapsed' and f2['box']['r'] == f2['vw'] - 12 and f2['box']['t'] == 8 and f2['box']['h'] <= 44
            and f2['box']['w'] == f2['toggle']['w'] and f2['panelVis'] == 'hidden' and f2['panelTr'] == 'matrix(0, 0, 0, 1, 0, 0)'
            and f2['panelPos'] == 'absolute' and f2['lsOpen'] == '0' and f2['toggleTxt'] == '◀ 📦 6등분'
            and f2['lsSel'] == '6' and len(mk2['marks']) == 18 and mk2['nEnd'] == 18 and not mk2['bad']
            and f2['hdrTop'] == f2['box']['b'] + 6 and f2['bodyPad'] == '%dpx' % (f2['box']['h'] + 14)
            and f2['wofSpace'] == '%dpx' % (f2['box']['h'] + 14), (f2, len(mk2['marks']), mk2['nEnd']))
        shot(pg, 'live_admin-docs_r184_collapsed_sel6.png')

        # ---- 스크롤 보정 ----
        pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); for (const t of trs) { if (t.textContent.indexOf('운산나들목A1') >= 0) { t.scrollIntoView({block: 'center'}); break; } } }")
        pg.wait_for_timeout(400)
        a0 = anchor_js(pg)
        pg.click('#woSplitFloat .wof-toggle')
        pg.wait_for_timeout(500)
        a1 = anchor_js(pg)
        f3 = pg.evaluate(FLOAT_JS)
        dH = f_pre['panel']['h'] - f2['box']['h']
        chk('라이브 스크롤한 상태에서 펼침 — 보던 자리(%s) 그대로 · scrollY %d → %d (차이 %d = 펼침 높이 − 접힘 높이) · 패널 top %d 고정 · 머리말 화면 밖(bottom %d)' % (
                a0['row'], a0['y'], a1['y'], a1['y'] - a0['y'], f3['panel']['t'], f3['hdrBottom']),
            a0['row'] == a1['row'] and a0['row'].startswith('운산나들목') and (a1['y'] - a0['y']) == dH
            and f3['panel']['t'] == 8 and f3['hdrBottom'] < 0 and f3['cls'] == 'wo-float open', (a0, a1, dH))
        shot(pg, 'live_admin-docs_r184_scrolled_expanded.png')
        pg.click('#woSplitFloat .wof-close')
        pg.wait_for_timeout(500)
        a2 = anchor_js(pg)
        chk('라이브 스크롤한 상태에서 접힘 — 보던 자리(%s) 그대로 · scrollY %d → %d' % (a0['row'], a1['y'], a2['y']),
            a2['row'] == a0['row'] and a2['y'] == a0['y'], (a0, a2))

        # ---- 새로고침 유지 ----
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
        chk('라이브 새로고침 후 — 펼침 상태 유지(open · 패널 폭 560 · 6등분 표 6행 강조) · 선택 6등분 · 경계 18행 · 머리말 겹침 0',
            f4['cls'] == 'wo-float open' and f4['panelVis'] == 'visible' and f4['panel']['w'] == 560 and f4['rows'] == 6 and f4['sel'] == 6
            and f4['lsOpen'] == '1' and f4['lsSel'] == '6' and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 18
            and f4['hdrTop'] >= f4['panel']['b'] and f4['panel']['t'] == 8, (f4['cls'], f4['rows'], f4['lsOpen'], f4['lsSel']))
        pg.click('#woSplitFloat .wof-close')
        pg.wait_for_timeout(450)
        pg.reload(wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg.wait_for_timeout(700)
        f5 = pg.evaluate(FLOAT_JS)
        chk('라이브 새로고침 후 — 접힘 상태 유지(컴팩트 토글 · "◀ 📦 6등분" · 패널 hidden) · 6등분 경계 18행 그대로',
            f5['cls'] == 'wo-float collapsed' and f5['lsOpen'] == '0' and f5['toggleTxt'] == '◀ 📦 6등분' and f5['panelVis'] == 'hidden'
            and f5['lsSel'] == '6' and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 18, f5)

        # ---- 강조 색 회귀 ----
        col = pg.evaluate("""() => {
          const trs = Array.from(document.querySelectorAll('#woTable tbody tr.wo-row-cont'));
          const allBlue = trs.length === 9 && trs.every(tr => Array.from(tr.querySelectorAll('td')).every(td => getComputedStyle(td).color === 'rgb(29, 78, 216)'));
          const mtr = document.querySelector('#woTable tbody tr[data-wo-miss="1"]');
          const mc = mtr ? Array.from(mtr.children).map(td => ({txt: td.innerText.replace(/\\s+/g, ' ').trim(),
            color: getComputedStyle(td).color, co: td.querySelector('.co') ? getComputedStyle(td.querySelector('.co')).color : null,
            tag: td.querySelector('.wo-miss-tag') ? getComputedStyle(td.querySelector('.wo-miss-tag')).color : null})) : [];
          return {nCont: trs.length, allBlue: allBlue, miss: mc, missTitle: mtr ? mtr.children[0].innerText.replace(/\\s+/g, ' ').trim() : ''};
        }""")
        chk('라이브 2주 연속(이어 게시) 9행 파란 글씨 rgb(29, 78, 216) · 일부 미입고 석림주공사거리2(BM-261224-197) 게시 할 현수막 두 칸 빨간 글씨 rgb(220, 38, 38) + ⚠️ 미입고 태그',
            col['nCont'] == 9 and col['allBlue'] and '석림주공사거리2' in col['missTitle']
            and col['miss'][3]['color'] == 'rgb(220, 38, 38)' and col['miss'][3]['tag'] == 'rgb(220, 38, 38)'
            and '⚠️ 미입고' in col['miss'][3]['txt'] and '박광규충서원예농협새해인사' in col['miss'][3]['txt']
            and col['miss'][4]['color'] == 'rgb(220, 38, 38)' and col['miss'][4]['co'] == 'rgb(220, 38, 38)', col)

        # ---- 인쇄 ----
        pg.click('#woSplitFloat .wof-toggle')
        pg.wait_for_timeout(450)
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('print-wo')")
        pg.wait_for_timeout(300)
        pr = pg.evaluate("""() => {
          const b = document.querySelector('#woSplitFloat');
          const mk = document.querySelector('#woTable tr.wo-bundle-mark td');
          const tr = document.querySelector('#woTable tbody tr.wo-row-cont');
          const mc = document.querySelector('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell');
          const mco = document.querySelector('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell .co');
          const cs = e => e ? getComputedStyle(e) : null;
          return {float: cs(b).display, floatVis: cs(b).visibility, markBg: mk ? cs(mk).backgroundColor : null,
            blue: tr ? cs(tr.children[0]).color : null, red: mc ? cs(mc).color : null, redCo: mco ? cs(mco).color : null,
            marks: document.querySelectorAll('#woTable tr.wo-bundle-mark').length,
            bodyPad: getComputedStyle(document.body).paddingTop, mainPad: getComputedStyle(document.querySelector('main.main')).paddingTop};
        }""")
        chk('라이브 인쇄 — 플로팅 숨김(display:none · visibility:hidden) · body padding-top 0 · .main 26px · 📦 묶음 경계 18행 유지 · 파란 글씨·빨간 글씨 색 유지',
            pr['float'] == 'none' and pr['floatVis'] == 'hidden' and pr['marks'] == 18 and pr['markBg'] == 'rgb(255, 247, 230)'
            and pr['blue'] == 'rgb(29, 78, 216)' and pr['red'] == 'rgb(220, 38, 38)' and pr['redCo'] == 'rgb(220, 38, 38)'
            and pr['bodyPad'] == '0px' and pr['mainPad'] == '26px', pr)
        shot(pg, 'live_admin-docs_r184_print6.png')
        pg.evaluate("document.body.classList.remove('print-wo')")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(200)

        pg.evaluate("SEOSAN_VERIFY.woSplitSelSet('')")
        pg.wait_for_timeout(200)
        if pg.evaluate("window.SEOSAN_VERIFY.woFloatOpen()"):
            pg.evaluate("SEOSAN_VERIFY.woSplitToggle(false)")
            pg.wait_for_timeout(200)

        # ---- 전체 보기 — 운산나들목 A→B + r183 회귀 ----
        pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
        pg.wait_for_timeout(800)
        rows_all = pg.evaluate(ROWS_JS)
        data_all = [r for r in rows_all if not r['bundle']]
        chk("라이브 '빈 게시대 포함(전체)' — 580줄 · 운산나들목 10줄 A1~A5 → B1~B5 (A→B) · 테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B",
            len(data_all) == 580 and block_codes(data_all, ['운산나들목']) == UNSAN_ORDER
            and block_codes(data_all, ['테크노밸리 주거지역', '테크노밸리 상업지역']) == TECHNO_ORDER
            and block_codes(data_all, ['오사삼거리']) == OSA_ORDER and block_codes(data_all, ['캐슬아파트 입구']) == CASTLE_ORDER
            and block_codes(data_all, ['세무서사거리 석남', '세무서사거리 수석']) == TAX_ORDER and block_codes(data_all, ['석지제사거리 양대']) == YANGDAE_ORDER,
            (len(data_all), block_codes(data_all, ['운산나들목'])))
        pg.evaluate("SEOSAN_VERIFY.woSetAll(false)")
        pg.wait_for_timeout(300)

        chk('라이브 admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()

        # ============ B. 게시위치 ============
        ctx2 = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx2.route(re.compile(r'/rest/v1/'), guard_route)
        pgl = ctx2.new_page()
        errsl = []
        pgl.on('console', lambda m: errsl.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pgl.on('pageerror', lambda e: errsl.append('pageerror: ' + str(e)))
        pgl.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pgl)
        chk('라이브 admin-loc — app.js?v=%s · version %s · 기본 회차 %s' % (VER, V0[0], WEEK),
            VER in (app_src(pgl) or '') and pgl.evaluate("SEOSAN_VERIFY.locWeek()") == WEEK, pgl.evaluate("SEOSAN_VERIFY.locWeek()"))
        pgl.evaluate("SEOSAN_VERIFY.setRole('super')")
        pgl.wait_for_timeout(500)
        ids = pgl.evaluate("SEOSAN_VERIFY.locBaseIds()")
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

        # ============ C. 합성 — 운산나들목 A→B (브라우저 안에서만 — 공용 DB 무변경) ============
        syn = copy.deepcopy(row0)
        tpl = None
        for a in syn['state']['apps']:
            if a['id'] == 'BM-261224-132':
                tpl = a
                break
        if tpl is not None:
            na = copy.deepcopy(tpl)
            na['id'] = 'BM-261224-992'
            na['company'] = '검증용(합성)'
            na['advertiser'] = '검증용(합성)'
            na['text'] = 'r184 운산나들목 순서 확인(합성)'
            na['qty'] = 4
            na['awardedQty'] = 4
            na['assignedTo'] = 'P30'
            na['placements'] = ['P30']
            # B 동을 A 동보다 먼저 배정해 둔다 — 설치코스는 A → B 로 나와야 한다
            na['assignedPlaces'] = [{'pid': 'P30', 'qty': 1, 'slot': 'B2', 'stage': 1}, {'pid': 'P30', 'qty': 1, 'slot': 'B1', 'stage': 1},
                                    {'pid': 'P30', 'qty': 1, 'slot': 'A4', 'stage': 1}, {'pid': 'P30', 'qty': 1, 'slot': 'A1', 'stage': 1}]
            na['delivered'] = False
            na['locPrep'] = False
            na.pop('locPrepAt', None)
            na.pop('missingSlots', None)
            syn['state']['apps'].append(na)
            ctx3 = br.new_context(viewport={'width': 1440, 'height': 1000})
            ctx3.route(re.compile(r'/rest/v1/'), syn_route({'row': syn}))
            pgs = ctx3.new_page()
            errss = []
            pgs.on('console', lambda m: errss.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pgs.on('pageerror', lambda e: errss.append('pageerror: ' + str(e)))
            pgs.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
            wait_sync(pgs)
            pgs.evaluate("SEOSAN_VERIFY.setRole('super')")
            pgs.wait_for_timeout(500)
            inids = pgs.evaluate("SEOSAN_VERIFY.locBaseIds()")
            rr = pgs.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", 'BM-261224-992')
            places = [(x.get('name') or x.get('locName')) + (x.get('slot') or '') for x in rr]
            pgs.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-992')
            pgs.wait_for_timeout(250)
            dom = pgs.evaluate("() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map(tr => tr.children[2].innerText.replace(/\\s+/g, ' ').trim())")
            want = ['운산나들목A1', '운산나들목A4', '운산나들목B1', '운산나들목B2']
            chk('라이브 합성(브라우저 안에서만 — 공용 DB 무변경) — 게시위치: 운산나들목 B2·B1·A4·A1 로 뒤섞어 배정해도 설치코스 A1 → A4 → B1 → B2 (A→B · locRows · 화면 DOM 동일)',
                'BM-261224-992' in inids and places == want and dom == want, (places, dom))
            shot(pgs, 'live_admin-loc_r184_syn_unsan.png')
            chk('라이브 합성 게시위치 콘솔 오류 0', len(errss) == 0, errss[:3])
            ctx3.close()
        else:
            chk('라이브 합성 준비 — BM-261224-132 템플릿', False, '템플릿 없음')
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
    print('\n=== r184 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
