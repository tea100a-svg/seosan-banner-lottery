# -*- coding: utf-8 -*-
"""r173 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

  · 배포 app.js — r173 locEtaInfo/renderLocFloat/setLocPrep(Date.now)/li-cum/locPlaceTxt
  · 배포 admin-loc.html — ?v=20261226r173 · #locFloatBar · style.css .loc-float{position:fixed}
  · 라이브 2026-12-28 주차 — 플로팅 바 position:fixed·viewport, 스크롤에도 같은 자리
    · 사전준비 21.3% (90/423매) · 입고 38.5% (163/423매) · ⏱️ 종료 예정 HH:MM + 예상(매당 2분) · 남은 333매
  · 상단 요약 게첨 완료 90/423매 (21.3%) · 10/67건 (건수 14.9% 아님)
  · 왼쪽 목록 누적 — 마지막 건 누적 423매 (100.0%) · 역순 시 새 순서대로 누적
  · 플로팅 바 정순/역순 ↔ #locRevChips 양방향 동기화
  · 오른쪽 표 — 잠홍삼거리B3 · 코아루삼거리(후문)B2 · 세무서사거리D1 · 캐슬아파트 입구B3 · 예천사거리B3
    · d-mon/d-tue 행 배경색 · 국립농산물품질관리원5단
  · 인쇄(@media print)에서 플로팅 바 숨김 · 콘솔 오류 0 · 공용 DB version·audit·state 해시 변화 없음

    python3 seosan-banner-lottery/_deploy/verify_live_r173.py
"""
import hashlib
import json
import math
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261226r173'
OUT = '/workspace/seosan-banner-lottery/evidence/r173'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
KST = timezone(timedelta(hours=9))
COL_MON = 'rgb(251, 233, 220)'
COL_TUE = 'rgb(231, 242, 222)'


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


def clock_txt(ms, now_ms):
    d = datetime.fromtimestamp(ms / 1000.0, KST)
    n = datetime.fromtimestamp(now_ms / 1000.0, KST)
    t = d.strftime('%H:%M')
    if d.date() == n.date():
        return t
    if (d.date() - n.date()).days == 1:
        return '익일 ' + t
    return '%d/%d %s' % (d.month, d.day, t)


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
           'prepApps': 0, 'prepRows': 0, 'delivApps': 0, 'delivRows': 0, 'awQty': 0, 'rowsById': {}}
    for a in apps:
        rp = rows_of(a)
        out['rowsById'][a['id']] = len(rp)
        aw = a.get('awardedQty')
        if aw is not None:
            out['awQty'] += int(aw or 0)
        elif a.get('assignedPlaces') or a.get('assignedTo'):
            out['awQty'] += len(rp)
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


