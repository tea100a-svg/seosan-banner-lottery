# -*- coding: utf-8 -*-
"""r175 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

  · 배포 app.js — locApps(): 일반 광고건 먼저 · 공문(isOfficialApp) 뒤쪽 · ui.locAppRev 면 일반끼리·공문끼리 각각 reverse 후 concat
    · renderLoc(): loc-item 클래스에 is-prep(a.locPrep)
  · 배포 style.css — .loc-item.is-prep (#eaf7ed · 왼쪽 4px #2e7d32) · .is-prep.on (파란 선택 테두리 + 초록 배경 #e1f2e6)
  · 라이브 2026-12-28 주차 — 정순 목록 = 일반 광고건 먼저 + 공문 건 맨 뒤 (공용 상태에서 독립 계산)
    · 사전준비 완료 항목 .is-prep 실제 background-color 녹색 계열 · 일반과 다름 · 왼쪽 초록 강조선 4px
    · 선택(.on)+is-prep 동시 상태 구분 · 누적 매수/퍼센트 100.0% 정합성
    · 역순 — 일반끼리 역순 + 공문끼리 역순, 공문은 계속 맨 뒤 · 누적 새 순서대로 100.0%
  · 모바일 390px — is-prep 초록 강조 · 공문 뒤쪽
  · 콘솔 오류 0 · 공용 DB version·audit·state 해시 변화 없음

    python3 seosan-banner-lottery/_deploy/verify_live_r175.py
"""
import hashlib
import json
import os
import re
import sys
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261226r175'
OUT = '/workspace/seosan-banner-lottery/evidence/r175'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
RID = '2026-W51'
WK = '2026-12-28'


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


