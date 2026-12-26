# -*- coding: utf-8 -*-
"""r174 검증 — 게시위치 플로팅 바(#locFloatBar)를 화면 최상단으로 이동 · 왼쪽 목록 위 정순/역순(#locRevChips) 삭제 · 설치코스 표 게시기간 날짜 굵은 글씨.

    python3 seosan-banner-lottery/multipage/verify_r174.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261226r174 · 구버전(20261226r173/20261226r172) 잔존 0
 2) style.css — .loc-float{position:fixed;left:50%;top:8px;bottom:auto} · admin-loc 에서만 .site-header{position:relative;top:auto}
    · body[data-page="admin-loc"]{padding-top:var(--loc-float-space,0px)} · r173 하단 여백(main 128px/btnTop 110px/toast 96px/모바일) 제거
    · @media print #locFloatBar display:none !important · body[data-page="admin-loc"]{padding-top:0 !important}
    · .loc-table td.loc-date b{font-weight:800} · #locRevChips CSS 제거
 3) app.js — locFloatSpaceSync(--loc-float-space = 바 높이 + 14) · renderLocFloat 에서 호출 · resize 재측정
    · #locRevChips 렌더링 제거 · 플로팅 바 정순/역순 토글(locFloatRevBtns · data-locapprev/data-locrowrev) 유지
    · 설치코스 표 게시기간 칸 <td class="mono loc-date"><b>…</b></td>
 4) admin-loc.html — #locFloatBar · #locRevChips 없음(전 페이지 없음) · ?v=20261226r174
    · README r174 절 · docs/releases-r174.md · WORK_ORDER_SEQ 108 · EXCEL_SEED_REV 9 유지
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단)]
 5) 스크롤 0px — #locFloatBar position:fixed · top 8px(0<=y<=24) · 가운데 · z-index 65 · 화면 가운데 elementFromPoint = 바 자체
    · 머리말(.site-header) 머리(bottom) ≤ 바 top · 탭(nav.site-nav) top ≥ 바 bottom → 겹침 없음
    · body padding-top = 바 높이 + 14(= top 8 + 여백 6) · tab·로고 요소가 바에 가리지 않음(elementFromPoint)
 6) 스크롤 1100px — 같은 top 8px · viewport 최상단 고정 · 머리말은 스크롤되어 화면 밖(겹침 없음) · elementFromPoint = 바 자체
    · 「맨 위로」(#btnTop) 와 겹침 없음 · .site-header 는 admin-loc 에서만 relative(다른 페이지는 sticky 유지)
 7) r173 하단 여백 원복 — main.main padding-bottom 56px · .to-top bottom 92px · .toast bottom 26px
 8) 중복 버튼 제거 — DOM 에 #locRevChips 없음 · [data-locapprev]/[data-locrowrev] 는 #locFloatBar 안 4개뿐
 9) 최상단 플로팅 바 토글 동작 — [광고건 ↕ 역순] 목록 역순 · [설치지역 ↕ 역순] 상세 표 행 역순 · [정순] 원복
10) 게시기간 날짜 굵은 글씨 — #locDetail td.loc-date b (12/28~01/03 · 12/29~01/04) font-weight 800 (>=700) · 셀 안의 날짜 텍스트 일치
11) 인쇄(@media print · body.print-loc) — 바 display:none · body padding-top 0px · 머리말 static(숨김) · 게시기간 날짜 굵은 글씨 유지
12) 모바일 390px — 바 top 8px · viewport 안(가로 넘침 0) · 머리말 top ≥ 바 bottom · body padding-top = 바 높이 + 14
    · 스크롤 1100px 뒤에도 top 8px · 바 토글 클릭 동작 · #locRevChips 없음 · 기본 회차 2026-12-28
13) 게시위치 기본 회차 locDefaultWeek() — 오늘(2026-12-26 토) 진입만으로 2026-12-28 주차 · 「기본 회차로」 버튼
    · 요일 시나리오(토 12/26→12/28 · 일 12/27→12/28 · 월 12/28→01/04 · 일 01/03→01/04 · 월 01/04→01/11)
14) 설치코스 표 열 순서(화면·인쇄) — 순번 | 설치요일 | 게시장소 | 게시기간(굵은 날짜) | 게시주소·위치설명 | 입고확인
15) 콘솔 오류 0 · 공용 DB 쓰기 차단 · version/state 해시 그대로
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
VER = '20261226r174'
OLD = ['20261226r173', '20261226r172']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r174')
STATE_ROW = [None]
V0 = [None]
H0 = [None]

VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']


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


def pct(n, d):
    return round(n / d * 1000) / 10 if d else 0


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


def expected_progress(state, rid, wk):
    apps = [a for a in state['apps']
            if a.get('status') not in VOID and (a.get('round') == rid or (a.get('postStart') or '')[:10] == wk)]
    out = {'ids': [a['id'] for a in apps], 'apps': len(apps), 'rows': 0,
           'prepApps': 0, 'prepRows': 0, 'delivApps': 0, 'delivRows': 0, 'rowsById': {}}
    for a in apps:
        rp = rows_of(a)
        out['rowsById'][a['id']] = len(rp)
        if not rp:
            continue
        out['rows'] += len(rp)
        prep = bool(a.get('locPrep'))
        deliv = bool(a.get('delivered'))
        if prep:
            out['prepApps'] += 1
            out['prepRows'] += len(rp)
        if deliv:
            out['delivApps'] += 1
            out['delivRows'] += len(rp)
    out['prepPct'] = pct(out['prepRows'], out['rows'])
    out['delivPct'] = pct(out['delivRows'], out['rows'])
    return out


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
    al = open(os.path.join(ROOT, 'admin-loc.html'), encoding='utf-8').read()
    all_html = {os.path.basename(f): open(f, encoding='utf-8').read() for f in pages}
    with_chip = [k for k, v in all_html.items() if 'locRevChips' in v]
    others = [k for k, v in all_html.items() if k != 'admin-loc.html' and 'locFloatBar' in v]
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r174.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r174.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('style.css — .loc-float 최상단 고정(fixed · left 50% · top 8px · bottom auto · z-index 65)',
        '.loc-float{position:fixed;left:50%;top:8px;bottom:auto;transform:translateX(-50%);z-index:65;' in css
        and '.loc-float{position:fixed;left:50%;bottom:14px' not in css)
    chk('style.css — admin-loc 에서만 머리말 sticky 해제 · body padding-top:var(--loc-float-space,0px)',
        'body[data-page="admin-loc"]{padding-top:var(--loc-float-space,0px)}' in css
        and 'body[data-page="admin-loc"] .site-header{position:relative;top:auto}' in css)
    chk('style.css — r173 하단 여백 원복(main 128px · to-top 110px · toast 96px · 모바일 200/212/180/190/152 제거)',
        'body[data-page="admin-loc"] main.main{padding-bottom:128px}' not in css
        and 'body[data-page="admin-loc"] .to-top{bottom:110px}' not in css
        and 'body[data-page="admin-loc"] .toast{bottom:96px}' not in css
        and 'main.main{padding-bottom:200px}' not in css
        and 'main.main{padding-bottom:212px}' not in css
        and '.to-top{bottom:180px}' not in css and '.to-top{bottom:190px}' not in css
        and '.toast{bottom:152px}' not in css)
    chk('style.css — 인쇄(@media print) #locFloatBar display:none !important · body padding-top:0 !important · 머리말 static',
        '#locFloatBar,.loc-float{display:none !important;visibility:hidden !important}' in css
        and 'body.print-loc #locFloatBar{display:none !important}' in css
        and 'body[data-page="admin-loc"]{padding-top:0 !important}' in css
        and 'body[data-page="admin-loc"] .site-header{position:static !important}' in css)
    chk('style.css — 게시기간 날짜 굵은 글씨 .loc-table td.loc-date b{font-weight:800} · #locRevChips CSS 제거',
        '.loc-table td.loc-date b{font-weight:800;' in css
        and '.loc-rev-chips{' not in css and '.loc-rev-grp{' not in css and '.loc-rev-lbl{' not in css)

    chk('app.js — locFloatSpaceSync(): 바 높이 + 14px → --loc-float-space · 0px(빈 바) · renderLocFloat 호출 · resize 재측정',
        'function locFloatSpaceSync()' in app
        and "document.documentElement.style.setProperty('--loc-float-space', h ? (h + 14) + 'px' : '0px');" in app
        and "var h = box.offsetHeight || 0;" in app
        and 'locFloatSpaceSync();\n    if (!locFloatResizeBound) {' in app
        and "window.addEventListener('resize', function () {" in app
        and 'locFloatResizeT = setTimeout(locFloatSpaceSync, 80);' in app)
    chk('app.js — #locRevChips 렌더링 제거(문자열 없음) · 플로팅 바 정순/역순 토글(locFloatRevBtns · data-locapprev/data-locrowrev) 유지',
        'locRevChips' not in app
        and "locFloatRevBtns('data-locapprev', ui.locAppRev)" in app
        and "locFloatRevBtns('data-locrowrev', ui.locRowRev)" in app
        and "box.querySelector('[data-locapprev]')" not in app)
    chk('app.js — 설치코스 표 게시기간 칸 <td class="mono loc-date"><b>기간</b></td> · 열 순서: 게시장소 바로 다음이 게시기간 · 그 뒤 게시주소·입고확인 (헤더·행 동일)',
        "<td class=\"mono loc-date\" title=\"' + esc(r.periodFull + ' (' + wd(r.start) + '~' + wd(r.end) + ')' + (r.explicitPeriod ? ' · 공문 기간' : '')) + '\"><b>' + esc(r.period) + '</b></td>' +" in app
        and "<th style=\"width:44px\">순번</th><th style=\"width:52px\">설치요일</th><th class=\"loc-place-th\">게시장소</th>' +" in app
        and "<th class=\"loc-date-th\" style=\"width:150px\">게시기간</th><th class=\"loc-addr\">게시주소 · 위치설명</th><th class=\"loc-deliver-th\" style=\"width:122px\">입고확인</th></tr></thead><tbody>" in app
        and app.find('class="loc-place"><b>') < app.find('class="mono loc-date"') < app.find('class="loc-addr"><span class="loc-addr-dong"')
        and 'function printLoc(id)' in app)
    chk('app.js — 게시위치 기본 회차 locDefaultWeek() = addDays(weekStartOf(getNowISO()), 7) · realignCalendar ui.locWeek · locWeekStart 폴백 · #btnLocWeekNow · syncWeekSelectEl homeWk',
        'function locDefaultWeek()' in app and 'return addDays(weekStartOf(getNowISO()), 7);' in app
        and 'ui.locWeek = locDefaultWeek();' in app and 'function locWeekStart() { return weekStartOf(ui.locWeek || locDefaultWeek()); }' in app
        and "onEl('#btnLocWeekNow', 'click', function () {\n      ui.locWeek = locDefaultWeek();" in app
        and 'function syncWeekSelectEl(selEl, badgeEl, nowBtnEl, curWk, homeWk)' in app
        and "var home = homeWk ? weekStartOf(homeWk) : live;" in app
        and "if (nowBtnEl) nowBtnEl.style.display = (wk === home) ? 'none' : '';" in app
        and "syncWeekSelectEl($('#locWeekSelect'), $('#locWeekBadge'), $('#btnLocWeekNow'), wk, locDefaultWeek());" in app
        and "if (PAGE === 'admin-loc') renderLoc();" in app)
    chk('admin-loc.html — #btnLocWeekNow 「기본 회차로」 버튼',
        'id="btnLocWeekNow"' in al and '기본 회차로</button>' in al and '이번 회차로</button>' not in al)
    wseq = re.findall(r"'([^']+)'", app[app.find('var WORK_ORDER_SEQ = ['):app.find('];', app.find('var WORK_ORDER_SEQ = ['))])
    chk('r168 작업지시서 순서 유지 — WORK_ORDER_SEQ 108개 · EXCEL_SEED_REV 9 그대로',
        len(wseq) == 108 and 'var EXCEL_SEED_REV = 9;' in app, len(wseq))
    chk('admin-loc.html — #locFloatBar · #locRevChips 없음(전 33개 페이지에 없음) · ?v=%s · 다른 페이지에 #locFloatBar 없음(%d개)' % (VER, len(others)),
        'id="locFloatBar"' in al and VER in al and not with_chip and 'locRevChips' not in al and not others, (with_chip, others))
    chk('README r174 절 · docs/releases-r174.md · 최상단 이동/중복 버튼 삭제/날짜 굵은 글씨 안내',
        ('r174 개정' in readme) and (VER in readme) and ('releases-r174.md' in readme)
        and ('locFloatBar' in reldoc) and ('최상단' in reldoc) and ('locRevChips' in reldoc) and ('게시기간' in reldoc) and ('굵은' in reldoc))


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


def dom_float(pg):
    return pg.evaluate("""() => {
      const box = document.querySelector('#locFloatBar');
      if (!box) return null;
      const cs = getComputedStyle(box), r = box.getBoundingClientRect();
      const mid = document.elementFromPoint(Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2));
      const btns = Array.from(box.querySelectorAll('button')).map(b => { const br = b.getBoundingClientRect();
        const e = document.elementFromPoint(Math.round(br.left + br.width / 2), Math.round(br.top + br.height / 2));
        return { t: b.textContent.trim(), hit: !!(e && e.closest && e.closest('#locFloatBar')), w: br.width, h: br.height }; });
      const hdr = document.querySelector('header.site-header');
      const tabs = document.querySelector('nav.tabs');
      const topbtn = document.querySelector('#btnTop');
      const rect = el => { if (!el) return null; const x = el.getBoundingClientRect(); return { left: x.left, top: x.top, right: x.right, bottom: x.bottom, width: x.width, height: x.height }; };
      return { pos: cs.position, display: cs.display, z: Number(cs.zIndex) || 0,
        rect: rect(box), hdr: rect(hdr), hdrPos: hdr ? getComputedStyle(hdr).position : '',
        tabs: rect(tabs), topbtn: rect(topbtn), topbtnHidden: !topbtn || topbtn.hasAttribute('hidden') || getComputedStyle(topbtn).display === 'none',
        vw: window.innerWidth, vh: window.innerHeight, scrollY: window.scrollY,
        padTop: parseFloat(getComputedStyle(document.body).paddingTop) || 0,
        varSpace: document.documentElement.style.getPropertyValue('--loc-float-space'),
        scrollW: document.documentElement.scrollWidth,
        txt: box.innerText.replace(/\\s+/g, ' ').trim(),
        inBar: !!(mid && mid.closest && mid.closest('#locFloatBar')), btns,
        revApp: Array.from(box.querySelectorAll('[data-locapprev]')).map(b => b.getAttribute('data-locapprev') + ':' + b.className + ':' + b.getAttribute('aria-pressed')),
        revRow: Array.from(box.querySelectorAll('[data-locrowrev]')).map(b => b.getAttribute('data-locrowrev') + ':' + b.className + ':' + b.getAttribute('aria-pressed')) };
    }""")


def dom_items(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#locList .loc-item')).map(e => ({
      id: e.getAttribute('data-locpick'), rows: Number(e.getAttribute('data-locrows')),
      cum: Number(e.getAttribute('data-loccum')), pct: e.getAttribute('data-loccumpct') }))""")


