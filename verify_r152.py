# -*- coding: utf-8 -*-
"""취소석 시드·승계 주차 패치 검증 (r152).

    python3 seosan-banner-lottery/verify_r152.py [--live]

· 시드·이전 저장분의 취소 건(2026-W48-33 등)이 그 게첨 주(2026-12-07)의 회수 잠금으로 집계돼
  미배정 상시접수(remain)·현황 잔여로 새지 않는지 (r151 '구멍 1')
· 부팅·새로고침을 반복해도 회수 카운터가 두 번 쌓이지 않는지 (이중 집계 없음)
· 목요일 09:00 이 지나면 잠금이 풀리고 first.html 취소분 1매로 잡히는지 · first 확정 뒤 이중 잠금이 없는지
· 차순위 승계(nextCandidate)가 취소 건과 같은 게첨 주의 낙첨자만 고르는지 (r151 '구멍 2')
· guide-rules 금요일 행 '상시접수 가능' 표기 · ?demo=1 기준일 변경 시 [data-fcdue] 날짜 즉시 갱신
· 오늘(12-11) status 카드 합 = 주간 합계 = remain 잔여 · 콘솔 오류 0건
종료 코드 0 = 전 항목 통과, 1 = 실패.
"""
import functools
import http.server
import os
import re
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
WK = '2026-12-07'          # 12월 2주차 게첨 주 — 이 주의 시드 취소 건이 잠겨야 한다


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:400]))


def close_modal(page):
    """안내 팝업(공지·규정)이 떠 있으면 닫는다 — 클릭이 팝업에 가로막히지 않게."""
    try:
        page.evaluate("""() => {
          const m = document.querySelector('#modal.open'); if (!m) return false;
          const b = m.querySelector('[data-close]'); if (b) { b.click(); return true; }
          const bg = m.querySelector('.modal-bg'); if (bg) { bg.click(); return true; }
          return false;
        }""")
        page.wait_for_timeout(350)
    except Exception:
        pass


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


SUMS = """(w) => {
  const V = window.SEOSAN_VERIFY, st = V.state();
  const g = st.placements.filter(p => !p.low && !p.officialOnly && !p.broken);
  let n = 0; g.forEach(p => { n += V.seatFree(p.id, w); });
  return n;
}"""

ONE_NOLOCK = """(a) => {
  const V = window.SEOSAN_VERIFY, st = V.state();
  const keep = JSON.parse(JSON.stringify(st.reclaimWk || {}));
  st.reclaimWk = {}; V.refreshSeats();
  const n = V.seatFree(a.pid, a.wk);
  st.reclaimWk = keep; V.refreshSeats();
  return n;
}"""

SUMS_NOLOCK = """(w) => {
  const V = window.SEOSAN_VERIFY, st = V.state();
  const keep = JSON.parse(JSON.stringify(st.reclaimWk || {}));
  const g = st.placements.filter(p => !p.low && !p.officialOnly && !p.broken);
  st.reclaimWk = {}; V.refreshSeats();
  let n = 0; g.forEach(p => { n += V.seatFree(p.id, w); });
  st.reclaimWk = keep; V.refreshSeats();
  return n;
}"""

