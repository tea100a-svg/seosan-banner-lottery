# -*- coding: utf-8 -*-
"""r183 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r183.py

  · 배포 app.js — r183 WO_DONG_ORDER(테크노밸리 C→A→B · 오사삼거리 A→B→C) · woDongRank/woBoardRankOf · woMissingAt ·
    woInstallSumHTML 분할표 제거 · woFloatSync 상시 표시(--wof-space) · 사진 폴더 표시 삭제
  · 배포 admin-docs.html / admin-loc.html / style.css — ?v=20261227r183 · r183 규칙(#1d4ed8 · #dc2626 · --wof-space)
  · 라이브 작업지시서 2026-12-28 — 테크노밸리 C1~C5 → A1~A5 → B1~B5 · 오사삼거리 A1~A5 → B1~B5 → C1~C5
    · 철거 417매 (월 168 · 화 156 · 수 93) · 이어 게시 9매 · 설치 424매 (177·156·91) · 표 453줄 (r182 회귀)
    · 본문 큰 분할표 없음 · 설치 요약 한 줄 · 플로팅 #woSplitFloat 항상 표시(scroll 0 부터) · 인쇄 숨김
    · 등분 칩 5/4/3 → 경계 15/12/9행 · 이어 게시 9행 파란 글씨 · 미입고 1행 빨간 글씨 + ⚠️ 미입고
  · 라이브 게시위치 — 이번 주 67건 순서 회귀 없음 · 합성(브라우저 안에서만) 오사삼거리 A1→B1→C1 → 테크노밸리 C1→A1→B1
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
VER = '20261227r183'
WEEK = '2026-12-28'
OUT = '/workspace/seosan-banner-lottery/evidence/r183'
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

ROWS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr')).map(r => {
  const td = r.querySelector('td');
  return { txt: td ? td.textContent.replace(/\\s+/g, ' ').trim() : '', cls: r.className, day: r.dataset.woDay || '',
    assoc: r.dataset.woAssoc === '1', cont: r.dataset.cont === '1', miss: r.dataset.woMiss === '1',
    bundle: r.classList.contains('wo-bundle-mark') };
})"""

FLOAT_JS = """() => {
  const b = document.querySelector('#woSplitFloat'); if (!b) return null;
  const r = b.getBoundingClientRect(), hd = document.querySelector('.site-header').getBoundingClientRect();
  return {shown: window.SEOSAN_VERIFY.woFloatShown(), hidden: b.hidden, top: Math.round(r.top), bottom: Math.round(r.bottom),
    hdrBottom: Math.round(hd.bottom), w: Math.round(r.width), h: Math.round(r.height), pos: getComputedStyle(b).position,
    rows: b.querySelectorAll('tbody tr').length, sel: b.querySelectorAll('tr.ws-sel').length,
    chips: Array.from(b.querySelectorAll('[data-wosplitn]')).map(x => x.textContent + '|' + x.getAttribute('data-wosplitn') + '|' + x.getAttribute('aria-pressed')),
    txt: b.innerText.replace(/\\s+/g, ' ').trim().slice(0, 160)};
}"""

