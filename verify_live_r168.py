# -*- coding: utf-8 -*-
"""r168 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인.

  · 라이브 admin-docs.html?v=20261225r168 — app.js r168 · 공용 DB v0 연결
  · 2026-12-21 주차 작업지시서 — 석림주공사거리 → 의료원사거리(A1~D5 20줄) → 석림육교(C1~B5 15줄) → 의료원담장(F1·F2·G1·G2 4줄) → 애향삼거리
  · 전체 보기(빈 게시대 포함) — 게시대 82곳 WORK_ORDER_SEQ 순서 그대로
  · 콘솔 오류 0 · 공용 DB version·감사 로그 변화 없음(읽기 전용 — 비GET 요청 차단)

    python3 seosan-banner-lottery/_deploy/verify_live_r168.py
"""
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
VER = '20261225r168'
WEEK = '2026-12-21'
OUT = '/workspace/seosan-banner-lottery/evidence/r168'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}

WEEK_HEAD = ['석림주공사거리', '의료원사거리', '석림육교', '의료원담장', '애향삼거리',
             '잠홍야구장입구사거리', '국립농산물품질관리원', '중앙병원앞', '음암교차로', '운산나들목',
             '개나리@입구', '동서간선도로입구', '잠홍삼거리', '온석교차로', '서령고앞']
ALL_HEAD = ['석림주공사거리', '의료원사거리', '석림육교', '의료원담장', '애향삼거리',
            '잠홍야구장입구사거리', '국립농산물품질관리원', '중앙병원앞', '음암교차로', '운산나들목',
            '용장리', '개나리@입구', '동서간선도로입구', '잠홍삼거리', '온석교차로', '서령고앞']

ROWS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr')).map(r => {
  const td = r.querySelector('td'); return td ? td.textContent.replace(/\\s+/g, ' ').trim() : '';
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


def split_board(label, names):
    best = ''
    for nm in names:
        if label.startswith(nm) and len(nm) > len(best):
            best = nm
    if not best:
        m = re.match(r'^(.*?)([A-Z]?\d+)(\s|📁|$)', label)
        best = m.group(1) if m else label
    rest = label[len(best):].strip()
    mc = re.match(r'^([A-Z]?\d+)', rest)
    return best, (mc.group(1) if mc else '')