def wait_sync(pg, timeout=40000):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online && !s.saving; }", timeout=timeout)
    except Exception:
        pass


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
        chk('배포 app.js — r173 locEtaInfo(LOC_ETA_DEFAULT_SEC 120/클램프 15~900) · renderLocFloat · setLocPrep(Date.now/delete) · li-cum · locPlaceTxt',
            'var LOC_ETA_DEFAULT_SEC = 120;' in js and 'var LOC_ETA_MIN_SEC = 15;' in js and 'var LOC_ETA_MAX_SEC = 900;' in js
            and 'function locEtaInfo(pg, nowMs)' in js and 'function renderLocFloat(pg, wkLabel)' in js
            and 'if (a.locPrep) a.locPrepAt = Date.now();' in js and 'else delete a.locPrepAt;' in js
            and "class=\"li-cum\">누적 " in js and 'function locPlaceTxt(r)' in js
            and "out.main = '⏱️ 완료!'; out.sub = '100% 완료';" in js, len(js))
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            al = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            css = r.read().decode('utf-8', 'replace')
        chk('배포 admin-loc.html·style.css — #locFloatBar · app.js?v=%s · .loc-float{position:fixed} · print 숨김 · 요일 행 배경' % VER,
            'id="locFloatBar"' in al and 'app.js?v=' + VER in al and '.loc-float{position:fixed;' in css
            and '#locFloatBar,.loc-float{display:none !important;visibility:hidden !important}' in css
            and '.loc-table tr.d-mon td{background:#fbe9dc}' in css and '.loc-table tr.d-tue td{background:#e7f2de}' in css
            and '.loc-table tr.d-wed td{background:#e1eef9}' in css, (len(al), len(css)))
    except Exception as e:
        chk('배포 파일 확인', False, e)
        js = open('/workspace/seosan-banner-lottery/multipage/assets/app.js', encoding='utf-8').read()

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
        pg.wait_for_timeout(600)
        pg.evaluate("(wk) => SEOSAN_VERIFY.locWeek(wk)", '2026-12-28')
        pg.wait_for_timeout(700)

        # ---------- 플로팅 바 ----------
        def dom_float():
            return pg.evaluate("""() => {
              const box = document.querySelector('#locFloatBar'); if (!box) return null;
              const cs = getComputedStyle(box), r = box.getBoundingClientRect();
              const top = document.elementFromPoint(Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2));
              return { pos: cs.position, display: cs.display, z: Number(cs.zIndex) || 0,
                rect: { left: r.left, top: r.top, right: r.right, bottom: r.bottom, height: r.height },
                vh: window.innerHeight, scrollY: window.scrollY,
                txt: box.innerText.replace(/\\s+/g, ' ').trim(),
                inBar: !!(top && top.closest && top.closest('#locFloatBar')),
                eta: (box.querySelector('#locFloatEta') ? box.querySelector('#locFloatEta').innerText.replace(/\\s+/g, ' ').trim() : '') };
            }""")
        f0 = dom_float()
        chk('라이브 플로팅 바 #locFloatBar — position:fixed · z-index %d · viewport 하단 안 · 화면 가운데가 바 자체' % (f0['z'] if f0 else -1),
            f0 and f0['pos'] == 'fixed' and f0['display'] != 'none' and f0['z'] >= 60
            and f0['rect']['top'] >= 0 and f0['rect']['bottom'] <= f0['vh'] and f0['rect']['bottom'] >= f0['vh'] - 60
            and f0['inBar'], f0)
        pg.evaluate("window.scrollTo(0, 1200)")
        pg.wait_for_timeout(300)
        f1 = dom_float()
        chk('라이브 스크롤(scrollY=%d) 뒤에도 플로팅 바 같은 자리·viewport (position:fixed)' % f1['scrollY'],
            f1['pos'] == 'fixed' and abs(f1['rect']['top'] - f0['rect']['top']) < 1 and abs(f1['rect']['bottom'] - f0['rect']['bottom']) < 1
            and f1['rect']['bottom'] <= f1['vh'] and f1['inBar'] and f1['scrollY'] >= 1100, (f0['rect'], f1['rect']))
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)

        p_float = '사전준비 %.1f%% (%d/%d매)' % (e51['prepPct'], e51['prepRows'], e51['rows'])
        d_float = '입고 %.1f%% (%d/%d매)' % (e51['delivPct'], e51['delivRows'], e51['rows'])
        chk('라이브 플로팅 바 문구 — 광고건/설치지역 [↕ 정순][↕ 역순] · %s · %s' % (p_float, d_float),
            all(x in f0['txt'] for x in ['광고건', '설치지역', '↕ 정순', '↕ 역순', p_float, d_float]), f0['txt'][:300])

        now0 = pg.evaluate("Date.now()")
        e0 = pg.evaluate("(n) => SEOSAN_VERIFY.locEta(n)", now0)
        rem0 = e51['rows'] - e51['prepRows']
        exp_at0 = now0 + rem0 * 120 * 1000
        exp_hhmm0 = clock_txt(exp_at0, now0)
        chk('라이브 종료 예정시간(기본 매당 2분) — rem %d매 · 120초/매 · at = now + %d×120초 → %s (독립 계산 KST HH:MM 일치)' % (
            rem0, rem0, exp_hhmm0),
            e0['mode'] == 'base' and e0['rem'] == rem0 and e0['secPerRow'] == 120 and e0['at'] == exp_at0
            and e0['hhmm'] == exp_hhmm0 and e0['main'] == '⏱️ 종료 예정 ' + exp_hhmm0 and e0['sub'] == '예상(매당 2분)'
            and e0['tsCount'] == 0, e0)
        chk('라이브 플로팅 바 종료 예정 칸 — "⏱️ 종료 예정 %s" + "예상(매당 2분) · 남은 %d매" (옛 문자열 locPrepAt 은 타임스탬프로 안 셈)' % (exp_hhmm0, rem0),
            ('⏱️ 종료 예정 ' + exp_hhmm0) in f0['eta'] and '예상(매당 2분)' in f0['eta'] and ('남은 %d매' % rem0) in f0['eta'], f0['eta'])
        prog_eta = pg.evaluate("document.querySelector('#locProgEta').innerText.replace(/\\s+/g, ' ').trim()")
        chk('라이브 #locProgress 안 lp-eta 한 줄 — 같은 종료 예정 시각 · 예상(매당 2분) · 남은 매수',
            ('⏱️ 종료 예정 ' + exp_hhmm0) in prog_eta and '예상(매당 2분)' in prog_eta, prog_eta)

        # ---------- 상단 요약 매수 기준 ----------
        info = pg.evaluate("document.querySelector('#locInfo').textContent")
        cnt = pg.evaluate("document.querySelector('#locCount').textContent")
        want_sum = '게첨 완료 %d/%d매 (%.1f%%) · %d/%d건' % (e51['prepRows'], e51['rows'], e51['prepPct'], e51['prepApps'], e51['apps'])
        chk('라이브 #locInfo·#locCount — "%s" (건수 기준 14.9%% 아님)' % want_sum,
            want_sum in info and want_sum in cnt and '14.9%' not in info and '14.9%' not in cnt, (info, cnt))

        # ---------- 왼쪽 목록 누적 ----------
        def dom_items():
            return pg.evaluate("""() => Array.from(document.querySelectorAll('#locList .loc-item')).map(e => ({
              id: e.getAttribute('data-locpick'), rows: Number(e.getAttribute('data-locrows')),
              cum: Number(e.getAttribute('data-loccum')), pct: e.getAttribute('data-loccumpct'),
              sub: e.querySelector('.li-sub').innerText.replace(/\\s+/g, ' ').trim() }))""")
        it = dom_items()
        cum = 0
        cum_ok = True
        for x in it:
            cum += x['rows']
            if x['cum'] != cum or abs(float(x['pct']) - pct(cum, e51['rows'])) > 1e-9 or ('누적 %d매 (%.1f%%)' % (cum, pct(cum, e51['rows']))) not in x['sub']:
                cum_ok = False
        chk('라이브 왼쪽 목록 누적 — %d건 · 건별 매수 합 %d매 = %d매 · 마지막 건 "누적 %d매 (100.0%%)"' % (len(it), sum(x['rows'] for x in it), e51['rows'], e51['rows']),
            len(it) == e51['apps'] and sum(x['rows'] for x in it) == e51['rows'] and cum_ok
            and it[-1]['cum'] == e51['rows'] and it[-1]['pct'] == '100.0', (len(it), sum(x['rows'] for x in it), it[-1] if it else None))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r173_w51.png'))

        # ---------- 정순/역순 양방향 동기화 ----------
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
        pg.wait_for_timeout(300)
        d_base = pg.evaluate("() => Array.from(document.querySelectorAll('#locDetail table tbody tr td.loc-place b')).map(b => b.textContent.trim())")
        pg.click('#locFloatBar [data-locapprev="1"]')
        pg.wait_for_timeout(350)
        it_rev = dom_items()
        chips = pg.evaluate("() => Array.from(document.querySelectorAll('#locRevChips [data-locapprev=\"1\"]')).map(b => b.className)")
        fbtn = pg.evaluate("() => Array.from(document.querySelectorAll('#locFloatBar [data-locapprev=\"1\"]')).map(b => b.className)")
        chk('라이브 플로팅 바 [광고건 ↕ 역순] 클릭 → 목록 역순 · #locRevChips·플로팅 바 모두 활성 · 역순 누적도 새 순서대로 (마지막 100.0%)',
            pg.evaluate("SEOSAN_VERIFY.locAppRev()") is True and [x['id'] for x in it_rev] == [x['id'] for x in reversed(it)]
            and any('active' in c for c in chips) and any('lfb-btn on' in c for c in fbtn)
            and all(it_rev[k]['cum'] == sum(x['rows'] for x in it_rev[:k + 1]) for k in range(len(it_rev)))
            and it_rev[-1]['cum'] == e51['rows'], (chips, fbtn))
        pg.click('#locFloatBar [data-locrowrev="1"]')
        pg.wait_for_timeout(350)
        d_rev = pg.evaluate("() => Array.from(document.querySelectorAll('#locDetail table tbody tr td.loc-place b')).map(b => b.textContent.trim())")
        chips_r = pg.evaluate("() => Array.from(document.querySelectorAll('#locRevChips [data-locrowrev=\"1\"]')).map(b => b.className)")
        chk('라이브 플로팅 바 [설치지역 ↕ 역순] 클릭 → 상세 표 행 역순 · #locRevChips 설치지역 역순 활성 · 광고건 역순과 독립',
            pg.evaluate("SEOSAN_VERIFY.locRowRev()") is True and d_rev == list(reversed(d_base))
            and any('active' in c for c in chips_r) and pg.evaluate("SEOSAN_VERIFY.locAppRev()") is True, (d_rev[:3], chips_r))
        pg.click('#locRevChips [data-locapprev="0"]')
        pg.wait_for_timeout(300)
        fb = pg.evaluate("() => Array.from(document.querySelectorAll('#locFloatBar [data-locapprev=\"0\"]')).map(b => b.className)")
        chk('라이브 #locRevChips [광고건 ↕ 정순] 클릭 → 플로팅 바 광고건 정순 활성 · 목록 원래 순서 (양방향)',
            pg.evaluate("SEOSAN_VERIFY.locAppRev()") is False and any('lfb-btn on' in c for c in fb)
            and [x['id'] for x in dom_items()] == [x['id'] for x in it], fb)
        pg.click('#locRevChips [data-locrowrev="0"]')
        pg.wait_for_timeout(300)
        chk('라이브 #locRevChips [설치지역 ↕ 정순] 클릭 → 상세 표 원래 행 순서로 원복',
            pg.evaluate("SEOSAN_VERIFY.locRowRev()") is False
            and pg.evaluate("() => Array.from(document.querySelectorAll('#locDetail table tbody tr td.loc-place b')).map(b => b.textContent.trim())") == d_base)

        # ---------- 오른쪽 표 게시장소 · 요일 색 ----------
        d138 = pg.evaluate("""() => Array.from(document.querySelectorAll('#locDetail table tbody tr')).map(tr => ({
          cls: tr.className, place: (tr.querySelector('td.loc-place b') || {}).textContent || '',
          day: (tr.querySelector('.loc-day-tag') || {}).textContent || '',
          bg: getComputedStyle(tr.children[0]).backgroundColor,
          dong: (tr.querySelector('.loc-addr-dong') || {}).textContent || '' }))""")
        chk('라이브 설치코스 표(BM-261224-138) — 게시장소가 붙은 한 칸: 잠홍삼거리B3 · 코아루삼거리(후문)B2 · 세무서사거리D1 · 캐슬아파트 입구B3 · 예천사거리B3',
            [r['place'].strip() for r in d138] == ['잠홍삼거리B3', '코아루삼거리(후문)B2', '세무서사거리D1', '캐슬아파트 입구B3', '예천사거리B3'],
            [r['place'] for r in d138])
        chk('라이브 요일별 행 클래스·배경 — d-mon %s(월 2행) · d-tue %s(화 3행) · 괄호 부연은 주소 칸에만' % (COL_MON, COL_TUE),
            [r['cls'].split()[0] for r in d138] == ['d-mon', 'd-mon', 'd-tue', 'd-tue', 'd-tue']
            and all(r['bg'] == COL_MON for r in d138[:2]) and all(r['bg'] == COL_TUE for r in d138[2:])
            and all(' (' in r['dong'] or '동' in r['dong'] for r in d138), [(r['cls'], r['bg']) for r in d138])
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-132')
        pg.wait_for_timeout(300)
        d132 = pg.evaluate("() => Array.from(document.querySelectorAll('#locDetail table tbody tr td.loc-place b')).map(b => b.textContent.trim())")
        chk('라이브 1동짜리 게시대 게시장소 — 게시대명 + N단 (국립농산물품질관리원5단 · 음암교차로5단)',
            '국립농산물품질관리원5단' in d132 and '음암교차로5단' in d132, d132)
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-138')
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r173_table.png'))

        # ---------- 인쇄 ----------
        pg.emulate_media(media='print')
        pg.wait_for_timeout(200)
        pr = pg.evaluate("getComputedStyle(document.querySelector('#locFloatBar')).display")
        pr_bg = pg.evaluate("getComputedStyle(document.querySelector('#locDetail table tbody tr td')).backgroundColor")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(200)
        chk('라이브 인쇄(@media print) — 플로팅 바 display:none · 요일 행 배경 유지', pr == 'none' and pr_bg == COL_MON, (pr, pr_bg))

        # ---------- 모바일 화면 ----------
        pg.set_viewport_size({'width': 390, 'height': 844})
        pg.wait_for_timeout(400)
        fm = dom_float()
        chk('라이브 모바일(390px) — 플로팅 바 viewport 안 · position:fixed · 가로 넘침 없음',
            fm['pos'] == 'fixed' and fm['rect']['left'] >= 0 and fm['rect']['right'] <= 390
            and fm['rect']['bottom'] <= fm['vh'] and fm['rect']['top'] >= 0, fm['rect'])
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r173_mobile.png'))
        pg.set_viewport_size({'width': 1440, 'height': 1000})

        chk('라이브 동작 중 콘솔 오류 0', len(errs) == 0, errs[:5])
        chk('라이브 읽기 전용 — 비GET 요청 차단(%d건)' % len(blocked),
            len(blocked) >= 1 and all(b.split(' ')[0] in ('POST', 'PATCH') for b in blocked), blocked[:5])
        ctx.close()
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
    print('\n=== r173 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