def wait_sync(pg, timeout=40000):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online && !s.saving; }", timeout=timeout)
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
    row0 = rest()
    v0 = row0['version']
    h0 = state_hash(row0['state'])
    a0 = rest_audit_top()
    print('server before: version %s · audit top id %s' % (v0, a0))

    st = row0['state']
    exp_fwd = expected_order(st, False)
    exp_rev = expected_order(st, True)
    exp_ids_fwd = [a['id'] for a in exp_fwd]
    exp_ids_rev = [a['id'] for a in exp_rev]
    normal_n = len([a for a in exp_fwd if not (a.get('official') is True)])
    offs_n = len([a for a in exp_fwd if a.get('official') is True])
    offs_ids = set(a['id'] for a in exp_fwd if a.get('official') is True)
    prep_ids = [a['id'] for a in exp_fwd if a.get('locPrep')]
    total_rows = sum(len(rows_of(a)) for a in exp_fwd)
    print('state: week apps %d (normal %d · official %d) · locPrep %d · rows %d' % (len(exp_fwd), normal_n, offs_n, len(prep_ids), total_rows))

    # 배포 정적 파일
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            al = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            css = r.read().decode('utf-8', 'replace')
        chk('배포 app.js — r175 locApps(): 일반 먼저·공문(isOfficialApp) 뒤쪽·역순은 각각 reverse 후 concat · renderLoc() is-prep',
            'var locNormal = [], locOffs = [];' in js
            and 'list.forEach(function (a) { (isOfficialApp(a) ? locOffs : locNormal).push(a); });' in js
            and 'if (ui.locAppRev) { locNormal.reverse(); locOffs.reverse(); }' in js
            and 'return locNormal.concat(locOffs);' in js
            and 'if (ui.locAppRev) list = list.slice().reverse();' not in js
            and "'<button type=\"button\" class=\"loc-item' + (a.locPrep ? ' is-prep' : '') + (a.id === ui.locSel ? ' on' : '')\"" in js
            and 'function locFloatSpaceSync()' in js and 'function locDefaultWeek()' in js, len(js))
        chk('배포 admin-loc.html · style.css — app.js?v=%s · .loc-item.is-prep(#eaf7ed · 4px #2e7d32) · .is-prep.on(파란 테두리 + #e1f2e6)' % VER,
            ('app.js?v=' + VER) in al and ('style.css?v=' + VER) in al and 'id="locFloatBar"' in al
            and '.loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}' in css
            and '.loc-item.is-prep.on{border-color:var(--blue);border-left-color:#2e7d32;background:#e1f2e6;box-shadow:0 0 0 2px rgba(28,111,184,.2)}' in css
            and css.find('.loc-item.on{border-color:var(--blue);background:#f3f8ff') < css.find('.loc-item.is-prep{')
            and css.find('.loc-item.is-prep:hover{') < css.find('.loc-item.is-prep.on{'), (len(al), len(css)))
    except Exception as e:
        chk('배포 파일 확인', False, e)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        blocked = []

        def guard(route):
            if route.request.method == 'GET':
                route.continue_()
            else:
                blocked.append(route.request.method + ' ' + route.request.url.split('?')[0])
                route.fulfill(status=200, content_type='application/json', body='[]')
        ctx.route(re.compile(r'/rest/v1/'), guard)
        errs = []
        pg = ctx.new_page()
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        os.makedirs(OUT, exist_ok=True)

        pg.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(600)
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-loc — app.js?v=%s · 공용 서버 연결(v%s) · 저장 중 아님 · 기본 회차 2026-12-28' % (VER, sync.get('version')),
            (VER in (src or '')) and sync.get('online') and not sync.get('saving') and sync.get('version') == v0
            and pg.evaluate("SEOSAN_VERIFY.locWeek()") == WK, (src, sync.get('version'), pg.evaluate("SEOSAN_VERIFY.locWeek()")))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(700)

        # ---------- 정순 순서 ----------
        it = dom_items(pg)
        ids = [x['id'] for x in it]
        chk('라이브 정순 목록 순서 — 일반 광고건 %d건 먼저 + 공문 %d건 맨 뒤 (총 %d건 · 공용 상태에서 독립 계산한 기대 순서와 일치)' % (normal_n, offs_n, len(exp_fwd)),
            ids == exp_ids_fwd, (len(ids), ids[:4], ids[normal_n - 2:normal_n + 3]))
        chk('라이브 공문 건이 모두 목록 뒤쪽 — 첫 공문 %d번째(1-based %d) 이후 전부 공문 · 그 앞에 공문 없음' % (normal_n + 1, normal_n + 1),
            ids[normal_n:] == [a['id'] for a in exp_fwd[normal_n:]]
            and all(sid in offs_ids for sid in ids[normal_n:])
            and not any(sid in offs_ids for sid in ids[:normal_n]), ids[normal_n - 1:normal_n + 2])
        chk('라이브 순번 — 1…%d 이 DOM 순서대로 (공문 건도 그 순서 번호)' % len(it),
            all(x['name'].startswith('%d. ' % (i + 1)) for i, x in enumerate(it))
            and it[normal_n]['name'].startswith('%d. ' % (normal_n + 1)), [x['name'] for x in it[normal_n - 1:normal_n + 2]])

        # ---------- is-prep 색상 강조 ----------
        prep_dom = [x['id'] for x in it if x['prep']]
        chk('라이브 .is-prep — DOM %d건 = 공용 상태의 locPrep %d건 · locPrep 항목에만' % (len(prep_dom), len(prep_ids)),
            len(prep_dom) == len(prep_ids) and set(prep_dom) == set(prep_ids), (prep_dom[:4], prep_ids[:4]))
        prep_items = [x for x in it if x['prep']]
        norm_items = [x for x in it if not x['prep']]
        on_item = [x for x in it if x['on']]
        p0 = ([x for x in prep_items if not x['on']] or prep_items)[0]
        n0 = ([x for x in norm_items if not x['on']] or norm_items)[0]
        prgb = parse_rgb(p0['bg'])
        chk('라이브 is-prep 실제 background-color %s (#eaf7ed) vs 일반 %s (#ffffff) — 다르고 녹색 계열(g > r, g > b)' % (p0['bg'], n0['bg']),
            p0['bg'] == rgb('#eaf7ed') and n0['bg'] == rgb('#ffffff') and prgb[1] > prgb[0] and prgb[1] > prgb[2]
            and all(x['bg'] == (rgb('#e1f2e6') if x['on'] else rgb('#eaf7ed')) for x in prep_items)
            and all(x['bg'] == (rgb('#f3f8ff') if x['on'] else rgb('#ffffff')) for x in norm_items), (p0['bg'], n0['bg']))
        chk('라이브 is-prep 왼쪽 초록 강조선 — border-left 4px · %s (#2e7d32) · 일반 항목은 1px' % p0['blc'],
            all(x['blw'] == 4 and x['blc'] == rgb('#2e7d32') for x in prep_items)
            and all(x['blw'] == 1 for x in norm_items), (p0['blw'], p0['blc'], n0['blw']))

        # ---------- 선택 + is-prep ----------
        BLUE = rgb('#1d5fd6')
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", p0['id'])
        pg.wait_for_timeout(400)
        it2 = dom_items(pg)
        on_prep = [x for x in it2 if x['id'] == p0['id']][0]
        onp = parse_rgb(on_prep['bg'])
        chk('라이브 선택+사전준비(.is-prep.on) — .on 함께 · 초록 배경 %s(g>r,b) · 왼쪽 초록선 4px %s · 파란 선택 테두리 %s · 선택 그림자 있음' % (
            on_prep['bg'], on_prep['blc'], on_prep['btc']),
            on_prep['on'] and on_prep['prep'] and on_prep['bg'] == rgb('#e1f2e6') and onp[1] > onp[0] and onp[1] > onp[2]
            and on_prep['blw'] == 4 and on_prep['blc'] == rgb('#2e7d32') and on_prep['btc'] == BLUE
            and on_prep['bs'] not in ('none', ''), (on_prep['cls'], on_prep['bg'], on_prep['blc'], on_prep['btc'], on_prep['bs']))
        chk('라이브 선택+사전준비는 선택 아님 사전준비와 구분 — 배경 %s ≠ %s · 그림자·파란 테두리로 선택 구분' % (on_prep['bg'], p0['bg']),
            on_prep['bg'] != p0['bg'] and on_prep['bs'] not in ('none', '') and p0['bs'] == 'none' and on_prep['btc'] != p0['btc'],
            (on_prep['bg'], p0['bg'], p0['bs']))
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", n0['id'])
        pg.wait_for_timeout(400)
        it3 = dom_items(pg)
        on_norm = [x for x in it3 if x['id'] == n0['id']][0]
        chk('라이브 일반 항목 선택(.loc-item.on) 그대로 — 연파랑 배경 %s · 파란 테두리 %s · 그림자 · is-prep 아님' % (on_norm['bg'], on_norm['btc']),
            on_norm['on'] and not on_norm['prep'] and on_norm['bg'] == rgb('#f3f8ff') and on_norm['btc'] == BLUE
            and on_norm['bs'] not in ('none', '') and on_norm['blw'] == 1, (on_norm['bg'], on_norm['btc'], on_norm['blw']))

        # ---------- 누적 ----------
        cums = [x['cum'] for x in it3]
        exp_cum, ok_cum = 0, True
        for x, a in zip(it3, exp_fwd):
            exp_cum += len(rows_of(a))
            if x['cum'] != exp_cum or abs(float(x['pct']) - round(exp_cum / total_rows * 1000) / 10) > 0.051:
                ok_cum = False
        chk('라이브 정순 누적 매수·퍼센트 — 위에서부터 누적(단조 증가) · 마지막 건 %d매 (%.1f%%) = 100.0%%' % (cums[-1], float(it3[-1]['pct'])),
            ok_cum and cums[-1] == total_rows and float(it3[-1]['pct']) == 100.0
            and all(cums[i] < cums[i + 1] for i in range(len(cums) - 1))
            and ('누적 %d매 (100.0%%)' % total_rows) in it3[-1]['sub'], (cums[-3:], it3[-1]['pct']))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r175_list_fwd.png'))

        # ---------- 역순 ----------
        pg.click('#locFloatBar [data-locapprev="1"]')
        pg.wait_for_timeout(450)
        it_rev = dom_items(pg)
        ids_rev = [x['id'] for x in it_rev]
        chk('라이브 역순([광고건 ↕ 역순]) — 일반 %d건 역순 · 공문 %d건 역순이되 계속 맨 뒤 (총 %d건)' % (normal_n, offs_n, len(exp_rev)),
            ids_rev == exp_ids_rev and pg.evaluate("SEOSAN_VERIFY.locAppRev()") is True
            and ids_rev[:normal_n] == list(reversed([a['id'] for a in exp_fwd[:normal_n]]))
            and ids_rev[normal_n:] == list(reversed([a['id'] for a in exp_fwd[normal_n:]])),
            (len(ids_rev), ids_rev[:3], ids_rev[normal_n - 1:normal_n + 2]))
        chk('라이브 역순에서도 공문 건이 모두 목록 뒤쪽 — %d번째 이후 전부 공문' % (normal_n + 1),
            all(sid in offs_ids for sid in ids_rev[normal_n:]) and not any(sid in offs_ids for sid in ids_rev[:normal_n]),
            ids_rev[normal_n - 1:normal_n + 2])
        prep_rev = [x['id'] for x in it_rev if x['prep']]
        cums_r = [x['cum'] for x in it_rev]
        exp_cum, ok_cum = 0, True
        for x, a in zip(it_rev, exp_rev):
            exp_cum += len(rows_of(a))
            if x['cum'] != exp_cum or abs(float(x['pct']) - round(exp_cum / total_rows * 1000) / 10) > 0.051:
                ok_cum = False
        chk('라이브 역순 — .is-prep %d건 그대로(초록 %s) · 누적도 새 순서(일반 역순 → 공문 역순)대로 · 마지막 %d매 (%.1f%%) 100.0%%' % (
            len(prep_rev), rgb('#eaf7ed'), cums_r[-1], float(it_rev[-1]['pct'])),
            set(prep_rev) == set(prep_ids)
            and all(x['bg'] == (rgb('#e1f2e6') if x['on'] else rgb('#eaf7ed')) and x['blw'] == 4 and x['blc'] == rgb('#2e7d32') for x in it_rev if x['prep'])
            and ok_cum and cums_r[-1] == total_rows and float(it_rev[-1]['pct']) == 100.0
            and all(cums_r[i] < cums_r[i + 1] for i in range(len(cums_r) - 1)), (prep_rev[:4], cums_r[-3:]))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r175_list_rev.png'))
        pg.click('#locFloatBar [data-locapprev="0"]')
        pg.wait_for_timeout(450)
        chk('라이브 정순 복귀 — 역순 전과 같은 순서 · 공문 뒤쪽 유지',
            [x['id'] for x in dom_items(pg)] == ids and pg.evaluate("SEOSAN_VERIFY.locAppRev()") is False)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r175_list.png'))

        chk('라이브 데스크톱 콘솔 오류 0', len(errs) == 0, errs[:5])

        # ---------- 모바일 390 ----------
        ctx2 = br.new_context(viewport={'width': 390, 'height': 844})
        blocked2 = []

        def guard2(route):
            if route.request.method == 'GET':
                route.continue_()
            else:
                blocked2.append(route.request.method)
                route.fulfill(status=200, content_type='application/json', body='[]')
        ctx2.route(re.compile(r'/rest/v1/'), guard2)
        errs2 = []
        pg2 = ctx2.new_page()
        pg2.on('console', lambda m: errs2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg2.on('pageerror', lambda e: errs2.append('pageerror: ' + str(e)))
        pg2.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg2)
        pg2.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg2.wait_for_timeout(700)
        itm = dom_items(pg2)
        sw = pg2.evaluate("document.documentElement.scrollWidth")
        chk('라이브 모바일 390px — 정순 순서 일반 먼저·공문 뒤 · is-prep %d건 초록 배경(#eaf7ed, 선택 .on 은 #e1f2e6) · 왼쪽 초록선 4px · 가로 넘침 %d' % (
            len([x for x in itm if x['prep']]), sw),
            [x['id'] for x in itm] == exp_ids_fwd and len([x for x in itm if x['prep']]) == len(prep_ids)
            and all(x['bg'] == (rgb('#e1f2e6') if x['on'] else rgb('#eaf7ed')) and x['blw'] == 4 and x['blc'] == rgb('#2e7d32') for x in itm if x['prep'])
            and sw <= 390, (len(itm), sw))
        pg2.click('#locFloatBar [data-locapprev="1"]')
        pg2.wait_for_timeout(450)
        chk('라이브 모바일 390px 역순 — 일반 역순 + 공문 역순 뒤쪽 유지',
            [x['id'] for x in dom_items(pg2)] == exp_ids_rev, [x['id'] for x in dom_items(pg2)][normal_n - 1:normal_n + 2])
        pg2.screenshot(path=os.path.join(OUT, 'live_admin-loc_r175_mobile.png'))
        chk('라이브 모바일 390px 콘솔 오류 0', len(errs2) == 0, errs2[:3])
        ctx2.close()
        ctx.close()

        nblock = len(blocked) + len(blocked2)
        chk('라이브 읽기 전용 — 비GET 요청 차단(%d건)' % nblock,
            nblock >= 1 and all(b.split(' ')[0] in ('POST', 'PATCH') for b in blocked) and all(b in ('POST', 'PATCH') for b in blocked2),
            (blocked[:4], blocked2[:4]))
        br.close()

    try:
        row1 = rest()
        a1 = rest_audit_top()
        chk('라이브 읽기 전용 회귀 — 공용 DB version %s 그대로 · state 해시 그대로 · 감사 로그 최신 id %s 그대로' % (v0, a0),
            row1['version'] == v0 and state_hash(row1['state']) == h0 and a1 == a0,
            (row1['version'], v0, state_hash(row1['state'])[:12], h0[:12], a1, a0))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r175 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
