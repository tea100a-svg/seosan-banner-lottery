# -*- coding: utf-8 -*-
"""r157 검증 — 목요일 선착순 폐지 · 취소 자리 랜덤 지연 오픈 · 목 18:00 입고 협회 설치.

    python3 seosan-banner-lottery/multipage/verify_r157.py [--live]

[정적]
 1) 캐시 버스터가 전 페이지 20261216r157 · 옛 버전 잔존 0
 2) first.html 로 가는 링크가 남아 있지 않다 (first.html 자신 제외)
 3) '선착순' 문구가 남아 있지 않다 (first.html 안내문 제외)
 4) first.html 은 remain.html 로 넘긴다 (meta refresh + location.replace)
 5) 옛 설치 기준('수요일 18:00까지 입고하면 협회 설치') 잔존 0
 6) guide-rules 에 랜덤 오픈·목 18:00 설치 문구가 있다
 7) 상단 메뉴의 잔여석 접수 탭 라벨이 '잔여석 접수'
[동작 — 로컬 서버 + Chromium]
 8) 33개 페이지 콘솔·페이지 오류 0
 9) first.html?demo=1 → remain.html
10) 홈 주간 타임라인 5칸 — 취소 자리 랜덤 공개 / 잔여석 접수 (선착순 없음)
11) 잔여석 접수 페이지 — 주차 칩 · 기본 주차 = 이번 주
12) 개별 취소 랜덤 지연 — 30~180분, 매번 다른 값 (20회 중 서로 다른 값 ≥ 12)
13) 수요일 18:30 취소 → 다음 일과일(목) 09:00~18:00
14) 금요일 17:30 취소 → 18:00 을 넘으면 다음 일과일(월) 09:00~18:00
15) 일괄 취소분 → 그 주 목요일 09:00~12:00 분산
16) 실제 취소 → 오픈 시각 저장 · 오픈 전 잠금(잔여 불변) · 오픈 후 잔여 +1
17) 취소 2건 이상 → 오픈 시각이 서로 다르다
18) 관리자 입고 화면 '⏱ 취소석 오픈 대기' 표 — 잠긴 자리 표시
19) 잔여석 접수 예약(다음 주) → remainRule · installRule · 입고 마감 = 그 주 목 18:00
20) 입고 17:00 = 협회 설치 / 19:30 = 직접 설치
21) 입고 마감이 지난 뒤 접수 → 즉시 직접 설치 · 미입고 취소 대상 제외
22) 게시대 현황 카드 합 = 주간 합계 = 잔여석 접수 잔여
23) guide-rules 화면에 랜덤 오픈 문구 노출

종료 코드 0 = 전 항목 통과, 1 = 실패.
"""
import functools
import glob
import http.server
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBDIR = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBDIR + ':' + os.environ.get('LD_LIBRARY_PATH', '')

LIVE = '--live' in sys.argv
LIVE_BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
VER = '20261216r157'
RESULTS = []


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:400]))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad_ver, old_ver, first_links, firstcome, redirect_ok = [], [], [], [], False
    old_install = []
    for f in pages:
        s = open(f, encoding='utf-8').read()
        name = os.path.basename(f)
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        if vs and any(v != VER for v in vs):
            bad_ver.append((name, sorted(set(vs))))
        if re.search(r'\?v=20261212r15[0-9]', s):
            old_ver.append(name)
        if name != 'first.html' and 'first.html' in s:
            first_links.append(name)
        body = re.sub(r'<script[\s\S]*?</script>', '', s)
        if name != 'first.html' and '선착순' in body:
            firstcome.append((name, len(re.findall('선착순', body))))
        if re.search(r'수요일 18:00까지 입고(를|하면)', s):
            old_install.append(name)
    chk('캐시 버스터 전 페이지 %s' % VER, not bad_ver, bad_ver[:4])
    chk('구버전 ?v=20261212r15x 잔존 0', not old_ver, old_ver[:4])
    chk('first.html 링크 잔존 0 (first.html 자신 제외)', not first_links, first_links[:5])
    chk("'선착순' 문구 잔존 0 (first.html 안내문 제외)", not firstcome, firstcome[:5])
    chk("옛 설치 기준('수요일 18:00까지 입고하면 협회 설치') 잔존 0", not old_install, old_install[:5])

    fp = open(os.path.join(ROOT, 'first.html'), encoding='utf-8').read()
    redirect_ok = ('url=remain.html' in fp) and ("location.replace('remain.html')" in fp)
    chk('first.html → remain.html 이동 (meta + location.replace)', redirect_ok)

    gr = open(os.path.join(ROOT, 'guide-rules.html'), encoding='utf-8').read()
    chk('guide-rules — 취소 자리 랜덤 오픈 원칙 문구',
        ('랜덤' in gr) and ('30분~3시간' in gr) and ('잔여석 접수로 열립니다' in gr or '잔여석 접수' in gr))
    chk('guide-rules — 목요일 18:00까지 입고하면 협회 설치',
        '목요일 18:00까지 입고하면 협회 설치' in gr or '목요일 18:00까지 입고를 마치면 협회가 설치' in gr)
    chk('guide-rules — 금요일 접수 제한 문구 삭제', '접수 제한' not in gr or '잔여석 접수 계속' in gr)

    nav_bad = []
    for f in pages:
        if os.path.basename(f) == 'first.html':
            continue
        s = open(f, encoding='utf-8').read()
        m = re.search(r'<a class="tab[^"]*" href="remain\.html"[\s\S]*?</svg>\s*([^<\n]+)\s*\n\s*</a>', s)
        if not m or '잔여석 접수' not in m.group(1):
            nav_bad.append(os.path.basename(f))
    chk('상단 메뉴 잔여석 접수 탭 라벨', not nav_bad, nav_bad[:5])
    return pages


