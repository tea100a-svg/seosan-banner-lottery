# -*- coding: utf-8 -*-
"""r176 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

  · 배포 app.js — renderLocDetail(): (i + 1) % 5 === 0 인 데이터 행 tr 에 loc-row-5 클래스
  · 배포 style.css — .loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important; …}
    · @media print body.print-loc .loc-table tr.loc-row-5 td{…}
  · 라이브 2026-12-28 주차 — 20줄 이상 광고건(공용 상태에서 독립 계산 · 최대 행 수 광고건)에서
    5·10·15·20…번째 행 모든 칸 border-bottom 이 일반 행(1px · #e2e8f2)과 다르게 굵고(계산 2px · CSS 2.5px) 진한 #475569
    · 요일 행 배경(월·화·수) 위에서도 같은 구분선 · 마지막 행이 5의 배수 아닌 건(21·22행 등)은 5n 행만
    · 인쇄(printLoc → @media print + body.print-loc) — 같은 굵기·색 · 인쇄 색 보정 exact · PDF #475569 구분선
  · 모바일 390px — 5n 행 구분선 유지 · 가로 넘침 0
  · 콘솔 오류 0 · 공용 DB version·audit·state 해시 변화 없음

    python3 seosan-banner-lottery/_deploy/verify_live_r176.py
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
VER = '20261226r176'
OUT = '/workspace/seosan-banner-lottery/evidence/r176'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
RID = '2026-W51'
WK = '2026-12-28'
SEP = '#475569'
SEP_RGB = 'rgb(71, 85, 105)'
LINE_RGB = 'rgb(226, 232, 242)'
DAY_BG = {'mon': 'rgb(251, 233, 220)', 'tue': 'rgb(231, 242, 222)', 'wed': 'rgb(225, 238, 249)'}

DOM_ROWS = """() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map((tr, i) => {
  const tds = Array.from(tr.children);
  const cs = tds.map(td => getComputedStyle(td));
  return { idx: i + 1, cls: tr.className, has5: tr.classList.contains('loc-row-5'), ntd: tds.length,
    day: tr.classList.contains('d-mon') ? 'mon' : (tr.classList.contains('d-tue') ? 'tue' : (tr.classList.contains('d-wed') ? 'wed' : '')),
    w: cs.map(c => parseFloat(c.borderBottomWidth)), c: cs.map(c => c.borderBottomColor), s: cs.map(c => c.borderBottomStyle),
    bg: cs.map(c => c.backgroundColor),
    pca: cs.map(c => (c.getPropertyValue('print-color-adjust') || c.getPropertyValue('-webkit-print-color-adjust') || '').trim()),
    fsz: cs.map(c => parseFloat(c.fontSize)) };
})"""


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


def parse_rgb(s):
    m = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)', s or '')
    return tuple(int(x) for x in m.groups()) if m else None


def row_ok(r):
    return r['has5'] and all(w >= 2 for w in r['w']) and all(c == SEP_RGB for c in r['c']) and all(s == 'solid' for s in r['s'])


def row_normal(r):
    return (not r['has5']) and all(w == 1 for w in r['w']) and all(c == LINE_RGB for c in r['c'])


def row_last(r):
    return (not r['has5']) and all(w == 0 for w in r['w'])


def wait_sync(pg, timeout=40000):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online && !s.saving; }", timeout=timeout)
    except Exception:
        pass


def pick(pg, app_id, settle=400):
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", app_id)
    pg.wait_for_timeout(settle)


def main():
    row0 = rest()
    v0 = row0['version']
    h0 = state_hash(row0['state'])
    a0 = rest_audit_top()
    print('server before: version %s · audit top id %s' % (v0, a0))

    st = row0['state']
    wk = week_apps(st)
    wk_sorted = sorted(wk, key=lambda a: (-len(rows_of(a)), str(a.get('id'))))
    big = wk_sorted[0]
    big_n = len(rows_of(big))
    pg24 = [a for a in wk_sorted if len(rows_of(a)) >= 5 and len(rows_of(a)) % 5 != 0]
    alt = pg24[0] if pg24 else None
    alt_n = len(rows_of(alt)) if alt else 0
    print('state: week apps %d · rows %d' % (len(wk), sum(len(rows_of(a)) for a in wk)))
    print('target: %s %s %d행 · alt: %s' % (big['id'], big.get('company'), big_n, (alt.get('company') + ' %d행' % alt_n) if alt else '없음'))

    # 배포 정적 파일
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            al = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            css = r.read().decode('utf-8', 'replace')
        base_rule = '.loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}'
        print_rule = 'body.print-loc .loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}'
        chk('배포 app.js — r176 renderLocDetail(): row5 = ((i + 1) % 5 === 0) · tr 에 loc-row-5 클래스 · r175 기능 유지',
            'var row5 = ((i + 1) % 5 === 0);' in js
            and "(rowOn ? ' addr-open' : '') + (row5 ? ' loc-row-5' : '')" in js
            and 'var locNormal = [], locOffs = [];' in js
            and 'return locNormal.concat(locOffs);' in js
            and "'<button type=\"button\" class=\"loc-item' + (a.locPrep ? ' is-prep' : '') + (a.id === ui.locSel ? ' on' : '')" in js
            and 'function locFloatSpaceSync()' in js and 'function locDefaultWeek()' in js, len(js))
        chk('배포 admin-loc.html · style.css — app.js?v=%s · 5줄 구분선 규칙(2.5px solid %s !important) · 인쇄 규칙 · r175 .is-prep 유지' % (VER, SEP),
            ('app.js?v=' + VER) in al and ('style.css?v=' + VER) in al and 'id="locFloatBar"' in al
            and base_rule in css and print_rule in css
            and '.loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}' in css
            and '.loc-table tr.d-mon td{background:#fbe9dc}' in css
            and '.loc-table tr.d-tue td{background:#e7f2de}' in css
            and '.loc-table tr.d-wed td{background:#e1eef9}' in css, (len(al), len(css)))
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
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-loc — app.js?v=%s · 공용 서버 연결(v%s) · 저장 중 아님 · 기본 회차 2026-12-28' % (VER, sync.get('version')),
            (VER in (src or '')) and sync.get('online') and not sync.get('saving') and sync.get('version') == v0
            and pg.evaluate("SEOSAN_VERIFY.locWeek()") == WK, (src, sync.get('version'), pg.evaluate("SEOSAN_VERIFY.locWeek()")))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(600)

        # ---------- 대상 광고건 ----------
        pick(pg, big['id'], 550)
        rs = pg.evaluate(DOM_ROWS)
        marks = [r['idx'] for r in rs if r['has5']]
        want = [i for i in range(1, big_n + 1) if i % 5 == 0]
        chk('라이브 대상 광고건(%s · %d행) — DOM %d행 = 기대 %d행 · 5·10·15·20…번째 행에만 loc-row-5 %s' % (
            big.get('company'), big_n, len(rs), big_n, marks),
            big_n >= 20 and len(rs) == big_n and marks == want and want[:4] == [5, 10, 15, 20]
            and all(r['has5'] == (r['idx'] % 5 == 0) for r in rs), (len(rs), marks, want))
        seps = [r for r in rs if r['has5']]
        normals = [r for r in rs if not r['has5']]
        sep_c = [r for r in seps if r['idx'] in (5, 10, 15, 20)]
        chk('라이브 화면 — 5n 행 border-bottom 계산 %s px · %s (#475569) solid vs 일반 행 %s px · %s (#e2e8f2) · 6칸 모두 같음' % (
            sep_c[0]['w'][0] if sep_c else '?', sep_c[0]['c'][0] if sep_c else '?',
            normals[0]['w'][0] if normals else '?', normals[0]['c'][0] if normals else '?'),
            len(sep_c) == 4 and all(row_ok(r) and r['ntd'] == 6 and len(set(r['w'])) == 1 and len(set(r['c'])) == 1 for r in seps)
            and all(row_normal(r) and r['ntd'] == 6 for r in normals)
            and all(r['w'][0] > normals[0]['w'][0] for r in sep_c)
            and all(parse_rgb(r['c'][0])[0] < parse_rgb(normals[0]['c'][0])[0] - 100 for r in sep_c),
            ([(r['idx'], r['w'][0], r['c'][0]) for r in sep_c], (normals[0]['w'][0], normals[0]['c'][0])))
        days_in_sep = {}
        for r in seps:
            days_in_sep.setdefault(r['day'], []).append(r['idx'])
        chk('라이브 요일 배경(월·화·수) 위에서도 구분선 — 5n 행 요일 분포 %s · 배경은 요일 색 유지 · 테두리 #475569' % (days_in_sep,),
            len([d for d in days_in_sep if d]) >= 2
            and all(row_ok(r) and all(bg == DAY_BG.get(r['day']) for bg in r['bg']) for r in seps if r['day']),
            (days_in_sep, [(r['idx'], r['day'], r['bg'][0], r['c'][0]) for r in seps[:4]]))
        try:
            pg.evaluate("document.querySelector('#locDetail table.loc-table').scrollIntoView({block:'start'})")
            pg.wait_for_timeout(250)
            el = pg.query_selector('#locDetail table.loc-table')
            if el:
                el.screenshot(path=os.path.join(OUT, 'live_admin-loc_r176_table.png'))
            pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r176_full.png'))
        except Exception:
            pass

        # ---------- 마지막 행이 5의 배수 아닌 광고건 ----------
        if alt:
            pick(pg, alt['id'], 450)
            ra = pg.evaluate(DOM_ROWS)
            am = [r['idx'] for r in ra if r['has5']]
            wa = [i for i in range(1, alt_n + 1) if i % 5 == 0]
            chk('라이브 마지막 행이 5의 배수 아닌 광고건(%s · %d행) — 5n 행만 %s · 마지막 %d행 loc-row-5 아님(last-child 0px)' % (
                alt.get('company'), alt_n, am, alt_n),
                len(ra) == alt_n and am == wa and len(am) == alt_n // 5
                and all(row_ok(r) for r in ra if r['has5']) and row_last(ra[-1])
                and all(row_normal(r) for r in ra[:-1] if not r['has5']),
                (len(ra), am, wa, ra[-1]['w']))
        else:
            chk('라이브 마지막 행이 5의 배수 아닌 광고건 없음 — 건너뜀', True)

        # ---------- 인쇄 ----------
        pick(pg, big['id'], 400)
        pg.evaluate("(id) => SEOSAN_VERIFY.locPrint(id)", big['id'])
        pg.wait_for_timeout(90)
        rule = pg.evaluate("document.getElementById('printPageRule').textContent")
        bcls = pg.evaluate("document.body.className")
        pg.emulate_media(media='print')
        pg.wait_for_timeout(120)
        pr = pg.evaluate(DOM_ROWS)
        pmarks = [r['idx'] for r in pr if r['has5']]
        pseps = [r for r in pr if r['has5']]
        pnorm = [r for r in pr if not r['has5']]
        chk('라이브 인쇄(printLoc) — @page A4 세로 · body.print-loc · 5n 행 loc-row-5 %s 유지' % pmarks,
            '@page{size:A4 portrait;margin:8mm}' in rule and 'print-loc' in bcls
            and len(pr) == big_n and pmarks == want, (rule, bcls, len(pr), pmarks[:6]))
        chk('라이브 인쇄 표 — 5n 행 border-bottom 계산 %s px · %s (#475569) solid · 인쇄 색 보정 exact · 일반 행 1px %s' % (
            pseps[0]['w'][0] if pseps else '?', pseps[0]['c'][0] if pseps else '?', pnorm[0]['c'][0] if pnorm else '?'),
            len(pseps) == len(want) and all(row_ok(r) and r['ntd'] == 6 for r in pseps)
            and all(row_normal(r) for r in pnorm)
            and all(r['w'][0] > pnorm[0]['w'][0] for r in pseps)
            and all(all(x == 'exact' for x in r['pca']) for r in pseps)
            and abs(pseps[0]['fsz'][0] - 9.5) < 0.1,
            ([(r['idx'], r['w'][0], r['c'][0], r['pca'][0], r['fsz'][0]) for r in pseps[:4]],
             (pnorm[0]['w'][0], pnorm[0]['c'][0])))
        chk('라이브 인쇄 표 — 요일 배경 위 5n 행도 같은 구분선(색·두께) · 배경 유지',
            all(row_ok(r) and all(bg == DAY_BG.get(r['day']) for bg in r['bg']) for r in pseps if r['day']),
            [(r['idx'], r['day'], r['bg'][0]) for r in pseps[:4]])
        pg.evaluate("document.body.classList.add('print-loc')")
        pdf = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
        pdfpath = os.path.join(OUT, 'live_admin-loc_r176_print.pdf')
        open(pdfpath, 'wb').write(pdf)
        npages, pdf_lines, page1_lines, pdf_eff, pdf_dups, pdf_txt = 0, [], 0, 0, 0, ''
        try:
            import fitz
            d = fitz.open(pdfpath)
            npages = d.page_count
            pdf_txt = ''.join(pg_i.get_text() for pg_i in d)
            tgt = (round(71 / 255, 3), round(85 / 255, 3), round(105 / 255, 3))
            for pi, page in enumerate(d):
                segs = {}
                for dr in page.get_drawings():
                    fl = dr.get('fill')
                    if fl and tuple(round(v, 3) for v in fl) == tgt:
                        rc = dr['rect']
                        segs.setdefault(round(rc.y0, 1), []).append((round(rc.x0, 1), round(rc.x1, 1), round(rc.height, 2)))
                for y in sorted(segs):
                    arr = sorted(segs[y])
                    pdf_lines.append({'page': pi + 1, 'y': y, 'segs': len(arr), 'w': sum(x[1] - x[0] for x in arr),
                                      'h': arr[0][2], 'x0': arr[0][0], 'x1': arr[-1][1]})
                    if pi == 0:
                        page1_lines += 1
                if pi == 0:
                    page.get_pixmap(dpi=110).save(os.path.join(OUT, 'live_admin-loc_r176_print_p1.png'))
            d.close()
            for i in range(npages - 1):
                a = [l for l in pdf_lines if l['page'] == i + 1]
                b = [l for l in pdf_lines if l['page'] == i + 2]
                if a and b and a[-1]['h'] < 1.2 and a[-1]['y'] > 740 and b[0]['y'] < 100 and b[0]['h'] >= 1.2:
                    pdf_dups += 1
            pdf_eff = len(pdf_lines) - pdf_dups
        except Exception as e:
            pdf_txt = 'ERR ' + str(e)
        chk('라이브 인쇄 PDF — A4 %d쪽 · #475569 가로 구분선 %d줄(경계 중복 %d 보정 후 %d = 30행의 6줄) · 줄마다 6칸 이어짐(폭 ~516pt) · 1쪽 %d줄' % (
            npages, len(pdf_lines), pdf_dups, pdf_eff, page1_lines),
            npages >= 1 and pdf_eff == len(want) and page1_lines >= 2
            and all(l['segs'] == 6 and l['w'] >= 450 and 0.5 <= l['h'] <= 2.0 for l in pdf_lines)
            and all(l['h'] >= 1.2 for l in pdf_lines if l['page'] > 1 and l['y'] < 100)
            and '~' in pdf_txt and ('설치코스' in pdf_txt or '게시' in pdf_txt),
            (npages, len(pdf_lines), pdf_dups, pdf_eff, page1_lines, pdf_lines[:4], pdf_txt[:80]))
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(700)
        chk('라이브 인쇄 해제 정리 — body.print-loc 제거 · @page 규칙 비움 · 화면 5n 행 구분선 유지',
            'print-loc' not in pg.evaluate("document.body.className")
            and pg.evaluate("document.getElementById('printPageRule').textContent") == ''
            and all(row_ok(r) for r in pg.evaluate(DOM_ROWS) if r['has5']))
        chk('라이브 데스크톱 콘솔 오류 0', len(errs) == 0, errs[:5])

        # ---------- 모바일 390 ----------
        ctx2 = br.new_context(viewport={'width': 390, 'height': 844})
        blocked2 = []

        def guard2(route):
            if route.request.method == 'GET':
                route.continue_()
            else:
                blocked2.append(route.request.method + ' ' + route.request.url.split('?')[0])
                route.fulfill(status=200, content_type='application/json', body='[]')
        ctx2.route(re.compile(r'/rest/v1/'), guard2)
        errs2 = []
        pg2 = ctx2.new_page()
        pg2.on('console', lambda m: errs2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg2.on('pageerror', lambda e: errs2.append('pageerror: ' + str(e)))
        pg2.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg2)
        pg2.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg2.wait_for_timeout(600)
        pick(pg2, big['id'], 450)
        rm = pg2.evaluate(DOM_ROWS)
        sw = pg2.evaluate("document.documentElement.scrollWidth")
        mmarks = [r['idx'] for r in rm if r['has5']]
        chk('라이브 모바일 390px — %d행 · 5n 행 %s 구분선(계산 %s px · #475569) · 일반 1px · 가로 넘침 %d' % (
            len(rm), mmarks[:6], rm[4]['w'][0] if len(rm) >= 5 else '?', sw),
            len(rm) == big_n and mmarks == want
            and all(row_ok(r) for r in rm if r['has5'])
            and all(row_normal(r) for r in rm[:-1] if not r['has5'])
            and (row_ok(rm[-1]) if rm[-1]['has5'] else row_last(rm[-1]))
            and sw <= 390, (len(rm), mmarks[:6], sw))
        pg2.screenshot(path=os.path.join(OUT, 'live_admin-loc_r176_mobile.png'))
        chk('라이브 모바일 390px 콘솔 오류 0', len(errs2) == 0, errs2[:3])
        ctx2.close()
        ctx.close()

        nblock = len(blocked) + len(blocked2)
        chk('라이브 읽기 전용 — 비GET 요청 차단(%d건)' % nblock,
            nblock >= 1 and all(b.split(' ')[0] in ('POST', 'PATCH') for b in blocked)
            and all(b.split(' ')[0] in ('POST', 'PATCH') for b in blocked2),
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
    print('\n=== r176 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
