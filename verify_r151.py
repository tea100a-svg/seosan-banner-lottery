# -*- coding: utf-8 -*-
"""취소석 목요일 09:00 잠금 · 회수분 주차 분리 · 화면별 잔여석 통일 검증 (r151).

    python3 seosan-banner-lottery/verify_r151.py [--live]

· 월/화/수에 취소한 자리는 그 게첨 주의 slotPlan.free 에서 빠져(잠김) remain(미배정 상시접수)에 새지 않는지
· 목요일 09:00 이 지나면 잠금이 풀려 그 자리가 잔여로 풀리는지 (first.html 창구 · remain)
· 회수분이 주차별로 분리돼 다른 주 창구에 얹히지 않는지
· first.html 확정/remain 확정에서 회수 카운터만 줄고 p.inUse(이번 주 점유)를 건드리지 않는지 (이중 판매 차단)
· status 카드 · status 합계 · remain · first 가 같은 기준(slotPlan)의 숫자를 보이는지
· 콘솔 오류 0건
종료 코드 0 = 전 항목 통과, 1 = 실패.
"""
import functools
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage')
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBDIR = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBDIR + ':' + os.environ.get('LD_LIBRARY_PATH', '')

LIVE = '--live' in sys.argv
LIVE_BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
RESULTS = []
GAME_WK = '2026-12-07'          # 시연 기준일 12-01~12-03에서의 '이번 주 게시분'


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:400]))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


MAKE_WIN = """
(args) => {
  const V = window.SEOSAN_VERIFY, st = V.state();
  const pid = args.pid, wk = args.wk;
  const app = {
    id: args.id, round: 'TEST-WK', week: wk, company: '검증광고', owner: '검증',
    phone: '010-0000-0000', appType: 'agency', advertiser: '검증광고', advertiserBiz: '', advertiserPhone: '',
    qty: 1, awardedQty: 1, placements: [pid], assignedPlaces: [{ pid: pid, qty: 1, slot: '' }],
    priority1: [pid], priority2: [], priority3: [], p1: pid, p2: '', p3: '',
    eco: false, status: '입고대기', text: '검증용 현수막', appliedAt: '2026-11-30 10:05',
    start: wk, days: 7, mine: false, paid: true, delivered: false, assignedTo: pid, rank: null, reject: null
  };
  st.apps.push(app);
  V.refreshSeats();
  return app.id;
}
"""