def dom_places(pg):
    return pg.evaluate("() => Array.from(document.querySelectorAll('#locDetail table tbody tr td.loc-place b')).map(b => b.textContent.trim())")


def dom_dates(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#locDetail table tbody tr')).map(tr => {
      const td = tr.querySelector('td.loc-date'); const b = td ? td.querySelector('b') : null;
      return { hasB: !!b, txt: b ? b.textContent.trim() : (td ? td.textContent.trim() : ''), cell: td ? td.textContent.trim() : '',
        fw: b ? Number(getComputedStyle(b).fontWeight) : (td ? Number(getComputedStyle(td).fontWeight) : 0),
        cellFw: td ? Number(getComputedStyle(td).fontWeight) : 0,
        color: b ? getComputedStyle(b).color : '', fs: b ? parseFloat(getComputedStyle(b).fontSize) : 0 };
    })""")


def dom_dateholder(pg):
    return pg.evaluate("""() => ({
      heads: Array.from(document.querySelectorAll('#locDetail table thead th')).map(th => th.textContent.trim()),
      headsCls: Array.from(document.querySelectorAll('#locDetail table thead th')).map(th => th.className),
      rows: Array.from(document.querySelectorAll('#locDetail table tbody tr')).slice(0, 6).map(tr => Array.from(tr.children).map(td => ({ cls: td.className, txt: td.textContent.replace(/\\s+/g, ' ').trim(),
        bold: td.querySelector('b') ? Number(getComputedStyle(td.querySelector('b')).fontWeight) : Number(getComputedStyle(td).fontWeight) })))
    })""")


def overlap(a, b):
    return not (a['right'] <= b['left'] or b['right'] <= a['left'] or a['bottom'] <= b['top'] or b['bottom'] <= a['top'])


def behavior(browser, base):
    row = STATE_ROW[0]
    st0 = row['state']
    e51 = expected_progress(st0, '2026-W51', '2026-12-28')
    blocked = []

    def make_ctx(vw, vh):
        ctx = browser.new_context(viewport={'width': vw, 'height': vh})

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
        return ctx

    # ══════════ 데스크톱 1440 ══════════
    ctx = make_ctx(1440, 1000)
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

    pg.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
    wait_sync(pg)
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
    chk('admin-loc 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, V0[0]),
        (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0], (src, sync.get('version')))
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(700)

    # ---------- 4) 게시위치 기본 회차 — 오늘(2026-12-26 토) 별도 조작 없이 2026-12-28 주차 ----------
    dflt = pg.evaluate("""() => { const s = document.querySelector('#locWeekSelect'); const sel = s ? s.options[s.selectedIndex] : null;
      const nb = document.querySelector('#btnLocWeekNow');
      return { locWeek: SEOSAN_VERIFY.locWeek(), select: s ? s.value : null, selText: sel ? sel.textContent : '',
        nowDisplay: nb ? getComputedStyle(nb).display : null, info: (document.querySelector('#locInfo') || {}).textContent || '',
        cur: SEOSAN_VERIFY.round().CUR.start }; }""")
    chk('기본 회차 — 오늘(2026-12-26 토) admin-loc 진입만으로 2026-12-28 주차(12월 5주차 · 다음 주 게시)가 기본으로 열림 (CUR %s + 7)' % dflt['cur'],
        dflt['cur'] == '2026-12-21' and dflt['locWeek'] == '2026-12-28' and dflt['select'] == '2026-12-28'
        and '2026년 12월 5주차' in dflt['selText'] and '다음 주 게시' in dflt['selText']
        and ('2026년 12월 5주차' in dflt['info']) and dflt['nowDisplay'] == 'none', dflt)
    chk('기본 회차 내용 — 2026-12-28 주차 %d건 · 게첨 완료 %d/%d매 (%.1f%%) (독립 계산 일치)' % (e51['apps'], e51['prepRows'], e51['rows'], e51['prepPct']),
        ('%d건' % e51['apps']) in dflt['info'] and ('게첨 완료 %d/%d매 (%.1f%%)' % (e51['prepRows'], e51['rows'], e51['prepPct'])) in dflt['info'], dflt['info'])

    # ---------- 4b) 「기본 회차로」 버튼 — 지난 주를 보면 나타나고 누르면 기본 회차(2026-12-28)로 복귀 ----------
    pg.click('#btnLocWeekPrev')
    pg.wait_for_timeout(400)
    prev = pg.evaluate("""() => { const nb = document.querySelector('#btnLocWeekNow'); const s = document.querySelector('#locWeekSelect');
      return { wk: SEOSAN_VERIFY.locWeek(), nowDisplay: nb ? getComputedStyle(nb).display : null, label: nb ? nb.textContent.trim() : '',
        selText: s && s.selectedIndex >= 0 ? s.options[s.selectedIndex].textContent : '' }; }""")
    pg.click('#btnLocWeekNow')
    pg.wait_for_timeout(400)
    back = pg.evaluate("""() => { const nb = document.querySelector('#btnLocWeekNow'); const s = document.querySelector('#locWeekSelect');
      return { wk: SEOSAN_VERIFY.locWeek(), nowDisplay: nb ? getComputedStyle(nb).display : null, select: s ? s.value : null }; }""")
    chk('#btnLocWeekNow 「%s」 — ◀ 이전 → %s 주차 보임·버튼 나타남 → 누르면 기본 회차 2026-12-28 복귀·버튼 숨김' % (prev['label'], prev['wk']),
        prev['wk'] == '2026-12-21' and prev['nowDisplay'] != 'none' and prev['label'] == '기본 회차로'
        and back['wk'] == '2026-12-28' and back['select'] == '2026-12-28' and back['nowDisplay'] == 'none', (prev, back))
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
    pg.wait_for_timeout(400)

    # ---------- 5) 스크롤 0px · 최상단 고정 ----------
    f0 = dom_float(pg)
    chk('스크롤 0px — #locFloatBar position:fixed · top 8px(0~24) · z-index 65 · 가운데 정렬 · viewport 안',
        f0 and f0['pos'] == 'fixed' and f0['display'] != 'none' and f0['z'] == 65
        and 0 <= f0['rect']['top'] <= 24 and abs(f0['rect']['top'] - 8) < 1
        and f0['rect']['left'] >= 0 and f0['rect']['right'] <= f0['vw'] and f0['rect']['bottom'] <= f0['vh']
        and abs((f0['rect']['left'] + f0['rect']['right']) / 2 - f0['vw'] / 2) <= 1
        and f0['rect']['height'] >= 30 and f0['inBar'], f0 and (f0['rect'], f0['inBar']))
    chk('맨 위에서 머리말(.site-header)·탭(nav.site-nav)과 겹치지 않음 — 머리말 top %.1f ≥ 바 bottom %.1f' % (f0['hdr']['top'], f0['rect']['bottom']),
        f0['hdr'] is not None and f0['hdr']['top'] >= f0['rect']['bottom'] - 0.5
        and (f0['tabs'] is None or f0['tabs']['top'] >= f0['rect']['bottom'] - 0.5)
        and not overlap(f0['hdr'], f0['rect']), (f0['hdr'], f0['tabs'], f0['rect']))
    chk('본문 위 여백(body padding-top %.1fpx = 바 높이 %.1f + 14) — --loc-float-space %s · 로고·탭이 바 아래에 그대로' % (
        f0['padTop'], f0['rect']['height'], f0['varSpace']),
        abs(f0['padTop'] - (f0['rect']['height'] + 14)) <= 1.5 and abs(f0['hdr']['top'] - f0['padTop']) <= 1.5
        and f0['varSpace'].strip() == '%.0fpx' % round(f0['rect']['height'] + 14), (f0['padTop'], f0['rect']['height'], f0['varSpace']))
    chk('바 위 버튼 4개(광고건 정순/역순 · 설치지역 정순/역순) 모두 elementFromPoint 로 눌러 닿음 · 화면 가운데가 바 자체',
        f0['inBar'] and len(f0['btns']) == 4 and all(b['hit'] and b['w'] > 20 and b['h'] >= 20 for b in f0['btns'])
        and all(x in f0['txt'] for x in ['광고건', '설치지역', '↕ 정순', '↕ 역순']), f0['btns'])
    p_float = '사전준비 %.1f%% (%d/%d매)' % (e51['prepPct'], e51['prepRows'], e51['rows'])
    d_float = '입고 %.1f%% (%d/%d매)' % (e51['delivPct'], e51['delivRows'], e51['rows'])
    chk('바 문구 — %s · %s · 종료 예정' % (p_float, d_float),
        p_float in f0['txt'] and d_float in f0['txt'] and '⏱️ 종료 예정' in f0['txt'], f0['txt'][:240])

    # ---------- 8) 중복 버튼 제거 ----------
    dup = pg.evaluate("""() => ({
      chips: !!document.querySelector('#locRevChips'),
      all: document.querySelectorAll('[data-locapprev],[data-locrowrev]').length,
      inBar: document.querySelectorAll('#locFloatBar [data-locapprev],#locFloatBar [data-locrowrev]').length,
      outside: Array.from(document.querySelectorAll('[data-locapprev],[data-locrowrev]')).filter(e => !e.closest('#locFloatBar')).length,
      tools: document.querySelector('#locTools, .loc-tools') ? document.querySelector('.loc-tools').children.length : null,
      toolsHtml: document.querySelector('.loc-tools') ? document.querySelector('.loc-tools').innerText.replace(/\\s+/g, ' ').trim() : '' })""")
    chk('왼쪽 목록 위 중복 정순/역순(#locRevChips) 삭제 — DOM 없음 · 토글은 #locFloatBar 안 4개뿐(밖 0개) · 목록 도구줄에 정순/역순 글자 없음',
        (not dup['chips']) and dup['all'] == 4 and dup['inBar'] == 4 and dup['outside'] == 0
        and '정순' not in dup['toolsHtml'] and '역순' not in dup['toolsHtml'], dup)

    # ---------- 6) 스크롤 1100px ----------
    pg.set_viewport_size({'width': 1440, 'height': 600})
    pg.wait_for_timeout(350)
    pg.evaluate("window.scrollTo(0, 1100)")
    pg.wait_for_timeout(350)
    f1 = dom_float(pg)
    chk('스크롤 %dpx — 바는 그대로 top 8px(0~24) · position:fixed · 화면 가운데가 바 자체' % f1['scrollY'],
        f1['scrollY'] >= 1100 and f1['pos'] == 'fixed'
        and abs(f1['rect']['top'] - f0['rect']['top']) < 1 and 0 <= f1['rect']['top'] <= 24
        and f1['rect']['left'] >= 0 and f1['rect']['right'] <= f1['vw'] and f1['inBar'], (f1['scrollY'], f1['rect'], f1['inBar']))
    chk('스크롤 뒤 머리말은 화면 밖(머리말 bottom %.1f ≤ 0) · 바와 겹치지 않음 · 「맨 위로」(#btnTop)와도 겹치지 않음' % f1['hdr']['bottom'],
        f1['hdrPos'] == 'relative' and f1['hdr']['bottom'] <= 0
        and (f1['topbtnHidden'] or f1['topbtn'] is None or not overlap(f1['topbtn'], f1['rect'])), (f1['hdr'], f1['hdrPos'], f1['topbtn']))
    chk('바 버튼 4개 — 스크롤 뒤에도 elementFromPoint 로 눌러 닿음',
        len(f1['btns']) == 4 and all(b['hit'] for b in f1['btns']), f1['btns'])
    shot(pg, 'local_admin-loc_r174_scrolled.png')
    pg.evaluate("window.scrollTo(0, 0)")
    pg.set_viewport_size({'width': 1440, 'height': 1000})
    pg.wait_for_timeout(400)

    # ---------- 7) r173 하단 여백 원복 ----------
    comp = pg.evaluate("""() => { const m = document.querySelector('main.main'); const t = document.querySelector('#btnTop'); const ts = document.querySelector('.toast');
      const g = e => e ? getComputedStyle(e) : null;
      return { mainPb: g(m) ? parseFloat(g(m).paddingBottom) : null, topBottom: t ? g(t).bottom : null, toastBottom: ts ? g(ts).bottom : null }; }""")
    chk('r173 하단 플로팅용 여백 원복 — main.main padding-bottom 56px · .to-top bottom 92px · .toast bottom 26px',
        comp['mainPb'] == 56 and comp['topBottom'] == '92px' and comp['toastBottom'] == '26px', comp)

    # ---------- 9) 플로팅 바 정순/역순 토글 동작 ----------
    it = dom_items(pg)
    d_base = dom_places(pg)
    pg.click('#locFloatBar [data-locapprev="1"]')
    pg.wait_for_timeout(350)
    it_rev = dom_items(pg)
    f_rev = dom_float(pg)
    chosen = pg.evaluate("SEOSAN_VERIFY.locAppRev()")
    chk('최상단 바 [광고건 ↕ 역순] 클릭 — 목록 역순 · 버튼 on/aria-pressed=true · 목록 위에 다른 토글 없음',
        chosen is True and [x['id'] for x in it_rev] == [x['id'] for x in reversed(it)]
        and any(x.startswith('1:lfb-btn on:true') for x in f_rev['revApp'])
        and any(x.startswith('0:lfb-btn:false') for x in f_rev['revApp'])
        and not pg.evaluate("!!document.querySelector('#locRevChips')"), (chosen, f_rev['revApp']))
    pg.click('#locFloatBar [data-locrowrev="1"]')
    pg.wait_for_timeout(350)
    d_rowrev = dom_places(pg)
    f_row = dom_float(pg)
    chk('최상단 바 [설치지역 ↕ 역순] 클릭 — 상세 표 행 역순 · 설치지역 역순 활성 · 광고건 역순과 독립',
        pg.evaluate("SEOSAN_VERIFY.locRowRev()") is True and d_rowrev == list(reversed(d_base))
        and any(x.startswith('1:lfb-btn on:true') for x in f_row['revRow'])
        and pg.evaluate("SEOSAN_VERIFY.locAppRev()") is True, (d_rowrev, f_row['revRow']))
    pg.click('#locFloatBar [data-locapprev="0"]')
    pg.wait_for_timeout(350)
    f_back = dom_float(pg)
    chk('최상단 바 [광고건 ↕ 정순] 클릭 — 목록 원래 순서 · 정순 활성 (역순 해제)',
        pg.evaluate("SEOSAN_VERIFY.locAppRev()") is False
        and [x['id'] for x in dom_items(pg)] == [x['id'] for x in it]
        and any(x.startswith('0:lfb-btn on:true') for x in f_back['revApp']), f_back['revApp'])
    pg.click('#locFloatBar [data-locrowrev="0"]')
    pg.wait_for_timeout(350)
    chk('최상단 바 [설치지역 ↕ 정순] 클릭 — 상세 표 원래 행 순서로 원복',
        pg.evaluate("SEOSAN_VERIFY.locRowRev()") is False and dom_places(pg) == d_base)
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(200)
    shot(pg, 'local_admin-loc_r174_top.png')

    # ---------- 10) 게시기간 날짜 굵은 글씨 ----------
    dates = dom_dates(pg)
    chk('설치코스 표 게시기간 날짜 굵은 글씨 — BM-261224-138 %d행 모두 <b> · font-weight ≥ 700 (800)' % len(dates),
        len(dates) >= 5 and all(x['hasB'] and x['fw'] >= 700 for x in dates)
        and all(re.match(r'^\d{2}/\d{2}~\d{2}/\d{2}$', x['txt']) for x in dates)
        and dates[0]['txt'] == '12/28~01/03' and dates[0]['cell'] == dates[0]['txt'], [x for x in dates if not (x['hasB'] and x['fw'] >= 700)][:3] or dates)
    chk('게시기간 날짜 — 셀 자체(.loc-date)는 보통 굵기보다 굵게 보임(날짜 <b> 800 > 일반 td) · 예: %s' % ', '.join(x['txt'] for x in dates[:3]),
        all(x['fw'] >= x['cellFw'] for x in dates) and dates[0]['fw'] == 800, dates[:2])
    cols = dom_dateholder(pg)
    want_heads = ['순번', '설치요일', '게시장소', '게시기간', '게시주소 · 위치설명', '입고확인']
    rows_ok = len(cols['rows']) >= 5 and all(
        len(r) == 6 and ('loc-date' in r[3]['cls']) and r[3]['bold'] >= 700 and re.match(r'^\d{2}/\d{2}~\d{2}/\d{2}$', r[3]['txt'])
        and ('loc-addr' in r[4]['cls']) and ('입고' in r[5]['txt']) and re.search(r'\d+$', r[0]['txt']) and ('월' in r[1]['txt'] or '화' in r[1]['txt'] or '수' in r[1]['txt'])
        for r in cols['rows'])
    chk('설치코스 표 열 순서 — 헤더 %s · 모든 행에서 게시장소(3칸) 바로 다음 4칸이 게시기간(굵은 날짜) · 그 뒤 주소·입고확인' % ' | '.join(cols['heads']),
        cols['heads'] == want_heads and rows_ok and cols['rows'][0][2]['txt'] == '잠홍삼거리B3' and cols['rows'][0][3]['txt'] == '12/28~01/03',
        (cols['heads'], cols['rows'][:2]))
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-198')
    pg.wait_for_timeout(350)
    dates2 = dom_dates(pg)
    chk('다른 건(BM-261224-198) 게시기간 날짜도 모두 굵은 글씨 (%d행 · %s …)' % (len(dates2), dates2[0]['txt'] if dates2 else ''),
        len(dates2) >= 10 and all(x['hasB'] and x['fw'] >= 700 and re.match(r'^\d{2}/\d{2}~\d{2}/\d{2}$', x['txt']) for x in dates2),
        [x for x in dates2 if x['fw'] < 700][:3])
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
    pg.wait_for_timeout(300)

    # ---------- 11) 인쇄 ----------
    pg.emulate_media(media='print')
    pg.evaluate("document.body.classList.add('print-loc')")
    pg.wait_for_timeout(250)
    pr = pg.evaluate("""() => ({ float: getComputedStyle(document.querySelector('#locFloatBar')).display,
      pad: parseFloat(getComputedStyle(document.body).paddingTop) || 0,
      hdr: getComputedStyle(document.querySelector('header.site-header')).display,
      hdrPos: getComputedStyle(document.querySelector('header.site-header')).position,
      dateFw: (() => { const b = document.querySelector('#locDetail td.loc-date b'); return b ? Number(getComputedStyle(b).fontWeight) : 0; })(),
      dateTxt: (() => { const b = document.querySelector('#locDetail td.loc-date b'); return b ? b.textContent.trim() : ''; })(),
      heads: Array.from(document.querySelectorAll('#locDetail table thead th')).map(th => th.textContent.trim()),
      addrShown: getComputedStyle(document.querySelector('#locDetail table thead th.loc-addr')).display,
      row3: (() => { const tr = document.querySelector('#locDetail table tbody tr'); if (!tr) return null;
        const td = tr.children[3]; const b = td ? td.querySelector('b') : null;
        return td ? { cls: td.className, txt: td.textContent.trim(), fw: b ? Number(getComputedStyle(b).fontWeight) : Number(getComputedStyle(td).fontWeight) } : null; })(),
      rows: document.querySelectorAll('#locDetail table tbody tr').length })""")
    chk('인쇄(@media print + body.print-loc) — #locFloatBar display:none · 본문 위 여백 0px · 머리말 숨김(static)',
        pr['float'] == 'none' and pr['pad'] == 0 and pr['hdr'] == 'none' and pr['hdrPos'] == 'static', pr)
    chk('인쇄 표 — 게시기간 날짜 굵은 글씨 유지 (%s · font-weight %s) · 열 순서 게시장소 다음 게시기간 · 주소 칸 표시' % (pr['dateTxt'], pr['dateFw']),
        pr['rows'] >= 5 and pr['dateFw'] >= 700 and re.match(r'^\d{2}/\d{2}~\d{2}/\d{2}$', pr['dateTxt'])
        and pr['heads'] == ['순번', '설치요일', '게시장소', '게시기간', '게시주소 · 위치설명', '입고확인']
        and pr['addrShown'] == 'table-cell' and pr['row3'] and 'loc-date' in pr['row3']['cls'] and pr['row3']['fw'] == 800
        and pr['row3']['txt'] == '12/28~01/03', (pr['heads'], pr['addrShown'], pr['row3']))
    shot(pg, 'local_admin-loc_r174_print.png')
    pg.emulate_media(media='screen')
    pg.evaluate("document.body.classList.remove('print-loc')")
    pg.wait_for_timeout(250)
    f_s = dom_float(pg)
    chk('인쇄 해제(media=screen · print-loc 제거) — 바 다시 fixed · top 8px · 본문 위 여백 복귀',
        f_s['display'] != 'none' and f_s['pos'] == 'fixed' and abs(f_s['rect']['top'] - 8) < 1
        and abs(f_s['padTop'] - (f_s['rect']['height'] + 14)) <= 1.5, (f_s['display'], f_s['rect']['top'], f_s['padTop']))
    ctx.close()

    # ══════════ 다른 페이지 머리말은 sticky 유지 ══════════
    ctx2 = make_ctx(1440, 900)
    pg2 = ctx2.new_page()
    pg2.goto(base + 'status.html', wait_until='domcontentloaded')
    pg2.wait_for_timeout(400)
    pos2 = pg2.evaluate("getComputedStyle(document.querySelector('header.site-header')).position")
    pad2 = pg2.evaluate("parseFloat(getComputedStyle(document.body).paddingTop) || 0")
    chk('다른 페이지(status.html) 머리말은 그대로 sticky · 본문 위 여백 0 (r174 는 admin-loc 에만 적용)', pos2 == 'sticky' and pad2 == 0, (pos2, pad2))
    ctx2.close()

    # ══════════ 요일별 기본 회차 시나리오 (시연 기준일 ?demo=1 · SEOSAN_VERIFY.setNow) ══════════
    ctx4 = make_ctx(1440, 900)
    pg4 = ctx4.new_page()
    pg4.goto(base + 'admin-loc.html?demo=1', wait_until='domcontentloaded')
    wait_sync(pg4)
    pg4.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg4.wait_for_timeout(500)
    scen, scen_ok = [], True
    for iso, dow, want in [('2026-12-26', 6, '2026-12-28'), ('2026-12-27', 0, '2026-12-28'), ('2026-12-28', 1, '2027-01-04'),
                           ('2026-12-30', 3, '2027-01-04'), ('2027-01-02', 6, '2027-01-04'), ('2027-01-03', 0, '2027-01-04'),
                           ('2027-01-04', 1, '2027-01-11')]:
        pg4.evaluate("(iso) => SEOSAN_VERIFY.setNow(iso)", iso)
        pg4.wait_for_timeout(350)
        got = pg4.evaluate("() => ({ wk: SEOSAN_VERIFY.locWeek(), dow: SEOSAN_VERIFY.nowDow(), select: document.querySelector('#locWeekSelect').value, nowDisplay: getComputedStyle(document.querySelector('#btnLocWeekNow')).display })")
        scen.append((iso, want, got))
        if got['wk'] != want or got['dow'] != dow or got['select'] != want or got['nowDisplay'] != 'none':
            scen_ok = False
    chk('기본 회차 요일 시나리오 — 토 12/26→12/28 · 일 12/27→12/28 · 월 12/28→01/04 · 수 12/30→01/04 · 토 01/02→01/04 · 일 01/03→01/04 · 월 01/04→01/11',
        scen_ok, [x for x in scen if x[2]['wk'] != x[1]] or scen)
    sun27 = [x for x in scen if x[0] == '2026-12-27'][0]
    chk('일요일 2026-12-27 — 「이번 주(내일 시작하는 12/28 주차)」가 기본 회차 · 토요일 2026-12-26 도 같은 2026-12-28 주차',
        sun27[2]['wk'] == '2026-12-28' and scen[0][2]['wk'] == '2026-12-28' and sun27[2]['select'] == '2026-12-28', sun27)
    sun03 = [x for x in scen if x[0] == '2027-01-03'][0]
    chk('다음 주도 같은 규칙 — 일요일 2027-01-03 → 2027-01-04 주차 (내일 시작하는 주) · 월요일 2027-01-04 → 2027-01-11 주차 (다음 주 준비)',
        sun03[2]['wk'] == '2027-01-04' and scen[-1][2]['wk'] == '2027-01-11', (sun03, scen[-1]))
    ctx4.close()

    # ══════════ 모바일 390 ══════════
    ctx3 = make_ctx(390, 844)
    pg3 = ctx3.new_page()
    errs3 = []
    pg3.on('console', lambda m: errs3.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg3.on('pageerror', lambda e: errs3.append('pageerror: ' + str(e)))
    pg3.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
    wait_sync(pg3)
    pg3.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg3.wait_for_timeout(700)
    m_dflt = pg3.evaluate("() => ({ wk: SEOSAN_VERIFY.locWeek(), select: document.querySelector('#locWeekSelect').value, info: document.querySelector('#locInfo').textContent })")
    chk('모바일 390px 기본 회차 — 별도 조작 없이 2026-12-28 주차',
        m_dflt['wk'] == '2026-12-28' and m_dflt['select'] == '2026-12-28' and ('%d건' % e51['apps']) in m_dflt['info'], m_dflt)
    pg3.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
    pg3.wait_for_timeout(400)
    m0 = dom_float(pg3)
    chk('모바일 390px 스크롤 0px — 바 top 8px · 좌우 viewport 안 · 가로 넘침 없음(scrollWidth %d ≤ 390) · 머리말 top %.1f ≥ 바 bottom %.1f' % (
        m0['scrollW'], m0['hdr']['top'], m0['rect']['bottom']),
        m0['pos'] == 'fixed' and abs(m0['rect']['top'] - 8) < 1 and m0['rect']['left'] >= 0 and m0['rect']['right'] <= 390
        and m0['scrollW'] <= 390 and m0['hdr']['top'] >= m0['rect']['bottom'] - 0.5
        and not overlap(m0['hdr'], m0['rect']) and m0['rect']['height'] <= 130, (m0['rect'], m0['hdr'], m0['scrollW']))
    chk('모바일 390px — body padding-top %.1f = 바 높이 %.1f + 14 · 바가 화면의 1/5 이하(%.0f%%) · 버튼 4개 누를 수 있음' % (
        m0['padTop'], m0['rect']['height'], m0['rect']['height'] / 844 * 100),
        abs(m0['padTop'] - (m0['rect']['height'] + 14)) <= 1.5 and m0['rect']['height'] <= 844 * 0.2
        and len(m0['btns']) == 4 and all(b['hit'] for b in m0['btns']), (m0['padTop'], m0['rect']['height'], m0['btns']))
    chk('모바일 390px — #locRevChips 없음 · [data-locapprev]/[data-locrowrev] 는 바 안 4개뿐',
        (not pg3.evaluate("!!document.querySelector('#locRevChips')"))
        and pg3.evaluate("document.querySelectorAll('[data-locapprev],[data-locrowrev]').length") == 4)
    shot(pg3, 'local_admin-loc_r174_mobile.png')
    pg3.evaluate("window.scrollTo(0, 1100)")
    pg3.wait_for_timeout(350)
    m1 = dom_float(pg3)
    chk('모바일 390px 스크롤 %dpx — 바 top 8px 고정 · 가운데 · 화면 가운데가 바 자체 · 머리말 화면 밖' % m1['scrollY'],
        m1['scrollY'] >= 1100 and abs(m1['rect']['top'] - 8) < 1 and m1['inBar']
        and m1['rect']['left'] >= 0 and m1['rect']['right'] <= 390 and m1['hdr']['bottom'] <= 0, (m1['scrollY'], m1['rect'], m1['hdr']))
    pg3.evaluate("window.scrollTo(0, 0)")
    pg3.wait_for_timeout(250)
    it3 = dom_items(pg3)
    d3 = dom_places(pg3)
    pg3.click('#locFloatBar [data-locapprev="1"]')
    pg3.wait_for_timeout(350)
    it3r = dom_items(pg3)
    pg3.click('#locFloatBar [data-locrowrev="1"]')
    pg3.wait_for_timeout(350)
    d3r = dom_places(pg3)
    chk('모바일 390px 바 토글 클릭 — [광고건 ↕ 역순] → 목록 역순 · [설치지역 ↕ 역순] → 상세 표 행 역순',
        pg3.evaluate("SEOSAN_VERIFY.locAppRev()") is True and [x['id'] for x in it3r] == [x['id'] for x in reversed(it3)]
        and pg3.evaluate("SEOSAN_VERIFY.locRowRev()") is True and d3r == list(reversed(d3)),
        (it3[:2], it3r[:2], d3r))
    chk('모바일 390px 콘솔 오류 0', len(errs3) == 0, errs3[:3])
    ctx3.close()

    chk('데스크톱 동작 중 콘솔 오류 0', len(errs) == 0, errs[:4])
    nblock = len(blocked)
    kinds = sorted(set(x.split(' ')[0] for x in blocked))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (nblock, kinds))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    static_checks()
    row = None
    try:
        row = rest_state()
        STATE_ROW[0] = row
        V0[0] = row['version']
        H0[0] = state_hash(row['state'])
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 199)
    except Exception as e:
        chk('REST /lottery_state 읽기', False, e)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior(browser, base)
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass
    if V0[0] is not None:
        try:
            row2 = rest_state()
            chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0],
                row2['version'] == V0[0] and state_hash(row2['state']) == H0[0],
                (row2['version'], V0[0], state_hash(row2['state'])[:12], H0[0][:12]))
        except Exception as e:
            chk('읽기 전용 회귀', False, e)
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r174 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
