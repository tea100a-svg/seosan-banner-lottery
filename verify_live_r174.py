# -*- coding: utf-8 -*-
"""r174 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

  · 배포 app.js — locFloatSpaceSync(--loc-float-space) · renderLocFloat 호출 · locRevChips 없음 · td.loc-date > b
  · 배포 admin-loc.html — ?v=20261226r174 · #locFloatBar · #locRevChips 없음 · style.css 최상단(top:8px) · print 숨김 · 날짜 굵은 글씨
  · 라이브 2026-12-28 주차 — 스크롤 0px·1100px 모두 #locFloatBar top 8px(0<=y<=24) 고정 · 머리말·탭과 겹침 없음
    · body padding-top = 바 높이 + 14 · elementFromPoint = 바 자체 · 버튼 4개 클릭 가능
  · 왼쪽 목록 위 중복 정순/역순(#locRevChips) 없음 · [data-locapprev]/[data-locrowrev] 는 바 안 4개뿐 · 토글 동작
  · 설치코스 표 게시기간 날짜(12/28~01/03) font-weight 800 (>=700) · 인쇄에서도 굵게 유지
  · 인쇄(@media print) 플로팅 바 숨김 · 모바일 390px 최상단 고정·가로 넘침 0
  · 콘솔 오류 0 · 공용 DB version·audit·state 해시 변화 없음

    python3 seosan-banner-lottery/_deploy/verify_live_r174.py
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
VER = '20261226r174'
OUT = '/workspace/seosan-banner-lottery/evidence/r174'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']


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
    out = {'apps': len(apps), 'rows': 0, 'prepApps': 0, 'prepRows': 0, 'delivApps': 0, 'delivRows': 0}
    for a in apps:
        rp = rows_of(a)
        if not rp:
            continue
        out['rows'] += len(rp)
        if a.get('locPrep'):
            out['prepApps'] += 1
            out['prepRows'] += len(rp)
        if a.get('delivered'):
            out['delivApps'] += 1
            out['delivRows'] += len(rp)
    out['prepPct'] = pct(out['prepRows'], out['rows'])
    out['delivPct'] = pct(out['delivRows'], out['rows'])
    return out


def wait_sync(pg, timeout=40000):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online && !s.saving; }", timeout=timeout)
    except Exception:
        pass


def dom_float(pg):
    return pg.evaluate("""() => {
      const box = document.querySelector('#locFloatBar'); if (!box) return null;
      const cs = getComputedStyle(box), r = box.getBoundingClientRect();
      const mid = document.elementFromPoint(Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2));
      const btns = Array.from(box.querySelectorAll('button')).map(b => { const br = b.getBoundingClientRect();
        const e = document.elementFromPoint(Math.round(br.left + br.width / 2), Math.round(br.top + br.height / 2));
        return { t: b.textContent.trim(), hit: !!(e && e.closest && e.closest('#locFloatBar')) }; });
      const hdr = document.querySelector('header.site-header');
      const tabs = document.querySelector('nav.tabs');
      const topbtn = document.querySelector('#btnTop');
      const rect = el => { if (!el) return null; const x = el.getBoundingClientRect(); return { left: x.left, top: x.top, right: x.right, bottom: x.bottom, width: x.width, height: x.height }; };
      return { pos: cs.position, display: cs.display, z: Number(cs.zIndex) || 0, rect: rect(box), hdr: rect(hdr),
        hdrPos: hdr ? getComputedStyle(hdr).position : '', tabs: rect(tabs), topbtnHidden: !topbtn || topbtn.hasAttribute('hidden') || getComputedStyle(topbtn).display === 'none',
        topbtn: rect(topbtn), vw: window.innerWidth, vh: window.innerHeight, scrollY: window.scrollY,
        padTop: parseFloat(getComputedStyle(document.body).paddingTop) || 0, scrollW: document.documentElement.scrollWidth,
        txt: box.innerText.replace(/\\s+/g, ' ').trim(), inBar: !!(mid && mid.closest && mid.closest('#locFloatBar')), btns,
        revApp: Array.from(box.querySelectorAll('[data-locapprev]')).map(b => b.getAttribute('data-locapprev') + ':' + b.className),
        revRow: Array.from(box.querySelectorAll('[data-locrowrev]')).map(b => b.getAttribute('data-locrowrev') + ':' + b.className) };
    }""")


def dom_items(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#locList .loc-item')).map(e => ({
      id: e.getAttribute('data-locpick'), rows: Number(e.getAttribute('data-locrows')) }))""")