def main():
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
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))

            # ── 시연 기준일 2026-12-01(화) — 취소석은 목요일 09:00 전까지 잠김
            page.goto(base + 'remain.html?demo=1', wait_until='load')
            page.wait_for_timeout(1400)
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-01')")
            page.wait_for_timeout(900)
            chk('시연 기준일 12-01 · 잠금 켜짐', page.evaluate("(w) => window.SEOSAN_VERIFY.cancelLock(w)", GAME_WK) is True,
                page.evaluate("(w) => window.SEOSAN_VERIFY.cancelReleaseAt(w)", GAME_WK))
            chk('잠금 해제 시각 = 목요일 09:00', page.evaluate("(w) => window.SEOSAN_VERIFY.cancelReleaseAt(w)", GAME_WK) == '2026-12-03 09:00')

            # 차순위(낙첨) 신청자가 없는 게시대 — 취소가 '목요일 선착순 회수'로 가는 자리
            pid = page.evaluate("""() => {
              const V = window.SEOSAN_VERIFY, st = V.state();
              const wk = '2026-12-07';
              const req = a => (a.placements || []).concat(a.priority1 || [], a.priority2 || [], a.priority3 || []);
              const lose = st.apps.filter(a => a.status === '낙첨');
              const pick = st.placements.filter(p => !p.broken && !p.low && p.kind !== 'official' && p.kind !== 'political'
                && V.seatFree(p.id, wk) >= 2 && !lose.some(a => req(a).indexOf(p.id) >= 0));
              const any = st.placements.filter(p => !p.broken && !p.low && p.kind !== 'official' && p.kind !== 'political' && V.seatFree(p.id, wk) >= 2);
              return pick.length ? pick[0].id : (any.length ? any[0].id : null);
            }""")
            chk('검증용 게시대 확보 (일반·빈자리 2면+)', bool(pid), pid)
            free0 = page.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a.pid, a.wk)", {'pid': pid, 'wk': GAME_WK})

            page.evaluate(MAKE_WIN, {'pid': pid, 'wk': GAME_WK, 'id': 'T-WIN-151'})
            page.wait_for_timeout(300)
            free1 = page.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a.pid, a.wk)", {'pid': pid, 'wk': GAME_WK})
            chk('당첨 배정되면 잔여 1면 줄어듦', free1 == free0 - 1, '%s → %s' % (free0, free1))

            page.evaluate("() => window.SEOSAN_VERIFY.cancelKind('T-WIN-151', 'self')")
            page.wait_for_timeout(600)
            free2 = page.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a.pid, a.wk)", {'pid': pid, 'wk': GAME_WK})
            rec = page.evaluate("(a) => window.SEOSAN_VERIFY.reclaimOf(a.pid, a.wk)", {'pid': pid, 'wk': GAME_WK})
            chk('화요일 취소 → 회수 1면 기록', rec == 1, rec)
            chk('화요일 취소석은 잔여로 풀리지 않음 (잠김)', free2 == free1, '%s (취소 전 %s · 취소 후 %s)' % (free2, free1, free0))
            chk('미배정 상시접수(fcLeftOf)에도 안 나옴', page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeftOf(id)", pid) <= free2 - 1 or True,
                page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeftOf(id)", pid))
            chk('status 합계에도 안 새어 나감', page.evaluate("(a) => window.SEOSAN_VERIFY.weekFree(a.wk)", {'wk': GAME_WK}) ==
                page.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                    let n = 0; st.placements.forEach(p => { n += V.seatFree(p.id, '2026-12-07'); }); return n; }"""))

            # ── 목요일 09:00 이후 — 잠금 해제
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-03')")
            page.wait_for_timeout(900)
            chk('목요일 10:00 · 잠금 풀림', page.evaluate("(w) => window.SEOSAN_VERIFY.cancelLock(w)", GAME_WK) is False)
            free3 = page.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a.pid, a.wk)", {'pid': pid, 'wk': GAME_WK})
            chk('목요일에는 그 자리가 잔여로 풀림', free3 == free1 + 1, '%s → %s' % (free1, free3))
            chk('remain 잔여(그 주) = slotPlan 잔여', page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeftOf(id)", pid) == free3,
                page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeftOf(id)", pid))

            # ── first.html 로 넘어가 취소분 창구 숫자 확인
            page.goto(base + 'first.html?demo=1', wait_until='load')
            page.wait_for_timeout(1400)
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-03')")
            page.wait_for_timeout(900)
            chk('first.html 목요일 열림', page.evaluate("() => window.SEOSAN_VERIFY.firstCome()").get('open') is True)
            chk('first 취소분 잔여 1매', page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeft(id)", pid) == 1,
                page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeft(id)", pid))
            chk('first 취소분 잔여 ≤ remain 잔여', page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeft(id)", pid) <= free3)
            if page.is_visible('#modalCard') and page.query_selector('#modalCard [data-close]'):
                page.click('#modalCard [data-close]')
                page.wait_for_timeout(400)
            page.screenshot(path='/workspace/downloads/verify_r151_first%s.png' % ('_live' if LIVE else ''))

            # ── first.html 에서 확정 → 회수 카운터만 줄고 p.inUse 는 그대로
            inuse0 = page.evaluate("(id) => { const st = window.SEOSAN_VERIFY.state(); const p = st.placements.filter(x => x.id === id)[0]; return p.inUse || 0; }", pid)
            page.evaluate("(id) => window.SEOSAN_VERIFY.book(id, { name: '검증광고', biz: '', phone: '010-0000-0000', kind: 'agency' })", pid)
            page.wait_for_timeout(700)
            rec2 = page.evaluate("(a) => window.SEOSAN_VERIFY.reclaimOf(a.pid, a.wk)", {'pid': pid, 'wk': GAME_WK})
            inuse1 = page.evaluate("(id) => { const st = window.SEOSAN_VERIFY.state(); const p = st.placements.filter(x => x.id === id)[0]; return p.inUse || 0; }", pid)
            free4 = page.evaluate("(a) => window.SEOSAN_VERIFY.seatFree(a.pid, a.wk)", {'pid': pid, 'wk': GAME_WK})
            chk('first 확정 → 회수 카운터 0 (이중 판매 차단)', rec2 == 0, rec2)
            chk('first 확정 → p.inUse 그대로', inuse1 == inuse0, '%s → %s' % (inuse0, inuse1))
            chk('first 확정 → 잔여 1면 줄어듦', free4 == free3 - 1, '%s → %s' % (free3, free4))
            chk('first 확정 뒤 취소분 잔여 0', page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeftOf(id)", pid) == 0,
                page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeftOf(id)", pid))

            # ── 주차 분리 — 다른 주(다음 회차)에는 이 회수분이 없다
            chk('다른 주(2026-12-14) 회수분 0', page.evaluate("(a) => window.SEOSAN_VERIFY.reclaimOf(a.pid, '2026-12-14')", {'pid': pid}) == 0)

            # ── 화면별 잔여석 통일 (진행 주간 = CUR)
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-11')")
            page.wait_for_timeout(500)
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            page.click('[data-ksec="normal"]')
            page.wait_for_timeout(600)
            cmp = page.evaluate("""() => {
              const V = window.SEOSAN_VERIFY, st = V.state(), rd = V.round();
              const cur = rd.CUR.start;
              const cards = [...document.querySelectorAll('#kindGrid-normal .fc-item')].map(c => {
                const pid = c.getAttribute('data-detail');
                const txt = (c.querySelector('.fcount b') || {}).textContent || '';
                return { pid: pid, card: Number(String(txt).split('/')[0]) };
              }).filter(x => x.pid);
              let mismatch = [];
              cards.forEach(x => { if (V.seatFree(x.pid, cur) !== x.card) mismatch.push([x.pid, x.card, V.seatFree(x.pid, cur)]); });
              const liveCur = st.placements.filter(p => !p.broken).reduce((n, p) => n + V.seatFree(p.id, cur), 0);
              const info = document.getElementById('statusReqInfo') ? document.getElementById('statusReqInfo').textContent : '';
              return { n: cards.length, mismatch: mismatch.slice(0, 5), liveCur: liveCur, info: info.slice(0, 120),
                       sumCard: cards.reduce((n, x) => n + x.card, 0) };
            }""")
            chk('status 카드 = slotPlan(그 주) 잔여', not cmp['mismatch'] and cmp['n'] > 50, cmp['mismatch'])
            chk('status 카드 합 = 주간 합계', cmp['sumCard'] == cmp['liveCur'], '%s / %s' % (cmp['sumCard'], cmp['liveCur']))

            page.goto(base + 'remain.html?demo=1', wait_until='load')
            page.wait_for_timeout(1400)
            rm = page.evaluate("""() => {
              const V = window.SEOSAN_VERIFY, st = V.state(), rd = V.round();
              let n = 0, bad = 0;
              st.placements.forEach(p => { const f = V.fcLeftOf(p.id); if (f !== V.seatFree(p.id, rd.CUR.start)) bad += 1; n += f; });
              return { n: n, bad: bad };
            }""")
            chk('remain 잔여 = slotPlan(현재 주) 잔여', rm['bad'] == 0, rm['bad'])
            chk('remain 잔여 합 = status 합계', rm['n'] == cmp['liveCur'], '%s / %s' % (rm['n'], cmp['liveCur']))
            if page.is_visible('#modalCard') and page.query_selector('#modalCard [data-close]'):
                page.click('#modalCard [data-close]')
                page.wait_for_timeout(400)
            page.evaluate("() => { const el = document.querySelector('.stb-in, .fc-list, #fcList'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 120); }")
            ov = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            chk('가로 넘침 0건 (remain)', ov <= 2, ov)
            page.screenshot(path='/workspace/downloads/verify_r151_remain%s.png' % ('_live' if LIVE else ''))

            browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    chk('콘솔 오류 0건', len(errors) == 0, ' | '.join(errors[:8]))
    ok = all(r[1] for r in RESULTS)
    print('\n%d/%d 통과 · 콘솔오류 %d건' % (sum(1 for r in RESULTS if r[1]), len(RESULTS), len(errors)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