def main():
    row0 = rest()
    v0 = row0['version']
    a0 = rest_audit_top()
    print('server before: version %s · audit top id %s' % (v0, a0))

    # 배포된 app.js 내용 확인 (캐시 버스터 경로 그대로 내려오는지)
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        chk('배포 app.js — r168 WORK_ORDER_SEQ(석림육교 다음 의료원담장) · routeIdxOf 이름 우선 조회',
            "'석림육교',  /* 월 */" in js and "'의료원담장',  /* 월 — 석림육교 다음 (r168) */" in js
            and "if (ROUTE_ORDER[raw] !== undefined) return ROUTE_ORDER[raw];" in js,
            (len(js), "'의료원담장',  /* 월 — 석림육교 다음 (r168) */" in js))
    except Exception as e:
        chk('배포 app.js 확인', False, e)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        pg = ctx.new_page()

        # 읽기 전용 — /rest/v1/ 로 나가는 비GET(PATCH·POST·DELETE)은 전부 차단(공용 DB 보호)
        def guard(route):
            if route.request.method == 'GET':
                route.continue_()
            else:
                route.abort()
        ctx.route(re.compile(r'/rest/v1/'), guard)

        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        pg.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_timeout(8000)
        try:
            pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online && !s.saving; }", timeout=40000)
        except Exception:
            pass
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-docs — app.js?v=%s · 공용 서버 연결(v%s) · 저장 중 아님' % (VER, sync.get('version')),
            (VER in (src or '')) and sync.get('online') and not sync.get('saving') and sync.get('version') == v0, (src, sync))

        pnames = pg.evaluate("window.SEOSAN_VERIFY.placements().map(p => p.name)")
        pnames = sorted(set([n for n in pnames if n]), key=len, reverse=True)

        # 2026-12-21 주차 (이번 회차 실제 작업지시서)
        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg.wait_for_timeout(1200)
        rows = pg.evaluate(ROWS_JS)
        pairs = [split_board(r, pnames) for r in rows]
        names = []
        for nm, _c in pairs:
            if not names or names[-1] != nm:
                names.append(nm)
        chk('2026-12-21 주차 작업지시서 — 게시대 순서 첫 15개(석림주공사거리 → 의료원사거리 → 석림육교 → 의료원담장 → 애향삼거리…)',
            names[:len(WEEK_HEAD)] == WEEK_HEAD, names[:18])

        idx = {}
        for i, (nm, _c) in enumerate(pairs):
            idx.setdefault(nm, []).append(i)
        ok_blocks = all(k in idx for k in ('석림주공사거리', '의료원사거리', '석림육교', '의료원담장', '애향삼거리'))
        if ok_blocks:
            first = lambda k: min(idx[k])
            last_k = lambda k: max(idx[k])
            chk('의료원사거리(20줄) → 석림육교(15줄) → 의료원담장(4줄) → 애향삼거리 — 의료원담장이 석림육교 다음',
                len(idx['의료원사거리']) == 20 and len(idx['석림육교']) == 15 and len(idx['의료원담장']) == 4
                and last_k('석림주공사거리') < first('의료원사거리') and last_k('의료원사거리') < first('석림육교')
                and last_k('석림육교') < first('의료원담장') and last_k('의료원담장') < first('애향삼거리'),
                {k: (first(k), last_k(k), len(idx[k])) for k in ('의료원사거리', '석림육교', '의료원담장')})
            chk('라벨 — 의료원사거리 A1~D5 · 석림육교 C1~B5 · 의료원담장 F1·F2·G1·G2',
                [pairs[i][1] for i in idx['의료원담장']] == ['F1', 'F2', 'G1', 'G2']
                and pairs[first('의료원사거리')][1] == 'A1' and pairs[last_k('의료원사거리')][1] == 'D5'
                and pairs[first('석림육교')][1] == 'C1' and pairs[last_k('석림육교')][1] == 'B5',
                ([pairs[i][1] for i in idx['의료원담장']], pairs[first('석림육교')], pairs[last_k('석림육교')]))
        os.makedirs(OUT, exist_ok=True)
        pg.screenshot(path=os.path.join(OUT, 'live_workorder_2026-12-21.png'))

        # 전체 보기(빈 게시대 포함) — 게시대 82곳 순서
        pg.evaluate("window.SEOSAN_VERIFY.woSetAll(true)")
        pg.wait_for_timeout(900)
        rows2 = pg.evaluate(ROWS_JS)
        names2 = []
        for r in rows2:
            nm, _c = split_board(r, pnames)
            if not names2 or names2[-1] != nm:
                names2.append(nm)
        chk("'빈 게시대 포함(전체)' — %d줄 · 게시대 %d곳 · 의료원 구간 첫 16개 순서(석림주공사거리 → 의료원사거리 → 석림육교 → 의료원담장 → 애향삼거리…)"
            % (len(rows2), len(names2)),
            len(rows2) > len(rows) and len(names2) == 82 and names2[:len(ALL_HEAD)] == ALL_HEAD,
            names2[:18])
        pg.screenshot(path=os.path.join(OUT, 'live_workorder_all.png'))
        pg.evaluate("window.SEOSAN_VERIFY.woSetAll(false)")

        chk('라이브 작업지시서 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()
        br.close()

    row1 = rest()
    a1 = rest_audit_top()
    chk('읽기 전용 — 공용 DB version 그대로 (%s) · 감사 로그 최신 id 그대로 (%s)' % (v0, a0),
        row1['version'] == v0 and a1 == a0, (row1['version'], a1))
    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r168 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