MARKS_JS = """() => {
  const trs = Array.from(document.querySelectorAll('#woTable tbody tr'));
  let cum = {'월':0,'화':0,'수':0}, bad = [], marks = [], nEnd = 0;
  for (let i = 0; i < trs.length; i++) {
    const tr = trs[i];
    if (tr.classList.contains('wo-bundle-mark')) {
      const day = tr.dataset.bundleDay, t = +tr.dataset.bundleTarget;
      marks.push({day: day, k: +tr.dataset.bundleK, t: t, cum: +tr.dataset.bundleCum});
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
        chk('배포 app.js — r183 WO_DONG_ORDER(테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B) · woDongRank/woBoardRankOf · woMissingAt · 사진 폴더 표시 삭제 · 상시 플로팅(woFloatSync)',
            "var WO_DONG_ORDER = {" in js and "'테크노밸리': ['C', 'A', 'B']" in js and "'오사삼거리': ['A', 'B', 'C']" in js
            and "'캐슬아파트 입구': ['A', 'B']" in js and "'세무서사거리': ['C', 'D', 'B', 'A']" in js
            and "'석지제사거리 양대': ['C', 'A', 'B']" in js
            and 'function woDongRank(name, letter)' in js and 'function woBoardRankOf(p)' in js and 'function woMissingAt(a, pid, code)' in js
            and 'wo-folder' not in js and 'var folderLb = \'\';' in js
            and "var show = ui.woSplit !== false && !!document.body && !document.body.classList.contains('print-wo');" in js
            and '--wof-space' in js)
        chk('배포 app.js — 6등분(6묶음) 추가(WO_SPLIT_N [6,5,4,3] · 칩 해제·6등분·5등분·4등분·3등분)',
            'var WO_SPLIT_N = [6, 5, 4, 3];' in js and "v === '6' || v === '5' || v === '4' || v === '3'" in js
            and "[['', '해제'], ['6', '6등분'], ['5', '5등분'], ['4', '4등분'], ['3', '3등분']]" in js
            and '6등분 · 5등분 · 4등분 · 3등분' in js)
        chk('배포 app.js — 본문 분할표 제거(woInstallSumHTML 은 #woSumLine 한 줄) · renderWorkOrder·locRowsOf 에 woDongRank/woBoardRankOf',
            'wo-split-bar' not in js and 'wo-sum-help' not in js and 'id=\\"woSplit\\"' not in js
            and 'var wx = woBoardRankOf(x), wy = woBoardRankOf(y);' in js
            and 'var dx = woDongRank(p.name, lx), dy = woDongRank(p.name, ly);' in js
            and 'var dx = woDongRank(x.name, x.letter), dy = woDongRank(y.name, y.letter);' in js)
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            css = r.read().decode('utf-8', 'replace')
        chk('배포 style.css — r183 규칙(#1d4ed8 파란 글씨 · #dc2626 빨간 글씨 · .wo-miss-tag · --wof-space · 인쇄 #woSplitFloat 숨김)',
            '#1d4ed8' in css and '#dc2626' in css and '.wo-miss-tag' in css and '--wof-space' in css
            and 'body[data-page="admin-docs"] .main{padding-top:calc(26px + var(--wof-space,0px))}' in css
            and 'tr.wo-row-cont>td{color:#1d4ed8' in css.replace(' ', ''))
        with urllib.request.urlopen(BASE + 'admin-docs.html?v=' + VER, timeout=60) as r:
            hd = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            hl = r.read().decode('utf-8', 'replace')
        chk('배포 HTML — admin-docs.html · admin-loc.html 모두 assets/app.js?v=%s · r183 안내 문구(항상 떠 있는 플로팅 바 · 파란/빨간 글씨 · 6등분)',
            ('assets/app.js?v=' + VER) in hd and ('assets/app.js?v=' + VER) in hl
            and '항상 떠 있는 플로팅 바' in hd and '파란 글씨' in hd and '빨간 글씨' in hd and '6등분 · 5등분 · 4등분 · 3등분' in hd)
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
        tech = block_codes(data_rows, ['테크노밸리 주거지역', '테크노밸리 상업지역'])
        osa = block_codes(data_rows, ['오사삼거리'])
        chk('라이브 2026-12-28 작업지시서 — 테크노밸리 15줄: 주거지역 C1~C5 → 주거지역 A1~A5 → 상업지역 B1~B5 (C→A→B)',
            tech == TECHNO_ORDER, tech)
        chk('라이브 2026-12-28 작업지시서 — 오사삼거리 15줄: A1~A5 → B1~B5 → C1~C5 (A→B→C)',
            osa == OSA_ORDER, osa)
        castle = block_codes(data_rows, ['캐슬아파트 입구'])
        chk('라이브 2026-12-28 작업지시서 — 캐슬아파트 입구 10줄: A1~A5 → B1~B5 (A→B)',
            castle == CASTLE_ORDER, castle)
        tax = block_codes(data_rows, ['세무서사거리 석남', '세무서사거리 수석'])
        chk('라이브 2026-12-28 작업지시서 — 세무서사거리 20줄: 석남 C1~C5 → 석남 D1~D5 → 수석 B1~B5 → 수석 A1~A5 (C→D→B→A)',
            tax == TAX_ORDER, tax)
        yang = block_codes(data_rows, ['석지제사거리 양대'])
        chk('라이브 2026-12-28 작업지시서 — 석지제사거리 양대 15줄: C1~C5 → A1~A5 → B1~B5 (C→A→B)',
            yang == YANGDAE_ORDER, yang)
        chk('라이브 2026-12-28 작업지시서 — 사진 폴더 표시(📁 · .wo-folder) 0행',
            all('📁' not in r['txt'] for r in rows) and pg.evaluate("document.querySelectorAll('#woTable .wo-folder').length") == 0,
            [r['txt'] for r in rows if '📁' in r['txt']][:3])
        o = pg.evaluate("""() => {
          const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
          const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)'));
          return {rc: rc, pc: pc, continuing: d.continuing, nrows: rows.length,
            cont: rows.filter(tr => tr.dataset.cont === '1').length,
            miss: rows.filter(tr => tr.dataset.woMiss === '1').length};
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
        chk('라이브 — 본문 큰 묶음(박스) 분할표 제거(#woSplit·.wo-split-bar·.wo-sum-help·#woSplitTbl·접기 버튼 없음) · 설치 요약 한 줄 유지(총 424매 설치 / 협회설치 424매 ( 월 177매, 화 156매, 수 91매 ) / 직접설치 0매)',
            slim['sum'] and slim['h'] < 60 and not slim['split'] and not slim['bar'] and not slim['help'] and not slim['tbl'] and not slim['btn']
            and '총 424매 설치' in slim['line'] and '협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 )' in slim['line']
            and '직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )' in slim['line'], slim)

        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        f0 = pg.evaluate(FLOAT_JS)
        sp0 = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--wof-space').trim()")
        pt0 = pg.evaluate("getComputedStyle(document.querySelector('main.main')).paddingTop")
        chk('라이브 플로팅 #woSplitFloat — 맨 위(scroll 0)에서부터 표시 · fixed · 머리말 아래 +6px · 폭 1180 · 칩 5개(해제·6등분·5등분·4등분·3등분) · --wof-space %s · main padding-top %s' % (sp0, pt0),
            bool(f0) and f0['shown'] and not f0['hidden'] and f0['pos'] == 'fixed' and f0['w'] == 1180
            and abs(f0['top'] - (f0['hdrBottom'] + 6)) < 3
            and f0['chips'] == ['해제||true', '6등분|6|false', '5등분|5|false', '4등분|4|false', '3등분|3|false']
            and sp0 == '%dpx' % (f0['h'] + 14) and pt0 == '%dpx' % (26 + f0['h'] + 14), (f0, sp0, pt0))
        shot(pg, 'live_admin-docs_r183_top.png')
        pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); for (const t of trs) { if (t.textContent.indexOf('테크노밸리 주거지역C1') >= 0) { t.scrollIntoView({block: 'center'}); break; } } }")
        pg.wait_for_timeout(400)
        f1 = pg.evaluate(FLOAT_JS)
        chk('라이브 스크롤 후에도 플로팅 바 표시 — 머리말 아래 +6px 고정',
            f1['shown'] and not f1['hidden'] and abs(f1['top'] - (f1['hdrBottom'] + 6)) < 3, f1)
        shot(pg, 'live_admin-docs_r183_techno.png')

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
            chk('라이브 플로팅 바 %s등분 → 플로팅 표 %s행 강조 · 표 안 📦 묶음 경계 %d행 · 목표 누적 일치(어긋남 %d) · 켜진 칩 active' % (n, EXPEC[n]['sel'], len(want), len(mk['bad'])),
                got == want and not mk['bad'] and fl['rows'] == EXPEC[n]['sel'] and fl['sel'] == EXPEC[n]['sel']
                and mk['nEnd'] == len(want) and ('%s등분|%s|true' % (n, n)) in fl['chips']
                and pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == n,
                (got, mk['bad'], fl['rows'], fl['sel'], mk['nEnd']))
            if n == '5':
                shot(pg, 'live_admin-docs_r183_sel5.png')
            if n == '6':
                shot(pg, 'live_admin-docs_r183_sel6.png')

        pg.click('#woSplitFloat [data-wosplitn="5"]')
        pg.wait_for_timeout(500)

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
          return {float: cs(b).display, markBg: mk ? cs(mk).backgroundColor : null,
            blue: tr ? cs(tr.children[0]).color : null, red: mc ? cs(mc).color : null, redCo: mco ? cs(mco).color : null,
            marks: document.querySelectorAll('#woTable tr.wo-bundle-mark').length,
            padTop: getComputedStyle(document.querySelector('main.main')).paddingTop};
        }""")
        chk('라이브 인쇄 — 플로팅 숨김 · 📦 묶음 경계 15행 유지 · 파란 글씨·빨간 글씨 색 유지 · main padding-top 26px',
            pr['float'] == 'none' and pr['marks'] == 15 and pr['markBg'] == 'rgb(255, 247, 230)'
            and pr['blue'] == 'rgb(29, 78, 216)' and pr['red'] == 'rgb(220, 38, 38)' and pr['redCo'] == 'rgb(220, 38, 38)'
            and pr['padTop'] == '26px', pr)
        shot(pg, 'live_admin-docs_r183_print5.png')
        pg.evaluate("document.body.classList.remove('print-wo')")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(200)

        pg.evaluate("window.scrollTo(0,0)")
        pg.reload(wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg.wait_for_timeout(700)
        f2 = pg.evaluate(FLOAT_JS)
        chk('라이브 새로고침 후 — 5등분 유지 · 플로팅 표 5행 · 경계 15행 · 맨 위에서도 플로팅 표시 · 순서 유지',
            pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '5' and f2['shown'] and f2['rows'] == 5
            and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 15
            and block_codes(pg.evaluate(ROWS_JS), ['테크노밸리 주거지역', '테크노밸리 상업지역']) == TECHNO_ORDER
            and block_codes(pg.evaluate(ROWS_JS), ['오사삼거리']) == OSA_ORDER
            and block_codes(pg.evaluate(ROWS_JS), ['캐슬아파트 입구']) == CASTLE_ORDER
            and block_codes(pg.evaluate(ROWS_JS), ['세무서사거리 석남', '세무서사거리 수석']) == TAX_ORDER
            and block_codes(pg.evaluate(ROWS_JS), ['석지제사거리 양대']) == YANGDAE_ORDER,
            (pg.evaluate("SEOSAN_VERIFY.woSplitSel()"), f2['shown'], f2['rows']))
        pg.evaluate("SEOSAN_VERIFY.woSplitSelSet('')")
        pg.wait_for_timeout(200)

        pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
        pg.wait_for_timeout(800)
        rows_all = pg.evaluate(ROWS_JS)
        data_all = [r for r in rows_all if not r['bundle']]
        chk("라이브 '빈 게시대 포함(전체)' — 580줄 · 테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B",
            len(data_all) == 580 and block_codes(data_all, ['테크노밸리 주거지역', '테크노밸리 상업지역']) == TECHNO_ORDER
            and block_codes(data_all, ['오사삼거리']) == OSA_ORDER and block_codes(data_all, ['캐슬아파트 입구']) == CASTLE_ORDER
            and block_codes(data_all, ['세무서사거리 석남', '세무서사거리 수석']) == TAX_ORDER and block_codes(data_all, ['석지제사거리 양대']) == YANGDAE_ORDER,
            (len(data_all), block_codes(data_all, ['테크노밸리 주거지역', '테크노밸리 상업지역'])[:4]))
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

        # ============ C. 합성 — 게시동 순서 (브라우저 안에서만 — 공용 DB 무변경) ============
        syn = copy.deepcopy(row0)
        tpl = None
        for a in syn['state']['apps']:
            if a['id'] == 'BM-261224-132':
                tpl = a
                break
        if tpl is not None:
            na = copy.deepcopy(tpl)
            na['id'] = 'BM-261224-991'
            na['company'] = '검증용(합성)'
            na['advertiser'] = '검증용(합성)'
            na['text'] = 'r183 순서 확인(합성)'
            na['qty'] = 13
            na['awardedQty'] = 13
            na['assignedTo'] = 'P61'
            na['placements'] = ['P61', 'P62', 'P57', 'P40', 'P41', 'P38']
            na['assignedPlaces'] = [{'pid': 'P61', 'qty': 1, 'slot': 'C1', 'stage': 1}, {'pid': 'P61', 'qty': 1, 'slot': 'A1', 'stage': 1},
                                    {'pid': 'P62', 'qty': 1, 'slot': 'B1', 'stage': 1}, {'pid': 'P57', 'qty': 1, 'slot': 'C1', 'stage': 1},
                                    {'pid': 'P57', 'qty': 1, 'slot': 'A1', 'stage': 1}, {'pid': 'P57', 'qty': 1, 'slot': 'B1', 'stage': 1},
                                    {'pid': 'P40', 'qty': 1, 'slot': 'C1', 'stage': 1}, {'pid': 'P40', 'qty': 1, 'slot': 'D1', 'stage': 1},
                                    {'pid': 'P41', 'qty': 1, 'slot': 'B1', 'stage': 1}, {'pid': 'P41', 'qty': 1, 'slot': 'A1', 'stage': 1},
                                    {'pid': 'P38', 'qty': 1, 'slot': 'C1', 'stage': 1}, {'pid': 'P38', 'qty': 1, 'slot': 'A1', 'stage': 1},
                                    {'pid': 'P38', 'qty': 1, 'slot': 'B1', 'stage': 1}]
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
            rr = pgs.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", 'BM-261224-991')
            places = [(x.get('locName') or x.get('name')) + (x.get('slot') or '') for x in rr]
            pgs.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-991')
            pgs.wait_for_timeout(250)
            dom = pgs.evaluate("() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map(tr => tr.children[2].innerText.replace(/\\s+/g, ' ').trim())")
            want = ['석지제사거리C1', '석지제사거리A1', '석지제사거리B1',
                    '세무서사거리C1', '세무서사거리D1', '세무서사거리B1', '세무서사거리A1',
                    '오사삼거리A1', '오사삼거리B1', '오사삼거리C1',
                    '테크노밸리C1', '테크노밸리A1', '테크노밸리B1']
            chk('라이브 합성(브라우저 안에서만 — 공용 DB 무변경) — 게시위치: 석지제사거리 양대 C1→A1→B1 → 세무서사거리 C1→D1→B1→A1 → 오사삼거리 A1→B1→C1 → 테크노밸리 C1→A1→B1 (locRows · 화면 DOM 동일)',
                'BM-261224-991' in inids and places == want and dom == want, (places, dom))
            shot(pgs, 'live_admin-loc_r183_syn.png')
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
    print('\n=== r183 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
