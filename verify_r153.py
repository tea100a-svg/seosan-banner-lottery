# -*- coding: utf-8 -*-
"""외곽·원거리 게시대 후순위 배정 검증 (r153).

    python3 seosan-banner-lottery/verify_r153.py [--live]

· 기본 11개소가 후순위로 저장되고 관리자 화면에 체크된 상태로 보이는지
· 추첨 엔진 — 같은 지망에 일반 게시대와 외곽 게시대를 함께 적으면 **일반 게시대가 먼저** 배정되는지
  (규칙이 없을 때는 결과가 갈린다는 것도 함께 확인 — 순서가 실제로 바뀐다는 증거)
· 외곽 게시대만 적은 접수는 그대로 배정되는지(배제 아님) · 지망 순서(1→2→3)는 그대로인지
· 일반 게시대가 찬 뒤 남은 물량이 외곽 게시대로 정상 배정되는지
· 관리자 체크/해제·ON/OFF·기본값 되돌리기, 감사 로그
· 규격·안내(guide-rules) 공개 문구와 목록, 접수·현황 카드의 '외곽 후순위' 배지
· 실제 전산 추첨 — 추첨 기록에 후순위 목록 스냅숏이 남고 같은 시드로 재현되는지
· 콘솔 오류 0 · 가로 넘침 0 · 캐시 버스터 r153
종료 코드 0 = 전 항목 통과, 1 = 실패.
"""
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage')
CHROME = '/workspace/.preview-run/chrome-headless-shell'
os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')

LIVE = '--live' in sys.argv
LIVE_BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
VLIVE = '_live' if LIVE else ''
RESULTS = []

EXPECT = ['P24', 'P25', 'P29', 'P53', 'P54', 'P55', 'P59', 'P65', 'P74', 'P80', 'P81']
NAMES = {
    'P24': '한서대입구', 'P25': '원터삼거리', 'P29': '용장리',
    'P53': '부석중학교', 'P54': '간월도', 'P55': '창리사거리',
    'P59': '명천삼거리', 'P65': '무장고가교', 'P74': '삼길포',
    'P80': '양길주차장', 'P81': '오목내사거리'
}


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:400]))


def close_modal(page):
    try:
        page.evaluate("""() => {
          const m = document.querySelector('#modal.open'); if (!m) return false;
          const b = m.querySelector('[data-close]'); if (b) { b.click(); return true; }
          const bg = m.querySelector('.modal-bg'); if (bg) { bg.click(); return true; }
          return false;
        }""")
        page.wait_for_timeout(300)
    except Exception:
        pass


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


