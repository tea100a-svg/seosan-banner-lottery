# -*- coding: utf-8 -*-
"""r175 검증 — 게시위치(admin-loc) 왼쪽 광고건 목록: 사전준비 완료 색상 강조(.loc-item.is-prep) · 공문 건 뒤쪽 정렬.

    python3 seosan-banner-lottery/multipage/verify_r175.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261226r175 · 구버전(20261226r174/20261226r173) 잔존 0
 2) style.css — .loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}
    · :hover · .loc-item.is-prep.on{border-color:var(--blue);border-left-color:#2e7d32;background:#e1f2e6;box-shadow:…}
 3) app.js — locApps(): 일반 광고건 먼저 · 공문(isOfficialApp) 뒤쪽 · ui.locAppRev 면 일반끼리·공문끼리 각각 reverse 후 concat
    · renderLoc(): loc-item 클래스에 is-prep(a.locPrep) · 누적 매수/퍼센트는 목록 순서 그대로
 4) r174 기능 유지(locFloatBar 최상단 · locDefaultWeek · 날짜 굵은 글씨) · WORK_ORDER_SEQ 108 · EXCEL_SEED_REV 9
 5) README r175 절 · docs/releases-r175.md
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단)]
 6) admin-loc 로드 — app.js?v=20261226r175 · 기본 회차 2026-12-28 주차
 7) 정순 목록 순서 = 일반 광고건(먼저) + 공문 건(뒤) — 공용 상태에서 독립 계산한 기대 순서와 일치
 8) 사전준비 완료(a.locPrep) 항목에만 is-prep · 실제 background-color 가 일반 항목과 다르고 녹색 계열 · 왼쪽 초록 강조선 4px #2e7d32
 9) 선택(on) + is-prep 동시 상태 — 초록 배경·왼쪽 초록선 유지 + 파란 선택 테두리·그림자 · 일반 on(#f3f8ff)과 구분
10) 누적 매수·퍼센트 — 정순에서 위에서부터 누적(단조 증가) · 마지막 건 100.0% · 합계 = 그 주 총 매수
11) 역순 클릭 — 일반끼리 역순 + 공문끼리 역순, 공문은 계속 맨 뒤 · is-prep 그대로 · 누적도 새 순서대로 100.0%
12) 정순 복귀 · 요일 필터(월요일)에서도 공문 뒤쪽 · 검색(광고랜드: 일반1+공문3 / 유박사: 일반만)
13) 모바일 390px — is-prep 초록 강조 · 공문 뒤쪽
14) 콘솔 오류 0 · 공용 DB 쓰기 차단 · version/state 해시 그대로
"""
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
VER = '20261226r175'
OLD = ['20261226r174', '20261226r173']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r175')
STATE_ROW = [None]
V0 = [None]
H0 = [None]

VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
RID = '2026-W51'
WK = '2026-12-28'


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


def week_apps(state):
    return [a for a in state['apps']
            if a.get('status') not in VOID and (a.get('round') == RID or (a.get('postStart') or '')[:10] == WK)]


def expected_order(state, rev=False):
    apps = week_apps(state)
    normal = [a for a in apps if not (a.get('official') is True)]
    offs = [a for a in apps if a.get('official') is True]
    if rev:
        normal = list(reversed(normal))
        offs = list(reversed(offs))
    return normal + offs