def dom_places(pg):
    return pg.evaluate("() => Array.from(document.querySelectorAll('#locDetail table tbody tr td.loc-place b')).map(b => b.textContent.trim())")


def dom_dates(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#locDetail table tbody tr td.loc-date')).map(td => {
      const b = td.querySelector('b');
      return { hasB: !!b, txt: b ? b.textContent.trim() : td.textContent.trim(), cell: td.textContent.trim(),
        fw: b ? Number(getComputedStyle(b).fontWeight) : Number(getComputedStyle(td).fontWeight) };
    })""")


def overlap(a, b):
    return not (a['right'] <= b['left'] or b['right'] <= a['left'] or a['bottom'] <= b['top'] or b['bottom'] <= a['top'])


def main():
    row0 = rest()
    v0 = row0['version']
    h0 = state_hash(row0['state'])
    a0 = rest_audit_top()
    print('server before: version %s · audit top id %s' % (v0, a0))

    # 배포 정적 파일
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        chk('배포 app.js — r174 locFloatSpaceSync(--loc-float-space = h+14) · resize 80ms · locRevChips 없음 · td.loc-date > b · 열 순서(게시장소 다음 게시기간) · locDefaultWeek()',
            'function locFloatSpaceSync()' in js
            and "document.documentElement.style.setProperty('--loc-float-space', h ? (h + 14) + 'px' : '0px');" in js
            and 'locFloatResizeT = setTimeout(locFloatSpaceSync, 80);' in js
            and 'locRevChips' not in js
            and 'mono loc-date' in js and "<b>' + esc(r.period) + '</b></td>'" in js
            and 'class="loc-date-th" style="width:150px">게시기간</th><th class="loc-addr">게시주소 · 위치설명</th>' in js
            and js.find('class="loc-place"><b>') < js.find('class="mono loc-date"') < js.find('class="loc-addr"><span class="loc-addr-dong"')
            and "locFloatRevBtns('data-locapprev', ui.locAppRev)" in js and "locFloatRevBtns('data-locrowrev', ui.locRowRev)" in js
            and 'function locDefaultWeek()' in js and 'return addDays(weekStartOf(getNowISO()), 7);' in js
            and 'ui.locWeek = locDefaultWeek();' in js and "onEl('#btnLocWeekNow', 'click', function () {\n      ui.locWeek = locDefaultWeek();" in js, len(js))
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            al = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            css = r.read().decode('utf-8', 'replace')
        chk('배포 admin-loc.html·style.css — #locFloatBar · #locRevChips 없음 · 「기본 회차로」 · app.js?v=%s · .loc-float top:8px · print 숨김 · 날짜 굵은 글씨' % VER,
            'id="locFloatBar"' in al and 'locRevChips' not in al and ('app.js?v=' + VER) in al and '기본 회차로</button>' in al
            and '.loc-float{position:fixed;left:50%;top:8px;bottom:auto;' in css
            and 'body[data-page="admin-loc"]{padding-top:var(--loc-float-space,0px)}' in css
            and 'body[data-page="admin-loc"] .site-header{position:relative;top:auto}' in css
            and '#locFloatBar,.loc-float{display:none !important;visibility:hidden !important}' in css
            and 'body[data-page="admin-loc"]{padding-top:0 !important}' in css
            and '.loc-table td.loc-date b{font-weight:800;' in css, (len(al), len(css)))
    except Exception as e:
        chk('배포 파일 확인', False, e)

    e51 = expected_progress(row0['state'], '2026-W51', '2026-12-28')
    print('expected 12-28:', e51)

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
        chk('라이브 admin-loc — app.js?v=%s · 공용 서버 연결(v%s) · 저장 중 아님' % (VER, sync.get('version')),
            (VER in (src or '')) and sync.get('online') and not sync.get('saving') and sync.get('version') == v0, (src, sync.get('version')))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(700)
        dflt = pg.evaluate("""() => { const s = document.querySelector('#locWeekSelect'); const sel = s ? s.options[s.selectedIndex] : null;
          const nb = document.querySelector('#btnLocWeekNow');
          return { locWeek: SEOSAN_VERIFY.locWeek(), select: s ? s.value : null, selText: sel ? sel.textContent : '',
            nowDisplay: nb ? getComputedStyle(nb).display : null, info: (document.querySelector('#locInfo') || {}).textContent || '', cur: SEOSAN_VERIFY.round().CUR.start }; }""")
        chk('라이브 기본 회차 — 오늘(2026-12-26 토) admin-loc 진입만으로 2026-12-28 주차(12월 5주차)가 기본으로 열림 (CUR %s + 7)' % dflt['cur'],
            dflt['cur'] == '2026-12-21' and dflt['locWeek'] == '2026-12-28' and dflt['select'] == '2026-12-28'
            and '2026년 12월 5주차' in dflt['selText'] and dflt['nowDisplay'] == 'none' and ('%d건' % e51['apps']) in dflt['info'], dflt)
        pg.click('#btnLocWeekPrev')
        pg.wait_for_timeout(400)
        prev = pg.evaluate("() => { const nb = document.querySelector('#btnLocWeekNow'); return { wk: SEOSAN_VERIFY.locWeek(), nowDisplay: nb ? getComputedStyle(nb).display : null, label: nb ? nb.textContent.trim() : '' }; }")
        pg.click('#btnLocWeekNow')
        pg.wait_for_timeout(400)
        back = pg.evaluate("() => { const nb = document.querySelector('#btnLocWeekNow'); return { wk: SEOSAN_VERIFY.locWeek(), select: document.querySelector('#locWeekSelect').value, nowDisplay: nb ? getComputedStyle(nb).display : null }; }")
        chk('#btnLocWeekNow 「%s」 — ◀ 이전 → %s 주차 보임·버튼 나타남 → 누르면 기본 회차 2026-12-28 복귀·버튼 숨김' % (prev['label'], prev['wk']),
            prev['wk'] == '2026-12-21' and prev['nowDisplay'] != 'none' and prev['label'] == '기본 회차로'
            and back['wk'] == '2026-12-28' and back['select'] == '2026-12-28' and back['nowDisplay'] == 'none', (prev, back))
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
        pg.wait_for_timeout(400)

        # ---------- 스크롤 0px ----------
        f0 = dom_float(pg)
        chk('라이브 스크롤 0px — #locFloatBar position:fixed · top 8px(0~24) · z-index 65 · 가운데 · viewport 안 · 화면 가운데가 바 자체',
            f0 and f0['pos'] == 'fixed' and f0['display'] != 'none' and f0['z'] == 65 and 0 <= f0['rect']['top'] <= 24
            and abs(f0['rect']['top'] - 8) < 1 and f0['rect']['left'] >= 0 and f0['rect']['right'] <= f0['vw']
            and abs((f0['rect']['left'] + f0['rect']['right']) / 2 - f0['vw'] / 2) <= 1 and f0['inBar'], f0 and (f0['rect'], f0['inBar']))
        chk('라이브 맨 위 — 머리말 top %.1f ≥ 바 bottom %.1f · 탭 겹침 없음 · body padding-top %.1f = 바 높이 %.1f + 14' % (
            f0['hdr']['top'], f0['rect']['bottom'], f0['padTop'], f0['rect']['height']),
            f0['hdr']['top'] >= f0['rect']['bottom'] - 0.5 and (f0['tabs'] is None or f0['tabs']['top'] >= f0['rect']['bottom'] - 0.5)
            and not overlap(f0['hdr'], f0['rect']) and abs(f0['padTop'] - (f0['rect']['height'] + 14)) <= 1.5
            and abs(f0['hdr']['top'] - f0['padTop']) <= 1.5, (f0['hdr'], f0['rect'], f0['padTop']))
        chk('라이브 바 버튼 4개 elementFromPoint 로 누를 수 있음 · 문구 광고건/설치지역/정순/역순/사전준비/입고/종료 예정',
            len(f0['btns']) == 4 and all(b['hit'] for b in f0['btns'])
            and all(x in f0['txt'] for x in ['광고건', '설치지역', '↕ 정순', '↕ 역순', '사전준비', '입고', '종료 예정']), f0['btns'])
        p_float = '사전준비 %.1f%% (%d/%d매)' % (e51['prepPct'], e51['prepRows'], e51['rows'])
        d_float = '입고 %.1f%% (%d/%d매)' % (e51['delivPct'], e51['delivRows'], e51['rows'])
        chk('라이브 바 퍼센트(매수 기준) — %s · %s (독립 계산 일치)' % (p_float, d_float),
            p_float in f0['txt'] and d_float in f0['txt'], f0['txt'][:240])
        dup = pg.evaluate("""() => ({ chips: !!document.querySelector('#locRevChips'),
          all: document.querySelectorAll('[data-locapprev],[data-locrowrev]').length,
          inBar: document.querySelectorAll('#locFloatBar [data-locapprev],#locFloatBar [data-locrowrev]').length,
          toolsHtml: document.querySelector('.loc-tools') ? document.querySelector('.loc-tools').innerText.replace(/\\s+/g, ' ').trim() : '' })""")
        chk('라이브 왼쪽 목록 위 중복 정순/역순(#locRevChips) 없음 — 토글은 #locFloatBar 안 4개뿐 · .loc-tools 에 정순/역순 글자 없음',
            (not dup['chips']) and dup['all'] == 4 and dup['inBar'] == 4 and '정순' not in dup['toolsHtml'] and '역순' not in dup['toolsHtml'], dup)

        # ---------- 스크롤 1100px ----------
        pg.set_viewport_size({'width': 1440, 'height': 600})
        pg.wait_for_timeout(350)
        pg.evaluate("window.scrollTo(0, 1100)")
        pg.wait_for_timeout(350)
        f1 = dom_float(pg)
        chk('라이브 스크롤 %dpx — 바 top 8px 그대로(0~24) · fixed · 화면 가운데가 바 자체 · 버튼 4개 클릭 가능' % f1['scrollY'],
            f1['scrollY'] >= 1100 and f1['pos'] == 'fixed' and abs(f1['rect']['top'] - f0['rect']['top']) < 1
            and 0 <= f1['rect']['top'] <= 24 and f1['inBar'] and len(f1['btns']) == 4 and all(b['hit'] for b in f1['btns']),
            (f1['scrollY'], f1['rect'], f1['inBar']))
        chk('라이브 스크롤 뒤 머리말은 화면 밖(relative · bottom %.1f ≤ 0) · 겹침 없음 · 「맨 위로」와도 겹침 없음' % f1['hdr']['bottom'],
            f1['hdrPos'] == 'relative' and f1['hdr']['bottom'] <= 0
            and (f1['topbtnHidden'] or f1['topbtn'] is None or not overlap(f1['topbtn'], f1['rect'])), (f1['hdr'], f1['hdrPos'], f1['topbtn']))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r174_scrolled.png'))
        pg.evaluate("window.scrollTo(0, 0)")
        pg.set_viewport_size({'width': 1440, 'height': 1000})
        pg.wait_for_timeout(400)

        comp = pg.evaluate("""() => { const m = document.querySelector('main.main'); const t = document.querySelector('#btnTop'); const ts = document.querySelector('.toast');
          const g = e => e ? getComputedStyle(e) : null;
          return { mainPb: g(m) ? parseFloat(g(m).paddingBottom) : null, topBottom: t ? g(t).bottom : null, toastBottom: ts ? g(ts).bottom : null }; }""")
        chk('라이브 r173 하단 여백 원복 — main.main padding-bottom 56px · .to-top bottom 92px · .toast bottom 26px',
            comp['mainPb'] == 56 and comp['topBottom'] == '92px' and comp['toastBottom'] == '26px', comp)

        # ---------- 최상단 바 토글 ----------
        it = dom_items(pg)
        d_base = dom_places(pg)
        pg.click('#locFloatBar [data-locapprev="1"]')
        pg.wait_for_timeout(350)
        it_rev = dom_items(pg)
        fa = dom_float(pg)
        chk('라이브 최상단 바 [광고건 ↕ 역순] 클릭 — 목록 역순 · 버튼 on · #locRevChips 없음',
            pg.evaluate("SEOSAN_VERIFY.locAppRev()") is True and [x['id'] for x in it_rev] == [x['id'] for x in reversed(it)]
            and any(x.startswith('1:lfb-btn on') for x in fa['revApp']) and not pg.evaluate("!!document.querySelector('#locRevChips')"),
            fa['revApp'])
        pg.click('#locFloatBar [data-locrowrev="1"]')
        pg.wait_for_timeout(350)
        d_rev = dom_places(pg)
        chk('라이브 최상단 바 [설치지역 ↕ 역순] 클릭 — 상세 표 행 역순 · 광고건 역순과 독립',
            pg.evaluate("SEOSAN_VERIFY.locRowRev()") is True and d_rev == list(reversed(d_base))
            and pg.evaluate("SEOSAN_VERIFY.locAppRev()") is True, (d_rev[:3], d_base[:3]))
        pg.click('#locFloatBar [data-locapprev="0"]')
        pg.wait_for_timeout(350)
        chk('라이브 최상단 바 [광고건 ↕ 정순] 클릭 — 목록 원래 순서 · 정순 활성',
            pg.evaluate("SEOSAN_VERIFY.locAppRev()") is False and [x['id'] for x in dom_items(pg)] == [x['id'] for x in it])
        pg.click('#locFloatBar [data-locrowrev="0"]')
        pg.wait_for_timeout(350)
        chk('라이브 최상단 바 [설치지역 ↕ 정순] 클릭 — 상세 표 행 순서 원복',
            pg.evaluate("SEOSAN_VERIFY.locRowRev()") is False and dom_places(pg) == d_base)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r174_top.png'))

        # ---------- 게시기간 날짜 굵은 글씨 ----------
        dates = dom_dates(pg)
        chk('라이브 설치코스 표 게시기간 날짜 굵은 글씨 — BM-261224-138 %d행 모두 <b> · font-weight ≥ 700 (800) · 12/28~01/03 …' % len(dates),
            len(dates) >= 5 and all(x['hasB'] and x['fw'] >= 700 and re.match(r'^\d{2}/\d{2}~\d{2}/\d{2}$', x['txt']) and x['cell'] == x['txt'] for x in dates)
            and dates[0]['txt'] == '12/28~01/03' and dates[0]['fw'] == 800, [x for x in dates if x['fw'] < 700][:3] or dates)
        cols = pg.evaluate("""() => ({
          heads: Array.from(document.querySelectorAll('#locDetail table thead th')).map(th => th.textContent.trim()),
          rows: Array.from(document.querySelectorAll('#locDetail table tbody tr')).slice(0, 6).map(tr => Array.from(tr.children).map(td => ({ cls: td.className, txt: td.textContent.replace(/\\s+/g, ' ').trim(),
            bold: td.querySelector('b') ? Number(getComputedStyle(td.querySelector('b')).fontWeight) : Number(getComputedStyle(td).fontWeight) }))) })""")
        rows_ok = len(cols['rows']) >= 5 and all(
            len(r) == 6 and ('loc-date' in r[3]['cls']) and r[3]['bold'] >= 700 and re.match(r'^\d{2}/\d{2}~\d{2}/\d{2}$', r[3]['txt'])
            and ('loc-addr' in r[4]['cls']) and ('입고' in r[5]['txt']) and re.search(r'\d+$', r[0]['txt']) for r in cols['rows'])
        chk('라이브 설치코스 표 열 순서 — 헤더 %s · 모든 행에서 게시장소(3칸) 바로 다음 4칸이 게시기간(굵은 날짜) · 그 뒤 주소·입고확인' % ' | '.join(cols['heads']),
            cols['heads'] == ['순번', '설치요일', '게시장소', '게시기간', '게시주소 · 위치설명', '입고확인'] and rows_ok
            and cols['rows'][0][2]['txt'] == '잠홍삼거리B3' and cols['rows'][0][3]['txt'] == '12/28~01/03', (cols['heads'], cols['rows'][:2]))

        # ---------- 인쇄 ----------
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('print-loc')")
        pg.wait_for_timeout(250)
        pr = pg.evaluate("""() => ({ float: getComputedStyle(document.querySelector('#locFloatBar')).display,
          pad: parseFloat(getComputedStyle(document.body).paddingTop) || 0,
          hdr: getComputedStyle(document.querySelector('header.site-header')).display,
          hdrPos: getComputedStyle(document.querySelector('header.site-header')).position,
          heads: Array.from(document.querySelectorAll('#locDetail table thead th')).map(th => th.textContent.trim()),
          addrShown: getComputedStyle(document.querySelector('#locDetail table thead th.loc-addr')).display,
          row3: (() => { const tr = document.querySelector('#locDetail table tbody tr'); if (!tr) return null; const td = tr.children[3]; const b = td ? td.querySelector('b') : null;
            return td ? { cls: td.className, txt: td.textContent.trim(), fw: b ? Number(getComputedStyle(b).fontWeight) : 0 } : null; })() })""")
        chk('라이브 인쇄(@media print · body.print-loc) — 플로팅 바 display:none · 본문 위 여백 0px · 머리말 숨김(static)',
            pr['float'] == 'none' and pr['pad'] == 0 and pr['hdr'] == 'none' and pr['hdrPos'] == 'static', pr)
        chk('라이브 인쇄 표 — 게시장소 다음 게시기간(굵은 %s · font-weight %s) · 주소 칸 표시' % (pr['row3']['txt'] if pr['row3'] else '', pr['row3']['fw'] if pr['row3'] else 0),
            pr['heads'] == ['순번', '설치요일', '게시장소', '게시기간', '게시주소 · 위치설명', '입고확인'] and pr['addrShown'] == 'table-cell'
            and pr['row3'] and 'loc-date' in pr['row3']['cls'] and pr['row3']['fw'] >= 700 and re.match(r'^\d{2}/\d{2}~\d{2}/\d{2}$', pr['row3']['txt']),
            (pr['heads'], pr['addrShown'], pr['row3']))
        pg.emulate_media(media='screen')
        pg.evaluate("document.body.classList.remove('print-loc')")
        pg.wait_for_timeout(250)
        fs = dom_float(pg)
        chk('라이브 인쇄 해제 — 바 다시 fixed top 8px · 본문 위 여백 복귀',
            fs['display'] != 'none' and fs['pos'] == 'fixed' and abs(fs['rect']['top'] - 8) < 1
            and abs(fs['padTop'] - (fs['rect']['height'] + 14)) <= 1.5, (fs['display'], fs['rect']['top'], fs['padTop']))

        # ---------- 모바일 390 ----------
        pg.set_viewport_size({'width': 390, 'height': 844})
        pg.wait_for_timeout(500)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)
        fm = dom_float(pg)
        chk('라이브 모바일 390px — 바 top 8px · viewport 안 · 가로 넘침 없음(scrollWidth %d) · 머리말 top %.1f ≥ 바 bottom %.1f · padding-top %.1f = 바 %.1f + 14' % (
            fm['scrollW'], fm['hdr']['top'], fm['rect']['bottom'], fm['padTop'], fm['rect']['height']),
            fm['pos'] == 'fixed' and abs(fm['rect']['top'] - 8) < 1 and fm['rect']['left'] >= 0 and fm['rect']['right'] <= 390
            and fm['scrollW'] <= 390 and fm['hdr']['top'] >= fm['rect']['bottom'] - 0.5
            and abs(fm['padTop'] - (fm['rect']['height'] + 14)) <= 1.5, (fm['rect'], fm['hdr'], fm['scrollW'], fm['padTop']))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r174_mobile.png'))
        pg.evaluate("window.scrollTo(0, 1100)")
        pg.wait_for_timeout(350)
        fm1 = dom_float(pg)
        chk('라이브 모바일 390px 스크롤 %dpx — 바 top 8px 고정 · 화면 가운데가 바 자체 · 머리말 화면 밖' % fm1['scrollY'],
            fm1['scrollY'] >= 1100 and abs(fm1['rect']['top'] - 8) < 1 and fm1['inBar'] and fm1['hdr']['bottom'] <= 0, (fm1['scrollY'], fm1['rect']))
        pg.set_viewport_size({'width': 1440, 'height': 1000})
        pg.wait_for_timeout(300)

        chk('라이브 동작 중 콘솔 오류 0', len(errs) == 0, errs[:5])
        chk('라이브 읽기 전용 — 비GET 요청 차단(%d건)' % len(blocked),
            len(blocked) >= 1 and all(b.split(' ')[0] in ('POST', 'PATCH') for b in blocked), blocked[:5])
        ctx.close()

        # ---------- 요일별 기본 회차 시나리오 (라이브 · ?demo=1 · setNow) ----------
        ctx2 = br.new_context(viewport={'width': 1440, 'height': 900})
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
        pg2.goto(BASE + 'admin-loc.html?demo=1&v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg2)
        pg2.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg2.wait_for_timeout(500)
        scen, scen_ok = [], True
        for iso, dow, want in [('2026-12-26', 6, '2026-12-28'), ('2026-12-27', 0, '2026-12-28'), ('2026-12-28', 1, '2027-01-04'),
                               ('2027-01-03', 0, '2027-01-04'), ('2027-01-04', 1, '2027-01-11')]:
            pg2.evaluate("(iso) => SEOSAN_VERIFY.setNow(iso)", iso)
            pg2.wait_for_timeout(350)
            got = pg2.evaluate("() => ({ wk: SEOSAN_VERIFY.locWeek(), dow: SEOSAN_VERIFY.nowDow(), select: document.querySelector('#locWeekSelect').value, nowDisplay: getComputedStyle(document.querySelector('#btnLocWeekNow')).display })")
            scen.append((iso, want, got))
            if got['wk'] != want or got['dow'] != dow or got['select'] != want or got['nowDisplay'] != 'none':
                scen_ok = False
        chk('라이브 요일 시나리오 — 토 12/26→12/28 · 일 12/27→12/28 · 월 12/28→01/04 · 일 01/03→01/04 · 월 01/04→01/11 (월~토 다음 주 · 일요일 내일 시작하는 주)',
            scen_ok and len(errs2) == 0, ([x for x in scen if x[2]['wk'] != x[1]] or scen, errs2[:3]))
        ctx2.close()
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
    print('\n=== r174 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