# 합성 접수 1건 만들기 + 엔진 실행 — w: {id, qty, p1, p2} / outer: null(설정 그대로)·[]·목록
ENGINE = """(a) => {
  const V = window.SEOSAN_VERIFY;
  function mk(x) {
    return { id: x.id, round: 'T-R153', company: x.id, owner: '검증', phone: '010-0000-0000',
      qty: x.qty, eco: false, priority1: x.p1, priority2: x.p2 || [], priority3: x.p3 || [],
      designatedOnly: false, status: '추첨대기', text: '검증용 현수막', start: a.wk, days: 7,
      placements: (x.p1 || []).concat(x.p2 || []) };
  }
  const pool = a.apps.map(mk);
  const outerArg = (a.outer === null || a.outer === undefined) ? undefined : a.outer;
  const r = V.drawEngine(pool, a.seed || 'R153-SEED', 'sfc32-r149', outerArg);
  const out = {};
  Object.keys(r.out).forEach(k => {
    const o = r.out[k];
    out[k] = { qty: o.qty, places: o.places.map(x => x.pid + '@' + x.stage) };
  });
  return { out: out, stat: { seats: r.stat.seats, outerSeats: r.stat.outerSeats, outerPlaces: r.stat.outerPlaces,
    outerList: r.outerPids, stage1: r.stat.stage1, stage2: r.stat.stage2, stage3: r.stat.stage3 } };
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
            ctx = browser.new_context(viewport={'width': 1600, 'height': 1000})
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))

            # ── 1) 기본 설정 — 11개소가 체크된 상태로 저장
            page.goto(base + 'admin-system.html?demo=1', wait_until='load')
            page.wait_for_timeout(1700)
            page.evaluate("() => { const V = window.SEOSAN_VERIFY; if (V) { V.roleLogin('super'); } }")
            page.wait_for_timeout(500)
            cfg = page.evaluate("() => window.SEOSAN_VERIFY.outerPostCfg()")
            chk('기본 설정 — 후순위 ON · 11개소', cfg['on'] is True and sorted(cfg['pids']) == sorted(EXPECT),
                cfg)
            saved = page.evaluate("() => { const st = window.SEOSAN_VERIFY.state(); return (st.policy || {}).outerPost || null; }")
            chk('db.policy.outerPost 로 저장됨 (11개소)', bool(saved) and sorted(saved.get('pids') or []) == sorted(EXPECT),
                saved)
            panel = page.evaluate("""() => {
              const box = document.querySelector('#policyOuterPostList');
              const rows = box ? [...box.querySelectorAll('[data-outerpost]')] : [];
              return { exists: !!document.querySelector('#outerPostPanel'), n: rows.length,
                checked: rows.filter(r => r.checked).length,
                ids: rows.map(r => r.getAttribute('data-outerpost')),
                sw: !!document.querySelector('#policyOuterPost'),
                swOn: !!(document.querySelector('#policyOuterPost') || {}).checked,
                info: ((document.querySelector('#policyOuterPostInfo') || {}).textContent || '').replace(/\\s+/g, ' ').trim(),
                names: ((document.querySelector('#policyOuterPostList') || {}).textContent || '').replace(/\\s+/g, ' ').trim() }; }""")
            chk('관리자 화면 — 11개소 전부 체크', panel['exists'] and panel['n'] == 11 and panel['checked'] == 11,
                panel)
            chk('관리자 화면 — 후순위 ON 스위치·안내', panel['sw'] and panel['swOn'] is True and '후순위 11개소' in panel['info'],
                panel['info'])
            chk('관리자 목록에 11개 이름 표시', all(n in panel['names'] for n in NAMES.values()), panel['names'][:200])
            try:
                page.locator('#outerPostPanel').scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                page.locator('#outerPostPanel').screenshot(path='/workspace/downloads/verify_r153_admin%s.png' % VLIVE)
            except Exception:
                page.screenshot(path='/workspace/downloads/verify_r153_admin%s.png' % VLIVE)

            # ── 2) 추첨 엔진 — 같은 지망에서 일반 게시대 먼저
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            close_modal(page)
            wk = '2027-02-01'
            first = page.evaluate(ENGINE, {'wk': wk, 'seed': 'R153-A',
                                           'apps': [{'id': 'A1', 'qty': 1, 'p1': ['P53', 'P11']},
                                                    {'id': 'A2', 'qty': 1, 'p1': ['P53']}]})
            chk('일반+외곽 함께 적으면 일반 게시대 먼저 (P53 → P11)',
                first['out'].get('A1', {}).get('places') == ['P11@1'], first['out'])
            chk('외곽만 적은 접수는 정상 배정 (배제 아님)', first['out'].get('A2', {}).get('places') == ['P53@1'], first['out'])
            chk('배정 매수·집계 (외곽 1매)', first['stat']['outerSeats'] == 1 and first['stat']['outerPlaces'] == 1,
                first['stat'])
            chk('엔진이 후순위 11개소 목록을 돌려줌', sorted(first['stat']['outerList']) == sorted(EXPECT),
                len(first['stat']['outerList']))

            diff = page.evaluate("""(a) => {
              const V = window.SEOSAN_VERIFY;
              const mk = (p1) => ({ id: 'X1', round: 'T-R153', company: 'X1', owner: 'v', phone: '',
                qty: 1, eco: false, priority1: p1, priority2: [], priority3: [], designatedOnly: false,
                status: '추첨대기', start: a.wk });
              let withN = 0, withoutN = 0, diffN = 0;
              for (let i = 0; i < 40; i++) {
                const seed = 'R153-DIFF-' + i;
                const A = V.drawEngine([mk(['P53', 'P11'])], seed, 'sfc32-r149', ['P53']).out.X1;
                const B = V.drawEngine([mk(['P53', 'P11'])], seed, 'sfc32-r149', []).out.X1;
                if (A.pid === 'P11') withN += 1;
                if (B.pid === 'P11') withoutN += 1;
                if (A.pid !== B.pid) diffN += 1;
              }
              return { withN: withN, withoutN: withoutN, diffN: diffN };
            }""", {'wk': wk})
            chk('규칙이 있으면 40개 시드 모두 일반 게시대 먼저', diff['withN'] == 40, diff)
            chk('규칙이 없으면 결과가 갈림 (순서가 실제로 바뀐다)', diff['withoutN'] < 40 and diff['diffN'] > 0, diff)

            keep = page.evaluate(ENGINE, {'wk': '2027-02-08', 'seed': 'R153-B',
                                          'apps': [{'id': 'B1', 'qty': 1, 'p1': ['P53'], 'p2': ['P11']}]})
            chk('지망 순서(1→2→3)는 그대로 — 1지망 외곽은 1지망에서 배정',
                keep['out'].get('B1', {}).get('places') == ['P53@1'], keep['out'])

            heavy = page.evaluate(ENGINE, {'wk': '2027-02-15', 'seed': 'R153-C', 'apps': [
                {'id': 'D1', 'qty': 1, 'p1': ['P11']}, {'id': 'D2', 'qty': 1, 'p1': ['P11']},
                {'id': 'D3', 'qty': 1, 'p1': ['P11']}, {'id': 'D4', 'qty': 1, 'p1': ['P11']},
                {'id': 'E1', 'qty': 3, 'p1': ['P11'], 'p2': ['P53']}]})
            e1 = heavy['out'].get('E1', {}).get('places', [])
            chk('물량이 많으면 외곽 게시대도 정상 배정 (일반 1 + 외곽 1)',
                'P11@1' in e1 and 'P53@2' in e1 and heavy['stat']['outerSeats'] >= 1, heavy['out'])
            chk('일반 게시대 정원(5면) 그대로 — 초과 배정 없음', heavy['stat']['stage1'] == 5, heavy['stat'])

            # ── 3) 공개 규정 · 카드 배지
            page.goto(base + 'guide-rules.html?demo=1', wait_until='load')
            page.wait_for_timeout(1400)
            guide = page.evaluate("""() => {
              const pan = document.querySelector('#guideOuterPostPanel');
              const list = document.querySelector('#guideOuterPostList');
              return { exists: !!pan,
                text: pan ? pan.textContent.replace(/\\s+/g, ' ').trim() : '',
                list: list ? list.textContent.replace(/\\s+/g, ' ').trim() : '' }; }""")
            chk('규격·안내 — 후순위 배정 원칙 공개', guide['exists'] and '후순위' in guide['text'] and '정상 배정' in guide['text'],
                guide['text'][:200])
            chk('규격·안내 — 11개소 이름·개소수 공개', '11개소' in guide['list'] and all(n in guide['list'] for n in NAMES.values()),
                guide['list'][:200])
            chk('규격·안내 — 지망 순서 보존 문구', '지망 순서' in guide['text'], guide['text'][:200])
            try:
                page.locator('#guideOuterPostPanel').scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                page.locator('#guideOuterPostPanel').screenshot(path='/workspace/downloads/verify_r153_guide%s.png' % VLIVE)
            except Exception:
                page.screenshot(path='/workspace/downloads/verify_r153_guide%s.png' % VLIVE)

            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            close_modal(page)
            try:
                page.click('[data-ksec="normal"]')
                page.wait_for_timeout(600)
            except Exception:
                pass
            cards = page.evaluate("""(ids) => {
              const V = window.SEOSAN_VERIFY;
              const html = (document.querySelector('#kindGrid-normal') || {}).innerHTML || '';
              return { hits: (html.match(/외곽 후순위/g) || []).length,
                n: ids.filter(id => html.indexOf(V.state().placements.filter(p => p.id === id)[0].name) >= 0).length,
                ov: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""", EXPECT)
            chk('게시대 현황 카드 — 외곽 후순위 표시 (11곳)', cards['hits'] >= 11, cards)
            chk('게시대 현황 — 가로 넘침 0', cards['ov'] <= 2, cards['ov'])
            try:
                page.locator('[data-detail="P53"]').first.scroll_into_view_if_needed()
                page.wait_for_timeout(400)
                page.locator('[data-detail="P53"]').first.screenshot(path='/workspace/downloads/verify_r153_status%s.png' % VLIVE)
            except Exception:
                pass

            # ── 4) 관리자 조정 — 체크/해제 · ON/OFF · 되돌리기
            page.goto(base + 'admin-system.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            page.evaluate("() => window.SEOSAN_VERIFY.roleLogin('super')")
            page.wait_for_timeout(400)
            page.click('[data-outerpost="P53"]')
            page.wait_for_timeout(600)
            off1 = page.evaluate("() => window.SEOSAN_VERIFY.outerPostCfg()")
            chk('체크 해제 — 10개소로 저장', off1['on'] is True and 'P53' not in off1['pids'] and len(off1['pids']) == 10, off1)
            one = page.evaluate("""() => {
              const V = window.SEOSAN_VERIFY;
              const a = { id: 'F1', round: 'T-R153', company: 'F1', owner: 'v', phone: '', qty: 1, eco: false,
                priority1: ['P53'], priority2: [], priority3: [], designatedOnly: false, status: '추첨대기', start: '2027-03-01' };
              const r = V.drawEngine([a], 'R153-F', 'sfc32-r149');
              return { pid: r.out.F1 && r.out.F1.pid, outer: r.stat.outerSeats, list: r.outerPids.indexOf('P53') }; }""")
            chk('해제한 게시대는 후순위 집계에서 빠짐', one['pid'] == 'P53' and one['outer'] == 0 and one['list'] < 0, one)
            page.click('[data-outerpost="P53"]')
            page.wait_for_timeout(600)
            on1 = page.evaluate("() => window.SEOSAN_VERIFY.outerPostCfg()")
            chk('다시 체크 — 11개소로 복귀', len(on1['pids']) == 11 and 'P53' in on1['pids'], on1)
            try:
                page.locator('#outerPostPanel').screenshot(path='/workspace/downloads/verify_r153_admin_toggle%s.png' % VLIVE)
            except Exception:
                pass

            page.evaluate("() => window.SEOSAN_VERIFY.setOuterPostOn(false)")
            page.wait_for_timeout(500)
            offAll = page.evaluate("""() => { const V = window.SEOSAN_VERIFY;
              const a = { id: 'G1', round: 'T-R153', company: 'G1', owner: 'v', phone: '', qty: 1, eco: false,
                priority1: ['P53'], priority2: [], priority3: [], designatedOnly: false, status: '추첨대기', start: '2027-03-08' };
              const r = V.drawEngine([a], 'R153-G', 'sfc32-r149');
              return { pids: V.outerPostPids().length, on: V.outerPostCfg().on, outer: r.stat.outerSeats }; }""")
            chk('정책 OFF — 후순위 목록 비고 배정 그대로', offAll['on'] is False and offAll['pids'] == 0 and offAll['outer'] == 0, offAll)
            page.evaluate("() => window.SEOSAN_VERIFY.resetOuterPost()")
            page.wait_for_timeout(500)
            back = page.evaluate("() => window.SEOSAN_VERIFY.outerPostCfg()")
            chk('기본값 되돌리기 — ON · 11개소', back['on'] is True and sorted(back['pids']) == sorted(EXPECT), back)
            aud = page.evaluate("""() => (window.SEOSAN_VERIFY.state().audit || []).filter(x => (x.text || '').indexOf('외곽·원거리 후순위') >= 0).slice(0, 3).map(x => x.text)""")
            chk('감사 로그에 후순위 설정 변경 기록', len(aud) >= 2, aud)

            page.goto(base + 'guide-rules.html?demo=1', wait_until='load')
            page.wait_for_timeout(1300)
            page.evaluate("() => window.SEOSAN_VERIFY.setOuterPostPid('P54', false)")
            page.wait_for_timeout(500)
            g2 = page.evaluate("() => { const el = document.querySelector('#guideOuterPostList'); return { list: el ? el.textContent.replace(/\\s+/g, ' ').trim() : '', pids: window.SEOSAN_VERIFY.outerPostPids() }; }")
            chk('공개 목록도 관리자 설정을 따라 바뀜 (10개소)', '10개소' in g2['list'] and '간월도' not in g2['list'], g2['list'][:160])
            page.evaluate("() => window.SEOSAN_VERIFY.resetOuterPost()")
            page.wait_for_timeout(500)
            g3 = page.evaluate("() => { const el = document.querySelector('#guideOuterPostList'); return el ? el.textContent.replace(/\\s+/g, ' ').trim() : ''; }")
            chk('되돌리면 공개 목록도 11개소', '11개소' in g3 and '간월도' in g3, g3[:160])

            # ── 4-1) 모바일 360px — 관리자·규격 화면 가로 넘침 없음
            page.set_viewport_size({'width': 360, 'height': 780})
            mob = {}
            for nm in ('admin-system.html', 'guide-rules.html'):
                page.goto(base + nm + '?demo=1', wait_until='load')
                page.wait_for_timeout(1300)
                mob[nm] = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            chk('모바일 360px 가로 넘침 0 (관리자·규격)', all(v <= 2 for v in mob.values()), mob)
            try:
                page.locator('#guideOuterPostPanel').screenshot(path='/workspace/downloads/verify_r153_guide_mobile%s.png' % VLIVE)
            except Exception:
                pass
            page.set_viewport_size({'width': 1600, 'height': 1000})

            # ── 5) 실제 전산 추첨 — 기록에 후순위 스냅숏 · 같은 시드로 재현
            ctx2 = browser.new_context(viewport={'width': 1600, 'height': 1000})
            dr = ctx2.new_page()
            dr.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            dr.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))
            dr.goto(base + 'admin-draw.html?demo=1', wait_until='load')
            dr.wait_for_timeout(1500)
            prep = dr.evaluate("""() => {
              const V = window.SEOSAN_VERIFY, db = V.state();
              V.roleLogin('super');
              const R = V.round().ROUND;
              let pool = V.drawPool();
              if (pool.length < 3) {
                db.apps.slice(0, 5).forEach(a => {
                  a.round = R.id; a.status = '추첨대기'; a.awardedQty = 0; a.assignedTo = null;
                  a.assignedPlaces = []; a.drawId = null; a.drawKey = null;
                });
                V.renderAll(); pool = V.drawPool();
              }
              return { round: R.id, pool: pool.length, can: V.canRunDraw(), draws: db.draws.length }; }""")
            chk('전산 추첨 준비 (마스터 · 대상 접수)', prep['can'] and prep['pool'] >= 3, prep)
            dr.evaluate("() => { window.SEOSAN_VERIFY.executeDraw(window.SEOSAN_VERIFY.drawPool()); }")
            try:
                dr.wait_for_function('n => window.SEOSAN_VERIFY.state().draws.length > n', arg=prep['draws'], timeout=40000)
            except Exception:
                pass
            dr.wait_for_timeout(1200)
            rec = dr.evaluate("""() => {
              const V = window.SEOSAN_VERIFY, db = V.state();
              const d = db.draws[db.draws.length - 1];
              const pool = db.apps.filter(a => (d.poolIds || []).indexOf(a.id) >= 0 || a.drawId === d.id);
              const r = V.drawEngine(pool, d.seedStr, d.engine, d.outerPids || []);
              let same = Object.keys(d.result).length === Object.keys(r.out).length;
              Object.keys(d.result).forEach(id => {
                const rp = (d.resultPlaces[id] || []).join('+');
                const rq = r.out[id] ? r.out[id].places.map(x => x.pid).join('+') : '';
                if (rp !== rq) same = false;
              });
              return { id: d.id, outerPids: d.outerPids, outerSeats: d.outerSeats, seats: d.seats,
                log: d.log || '', same: same, n: Object.keys(d.result).length,
                logShown: ((document.querySelector('#drawLog') || {}).innerText || '').indexOf('외곽·원거리 후순위') >= 0 }; }""")
            chk('추첨 기록에 후순위 목록 스냅숏(11개소)', sorted(rec.get('outerPids') or []) == sorted(EXPECT), rec.get('outerPids'))
            chk('추첨 기록에 외곽 배정 매수', isinstance(rec.get('outerSeats'), int) and rec['outerSeats'] >= 0, rec.get('outerSeats'))
            chk('추첨 로그에 외곽 후순위 줄', '외곽·원거리 후순위' in (rec.get('log') or '') and rec['logShown'], (rec.get('log') or '')[:160])
            chk('같은 시드·같은 후순위 목록으로 결과 재현 (검증 일치)', rec['same'] and rec['n'] >= 3, rec)
            dr.screenshot(path='/workspace/downloads/verify_r153_draw%s.png' % VLIVE)
            ctx2.close()

            # ── 6) 캐시 버스터 · 콘솔
            ver = page.evaluate("() => { const s = [...document.querySelectorAll('script[src]')].map(x => x.getAttribute('src')); return s.join(','); }")
            chk('캐시 버스터 r153', '20261211r153' in ver, ver[:160])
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