def main():
    pages = static_checks()
    socketserver.TCPServer.allow_reuse_address = True
    httpd = None
    if LIVE:
        base = LIVE_BASE
    else:
        httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width': 1600, 'height': 1000})
            ctx.add_init_script(
                "try{localStorage.setItem('seosan-sb-sync-off','1');if(!localStorage.getItem('seosan-demo-now'))localStorage.setItem('seosan-demo-now','2026-12-16');"
                "if(!localStorage.getItem('seosan-demo-time'))localStorage.setItem('seosan-demo-time','10:00')}catch(e){}")
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))

            # ── 8) 전 페이지 오류 0
            perrs = []
            for f in pages:
                n0 = len(errors)
                page.goto(base + os.path.basename(f) + '?demo=1', wait_until='load')
                page.wait_for_timeout(420)
                if len(errors) > n0:
                    perrs.append((os.path.basename(f), errors[n0:n0 + 1]))
            chk('%d개 페이지 콘솔·페이지 오류 0' % len(pages), not perrs, perrs[:3])

            # ── 9) first.html 리다이렉트
            page.goto(base + 'first.html?demo=1', wait_until='load')
            page.wait_for_timeout(800)
            chk('first.html → remain.html', page.url.endswith('remain.html'), page.url)
            close_modal(page)

            # ── 10) 홈·이용안내 문구 (요일별 일정)
            page.goto(base + 'index.html?demo=1', wait_until='load')
            page.wait_for_timeout(1200)
            home = page.inner_text('body')
            chk('홈 화면 — 선착순 문구 없음 · 잔여석 접수 안내', '선착순' not in home and '잔여석' in home)
            page.goto(base + 'guide-rules.html?demo=1', wait_until='load')
            page.wait_for_timeout(1100)
            thu = page.text_content('#guideFirstProc') or ''
            proc = page.inner_text('.proc')
            chk('이용안내 목요일 칸 — 취소 자리 랜덤 공개', '랜덤' in thu and ('취소 자리' in thu), thu[:120])
            chk('이용안내 목요일 칸 — 18:00 입고·협회 설치', '18:00' in thu and '협회 설치' in thu, thu[:120])
            chk('이용안내 금요일 칸 — 잔여석 접수 계속', '잔여석 접수 계속' in proc)

            # ── 11) 잔여석 접수 화면
            page.goto(base + 'remain.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            close_modal(page)
            chips = page.evaluate("() => Array.from(document.querySelectorAll('#fcWeekPick [data-fcweek]')).map(b => b.getAttribute('data-fcweek'))")
            chk('잔여석 접수 — 주차 칩 있음', len(chips) >= 1, chips)
            chk('기본 주차 = 이번 주 게첨', page.evaluate("() => window.SEOSAN_VERIFY.fcWeek()") == page.evaluate("() => window.SEOSAN_VERIFY.round().CUR.start"))
            chk('2단계에 취소석 창구 안내', '잔여석 접수는 요일·일과시간 제한 없이' in page.inner_text('#fcDayChips'))

            # ── 12~15) 랜덤 오픈 계획 (12-21 게첨 주 기준)
            WK = '2026-12-21'
            p12 = page.evaluate("(w) => window.SEOSAN_VERIFY.planRelease(w, '2026-12-16 10:00', false)", WK)
            mins = int(p12[11:13]) * 60 + int(p12[14:16]) - 600

            def hhmm(s):
                return int(s[11:13]) * 60 + int(s[14:16])

            chk('개별 취소 — 30~180분 뒤 (평일 일과시간 안)', p12[:10] == '2026-12-16' and 30 <= mins <= 180, p12)
            vals = set(page.evaluate("(w) => window.SEOSAN_VERIFY.planRelease(w, '2026-12-16 10:00', false)", WK) for _ in range(20))
            chk('매번 다른 랜덤 (20회 중 서로 다른 값 ≥ 12)', len(vals) >= 12, len(vals))
            p13 = page.evaluate("(w) => window.SEOSAN_VERIFY.planRelease(w, '2026-12-16 18:30', false)", WK)
            chk('수요일 18:30 취소 → 다음 일과일(목) 09:00~18:00', p13[:10] == '2026-12-17' and 540 <= hhmm(p13) < 1080, p13)
            p14 = page.evaluate("(w) => window.SEOSAN_VERIFY.planRelease(w, '2026-12-18 17:30', false)", WK)
            chk('금요일 17:30 취소(18:00 초과) → 다음 일과일(월) 09:00~18:00', p14[:10] == '2026-12-21' and 540 <= hhmm(p14) < 1080, p14)
            bulk = [page.evaluate("(w) => window.SEOSAN_VERIFY.planRelease(w, '2026-12-16 18:05', true)", WK) for _ in range(8)]
            chk('일괄 취소분 → 목요일 09:00~12:00', all(b[:10] == '2026-12-17' and 540 <= hhmm(b) < 720 for b in bulk), bulk[:4])
            chk('일괄 취소분 자리별 분산 (서로 다른 시각 ≥ 3)', len(set(bulk)) >= 3, sorted(set(bulk)))

            # ── 16) 실제 취소 — 잠금 → 오픈
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            tgt = page.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                const a = st.apps.filter(x => x.status === '입고대기' && !x.official && (x.assignedPlaces || []).length
                    && String(x.start) >= '2026-12-21').sort((x, y) => (x.assignedPlaces.length - y.assignedPlaces.length))[0];
                if (!a) return null;
                const pid = a.assignedPlaces[0].pid, wk = String(a.start).slice(0, 10);
                return { id: a.id, pid: pid, week: wk, free: V.seatFree(pid, wk), locked: V.lockedCancelCount(pid, wk) }; }""")
            chk('검증용 입고대기 건 확보', bool(tgt), tgt)
            if tgt:
                pid, wk = tgt['pid'], tgt['week']
                page.evaluate("(id) => window.SEOSAN_VERIFY.cancelKind(id, 'force')", tgt['id'])
                page.wait_for_timeout(500)
                at = page.evaluate("(a) => window.SEOSAN_VERIFY.cancelAtList(a[0], a[1])", [pid, wk])
                chk('취소 → 오픈 시각 1건 저장', len(at) == 1 and re.match(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$', at[0]), at)
                chk('오픈 전에는 잠금(잔여 불변)', page.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a[0], a[1])", [pid, wk]) == tgt['free']
                    and page.evaluate("(a) => window.SEOSAN_VERIFY.lockedCancelCount(a[0], a[1])", [pid, wk]) == tgt['locked'] + 1, (tgt, at))
                nxt = at[0][:10]
                page.evaluate("(d) => window.SEOSAN_VERIFY.setNow(d)", '2026-12-31')
                page.wait_for_timeout(700)
                chk('오픈 시각이 지나면 잔여 +1', page.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a[0], a[1])", [pid, wk]) == tgt['free'] + 1,
                    page.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a[0], a[1])", [pid, wk]))
                chk('오픈 뒤 잠금 0', page.evaluate("(a) => window.SEOSAN_VERIFY.lockedCancelCount(a[0], a[1])", [pid, wk]) == 0)
                page.evaluate("(d) => window.SEOSAN_VERIFY.setNow(d)", '2026-12-16')
                page.wait_for_timeout(500)

            # ── 17) 취소 여러 건 — 서로 다른 오픈 시각
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            ids = page.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                return st.apps.filter(x => x.status === '입고대기' && !x.official && (x.assignedPlaces || []).length
                    && String(x.start) >= '2026-12-21').slice(0, 4)
                  .map(x => ({ id: x.id, pid: x.assignedPlaces[0].pid, week: String(x.start).slice(0, 10) })); }""")
            ats = []
            for it in ids:
                page.evaluate("(id) => window.SEOSAN_VERIFY.cancelKind(id, 'force')", it['id'])
                page.wait_for_timeout(220)
                lst = page.evaluate("(a) => window.SEOSAN_VERIFY.cancelAtList(a[0], a[1])", [it['pid'], it['week']])
                if lst:
                    ats.append(lst[-1])
            chk('취소 %d건 — 오픈 시각이 서로 다르다' % len(ats), len(ats) >= 2 and len(set(ats)) == len(ats), ats)

            # ── 18) 관리자 취소석 오픈 대기 표
            page.goto(base + 'admin-deliver.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            close_modal(page)
            q = page.evaluate("() => window.SEOSAN_VERIFY.cancelQueue()")
            rows = page.evaluate("() => document.querySelectorAll('#cancelWaitTable tbody tr').length")
            badges = page.evaluate("() => document.querySelectorAll('#cancelWaitTable .badge').length")
            chk('관리자 — 취소석 오픈 대기 표 렌더', rows >= 1 and rows == len(q), (rows, len(q)))
            chk('관리자 — 상태 배지(오픈 대기/접수 중)', badges >= rows, badges)
            chk('관리자 — 요약에 오픈 대기·오픈됨 면수', '오픈 대기' in (page.text_content('#cancelWaitInfo') or ''), page.text_content('#cancelWaitInfo'))

            # ── 19~21) 설치 기준 · 늦은 접수
            page.goto(base + 'remain.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            close_modal(page)
            chips = page.evaluate("() => Array.from(document.querySelectorAll('#fcWeekPick [data-fcweek]')).map(b => b.getAttribute('data-fcweek'))")
            future = [c for c in chips if c > page.evaluate("() => window.SEOSAN_VERIFY.round().CUR.start")]
            chk('다음 주 이후 주차 칩 확보', bool(future), chips)
            if future:
                wk = future[0]
                page.evaluate("(w) => window.SEOSAN_VERIFY.setFcWeek(w)", wk)
                page.wait_for_timeout(500)
                pid = page.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                    const c = st.placements.filter(p => !p.broken && !p.low && p.kind !== 'official' && V.fcLeftOf(p.id) > 0)[0];
                    return c && c.id; }""")
                app = page.evaluate("(pid) => window.SEOSAN_VERIFY.book(pid, {name:'검증광고', biz:'', phone:'010-0000-0000', kind:'agency'})", pid)
                chk('잔여석 예약 생성', bool(app) and app.get('start') == wk, app and app.get('start'))
                chk('예약 — remainRule · installRule remain-thu18', bool(app) and app.get('remainRule') is True and app.get('installRule') == 'remain-thu18',
                    app and (app.get('remainRule'), app.get('installRule')))
                cut = page.evaluate("(w) => window.SEOSAN_VERIFY.remainDeliverAt(w)", wk)
                chk('입고 마감 = 그 주 목요일 18:00', cut.endswith('18:00') and cut[:10] == page.evaluate("""(w) => { const d = new Date(w + 'T00:00:00'); d.setDate(d.getDate() - 4);
                    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }""", wk), cut)
                chk('예약 deliveryDue = 목 18:00', (app or {}).get('deliveryDue') == cut, (app or {}).get('deliveryDue'))
                page.evaluate("""(x) => { const a = window.SEOSAN_VERIFY.state().apps.filter(y => y.id === x[0])[0]; a.deliveredAt = x[1]; }""", [app['id'], cut[:10] + ' 17:00'])
                m17 = page.evaluate("(id) => window.SEOSAN_VERIFY.installOf(id)", app['id'])
                page.evaluate("""(x) => { const a = window.SEOSAN_VERIFY.state().apps.filter(y => y.id === x[0])[0]; a.deliveredAt = x[1]; }""", [app['id'], cut[:10] + ' 19:30'])
                m19 = page.evaluate("(id) => window.SEOSAN_VERIFY.installOf(id)", app['id'])
                chk('입고 17:00 → 협회 설치', m17 and m17['k'] == 'assoc', m17)
                chk('입고 19:30 → 직접 설치', m19 and m19['k'] == 'direct', m19)

                # 마감 뒤 접수 — 직접 설치 · 미입고 대상 제외
                page.evaluate("""(x) => { const st = window.SEOSAN_VERIFY.state();
                    st.apps.push({ id: 'T-R157-LATE', round: '2026-W99', week: x[0], start: x[0], status: '잔여석확정', company: '지연접수',
                      advertiser: '지연접수', qty: 1, awardedQty: 1, placements: [], assignedPlaces: [{ pid: 'P01', qty: 1, slot: '' }],
                      appliedAt: x[1], remainRule: true, installRule: 'remain-thu18', deliveryDue: x[2], paid: false, delivered: false, mine: true }); }""",
                               [wk, cut[:10] + ' 19:00', cut])
                late = page.evaluate("(id) => window.SEOSAN_VERIFY.installOf(id)", 'T-R157-LATE')
                chk('마감 뒤 접수 → 즉시 직접 설치', late and late['k'] == 'direct', late)
                chk('마감 뒤 접수 건은 미입고 취소 대상 아님', 'T-R157-LATE' not in page.evaluate("() => window.SEOSAN_VERIFY.missedList()"))

            # ── 22) 숫자 일치 (현재 주)
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            close_modal(page)
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-16')")
            page.wait_for_timeout(700)
            cmp = page.evaluate("""() => {
              const V = window.SEOSAN_VERIFY, st = V.state(), rd = V.round(); const cur = rd.CUR.start;
              const cards = [...document.querySelectorAll('#kindGrid-normal .fc-item')].map(c => {
                const pid = c.getAttribute('data-detail'); const txt = (c.querySelector('.fcount b') || {}).textContent || '';
                return { pid: pid, card: Number(String(txt).split('/')[0]) };
              }).filter(x => x.pid);
              const mismatch = cards.filter(x => V.seatFree(x.pid, cur) !== x.card).slice(0, 5);
              const sum = cards.reduce((n, x) => n + x.card, 0);
              return { n: cards.length, mismatch: mismatch, sum: sum, live: st.placements.filter(p => !p.broken).reduce((n, p) => n + V.seatFree(p.id, cur), 0) }; }""")
            chk('현황 카드 = 게시대 잔여 (slotPlan)', not cmp['mismatch'] and cmp['n'] > 50, cmp['mismatch'])
            chk('현황 카드 합 = 주간 잔여 합', cmp['sum'] == cmp['live'], (cmp['sum'], cmp['live']))
            page.goto(base + 'remain.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            rm = page.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state(), rd = V.round();
                let n = 0, bad = 0;
                st.placements.forEach(p => { const f = V.fcLeftOf(p.id); if (f !== V.seatFree(p.id, rd.CUR.start)) bad += 1; n += f; });
                return { n: n, bad: bad }; }""")
            chk('잔여석 접수 잔여 = 주간 잔여', rm['bad'] == 0, rm['bad'])
            chk('잔여석 접수 잔여 합 = 현황 합계', rm['n'] == cmp['live'], (rm['n'], cmp['live']))
            ov = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            chk('가로 넘침 0 (잔여석 접수)', ov <= 2, ov)
            page.screenshot(path='/workspace/downloads/verify_r157_remain%s.png' % ('_live' if LIVE else ''), full_page=False)

            # ── 24) 실제 접수 흐름 (4단계 제출) — 다음 주 / 이번 주 · 새 프로필(12-21 기준)
            ctx2 = browser.new_context(viewport={'width': 1500, 'height': 1100})
            ctx2.add_init_script("try{localStorage.setItem('seosan-sb-sync-off','1');localStorage.setItem('seosan-demo-now','2026-12-21');localStorage.setItem('seosan-demo-time','10:30')}catch(e){}")
            p2 = ctx2.new_page()
            p2.on('console', lambda m: errors.append('console2:' + m.text) if m.type == 'error' else None)
            p2.on('pageerror', lambda e: errors.append('pageerror2:' + str(e)))
            p2.goto(base + 'status.html?demo=1', wait_until='load')
            p2.wait_for_timeout(1800)
            p2.goto(base + 'remain.html?demo=1', wait_until='load')
            p2.wait_for_timeout(1700)
            close_modal(p2)
            p2.evaluate("() => window.SEOSAN_VERIFY.guestAccept()")
            chips2 = p2.evaluate("() => Array.from(document.querySelectorAll('#fcWeekPick [data-fcweek]')).map(b => b.getAttribute('data-fcweek'))")
            chk('다음 주 이후 주차 칩 2개 이상 (접수 경로)', len(chips2) >= 2, chips2)
            if len(chips2) >= 2:
                fw = chips2[-1]
                p2.evaluate("(w) => window.SEOSAN_VERIFY.setFcWeek(w)", fw)
                p2.wait_for_timeout(500)
                p2.evaluate("""() => window.SEOSAN_VERIFY.fcSet({ advertiser: '검증상사', phone: '010-0000-1111',
                    text: '검증 문구입니다', qty: 1, file: true, license: true, agree: true, picks: 'auto' })""")
                sid = p2.evaluate("() => window.SEOSAN_VERIFY.fcSubmit()")
                p2.wait_for_timeout(500)
                sa = p2.evaluate("(id) => { const a = window.SEOSAN_VERIFY.state().apps.filter(x => x.id === id)[0]; return a && { start: a.start, status: a.status, remainRule: a.remainRule, installRule: a.installRule, due: a.deliveryDue }; }", sid)
                chk('접수 제출 — 다음 주 잔여석 확정', bool(sid) and bool(sa) and sa['status'] == '잔여석확정', (sid, sa))
                chk('접수 제출 — 잔여석 설치 규칙(목 18:00)', bool(sa) and sa['remainRule'] is True and sa['installRule'] == 'remain-thu18'
                    and sa['due'] == p2.evaluate("(w) => window.SEOSAN_VERIFY.remainDeliverAt(w)", sa['start'] if sa else ''), sa)
                close_modal(p2)
            curw = p2.evaluate("() => window.SEOSAN_VERIFY.round().CUR.start")
            p2.goto(base + 'remain.html?demo=1', wait_until='load')
            p2.wait_for_timeout(1600)
            close_modal(p2)
            p2.evaluate("() => window.SEOSAN_VERIFY.guestAccept()")
            p2.evaluate("(w) => window.SEOSAN_VERIFY.setFcWeek(w)", curw)
            p2.wait_for_timeout(400)
            p2.evaluate("""() => window.SEOSAN_VERIFY.fcSet({ advertiser: '검증상사2', phone: '010-0000-2222',
                text: '진행 주간 검증 문구', qty: 1, file: true, license: true, agree: true, picks: 'auto' })""")
            sid2 = p2.evaluate("() => window.SEOSAN_VERIFY.fcSubmit()")
            p2.wait_for_timeout(400)
            sa2 = p2.evaluate("(id) => { const a = window.SEOSAN_VERIFY.state().apps.filter(x => x.id === id)[0]; return a && { start: a.start, status: a.status, remainRule: a.remainRule, directInstall: a.directInstall }; }", sid2)
            chk('접수 제출 — 진행 중 주간은 직접 설치', bool(sa2) and sa2['status'] == '게시중' and sa2['directInstall'] is True, (sid2, sa2))
            ctx2.close()

            # ── 23) guide-rules 화면
            page.goto(base + 'guide-rules.html?demo=1', wait_until='load')
            page.wait_for_timeout(1100)
            txt = page.inner_text('body')
            chk('이용안내 화면 — 랜덤 오픈 원칙', '랜덤' in txt and '30분~3시간' in txt)
            chk('이용안내 화면 — 목요일 18:00 협회 설치', '목요일 18:00까지 입고하면 협회 설치' in txt)
            chk('이용안내 화면 — 선착순 문구 없음', '선착순' not in txt)
            browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    bad = [r for r in RESULTS if not r[1]]
    print('\n결과: %d/%d 통과' % (len(RESULTS) - len(bad), len(RESULTS)))
    if errors:
        print('콘솔 오류 %d건 — %s' % (len(errors), errors[:3]))
    return 0 if not bad else 1


def close_modal(page):
    try:
        page.evaluate("""() => { const m = document.querySelector('#modal.open'); if (!m) return false;
            const b = m.querySelector('[data-close]'); if (b) { b.click(); return true; }
            const bg = m.querySelector('.modal-bg'); if (bg) { bg.click(); return true; } return false; }""")
        page.wait_for_timeout(300)
    except Exception:
        pass


if __name__ == '__main__':
    sys.exit(main())
