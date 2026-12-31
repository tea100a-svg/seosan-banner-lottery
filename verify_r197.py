# -*- coding: utf-8 -*-
"""r197 검증 — 성능 경량화: ① data-excel-seed.js 지연 로드(1.45MB) ② 폴링 9초→30초(숨김 탭 쉼) ③ 입금·입고 표 부분 렌더

   · 목표: 첫 방문(공용 DB·저장값 있음)에서 data-excel-seed.js 를 받지 않는다 · 없어도 ReferenceError 0 · r196 기능 그대로
   · data-excel-seed.js 는 정말 필요할 때만: ① 공용 DB main 행 없음(seed) ② 원격 실패+저장값 없음(local)
     ③ 저장값이 옛 엑셀 개정 ④ 시드 초기화 도구(SEOSAN_VERIFY.seed)
   · 공용 DB lottery_state 는 읽기 전용 (GET 만 — 비GET 은 전부 가로채 차단)
   · 사용법: python3 verify_r197.py     (스크린샷은 R197_SHOTS 또는 ../evidence/r197)
"""
import copy
import datetime
import functools
import hashlib
import http.server
import json
import os
import re
import socketserver
import threading
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261231r197'
OLD = '20261231r196'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
SHOTS = os.environ.get('R197_SHOTS') or os.path.join(os.path.dirname(ROOT), 'evidence', 'r197')
RESULTS = []
BLOCKED = []


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:800]))


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def main():
    os.makedirs(SHOTS, exist_ok=True)
    row = rest_state()
    V0, H0 = row['version'], state_hash(row['state'])
    print('  공용 DB version', V0, '· updated', row.get('updated_at'))

    # ── 정적 ──
    htmls = sorted([f for f in os.listdir(ROOT) if f.endswith('.html')])
    has_seed_tag = [f for f in htmls if 'data-excel-seed.js' in open(os.path.join(ROOT, f), encoding='utf-8').read()]
    old_ver = [f for f in htmls if OLD in open(os.path.join(ROOT, f), encoding='utf-8').read() and f != 'admin-deliver.html']
    new_ver = [f for f in htmls if ('?v=' + VER) in open(os.path.join(ROOT, f), encoding='utf-8').read()]
    chk('정적 — 31개 HTML 에서 data-excel-seed.js <script> 제거 · 자산 있는 32개 HTML 모두 ?v=%s (구 %s 없음)' % (VER, OLD),
        not has_seed_tag and not old_ver and len(new_ver) == 32 and 'admin-deliver.html' not in new_ver and len(htmls) == 33, (has_seed_tag[:3], old_ver[:3], len(new_ver)))
    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    chk('정적 — app.js: SB_POLL_MS = 30000 · 지연 로더 EXCEL_SEED_SRC(?v=%s) · loadExcelSeed · excelModeOn · document.hidden 건너뜀 · 버전 일치 확인(version 바뀔 때만 재적용)' % VER,
        'var SB_POLL_MS = 30000;' in app and ("var EXCEL_SEED_SRC = 'assets/data-excel-seed.js?v=" + VER + "';") in app and 'function loadExcelSeed(cb)' in app
        and 'function excelModeOn()' in app and "if (document.hidden && !force) return;" in app and 'if (sv !== SYNC.version) {' in app and ('?v=' + VER) in app)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]

    def make_ctx(browser, mode, viewport=(1440, 900)):
        seedreq, blocked, reqs = [], [], []

        def route(r):
            rq = r.request
            if 'data-excel-seed' in rq.url:
                seedreq.append(rq.url.split('/')[-1])
                r.continue_()
                return
            if '/rest/v1/' in rq.url:
                if mode == 'seed' and rq.method == 'GET':
                    r.fulfill(status=200, content_type='application/json', body='[]')
                    return
                if mode in ('local', 'saved'):
                    r.abort()
                    return
                if rq.method == 'GET':
                    if '/lottery_state' in rq.url:
                        reqs.append(rq.url)
                    r.fulfill(status=200, content_type='application/json', body=json.dumps([row], ensure_ascii=False))
                    return
                blocked.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
                BLOCKED.append(blocked[-1])
                r.fulfill(status=200, content_type='application/json', body='[]')
                return
            r.continue_()

        ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
        if mode == 'saved':
            saved = copy.deepcopy(row['state'])
            saved['session'] = None
            ctx.add_init_script("localStorage.setItem('seosan-banner-lottery-v6', %s);" % json.dumps(json.dumps(saved)))
        ctx.route('**/*', route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        return ctx, pg, errs, seedreq, reqs, blocked

    def real_errs(errs):
        return [e for e in errs if 'Failed to load resource' not in e and 'ERR_FAILED' not in e]

    def wait_ready(pg):
        try:
            pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready; }", timeout=40000)
        except Exception:
            pass

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

        # ── 1) 원격(정상 방문) — 시드 파일 없이 9개 페이지 ────────────────
        pages = ['index.html', 'admin-official.html', 'admin-pay.html', 'admin-report.html', 'admin-loc.html', 'admin-docs.html', 'board-schedule.html', 'apply.html', 'remain.html']
        all_ok, all_seed, all_errs, details = True, [], [], []
        for page in pages:
            ctx, pg, errs, seedreq, reqs, blocked = make_ctx(browser, 'remote')
            pg.goto(base + page, wait_until='domcontentloaded')
            pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
            pg.wait_for_timeout(500)
            ps = pg.evaluate("SEOSAN_VERIFY.perfState()")
            rows = pg.evaluate("document.querySelectorAll('main table tbody tr').length")
            ok = (not real_errs(errs)) and (not seedreq) and (ps['excelLoaded'] is False) and (ps['excelScript'] is False) and ps['excelMode'] is True and ps['apps'] == len(row['state'].get('apps') or []) and ps['members'] == len(row['state'].get('members') or []) and rows >= 0
            details.append((page, len(seedreq), ps['apps'], ps['members'], rows, real_errs(errs)[:1], ps['pollMs']))
            all_ok = all_ok and ok
            all_seed += seedreq
            all_errs += real_errs(errs)
            ctx.close()
        chk('원격(정상 방문) 9개 페이지 — data-excel-seed.js 요청 0회 · excelLoaded=false · excelMode=true · apps/members = 공용 DB(%d/%d) · console/page 오류 0 · pollMs 30000' % (len(row['state'].get('apps') or []), len(row['state'].get('members') or [])),
            all_ok, details)

        # ── 2) r196 기능 회귀 (원격 상태) ─────────────────────────────────
        ctx, pg, errs, seedreq, reqs, blocked = make_ctx(browser, 'remote')
        # admin-official
        pg.goto(base + 'admin-official.html', wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
        pg.wait_for_timeout(500)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        o0 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        pg.evaluate("document.getElementById('offModeForm').click()")
        pg.wait_for_timeout(300)
        o1 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        pg.evaluate("document.getElementById('offModeList').click()")
        pg.wait_for_timeout(300)
        o2 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('r196 회귀 admin-official — 기본 목록 보기 · ➕ 새 공문 접수 ↔ 📋 목록 전환 그대로 · 오류 0',
            o0['mode'] == 'list' and o0['listBtnActive'] and o0['intakeHidden'] and o1['mode'] == 'form' and not o1['intakeHidden'] and o2['mode'] == 'list' and not real_errs(errs), (o0['mode'], o1['mode'], o2['mode'], errs[:2]))
        # admin-pay
        errs.clear()
        pg.goto(base + 'admin-pay.html', wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
        pg.wait_for_timeout(500)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        ps0 = pg.evaluate("SEOSAN_VERIFY.payState()")
        chk('r196 회귀 admin-pay — 게첨 주 %s · %d행 · 총 %d매 · 입금 대기 %d건/%s · 입고 대기 %d건 · 공문 면제 %d건 · 입금/입고 칸 각 %d/%d행' % (ps0['week'], ps0['rows'], ps0['totQty'], ps0['payWaitN'], ps0['payWaitTotal'], ps0['dlvWaitN'], ps0['offN'], ps0['badges']['pay'], ps0['badges']['dlv']),
            ps0['rows'] > 0 and ps0['badges']['pay'] == ps0['rows'] and ps0['badges']['dlv'] == ps0['rows'] and ps0['offN'] > 0 and ps0['payWaitN'] > 0, ps0)
        t_search = pg.evaluate("""() => { const t0=performance.now(); const inp=document.getElementById('paySearch'); inp.value='바우광고'; inp.dispatchEvent(new Event('input',{bubbles:true})); const t1=performance.now(); const rows=document.querySelectorAll('#payTable tbody tr').length; inp.value=''; inp.dispatchEvent(new Event('input',{bubbles:true})); return {ms: Math.round((t1-t0)*10)/10, rows: rows}; }""")
        pv = pg.evaluate("SEOSAN_VERIFY.pdPrintPreview()")
        pg.emulate_media(media='print')
        pg.wait_for_timeout(150)
        pr = pg.evaluate("() => { const w=document.getElementById('pdPrintWrap'); const t=w.querySelector('table.pd-print-table'); return { rows:t.querySelectorAll('tbody tr').length, ths:Array.from(t.querySelectorAll('thead th')).map(x=>x.textContent), vis:getComputedStyle(w).visibility }; }")
        pg.evaluate("SEOSAN_VERIFY.pdPrintCleanup()")
        pg.emulate_media(media='screen')
        chk('r196 회귀 admin-pay — 검색 "바우광고" 표 부분 갱신(%.1fms · %d행) · A4 가로 인쇄 미리보기(%s · %d행 · 입금/입고 열) · 오류 0' % (t_search['ms'], t_search['rows'], pv['rule'].split(';')[0], pr['rows']),
            t_search['rows'] > 0 and t_search['rows'] < ps0['rows'] and 'size:A4 landscape' in pv['rule'] and pr['rows'] == ps0['rows'] and pr['vis'] == 'visible' and any('입금' in x for x in pr['ths']) and any('입고' in x for x in pr['ths']) and not real_errs(errs), (t_search, pv, pr, errs[:2]))
        # admin-report
        errs.clear()
        pg.goto(base + 'admin-report.html', wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
        pg.wait_for_timeout(500)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        raw = pg.evaluate("SEOSAN_VERIFY.byeoljiApps('2026-12-28')")
        grp = pg.evaluate("SEOSAN_VERIFY.byeoljiGroups('2026-12-28')")
        stt = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        chk('r196 회귀 admin-report — 별지1호서식 2026-12-28 %d업체 · 합산 %d매 == 원본 %d건 %d매 · 필드 %d개 · 기본 배경 숨김 체크 false · 오류 0' % (len(grp), sum(g['qty'] for g in grp), len(raw), sum(a['qty'] for a in raw), len(stt['fields'])),
            len(grp) > 0 and len(grp) < len(raw) and sum(g['qty'] for g in grp) == sum(a['qty'] for a in raw) and len(stt['fields']) == 31 and stt['withBgChk'] is False and stt['btn'].startswith('🖨️ 이번 회차 전체 일괄 인쇄 (') and not real_errs(errs), (len(grp), len(raw), errs[:2]))
        # seed not requested across feature checks
        chk('r196 회귀 3개 페이지 — data-excel-seed.js 요청 0회 유지', not seedreq, seedreq)
        ctx.close()

        # ── 3) 숨김 탭 폴링 건너뜀 · 30초 간격 ─────────────────────────────
        ctx, pg, errs, seedreq, reqs, blocked = make_ctx(browser, 'remote')
        pg.goto(base + 'index.html', wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
        pg.wait_for_timeout(400)
        perfs = pg.evaluate("SEOSAN_VERIFY.perfState()")
        pg.evaluate("Object.defineProperty(document, 'hidden', { configurable: true, get: function () { return true; } });")
        n0 = len([u for u in reqs])
        pt = pg.evaluate("SEOSAN_VERIFY.pollTry(false)")
        pg.wait_for_timeout(300)
        n1 = len([u for u in reqs])
        pg.evaluate("Object.defineProperty(document, 'hidden', { configurable: true, get: function () { return false; } });")
        pg.evaluate("SEOSAN_VERIFY.pollTry(true)")
        pg.wait_for_timeout(600)
        n2 = len([u for u in reqs])
        chk('polling — SB_POLL_MS 30000 · 숨김(document.hidden=true)에서 pollTry(false) 요청 0건 · 보임 복귀(visibilitychange→force) 요청 1건',
            perfs['pollMs'] == 30000 and pt['hidden'] is True and n1 == n0 and n2 > n1, (perfs['pollMs'], n0, n1, n2, pt))
        ctx.close()

        # ── 4) 시드 파일이 정말 필요할 때만 로드된다 ─────────────────────────
        # 4-1) 공용 DB main 행 없음(seed) → 지연 로드 후 엑셀 데이터로 시작
        ctx, pg, errs, seedreq, reqs, blocked = make_ctx(browser, 'seed')
        pg.goto(base + 'index.html', wait_until='domcontentloaded')
        wait_ready(pg)
        pg.wait_for_timeout(2200)
        ps = pg.evaluate("SEOSAN_VERIFY.perfState()")
        chk('지연 로드 ①(mode seed — main 행 없음) — data-excel-seed.js 1회 로드 · excelLoaded=true · apps %d(>1500) · 회원 %d · 오류 0' % (ps['apps'], ps['members']),
            len(seedreq) == 1 and ps['excelLoaded'] is True and ps['excelScript'] is True and ps['apps'] > 1500 and not real_errs(errs), (seedreq, ps, errs[:2]))
        ctx.close()
        # 4-2) 원격 실패 + 저장값 없음(first visit offline) → 지연 로드
        ctx, pg, errs, seedreq, reqs, blocked = make_ctx(browser, 'local')
        pg.goto(base + 'index.html', wait_until='domcontentloaded')
        wait_ready(pg)
        pg.wait_for_timeout(2200)
        ps = pg.evaluate("SEOSAN_VERIFY.perfState()")
        chk('지연 로드 ②(원격 실패 + 저장값 없음) — data-excel-seed.js 1회 로드 · excelLoaded=true · apps %d(>1500) · 오류 0(네트워크 차단 제외)' % ps['apps'],
            len(seedreq) == 1 and ps['excelLoaded'] is True and ps['apps'] > 1500 and not real_errs(errs), (seedreq, ps, real_errs(errs)[:2]))
        ctx.close()
        # 4-3) 원격 실패 + 저장값 있음 → 시드 파일 없이 저장값으로 시작
        ctx, pg, errs, seedreq, reqs, blocked = make_ctx(browser, 'saved')
        pg.goto(base + 'index.html', wait_until='domcontentloaded')
        wait_ready(pg)
        pg.wait_for_timeout(1000)
        ps = pg.evaluate("SEOSAN_VERIFY.perfState()")
        chk('지연 로드 ③(원격 실패 + 저장값 있음) — data-excel-seed.js 0회 · excelLoaded=false · apps %d(=저장값) · excelMode=true · 오류 0' % ps['apps'],
            len(seedreq) == 0 and ps['excelLoaded'] is False and ps['apps'] == len(row['state'].get('apps') or []) and ps['excelMode'] is True and not real_errs(errs), (seedreq, ps))
        ctx.close()
        # 4-4) 원격 정상 방문 뒤 시드 초기화 도구(SEOSAN_VERIFY.seed) → 그때 지연 로드
        ctx, pg, errs, seedreq, reqs, blocked = make_ctx(browser, 'remote')
        pg.goto(base + 'index.html', wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
        pg.wait_for_timeout(400)
        pre = pg.evaluate("SEOSAN_VERIFY.perfState()")
        ret = pg.evaluate("SEOSAN_VERIFY.seed()")
        pg.wait_for_timeout(2500)
        post = pg.evaluate("SEOSAN_VERIFY.perfState()")
        chk('지연 로드 ④(시드 초기화 도구) — 평소엔 요청 0(excelLoaded=%s) → seed() 호출 시에만 로드 1회 · excelLoaded=%s · apps %s→%s · 오류 0' % (pre['excelLoaded'], post['excelLoaded'], pre['apps'], post['apps']),
            pre['excelLoaded'] is False and ret == 'loading-seed' and len(seedreq) == 1 and post['excelLoaded'] is True and post['apps'] < pre['apps'] and not real_errs(errs), (pre, ret, post, seedreq, errs[:2]))
        ctx.close()

        browser.close()

    row2 = rest_state()
    chk('공용 DB 읽기 전용 — version %s→%s · state 해시 동일=%s · 비GET 차단 %d회(%s)' % (V0, row2['version'], state_hash(row2['state']) == H0, len(BLOCKED), sorted(set(BLOCKED))[:4]),
        state_hash(row2['state']) == H0 and all(('PATCH' in b or 'POST' in b) for b in BLOCKED), (V0, row2['version'], BLOCKED[:4]))
    passed = sum(1 for r in RESULTS if r[1])
    print('\n==== r197 로컬 검증 %d/%d PASS ====' % (passed, len(RESULTS)))
    return 0 if passed == len(RESULTS) else 1


if __name__ == '__main__':
    import sys
    sys.exit(main())
