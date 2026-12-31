# -*- coding: utf-8 -*-
"""r197 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 (공용 DB 읽기 전용).

  · 배포 파일 — 모든 HTML ?v=20261231r197 · data-excel-seed.js <script> 태그 없음 · app.js SB_POLL_MS=30000 · 지연 로더
  · 라이브 9개 페이지(정상 방문) — data-excel-seed.js 요청 0회 · console/page 오류 0 · 앱 수 = 공용 DB
  · 라이브 r196 기능 회귀 — admin-official 목록/폼 · admin-pay 한 표/A4 가로 인쇄 미리보기 · admin-report 합산
  · 폴링 — 30초 간격 확인(21초 창 폴링 0회) · 숨김 탭 건너뜀 코드
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261231r197'
OLD = '20261231r196'
RES = []
BLOCKED = []


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def fetch(url, raw=False):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=90) as r:
        b = r.read()
        return b if raw else b.decode('utf-8', errors='replace')


def main():
    ts = str(int(time.time()))
    hds = {p: fetch(BASE + p + '?x=' + ts) for p in ['index.html', 'admin-official.html', 'admin-pay.html', 'admin-report.html', 'admin-loc.html', 'admin-docs.html', 'board-schedule.html', 'apply.html', 'remain.html']}
    app = fetch(BASE + 'assets/app.js?v=' + VER + '&x=' + ts)
    chk('라이브 배포 — 9개 HTML 모두 자산 ?v=%s(구 %s 없음) · data-excel-seed.js <script> 태그 없음 · app.js SB_POLL_MS=30000 · loadExcelSeed/EXCEL_SEED_SRC 확인' % (VER, OLD),
        all(('?v=' + VER) in h and OLD not in h and 'data-excel-seed.js' not in h for h in hds.values())
        and 'var SB_POLL_MS = 30000;' in app and 'function loadExcelSeed(cb)' in app and ("var EXCEL_SEED_SRC = 'assets/data-excel-seed.js?v=" + VER + "';") in app)
    seed_stat = {}
    try:
        raw = fetch(BASE + 'assets/data-excel-seed.js?v=' + VER + '&x=' + ts, raw=True)
        seed_stat = {'bytes': len(raw), 'ok': len(raw) > 1400000}
    except Exception as e:
        seed_stat = {'err': str(e)[:80]}
    chk('라이브 자산 — data-excel-seed.js 는 지워지지 않고 지연 로드용으로 그대로 있음(%s bytes, 약 %.2fMB)' % (seed_stat.get('bytes'), (seed_stat.get('bytes') or 0) / 1048576.0), seed_stat.get('ok', False), seed_stat)

    row = rest()
    V0, H0 = row['version'], state_hash(row['state'])
    print('  공용 DB version', V0, '· updated', row.get('updated_at'), row.get('updated_by'))

    def guard(route):
        rq = route.request
        if rq.method == 'GET' or '/rest/v1/' not in rq.url:
            route.continue_()
        else:
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
            route.fulfill(status=200, content_type='application/json', body='[]')

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

        # ── 1) 정상 방문 9개 페이지 — 시드 요청 0 · 오류 0 ────────────────
        pages = ['index.html', 'admin-official.html', 'admin-pay.html', 'admin-report.html', 'admin-loc.html', 'admin-docs.html', 'board-schedule.html', 'apply.html', 'remain.html']
        ok_all, det_all = True, []
        for page in pages:
            ctx = br.new_context(viewport={'width': 1440, 'height': 900})
            ctx.route(re.compile(r'/rest/v1/'), guard)
            pg = ctx.new_page()
            errs, seedreq = [], []
            pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
            pg.on('request', lambda r: seedreq.append(r.url) if 'data-excel-seed' in r.url else None)
            pg.goto(BASE + page + '?v=' + VER, wait_until='domcontentloaded')
            try:
                pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
            except Exception:
                pass
            pg.wait_for_timeout(600)
            ps = pg.evaluate("SEOSAN_VERIFY.perfState()")
            rows = pg.evaluate("document.querySelectorAll('main table tbody tr').length")
            ok = (not errs) and (not seedreq) and ps['excelLoaded'] is False and ps['excelScript'] is False and ps['excelMode'] is True and ps['pollMs'] == 30000 and ps['apps'] == len(row['state'].get('apps') or [])
            det_all.append((page, len(seedreq), ps['apps'], ps['members'], rows, errs[:1]))
            ok_all = ok_all and ok
            ctx.close()
        chk('라이브 정상 방문 9개 페이지 — data-excel-seed.js 요청 0회 · excelLoaded=false · excelMode=true · apps=%d(공용 DB) · pollMs 30000 · console/page 오류 0' % len(row['state'].get('apps') or []), ok_all, det_all)

        # ── 2) r196 기능 회귀 ─────────────────────────────────────────
        ctx = br.new_context(viewport={'width': 1440, 'height': 900})
        ctx.route(re.compile(r'/rest/v1/'), guard)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'admin-official.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
        pg.wait_for_timeout(600)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        o0 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        pg.evaluate("document.getElementById('offModeForm').click()")
        pg.wait_for_timeout(300)
        o1 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('라이브 r196 회귀 admin-official — 기본 목록 보기 · ➕ 새 공문 접수 전환 · 오류 0', o0['mode'] == 'list' and o0['listBtnActive'] and o0['intakeHidden'] and o1['mode'] == 'form' and not o1['intakeHidden'] and not errs, (o0['mode'], o1['mode'], errs[:2]))
        errs.clear()
        pg.goto(BASE + 'admin-pay.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
        pg.wait_for_timeout(600)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        ps0 = pg.evaluate("SEOSAN_VERIFY.payState()")
        t0 = time.perf_counter()
        tsr = pg.evaluate("""() => { const t0=performance.now(); const inp=document.getElementById('paySearch'); inp.value='바우광고'; inp.dispatchEvent(new Event('input',{bubbles:true})); const t1=performance.now(); const rows=document.querySelectorAll('#payTable tbody tr').length; inp.value=''; inp.dispatchEvent(new Event('input',{bubbles:true})); return {ms: Math.round((t1-t0)*10)/10, rows: rows}; }""")
        pv = pg.evaluate("SEOSAN_VERIFY.pdPrintPreview()")
        pg.evaluate("SEOSAN_VERIFY.pdPrintCleanup()")
        chk('라이브 r196 회귀 admin-pay — %s %d행/총 %d매 · 입금·입고 칸 각 %d/%d행 · 공문 면제 %d건 · 검색 표 부분 갱신 %.1fms(%d행) · A4 가로 인쇄 미리보기 · 오류 0' % (ps0['week'], ps0['rows'], ps0['totQty'], ps0['badges']['pay'], ps0['badges']['dlv'], ps0['offN'], tsr['ms'], tsr['rows']),
            ps0['rows'] > 0 and ps0['badges']['pay'] == ps0['rows'] and ps0['badges']['dlv'] == ps0['rows'] and ps0['offN'] > 0 and tsr['rows'] > 0 and tsr['rows'] < ps0['rows'] and 'size:A4 landscape' in pv['rule'] and not errs, (ps0, tsr, pv, errs[:2]))
        errs.clear()
        pg.goto(BASE + 'admin-report.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
        pg.wait_for_timeout(600)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        raw = pg.evaluate("SEOSAN_VERIFY.byeoljiApps('2026-12-28')")
        grp = pg.evaluate("SEOSAN_VERIFY.byeoljiGroups('2026-12-28')")
        chk('라이브 r196 회귀 admin-report — 별지1호서식 2026-12-28 %d업체 · 합산 %d매 == 원본 %d건 %d매 · 오류 0' % (len(grp), sum(g['qty'] for g in grp), len(raw), sum(a['qty'] for a in raw)),
            len(grp) > 0 and len(grp) < len(raw) and sum(g['qty'] for g in grp) == sum(a['qty'] for a in raw) and not errs, (len(grp), len(raw), errs[:2]))
        ctx.close()

        # ── 3) 폴링 — 30초 간격(21초 창 요청 0건) ───────────────────────
        ctx = br.new_context(viewport={'width': 1440, 'height': 900})
        ctx.route(re.compile(r'/rest/v1/'), guard)
        pg = ctx.new_page()
        hits = []
        pg.on('request', lambda r: hits.append(r.url) if ('/rest/v1/lottery_state' in r.url and r.method == 'GET') else None)
        pg.goto(BASE + 'index.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
        pg.wait_for_timeout(1200)
        n0 = len(hits)
        pg.wait_for_timeout(21000)
        n1 = len(hits) - n0
        pf = pg.evaluate("SEOSAN_VERIFY.perfState()")
        chk('라이브 폴링 — SB_POLL_MS 30000 · 21초 창 폴링 요청 %d회(9초 간격이면 2회) · 숨김 탭 건너뜀 유지' % n1,
            pf['pollMs'] == 30000 and n1 <= 1 and 'if (document.hidden && !force) return;' in app, (pf, n1))
        ctx.close()
        br.close()

    row2 = rest()
    chk('공용 DB 읽기 전용 — version %s→%s · state 해시 동일=%s · 비GET 차단 %d회(%s)' % (V0, row2['version'], state_hash(row2['state']) == H0, len(BLOCKED), sorted(set(BLOCKED))[:4]),
        state_hash(row2['state']) == H0 and all(('PATCH' in b or 'POST' in b) for b in BLOCKED), (V0, row2['version'], BLOCKED[:4]))
    passed = sum(1 for r in RES if r[1])
    print('\n==== r197 라이브 검증 %d/%d PASS ====' % (passed, len(RES)))
    return 0 if passed == len(RES) else 1


if __name__ == '__main__':
    sys.exit(main())
