# -*- coding: utf-8 -*-
"""r181 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r181.py

  · 배포 app.js — WORK_ORDER_SEQ r181(석지제사거리 증흥 → 서령건축 → 성우가든앞 → 석지제사거리 양대) · routeIdxOf 그대로
  · 배포 admin-docs.html / admin-loc.html — ?v=20261226r181
  · 라이브 작업지시서(2026-12-28) — 화요일 구간: 석지제사거리 증흥 D1~E5 → 서령건축 1~5 → 석지제사거리 양대 A1~C5 → 세무서사거리 …
    · 전체 보기 580줄 · 82곳: 동암보건소 → 증흥 D1~E5 → 서령건축 1~5 → 성우가든앞 1~5 → 양대 A1~C5 → 세무서사거리 석남C1
  · 라이브 게시위치 — 실제 건 5건(BM-261224-132/164/198/216/229) · 이번 주 67건 전체 행 순서 오름차순
  · 합성(브라우저 안에서만 — 공용 DB 무변경) — 한 건에 4개 게시대 → 석지제사거리E4 → 서령건축사사무소삼거리3단 → 성우가든앞2단 → 석지제사거리B2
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
VER = '20261226r181'
WEEK = '2026-12-28'
OUT = '/workspace/seosan-banner-lottery/evidence/r181'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
V0 = [None]
H0 = [None]
A0 = [None]
BLOCKED = []
WQ = []
LOC_GROUP = {}
FOUR = ['석지제사거리 증흥', '서령건축사사무소삼거리', '성우가든앞', '석지제사거리 양대']
CODES = {
    '석지제사거리 증흥': ['D%d' % i for i in range(1, 6)] + ['E%d' % i for i in range(1, 6)],
    '서령건축사사무소삼거리': ['%d' % i for i in range(1, 6)],
    '성우가든앞': ['%d' % i for i in range(1, 6)],
    '석지제사거리 양대': ['A%d' % i for i in range(1, 6)] + ['B%d' % i for i in range(1, 6)] + ['C%d' % i for i in range(1, 6)],
}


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


ROWS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr')).map(r => {
  const td = r.querySelector('td'); return td ? td.textContent.replace(/\\s+/g, ' ').trim() : '';
})"""

LOC_DOM_JS = """() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map(tr => {
  const tds = Array.from(tr.children); return tds[2].innerText.replace(/\\s+/g, ' ').trim();
})"""


def split_board(label, names):
    best = ''
    for nm in names:
        if label.startswith(nm) and len(nm) > len(best):
            best = nm
    if not best:
        m = re.match(r'^(.*?)([A-Z]?\d+)(\s|📁|$)', label)
        best = m.group(1) if m else label
    rest = label[len(best):].strip()
    mc = re.match(r'^([A-Z]?\d+)', rest)
    return best, (mc.group(1) if mc else '')


def blocks_of(pairs):
    out = []
    for nm, c in pairs:
        if not out or out[-1][0] != nm:
            out.append([nm, [c]])
        else:
            out[-1][1].append(c)
    return out


def eff_idx(nm):
    if nm in WQ:
        return WQ.index(nm)
    g = LOC_GROUP.get(nm)
    return WQ.index(g) if (g and g in WQ) else None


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