def rgb(hexstr):
    h = hexstr.lstrip('#')
    return 'rgb(%d, %d, %d)' % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def parse_rgb(s):
    m = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)', s or '')
    return tuple(int(x) for x in m.groups()) if m else None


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
    rel = os.path.join(ROOT, 'docs', 'releases-r175.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r175.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('style.css — .loc-item.is-prep (연초록 배경 #eaf7ed · 왼쪽 초록 강조선 4px #2e7d32 · 초록 테두리)',
        '.loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}' in css
        and '.loc-item.is-prep:hover{border-color:#66a86b;border-left-color:#2e7d32}' in css)
    chk('style.css — .loc-item.is-prep.on (선택 + 사전준비: 파란 선택 테두리·그림자 + 초록 배경·왼쪽 초록선)',
        '.loc-item.is-prep.on{border-color:var(--blue);border-left-color:#2e7d32;background:#e1f2e6;box-shadow:0 0 0 2px rgba(28,111,184,.2)}' in css
        and css.find('.loc-item.on{border-color:var(--blue);background:#f3f8ff') < css.find('.loc-item.is-prep{')
        and css.find('.loc-item.is-prep:hover{') < css.find('.loc-item.is-prep.on{'))
    chk('app.js — locApps(): 일반 광고건 먼저 · 공문(isOfficialApp) 뒤쪽 · ui.locAppRev 면 일반끼리·공문끼리 각각 reverse 후 concat',
        'var locNormal = [], locOffs = [];' in app
        and 'list.forEach(function (a) { (isOfficialApp(a) ? locOffs : locNormal).push(a); });' in app
        and 'if (ui.locAppRev) { locNormal.reverse(); locOffs.reverse(); }' in app
        and 'return locNormal.concat(locOffs);' in app
        and 'if (ui.locAppRev) list = list.slice().reverse();' not in app)
    chk("app.js — renderLoc(): loc-item 클래스에 a.locPrep → ' is-prep' · 선택 .on 과 함께 붙을 수 있음",
        "'<button type=\"button\" class=\"loc-item' + (a.locPrep ? ' is-prep' : '') + (a.id === ui.locSel ? ' on' : '')" in app)
    chk('app.js — r174 기능 유지(locFloatBar 최상단 · locDefaultWeek · 게시기간 날짜 굵은 글씨) · WORK_ORDER_SEQ 108 · EXCEL_SEED_REV 9',
        'function locFloatSpaceSync()' in app and 'function locDefaultWeek()' in app
        and "mono loc-date" in app and 'function printLoc(id)' in app
        and len(re.findall(r"'([^']+)'", app[app.find('var WORK_ORDER_SEQ = ['):app.find('];', app.find('var WORK_ORDER_SEQ = ['))])) == 108
        and 'var EXCEL_SEED_REV = 9;' in app)
    chk('README r175 절 · docs/releases-r175.md · 사전준비 색 강조·공문 뒤쪽 정렬 안내',
        ('r175 개정' in readme) and (VER in readme) and ('releases-r175.md' in readme)
        and ('is-prep' in reldoc) and ('#2e7d32' in reldoc) and ('공문' in reldoc) and ('뒤' in reldoc))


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


def dom_items(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#locList .loc-item')).map(e => {
      const cs = getComputedStyle(e);
      return { id: e.getAttribute('data-locpick'), rows: Number(e.getAttribute('data-locrows')),
        cum: Number(e.getAttribute('data-loccum')), pct: e.getAttribute('data-loccumpct'),
        prep: e.classList.contains('is-prep'), on: e.classList.contains('on'),
        cls: e.className, bg: cs.backgroundColor, blw: parseFloat(cs.borderLeftWidth), blc: cs.borderLeftColor,
        btc: cs.borderTopColor, bs: cs.boxShadow, name: (e.querySelector('.li-nm') || {}).textContent || '',
        sub: (e.querySelector('.li-sub') || {}).textContent || '' };
    })""")


def main():
    static_checks()
    row = None
    try:
        row = rest_state()
        STATE_ROW[0] = row
        V0[0] = row['version']
        H0[0] = state_hash(row['state'])
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 206)
    except Exception as e:
        chk('REST /lottery_state 읽기', False, e)

    st = row['state']
    exp_fwd = expected_order(st, False)
    exp_rev = expected_order(st, True)
    exp_ids_fwd = [a['id'] for a in exp_fwd]
    exp_ids_rev = [a['id'] for a in exp_rev]
    normal_n = len([a for a in exp_fwd if not (a.get('official') is True)])
    offs_n = len([a for a in exp_fwd if a.get('official') is True])
    prep_ids = [a['id'] for a in exp_fwd if a.get('locPrep')]
    total_rows = sum(len(rows_of(a)) for a in exp_fwd)
    total_rows_dom = sum(len(rows_of(a)) for a in week_apps(st))
    print('state: week apps %d (normal %d · official %d) · locPrep %d · rows %d' % (len(exp_fwd), normal_n, offs_n, len(prep_ids), total_rows))
    chk('기대값 준비 — 공문 %d건 · 사전준비 완료 %d건 · 총 %d매 (공문 있음 · 사전준비 있음)' % (offs_n, len(prep_ids), total_rows),
        offs_n >= 1 and len(prep_ids) >= 1 and total_rows == total_rows_dom)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]

    blocked = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})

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
            pg.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
            wait_sync(pg)
            sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
            src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
            chk('admin-loc 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s · 기본 회차 2026-12-28' % (VER, V0[0]),
                (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0]
                and pg.evaluate("SEOSAN_VERIFY.locWeek()") == WK, (src, sync.get('version'), pg.evaluate("SEOSAN_VERIFY.locWeek()")))
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(700)

            # ---------- 7) 정순 목록 순서 ----------
            it = dom_items(pg)
            ids = [x['id'] for x in it]
            chk('정순 목록 순서 — 일반 광고건 %d건 먼저 + 공문 %d건 맨 뒤 (총 %d건 · 독립 계산 기대 순서와 일치)' % (normal_n, offs_n, len(exp_fwd)),
                ids == exp_ids_fwd, (len(ids), ids[:4], ids[normal_n - 2:normal_n + 3]))
            chk('공문 건이 모두 목록 뒤쪽 — 첫 공문 위치 %d번째(1-based %d) 이후는 전부 공문 · 일반 건 뒤에 공문 없음' % (normal_n + 1, normal_n + 1),
                all((st_id in [a['id'] for a in exp_fwd if a.get('official') is True]) for st_id in ids[normal_n:])
                and not any((sid in [a['id'] for a in exp_fwd if a.get('official') is True]) for sid in ids[:normal_n])
                and ids[normal_n:] == [a['id'] for a in exp_fwd[normal_n:]], ids[normal_n - 1:normal_n + 2])
            chk('순번 표시 — 1…%d 이 DOM 순서대로 붙음 (공문 건도 그 순서 번호)' % len(it),
                all(x['name'].startswith('%d. ' % (i + 1)) for i, x in enumerate(it))
                and it[normal_n]['name'].startswith('%d. ' % (normal_n + 1)), [x['name'] for x in it[normal_n - 1:normal_n + 2]])

            # ---------- 8) is-prep 색상 강조 ----------
            prep_dom = [x['id'] for x in it if x['prep']]
            chk('사전준비 완료(a.locPrep) 항목에만 .is-prep — DOM %d건 = 상태의 locPrep %d건 ' % (len(prep_dom), len(prep_ids)),
                len(prep_dom) == len(prep_ids) and set(prep_dom) == set(prep_ids)
                and all((' is-prep' in (' ' + x['cls'].replace('  ', ' '))) == x['prep'] for x in it), (prep_dom[:4], prep_ids[:4]))
            prep_items = [x for x in it if x['prep']]
            norm_items = [x for x in it if not x['prep']]
            on_item = [x for x in it if x['on']]
            p0 = ([x for x in prep_items if not x['on']] or prep_items)[0]
            n0 = ([x for x in norm_items if not x['on']] or norm_items)[0]
            prgb, nrgb = parse_rgb(p0['bg']), parse_rgb(n0['bg'])
            chk('기본 선택(.on) — 목록 첫 항목(일반 광고건 %s) · 사전준비 완료면 .is-prep.on 초록 배경 %s' % (
                on_item[0]['id'] if on_item else '', on_item[0]['bg'] if on_item else ''),
                len(on_item) == 1 and on_item[0]['id'] == ids[0] and ids[0] in [a['id'] for a in exp_fwd[:normal_n]]
                and on_item[0]['prep'] and on_item[0]['bg'] == rgb('#e1f2e6'), on_item[0] if on_item else None)
            chk('is-prep 실제 background-color %s (#eaf7ed) vs 일반 %s (#ffffff) — 다르고 초록 계열(g > r, g > b)' % (p0['bg'], n0['bg']),
                p0['bg'] == rgb('#eaf7ed') and n0['bg'] == rgb('#ffffff') and prgb[1] > prgb[0] and prgb[1] > prgb[2]
                and all(x['bg'] == (rgb('#e1f2e6') if x['on'] else rgb('#eaf7ed')) for x in prep_items)
                and all(x['bg'] == (rgb('#f3f8ff') if x['on'] else rgb('#ffffff')) for x in norm_items),
                (p0['bg'], n0['bg'], on_item[0]['bg'] if on_item else None))
            chk('is-prep 왼쪽 초록 강조선 — border-left 4px · %s (#2e7d32) · 일반 항목은 1px' % p0['blc'],
                all(x['blw'] == 4 and x['blc'] == rgb('#2e7d32') for x in prep_items)
                and all(x['blw'] == 1 for x in norm_items), (p0['blw'], p0['blc'], n0['blw']))
            chk('is-prep 항목에 초록 글씨 "사전준비 완료" 병기 유지', all('사전준비 완료' in x['sub'] for x in prep_items)
                and all('사전준비 완료' not in x['sub'] for x in norm_items), p0['sub'])

            # ---------- 9) 선택(on) + is-prep 동시 상태 ----------
            # 기본 선택은 목록 첫 항목(사전준비 완료 일반 광고건). 선택 안 된 사전준비 항목을 골라 on+is-prep 로 바꿔 본다.
            BLUE = rgb('#1d5fd6')   # style.css --blue
            first_id = ids[0]
            p_sel = p0['id']
            pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", p_sel)
            pg.wait_for_timeout(400)
            it2 = dom_items(pg)
            on_prep = [x for x in it2 if x['id'] == p_sel][0]
            prev_after = [x for x in it2 if x['id'] == first_id][0]
            onp = parse_rgb(on_prep['bg'])
            chk('선택+사전준비(.is-prep.on) — .on 함께 붙고 초록 배경 %s(g>r,b) · 왼쪽 초록선 4px %s 유지 · 위/오른쪽/아래 파란 선택 테두리 %s · 선택 그림자 있음' % (
                on_prep['bg'], on_prep['blc'], on_prep['btc']),
                on_prep['on'] and on_prep['prep'] and on_prep['bg'] == rgb('#e1f2e6') and onp[1] > onp[0] and onp[1] > onp[2]
                and on_prep['blw'] == 4 and on_prep['blc'] == rgb('#2e7d32') and on_prep['btc'] == BLUE
                and on_prep['bs'] not in ('none', ''), (on_prep['cls'], on_prep['bg'], on_prep['blc'], on_prep['btc'], on_prep['bs']))
            chk('선택+사전준비는 선택 아님 사전준비(.is-prep)와 구분 — 배경 %s ≠ %s · 선택 아님과 파란 테두리/그림자로 구분 · 이전 선택 항목은 .is-prep(%s)으로 원복' % (
                on_prep['bg'], p0['bg'], prev_after['bg']),
                on_prep['bg'] != p0['bg'] and on_prep['bs'] not in ('none', '') and p0['bs'] == 'none'
                and on_prep['btc'] != p0['btc'] and on_prep['btc'] == BLUE
                and (not prev_after['on']) and prev_after['prep'] and prev_after['bg'] == rgb('#eaf7ed')
                and prev_after['bs'] == 'none', (on_prep['bg'], p0['bg'], prev_after['cls'], prev_after['bg']))
            n_sel = n0['id']
            pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", n_sel)
            pg.wait_for_timeout(400)
            it3 = dom_items(pg)
            on_norm = [x for x in it3 if x['id'] == n_sel][0]
            chk('일반 항목 선택(.loc-item.on)은 그대로 — 파란 테두리 %s · 연파랑 배경 %s · 그림자 있음 · is-prep 아님' % (
                on_norm['btc'], on_norm['bg']),
                on_norm['on'] and not on_norm['prep'] and on_norm['bg'] == rgb('#f3f8ff') and on_norm['btc'] == BLUE
                and on_norm['bs'] not in ('none', '') and on_norm['blw'] == 1, (on_norm['bg'], on_norm['btc'], on_norm['blw']))

            # ---------- 10) 누적 매수·퍼센트 (정순) ----------
            cums = [x['cum'] for x in it3]
            pcts = [float(x['pct']) for x in it3]
            exp_cum, ok_cum = 0, True
            for x, a in zip(it3, exp_fwd):
                exp_cum += len(rows_of(a))
                if x['cum'] != exp_cum or x['rows'] != len(rows_of(a)):
                    ok_cum = False
                want_pct = round(exp_cum / total_rows * 1000) / 10 if total_rows else 0
                if abs(float(x['pct']) - want_pct) > 0.051:
                    ok_cum = False
            chk('정순 누적 매수·퍼센트 — 위에서부터 누적(단조 증가) · 기대 누적과 일치 · 마지막 건 %d매 (%.1f%%) = 100.0%%' % (
                cums[-1], pcts[-1]),
                ok_cum and cums[-1] == total_rows and pcts[-1] == 100.0
                and all(cums[i] < cums[i + 1] for i in range(len(cums) - 1))
                and ('누적 %d매 (100.0%%)' % total_rows) in it3[-1]['sub'], (cums[-3:], pcts[-3:]))
            shot(pg, 'local_admin-loc_r175_list_fwd.png')

            # ---------- 11) 역순 — 일반끼리 역순 · 공문끼리 역순 · 공문은 계속 맨 뒤 ----------
            pg.click('#locFloatBar [data-locapprev="1"]')
            pg.wait_for_timeout(400)
            it_rev = dom_items(pg)
            ids_rev = [x['id'] for x in it_rev]
            chk('역순([광고건 ↕ 역순]) — 일반 광고건 %d건은 역순 · 공문 %d건도 역순이되 계속 맨 뒤 (총 %d건)' % (normal_n, offs_n, len(exp_rev)),
                ids_rev == exp_ids_rev and pg.evaluate("SEOSAN_VERIFY.locAppRev()") is True
                and ids_rev[:normal_n] == list(reversed([a['id'] for a in exp_fwd[:normal_n]]))
                and ids_rev[normal_n:] == list(reversed([a['id'] for a in exp_fwd[normal_n:]])),
                (len(ids_rev), ids_rev[:3], ids_rev[normal_n - 1:normal_n + 3]))
            chk('역순에서도 공문 건이 모두 목록 뒤쪽 — %d번째(1-based %d) 이후는 전부 공문' % (normal_n + 1, normal_n + 1),
                ids_rev[normal_n:] == exp_ids_rev[normal_n:]
                and all((sid in [a['id'] for a in exp_fwd if a.get('official') is True]) for sid in ids_rev[normal_n:]),
                ids_rev[normal_n - 1:normal_n + 2])
            prep_rev = [x['id'] for x in it_rev if x['prep']]
            chk('역순에서도 .is-prep 표시 그대로 — %d건 · 같은 항목(상태 locPrep) · 초록 배경 %s' % (len(prep_rev), p0['bg']),
                len(prep_rev) == len(prep_ids) and set(prep_rev) == set(prep_ids)
                and all(x['bg'] == rgb('#eaf7ed') and x['blw'] == 4 and x['blc'] == rgb('#2e7d32') for x in it_rev if x['prep']),
                prep_rev[:4])
            cums_r = [x['cum'] for x in it_rev]
            exp_cum, ok_cum = 0, True
            for x, a in zip(it_rev, exp_rev):
                exp_cum += len(rows_of(a))
                if x['cum'] != exp_cum:
                    ok_cum = False
                if abs(float(x['pct']) - round(exp_cum / total_rows * 1000) / 10) > 0.051:
                    ok_cum = False
            chk('역순 누적 매수·퍼센트 — 새 표시 순서(일반 역순 → 공문 역순) 그대로 위에서부터 누적 · 마지막 %d매 (%.1f%%) · 100.0%%' % (
                cums_r[-1], float(it_rev[-1]['pct'])),
                ok_cum and cums_r[-1] == total_rows and float(it_rev[-1]['pct']) == 100.0
                and all(cums_r[i] < cums_r[i + 1] for i in range(len(cums_r) - 1))
                and ('누적 %d매 (100.0%%)' % total_rows) in it_rev[-1]['sub'], (cums_r[-3:], it_rev[-1]['pct']))
            shot(pg, 'local_admin-loc_r175_list_rev.png')

            # ---------- 12) 정순 복귀 · 요일 필터 · 검색 ----------
            pg.click('#locFloatBar [data-locapprev="0"]')
            pg.wait_for_timeout(400)
            chk('정순 복귀 — 역순 클릭 전과 같은 순서 · 공문 뒤쪽 유지',
                [x['id'] for x in dom_items(pg)] == ids and pg.evaluate("SEOSAN_VERIFY.locAppRev()") is False)
            pg.click('#locDayChips [data-locday="월"]')
            pg.wait_for_timeout(400)
            it_mon = dom_items(pg)
            offs_ids = set(a['id'] for a in exp_fwd if a.get('official') is True)
            first_off = next((i for i, x in enumerate(it_mon) if x['id'] in offs_ids), len(it_mon))
            mon_rows = sum(x['rows'] for x in it_mon)
            chk('요일 필터(월요일) — %d건 중 공문은 뒤쪽(%d번째부터 %d건) · 일반 먼저 · 누적 마지막 %d매 (%.1f%%)' % (
                len(it_mon), first_off + 1, len(it_mon) - first_off, it_mon[-1]['cum'], float(it_mon[-1]['pct'])),
                len(it_mon) >= 1 and all(x['id'] in offs_ids for x in it_mon[first_off:])
                and not any(x['id'] in offs_ids for x in it_mon[:first_off])
                and it_mon[-1]['cum'] == mon_rows and float(it_mon[-1]['pct']) == 100.0
                and [x['id'] for x in it_mon] == [a['id'] for a in exp_fwd if a['id'] in set(x['id'] for x in it_mon)],
                (len(it_mon), first_off, [x['id'] for x in it_mon[first_off - 1:first_off + 2]], mon_rows))
            pg.click('#locDayChips [data-locday=""]')
            pg.wait_for_timeout(350)

            def search_exp(q):
                return [a for a in exp_fwd if q in (str(a.get('company', '')) + ' ' + str(a.get('text') or ''))]
            pg.evaluate("() => SEOSAN_VERIFY.locFilter('', '광고랜드')")
            pg.wait_for_timeout(400)
            it_co = dom_items(pg)
            e_co = search_exp('광고랜드')
            co_n = len([a for a in e_co if not a.get('official')])
            chk('검색 "광고랜드" — %d건(일반 %d + 공문 %d) · 일반 먼저·공문 뒤쪽(%d번째부터) · 마지막 %d매 (100.0%%)' % (
                len(it_co), co_n, len(e_co) - co_n, co_n + 1, it_co[-1]['cum'] if it_co else 0),
                len(it_co) == len(e_co) >= 1 and [x['id'] for x in it_co] == [a['id'] for a in e_co]
                and all(x['id'] in offs_ids for x in it_co[co_n:]) and not any(x['id'] in offs_ids for x in it_co[:co_n])
                and it_co[-1]['cum'] == sum(len(rows_of(a)) for a in e_co) and float(it_co[-1]['pct']) == 100.0,
                ([x['id'] for x in it_co], [a['id'] for a in e_co]))
            pg.evaluate("() => SEOSAN_VERIFY.locFilter('', '유박사')")
            pg.wait_for_timeout(400)
            it_yb = dom_items(pg)
            e_yb = search_exp('유박사')
            chk('검색 "유박사"(일반만) — %d건 공문 0건 · 기대 순서대로 · is-prep %d건 초록 강조(선택 .on 은 %s)' % (
                len(it_yb), len([x for x in it_yb if x['prep']]), rgb('#e1f2e6')),
                len(it_yb) == len(e_yb) >= 1 and [x['id'] for x in it_yb] == [a['id'] for a in e_yb]
                and not any(x['id'] in offs_ids for x in it_yb)
                and all(x['bg'] == ((rgb('#e1f2e6') if x['on'] else rgb('#eaf7ed')) if x['prep'] else (rgb('#f3f8ff') if x['on'] else rgb('#ffffff'))) for x in it_yb),
                [x['id'] for x in it_yb])
            pg.evaluate("() => SEOSAN_VERIFY.locFilter('', '')")
            pg.wait_for_timeout(400)
            chk('검색·요일 필터 해제 — 원래 정순 목록 %d건 복귀' % len(ids), [x['id'] for x in dom_items(pg)] == ids)
            shot(pg, 'local_admin-loc_r175_list.png')

            chk('데스크톱 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ---------- 13) 모바일 390px ----------
            ctx3 = browser.new_context(viewport={'width': 390, 'height': 844})

            def route_st3(route):
                rq = route.request
                if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
                    route.fulfill(status=200, content_type='application/json', body=json.dumps([row], ensure_ascii=False))
                elif rq.method != 'GET' and '/rest/v1/' in rq.url:
                    blocked.append(rq.method + ' ' + rq.url.split('?')[0])
                    route.fulfill(status=200, content_type='application/json', body='[]')
                else:
                    route.continue_()
            ctx3.route('**/rest/v1/**', route_st3)
            pg3 = ctx3.new_page()
            errs3 = []
            pg3.on('console', lambda m: errs3.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pg3.on('pageerror', lambda e: errs3.append('pageerror: ' + str(e)))
            pg3.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
            wait_sync(pg3)
            pg3.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg3.wait_for_timeout(700)
            itm = dom_items(pg3)
            sw3 = pg3.evaluate("document.documentElement.scrollWidth")
            chk('모바일 390px — 목록 순서 일반 먼저·공문 뒤 · is-prep %d건 초록 배경(#eaf7ed, 선택 .on 은 #e1f2e6) · 왼쪽 초록선 4px · 가로 넘침 %d' % (
                len([x for x in itm if x['prep']]), sw3),
                [x['id'] for x in itm] == exp_ids_fwd
                and len([x for x in itm if x['prep']]) == len(prep_ids)
                and all(x['bg'] == (rgb('#e1f2e6') if x['on'] else rgb('#eaf7ed')) and x['blw'] == 4 and x['blc'] == rgb('#2e7d32') for x in itm if x['prep'])
                and all(x['bg'] == (rgb('#f3f8ff') if x['on'] else rgb('#ffffff')) for x in itm if not x['prep'])
                and sw3 <= 390, (len(itm), sw3, [x['id'] for x in itm[normal_n - 1:normal_n + 2]]))
            pg3.click('#locFloatBar [data-locapprev="1"]')
            pg3.wait_for_timeout(400)
            chk('모바일 390px 역순 — 일반 역순 + 공문 역순 뒤쪽 유지',
                [x['id'] for x in dom_items(pg3)] == exp_ids_rev)
            shot(pg3, 'local_admin-loc_r175_mobile.png')
            chk('모바일 390px 콘솔 오류 0', len(errs3) == 0, errs3[:3])
            ctx3.close()
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass

    nblock = len(blocked)
    kinds = sorted(set(x.split(' ')[0] for x in blocked))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (nblock, kinds))
    if V0[0] is not None:
        try:
            row2 = rest_state()
            chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0],
                row2['version'] == V0[0] and state_hash(row2['state']) == H0[0],
                (row2['version'], V0[0], state_hash(row2['state'])[:12], H0[0][:12]))
        except Exception as e:
            chk('읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r175 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