MAKE_APP = """(a) => {
  const V = window.SEOSAN_VERIFY, st = V.state();
  st.apps.push({
    id: a.id, round: a.round || 'TEST-WK', week: a.wk, company: a.company || '검증광고', owner: '검증',
    phone: '010-0000-0000', appType: 'agency', advertiser: a.company || '검증광고', advertiserBiz: '', advertiserPhone: '',
    qty: 1, awardedQty: a.status === '낙첨' ? 0 : 1,
    placements: a.status === '낙첨' ? [] : [a.pid],
    assignedPlaces: a.status === '낙첨' ? [] : [{ pid: a.pid, qty: 1, slot: '' }],
    priority1: [a.pid], priority2: [], priority3: [], p1: a.pid, p2: '', p3: '',
    eco: false, status: a.status, text: '검증용 현수막', appliedAt: '2026-11-20 10:05',
    start: a.wk, days: 7, mine: false, paid: true, delivered: false,
    assignedTo: a.status === '낙첨' ? null : a.pid, rank: null, reject: null
  });
  V.refreshSeats();
  return true;
}"""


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
            # ── 시연 기준일 2026-12-01(화) 로 시드되는 새 프로필 (애플파이 재현 조건)
            ctx = browser.new_context(viewport={'width': 1600, 'height': 1000})
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))
            if not LIVE:
                # 첫 로드만 12-01 — 이후 새로고침은 화면에서 바꾼 기준일을 그대로 따른다
                page.add_init_script("try{if(!localStorage.getItem('seosan-demo-now'))localStorage.setItem('seosan-demo-now','2026-12-01')}catch(e){}")

            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1700)
            if LIVE:
                page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-01')")
                page.wait_for_timeout(900)

            # ── 1) 시드 취소 건이 회수 잠금으로 집계
            chk('기준일 12-01 · 취소석 잠금 켜짐', page.evaluate("(w) => window.SEOSAN_VERIFY.cancelLock(w)", WK) is True,
                page.evaluate("(w) => window.SEOSAN_VERIFY.cancelReleaseAt(w)", WK))
            rec = page.evaluate("""(wk) => { const V = window.SEOSAN_VERIFY, st = V.state();
                const C = ['미입고취소', '미입금취소', '강제취소', '본인취소', '부족당첨취소'];
                const a = st.apps.filter(x => C.indexOf(x.status) >= 0 && String(x.start).slice(0, 10) === wk
                  && (x.assignedPlaces || []).length)[0];
                if (!a) return null;
                return { id: a.id, places: (a.assignedPlaces || []).map(x => x.pid), start: a.start, status: a.status,
                         reclaim: (a.assignedPlaces || []).map(x => V.reclaimOf(x.pid, wk)),
                         sum: (a.assignedPlaces || []).reduce((n, x) => n + V.reclaimOf(x.pid, wk), 0) }; }""", WK)
            chk('그 주 시드 취소 건 존재', bool(rec), rec)
            chk('시드 취소 건 배정면이 그 주 회수분으로 집계', bool(rec) and rec['sum'] == len(rec['places']) and rec['sum'] > 0, rec)
            free_now = page.evaluate(SUMS, WK)
            free_nolock = page.evaluate(SUMS_NOLOCK, WK)
            allrec = page.evaluate("""(wk) => { const V = window.SEOSAN_VERIFY, st = V.state();
                const C = ['미입고취소', '미입금취소', '강제취소', '본인취소', '부족당첨취소'];
                let n = 0;
                st.apps.forEach(a => { if (C.indexOf(a.status) < 0 || String(a.start).slice(0, 10) !== wk) return;
                  (a.assignedPlaces || []).forEach(pl => { if (pl && pl.pid) n += V.reclaimOf(pl.pid, wk); }); });
                return n; }""", WK)
            chk('그 주 잔여 = 잠금 전 잔여 − 그 주 취소면 전체', free_nolock - free_now == allrec and allrec >= rec['sum'],
                '잠금 후 %s · 잠금 전 %s · 그 주 취소면 %s (검사 건 %s)' % (free_now, free_nolock, allrec, rec['sum']))
            diffs = page.evaluate("""(ids) => { const V = window.SEOSAN_VERIFY, st = V.state();
                const keep = JSON.parse(JSON.stringify(st.reclaimWk || {}));
                st.reclaimWk = {}; V.refreshSeats();
                const free = ids.map(id => V.seatFree(id, '2026-12-07'));
                st.reclaimWk = keep; V.refreshSeats();
                return ids.map((id, i) => free[i] - V.seatFree(id, '2026-12-07')); }""", rec['places'] if rec else [])
            chk('취소된 면마다 그 주 잔여가 1면씩 빠짐', bool(diffs) and all(d >= 1 for d in diffs), diffs)

            # ── 2) 새로고침해도 이중 집계 없음
            before = page.evaluate("""() => { const st = window.SEOSAN_VERIFY.state();
                return JSON.stringify(st.reclaimWk || {}); }""")
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            if LIVE:
                page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-01')")
                page.wait_for_timeout(800)
            after = page.evaluate("""() => { const st = window.SEOSAN_VERIFY.state();
                return JSON.stringify(st.reclaimWk || {}); }""")
            chk('새로고침 반복해도 회수 카운터 그대로', before == after, '%s / %s' % (before, after))
            chk('새로고침 뒤 잔여도 그대로', page.evaluate(SUMS, WK) == free_now, page.evaluate(SUMS, WK))

            # ── 3) remain.html 에서 그 주를 골라도 취소면이 새지 않음
            page.goto(base + 'remain.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            if LIVE:
                page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-01')")
                page.wait_for_timeout(800)
            close_modal(page)
            chip = page.query_selector('[data-fcweek="%s"]' % WK)
            if chip:
                chip.click()
                page.wait_for_timeout(700)
            summary = page.evaluate("""() => { const s = document.querySelector('#fcRemainSumBox summary');
                return s ? s.textContent.replace(/\\s+/g, ' ').trim() : ''; }""")
            chk('remain 요약이 12월 2주차를 보여 줌', '12월 2주차' in summary or '12.07' in summary, summary)
            m = re.search(r'남은 면 (\d+)면', summary)
            chk('remain 남은 면 = 잠금 반영 잔여', bool(m) and int(m.group(1)) == free_now, '%s / %s' % (summary, free_now))
            rows = page.evaluate("""(ids) => ids.map(id => { const V = window.SEOSAN_VERIFY;
                const tr = document.querySelector('#fcRemainSumBox [data-fcpick="' + id + '"]');
                const row = tr ? tr.closest('tr') : null;
                const cell = row ? row.querySelector('.rs-left b') : null;
                return { listed: !!tr, shown: cell ? Number(cell.textContent) : null, real: V.seatFree(id, '2026-12-07') }; })""",
                rec['places'] if rec else [])
            chk('잔여 요약표의 그 게시대 잔여 = slotPlan 잔여 (취소면 미포함)',
                all(r['shown'] is None or r['shown'] == r['real'] for r in rows), rows)

            # ── 4) 목요일 09:00 이후 — 잠금 해제 + first.html 취소분
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-03')")
            page.wait_for_timeout(900)
            chk('목요일 10:00 · 잠금 풀림', page.evaluate("(w) => window.SEOSAN_VERIFY.cancelLock(w)", WK) is False)
            free_thu = page.evaluate(SUMS, WK)
            chk('목요일에는 취소면이 잔여로 풀림', free_thu == free_nolock, '%s / %s' % (free_thu, free_nolock))
            page.goto(base + 'first.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-03')")
            page.wait_for_timeout(900)
            chk('first.html 목요일 열림', page.evaluate("() => window.SEOSAN_VERIFY.firstCome()").get('open') is True)
            pid0 = page.evaluate("""(ids) => { const V = window.SEOSAN_VERIFY;
                const hit = ids.filter(id => V.fcLeft(id) >= 1);
                return hit.length ? hit[0] : ids[0]; }""", rec['places'])
            chk('first 취소분 1매 (%s)' % pid0, page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeft(id)", pid0) >= 1,
                page.evaluate("(id) => window.SEOSAN_VERIFY.fcLeft(id)", pid0))
            close_modal(page)
            page.screenshot(path='/workspace/downloads/verify_r152_first%s.png' % ('_live' if LIVE else ''))
            inuse0 = page.evaluate("(id) => { const st = window.SEOSAN_VERIFY.state(); const p = st.placements.filter(x => x.id === id)[0]; return p.inUse || 0; }", pid0)
            free_before_book = page.evaluate("(id) => window.SEOSAN_VERIFY.seatFree(id, '2026-12-07')", pid0)
            page.evaluate("(id) => window.SEOSAN_VERIFY.book(id, { name: '검증광고', biz: '', phone: '010-0000-0000', kind: 'agency' })", pid0)
            page.wait_for_timeout(800)
            chk('first 확정 → 회수 카운터 0 (이중 잠금 없음)',
                page.evaluate("(id) => window.SEOSAN_VERIFY.reclaimOf(id, '2026-12-07')", pid0) == 0,
                page.evaluate("(id) => window.SEOSAN_VERIFY.reclaimOf(id, '2026-12-07')", pid0))
            chk('first 확정 → p.inUse 그대로',
                page.evaluate("(id) => { const st = window.SEOSAN_VERIFY.state(); const p = st.placements.filter(x => x.id === id)[0]; return p.inUse || 0; }", pid0) == inuse0)
            chk('first 확정 → 그 게시대 잔여 1면 줄어듦', page.evaluate("(id) => window.SEOSAN_VERIFY.seatFree(id, '2026-12-07')", pid0) == free_before_book - 1,
                '%s → %s' % (free_before_book, page.evaluate("(id) => window.SEOSAN_VERIFY.seatFree(id, '2026-12-07')", pid0)))

            # ── 5) 차순위 승계 — 같은 게첨 주 낙첨자만
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-01')")
            page.wait_for_timeout(800)
            pick = page.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                const cand = st.placements.filter(p => !p.broken && !p.low && p.kind !== 'official' && p.kind !== 'political'
                  && V.seatFree(p.id, '2026-12-07') >= 2);
                return cand.slice(0, 2).map(p => p.id); }""")
            chk('검증용 게시대 2곳 확보', len(pick) == 2, pick)
            pidA, pidB = pick[0], pick[1]
            page.evaluate(MAKE_APP, {'id': 'T-R152-WIN-A', 'pid': pidA, 'wk': '2026-12-07', 'status': '입고대기'})
            page.evaluate(MAKE_APP, {'id': 'T-R152-WIN-B', 'pid': pidB, 'wk': '2026-12-07', 'status': '입고대기'})
            # A: 10월 낙첨자(옛 주) + 12-07 낙첨자  → 12-07 낙첨자만 승계돼야 한다
            page.evaluate(MAKE_APP, {'id': 'W41-LOSE-A', 'pid': pidA, 'wk': '2026-10-19', 'status': '낙첨', 'round': '2026-W41'})
            page.evaluate(MAKE_APP, {'id': 'W48-LOSE-A', 'pid': pidA, 'wk': '2026-12-07', 'status': '낙첨', 'round': '2026-W48'})
            # B: 10월 낙첨자만 → 승계하지 않고 회수분으로
            page.evaluate(MAKE_APP, {'id': 'W41-LOSE-B', 'pid': pidB, 'wk': '2026-10-19', 'status': '낙첨', 'round': '2026-W41'})
            freeA0 = page.evaluate("(id) => window.SEOSAN_VERIFY.seatFree(id, '2026-12-07')", pidA)
            freeB0 = page.evaluate("(id) => window.SEOSAN_VERIFY.seatFree(id, '2026-12-07')", pidB)
            page.evaluate("() => window.SEOSAN_VERIFY.cancelKind('T-R152-WIN-A', 'self')")
            page.wait_for_timeout(700)
            got = page.evaluate("""() => { const st = window.SEOSAN_VERIFY.state();
                const f = id => st.apps.filter(a => a.id === id)[0];
                return { promoted: (f('W48-LOSE-A') || {}).status, old: (f('W41-LOSE-A') || {}).status,
                         free: window.SEOSAN_VERIFY.seatFree(%s, '2026-12-07') }; }""" % repr(pidA).replace("'", '"'))
            chk('같은 주(12-07) 낙첨자가 승계됨', got['promoted'] == '입고대기', got)
            chk('10월 낙첨자는 승계되지 않음', got['old'] == '낙첨', got)
            chk('승계 뒤 잔여 그대로 (좌석 안 풀림)', got['free'] == freeA0, '%s → %s' % (freeA0, got['free']))
            page.evaluate("() => window.SEOSAN_VERIFY.cancelKind('T-R152-WIN-B', 'self')")
            page.wait_for_timeout(700)
            gotB = page.evaluate("""() => { const st = window.SEOSAN_VERIFY.state();
                const f = id => st.apps.filter(a => a.id === id)[0];
                return { old: (f('W41-LOSE-B') || {}).status, rec: window.SEOSAN_VERIFY.reclaimOf(%s, '2026-12-07'),
                         free: window.SEOSAN_VERIFY.seatFree(%s, '2026-12-07') }; }"""
                % (repr(pidB).replace("'", '"'), repr(pidB).replace("'", '"')))
            chk('그 주 낙첨자가 없으면 10월 낙첨자 승계 없음', gotB['old'] == '낙첨', gotB)
            chk('그 주 낙첨자가 없으면 회수분으로 잠김 (잔여 안 풀림)', gotB['rec'] >= 1 and gotB['free'] == freeB0,
                '%s / 잔여 %s (취소 전 %s)' % (gotB['rec'], gotB['free'], freeB0))

            # ── 6) 문구 · 시연 기준일 변경 시 마감 날짜 즉시 갱신
            page.goto(base + 'guide-rules.html?demo=1', wait_until='load')
            page.wait_for_timeout(1300)
            fri = page.evaluate("""() => { const els = Array.from(document.querySelectorAll('.proc-item b'));
                const e = els.filter(x => /취소분 선착순 접수 제한/.test(x.textContent))[0];
                return e ? e.textContent.replace(/\\s+/g, ' ').trim() : ''; }""")
            chk('guide-rules 금요일 행 = (미배정 잔여석은 상시접수 가능)', '상시접수 가능)' in fri, fri)
            due0 = page.eval_on_selector_all('[data-fcdue]', 'els => els.map(e => e.textContent.trim())')
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-07')")   # 회차가 바뀌는 날짜로
            page.wait_for_timeout(900)
            due1 = page.eval_on_selector_all('[data-fcdue]', 'els => els.map(e => e.textContent.trim())')
            chk('기준일 변경 시 [data-fcdue] 즉시 갱신 (새로고침 없이)', due0 != due1, '%s → %s' % (due0[:2], due1[:2]))
            page.goto(base + 'guide-rules.html?demo=1', wait_until='load')
            page.wait_for_timeout(1300)
            due2 = page.eval_on_selector_all('[data-fcdue]', 'els => els.map(e => e.textContent.trim())')
            chk('새로고침 뒤 값과 같음 (계산 일치)', due1 == due2, '%s / %s' % (due1[:2], due2[:2]))
            chk('마감 날짜 표기 형식', bool(due2) and all(re.match(r'^\d{2}\.\d{2}\([월화수목금토일]\) \d{2}:\d{2}$', d) for d in due2), due2)

            # ── 7) 오늘(12-11) 화면 숫자 일치
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-11')")
            page.wait_for_timeout(700)
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            close_modal(page)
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
              return { n: cards.length, mismatch: mismatch.slice(0, 5), liveCur: liveCur, sumCard: cards.reduce((n, x) => n + x.card, 0) };
            }""")
            chk('status 카드 = slotPlan(그 주) 잔여', not cmp['mismatch'] and cmp['n'] > 50, cmp['mismatch'])
            chk('status 카드 합 = 주간 합계', cmp['sumCard'] == cmp['liveCur'], '%s / %s' % (cmp['sumCard'], cmp['liveCur']))
            page.goto(base + 'remain.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            rm = page.evaluate("""() => {
              const V = window.SEOSAN_VERIFY, st = V.state(), rd = V.round();
              let n = 0, bad = 0;
              st.placements.forEach(p => { const f = V.fcLeftOf(p.id); if (f !== V.seatFree(p.id, rd.CUR.start)) bad += 1; n += f; });
              return { n: n, bad: bad };
            }""")
            chk('remain 잔여 = slotPlan(현재 주) 잔여', rm['bad'] == 0, rm['bad'])
            chk('remain 잔여 합 = status 합계', rm['n'] == cmp['liveCur'], '%s / %s' % (rm['n'], cmp['liveCur']))
            close_modal(page)
            ov = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            chk('가로 넘침 0건 (remain)', ov <= 2, ov)
            page.screenshot(path='/workspace/downloads/verify_r152_remain%s.png' % ('_live' if LIVE else ''))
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