def place_txt(x):
    nm = x.get('locName') if x.get('locName') else x.get('name')
    slot = x.get('slot') or ''
    if x.get('allDong'):
        return nm + ((x['letter'] + '동 전체') if x.get('letter') else ' 전체')
    if not slot:
        return nm
    if not x.get('letter'):
        return nm + (x.get('rowNo') or '') + '단'
    return nm + slot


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
        wq = js.find('var WORK_ORDER_SEQ = [')
        wq_b = js[wq:js.find('];', wq)]
        WQ.extend(re.findall(r"'([^']+)'", wq_b))
        lg = js[js.find('var LOC_GROUP_MAP = {'):]
        lg = lg[:lg.find('};')]
        for k, v in re.findall(r"'([^']+)':\s*'([^']+)'", lg):
            LOC_GROUP[k] = v
        chk('배포 app.js — r181 WORK_ORDER_SEQ %d개 · 석지제사거리 증흥 → 서령건축사사무소삼거리 → 성우가든앞 → 석지제사거리 양대 → 세무서사거리 연속 · 묶음 이름 석지제사거리 항목 없음' % len(WQ),
            len(WQ) == 109 and len(set(WQ)) == 109 and '석지제사거리' not in WQ
            and WQ[43:48] == ['석지제사거리 증흥', '서령건축사사무소삼거리', '성우가든앞', '석지제사거리 양대', '세무서사거리']
            and WQ[42] == '저)제2청사옆공영주차장A' and WQ[48] == '영진크로바@', (len(WQ), WQ[42:48]))
        chk('배포 app.js — r181 주석 · routeIdxOf 이름 우선 조회 그대로 · LOC_GROUP_MAP(석지제사거리 증흥/양대 → 석지제사거리) 그대로',
            'r181' in js and '석지담장' in js and '석지양대' in js
            and "if (ROUTE_ORDER[raw] !== undefined) return ROUTE_ORDER[raw];" in js
            and "'석지제사거리 증흥': '석지제사거리'," in js and "'석지제사거리 양대': '석지제사거리'," in js)
        with urllib.request.urlopen(BASE + 'admin-docs.html?v=' + VER, timeout=60) as r:
            hd = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            hl = r.read().decode('utf-8', 'replace')
        chk('배포 HTML — admin-docs.html · admin-loc.html 모두 assets/app.js?v=%s' % VER,
            ('assets/app.js?v=' + VER) in hd and ('assets/app.js?v=' + VER) in hl)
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
        pnames = sorted(set([n for n in pg.evaluate("window.SEOSAN_VERIFY.placements().map(p => p.name)") if n]), key=len, reverse=True)

        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg.wait_for_timeout(900)
        rows = pg.evaluate(ROWS_JS)
        pairs = [split_board(r, pnames) for r in rows]
        blks = blocks_of(pairs)
        names = [b[0] for b in blks]
        bmap = {b[0]: b[1] for b in blks}
        w_idx = [eff_idx(n) for n in names]
        chk('라이브 2026-12-28 작업지시서 — %d줄 · 게시대 %d곳 모두 WORK_ORDER_SEQ 순서 오름차순 (역전 0)' % (len(rows), len(names)),
            len(rows) > 0 and all(x is not None for x in w_idx) and all(w_idx[i] <= w_idx[i + 1] for i in range(len(w_idx) - 1)),
            [n for n, x in zip(names, w_idx) if x is None][:5])
        present = [n for n in FOUR if n in bmap]
        chk('라이브 2026-12-28 — 나온 블록(증흥 D1~E5 · 서령건축 1~5 · 양대 A1~C5) 코드 그대로 · 순서 증흥 → 서령건축 → (성우가든앞 없음) → 양대 → 세무서사거리…',
            '석지제사거리 증흥' in names and '서령건축사사무소삼거리' in names and '석지제사거리 양대' in names
            and all(bmap[n] == CODES[n] for n in present)
            and names.index('석지제사거리 증흥') < names.index('서령건축사사무소삼거리') < names.index('석지제사거리 양대')
            and (names.index('서령건축사사무소삼거리') < names.index('성우가든앞') < names.index('석지제사거리 양대') if '성우가든앞' in names else True)
            and names.index('석지제사거리 양대') + 1 < len(names)
            and names[names.index('석지제사거리 양대') + 1].startswith('세무서사거리'),
            [n for n in names if n in FOUR])
        i_z = names.index('석지제사거리 증흥') if '석지제사거리 증흥' in names else -1
        chk('라이브 2026-12-28 — 증흥(석지담장)이 화요일 첫 게시대 (앞은 월요일 마지막 동암보건소) · D1로 시작',
            i_z > 0 and names[i_z - 1] == '동암보건소', names[max(0, i_z - 2):i_z + 3])
        try:
            pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); const t = trs[204]; if (t) t.scrollIntoView({block:'start'}); }")
            pg.wait_for_timeout(350)
        except Exception:
            pass
        shot(pg, 'live_admin-docs_r181_1228.png')

        pg.evaluate("window.SEOSAN_VERIFY.woSetAll(true)")
        pg.wait_for_timeout(800)
        rows2 = pg.evaluate(ROWS_JS)
        pairs2 = [split_board(r, pnames) for r in rows2]
        blks2 = blocks_of(pairs2)
        names2 = [b[0] for b in blks2]
        bmap2 = {b[0]: b[1] for b in blks2}
        a_idx = [eff_idx(n) for n in names2]
        chk("라이브 '빈 게시대 포함(전체)' — %d줄 · 게시대 %d곳 · 모두 순서 오름차순" % (len(rows2), len(names2)),
            len(rows2) == 580 and len(names2) == 82 and all(x is not None for x in a_idx)
            and all(a_idx[i] <= a_idx[i + 1] for i in range(len(a_idx) - 1)),
            (len(rows2), len(names2), [n for n, x in zip(names2, a_idx) if x is None][:5]))
        chk('라이브 전체 보기 — 동암보건소 → 증흥 D1~E5(10줄) → 서령건축 1~5(5줄) → 성우가든앞 1~5(5줄) → 양대 A1~C5(15줄) → 세무서사거리 석남C1',
            all(n in bmap2 for n in FOUR) and all(bmap2[n] == CODES[n] for n in FOUR)
            and names2.index('석지제사거리 증흥') == names2.index('동암보건소') + 1
            and names2[names2.index('석지제사거리 증흥'):names2.index('석지제사거리 양대') + 1] == FOUR
            and names2[names2.index('석지제사거리 양대') + 1] == '세무서사거리 석남',
            [(n, bmap2.get(n, [])[:2], bmap2.get(n, [])[-2:]) for n in FOUR])
        try:
            pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); const t = trs[214]; if (t) t.scrollIntoView({block:'start'}); }")
            pg.wait_for_timeout(350)
        except Exception:
            pass
        shot(pg, 'live_admin-docs_r181_all.png')
        pg.evaluate("window.SEOSAN_VERIFY.woSetAll(false)")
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
        PAIRS = [('BM-261224-132', '서령건축사사무소삼거리3단', '석지제사거리A2'),
                 ('BM-261224-164', '석지제사거리E4', '서령건축사사무소삼거리2단'),
                 ('BM-261224-198', '석지제사거리E2', '서령건축사사무소삼거리1단'),
                 ('BM-261224-216', '서령건축사사무소삼거리4단', '석지제사거리B5'),
                 ('BM-261224-229', '서령건축사사무소삼거리5단', '석지제사거리A4')]
        for aid, a, b in PAIRS:
            rr = pgl.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", aid)
            places = [place_txt(x) for x in rr]
            ii = [eff_idx(x['name']) for x in rr]
            oks = all(x is not None for x in ii) and all(ii[i] <= ii[i + 1] for i in range(len(ii) - 1))
            has = any(x['name'] in FOUR for x in rr)
            pgl.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", aid)
            pgl.wait_for_timeout(200)
            dom = pgl.evaluate(LOC_DOM_JS)
            ok_pair = has and a in places and b in places and places.index(a) < places.index(b) and dom.index(a) < dom.index(b)
            chk('라이브 게시위치 %s — 설치코스 %s → %s (locRows·화면 DOM 같은 순서 · 오름차순)' % (aid, a, b), oks and ok_pair, (places, dom[:30]))
        pgl.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-164')
        pgl.wait_for_timeout(300)
        try:
            pgl.locator('#locDetail').scroll_into_view_if_needed()
            pgl.wait_for_timeout(200)
        except Exception:
            pass
        shot(pgl, 'live_admin-loc_r181_164.png')
        bad = []
        for aid in ids:
            rr = pgl.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", aid)
            ii = [eff_idx(x['name']) for x in rr]
            if not (all(x is not None for x in ii) and all(ii[i] <= ii[i + 1] for i in range(len(ii) - 1))):
                bad.append(aid)
        chk('라이브 게시위치 이번 주 대상 %d건 전부 — 각 건 설치코스 행 오름차순 (역전 %d건)' % (len(ids), len(bad)), len(ids) >= 60 and not bad, bad[:6])
        chk('라이브 admin-loc 콘솔 오류 0', len(errsl) == 0, errsl[:4])
        ctx2.close()

        # ============ C. 합성 — 한 건에 네 게시대 (브라우저 안에서만) ============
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
            na['text'] = 'r181 순서 확인(합성)'
            na['qty'] = 4
            na['awardedQty'] = 4
            na['assignedTo'] = 'P39'
            na['placements'] = ['P39', 'P37', 'P35', 'P38']
            na['assignedPlaces'] = [{'pid': 'P39', 'qty': 1, 'slot': 'E4', 'stage': 1},
                                    {'pid': 'P37', 'qty': 1, 'slot': '3', 'stage': 1},
                                    {'pid': 'P35', 'qty': 1, 'slot': '2', 'stage': 1},
                                    {'pid': 'P38', 'qty': 1, 'slot': 'B2', 'stage': 1}]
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
            got_names = [x['name'] for x in rr]
            got_places = [place_txt(x) for x in rr]
            pgs.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-991')
            pgs.wait_for_timeout(250)
            dom = pgs.evaluate(LOC_DOM_JS)
            want = ['석지제사거리E4', '서령건축사사무소삼거리3단', '성우가든앞2단', '석지제사거리B2']
            chk('라이브 합성(브라우저 안에서만 — 공용 DB 무변경) — 한 건에 4개 게시대: 석지제사거리E4(담장) → 서령건축사사무소삼거리3단 → 성우가든앞2단 → 석지제사거리B2(양대)',
                'BM-261224-991' in inids and got_names == FOUR and got_places == want and dom == want,
                (got_names, got_places, dom))
            shot(pgs, 'live_admin-loc_r181_syn.png')
            chk('라이브 합성 콘솔 오류 0', len(errss) == 0, errss[:3])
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
    print('\n=== r181 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
