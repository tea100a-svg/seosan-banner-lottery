# -*- coding: utf-8 -*-
"""r164 라이브 배포 검증 — GitHub Pages 라이브 페이지를 실제 Chromium 으로 열어 확인한다.
   (공용 서버는 읽기 전용: 라이브 상태는 이미 drawBackfillRev 3 이므로 이 검증으로 version 이 바뀌지 않는다)
"""
import json
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBS = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBS + ':' + os.environ.get('LD_LIBRARY_PATH', '')
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261223r164'
SHOTS = '/workspace/seosan-banner-lottery/evidence/r164'
RES = []


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:600]))


def rest_meta():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state->excelSeedRev,state->roundStart,state->drawBackfillRev', headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())[0]


def shot(pg, name):
    os.makedirs(SHOTS, exist_ok=True)
    pg.screenshot(path=os.path.join(SHOTS, name))


def main():
    m0 = rest_meta()
    print('server before:', m0)
    chk('라이브 공용 DB — version %s · excelSeedRev %s · drawBackfillRev 3 · roundStart 2027-01-04' % (m0['version'], m0.get('excelSeedRev')),
        m0.get('excelSeedRev') == 9 and m0.get('drawBackfillRev') == 3 and m0.get('roundStart') == '2027-01-04', m0)

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 1000})
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        # ① board-schedule 1주
        pg.goto(BASE + 'board-schedule.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_timeout(6000)
        st = pg.evaluate("""() => { const s = window.SEOSAN_VERIFY.state(); const wk = {};
          s.apps.forEach(a => { const w = String(a.start||'').slice(0,10); const e = wk[w] = wk[w] || {n:0,bf:0,ex:0}; e.n++; if (a.bf) e.bf++; if (a.excelNo) e.ex++; });
          const pre = Object.keys(wk).filter(w => w <= '2026-12-21');
          const d51 = (s.draws || []).find(d => d.id && d.id.indexOf('D-2026-W51') === 0);
          return { rev: s.drawBackfillRev, sr: s.excelSeedRev, apps: s.apps.length, cur: window.SEOSAN_VERIFY.round().CUR.start,
            preBf: pre.reduce((n,w) => n + wk[w].bf, 0), curW: wk['2026-12-21'], wk, nDraws: (s.draws||[]).length,
            d51: d51 ? {id:d51.id, locked:!!d51.locked, pool:(d51.poolIds||[]).length, awarded:d51.awarded} : null,
            sync: window.SEOSAN_VERIFY.syncState() }; }""")
        chk('라이브 board-schedule — drawBackfillRev 3 · excelSeedRev 9 · 현재 주 2026-12-21 · 앱 1782건',
            st['rev'] == 3 and st['sr'] == 9 and st['apps'] == 1782 and st['cur'] == '2026-12-21', {k: st[k] for k in ('rev', 'sr', 'apps', 'cur')})
        chk('2026-10-05 ~ 2026-12-21 전 주차 시연 bf 0건', st['preBf'] == 0, {w: st['wk'].get(w) for w in st['wk'] if w <= '2026-12-21'})
        chk('2026-12-21 은 엑셀 실데이터 118건(409매)만 — bf 0', st['curW']['n'] == 118 and st['curW']['ex'] == 118 and st['curW']['bf'] == 0, st['curW'])
        chk('2026-12-28 자동 추첨 D-2026-W51 보존 (locked · pool 113 · awarded 103) · 12-28 시연 bf 120 그대로',
            st['d51'] and st['d51']['locked'] and st['d51']['pool'] == 113 and st['d51']['awarded'] == 103
            and st['wk'].get('2026-12-28', {}).get('bf') == 120, (st['d51'], st['wk'].get('2026-12-28')))
        chk('Supabase 동기화 — 연결됨 · version %s · 동기화 진행 없음' % m0['version'],
            st['sync']['online'] and st['sync']['version'] == m0['version'] and not st['sync']['saving'], st['sync'])
        lg = pg.text_content('.xl-legend') or ''
        chk('게시현황 1주 헤더 — 12.21(월) ~ 12.27(일) · 1주간 (109개소)', ('12.21(월) ~ 12.27(일)' in lg) and ('1주간' in lg), lg[:100])
        pg.click('[data-bsfoldtoggle="normal"]')
        pg.wait_for_timeout(700)
        cnts = pg.locator('.xl-tbl .xl-slot').evaluate_all("els => { const c = {}; els.forEach(e => { const k = (e.className||'').replace('xl-slot','').trim(); c[k]=(c[k]||0)+1; }); return c; }")
        chk('1주 표 칸 — 공문·협회 90칸 · 확정·게시 319칸 (118건 409매 · 시연 접수 0)', cnts.get('official') == 90 and cnts.get('confirmed') == 319, cnts)
        t1 = pg.text_content('#bsScheduleRoot') or ''
        chk('1주 표 내용 — 엑셀 12월 4주차 문구·업체 (2026-2027겨울테마파크홍보 광고랜드 · 게시중)',
            ('2026-2027겨울테마파크홍보' in t1) and ('광고랜드' in t1) and ('게시중' in t1), '')
        shot(pg, 'live_board_schedule_1w.png')

        # ② 4주
        pg.click('[data-bsmode="4w"]')
        pg.wait_for_timeout(1000)
        lg4 = pg.text_content('.xl-legend') or ''
        chk('게시현황 4주 헤더 — 12.07(월) ~ 01.03(일) · 4주간', ('12.07(월) ~ 01.03(일)' in lg4) and ('4주간' in lg4), lg4[:100])
        t4 = pg.text_content('#bsScheduleRoot') or ''
        cur_rows = pg.locator('.xl-4w-tbl tr.is-cur').count()
        chk('4주 표 — 12.21 ~ 12.27 현재 주(●) 행 %d개 · 엑셀 문구·게시중 표시' % cur_rows,
            cur_rows >= 50 and ('12.21 ~ 12.27' in t4) and ('2026-2027겨울테마파크홍보' in t4) and ('게시중' in t4), cur_rows)
        shot(pg, 'live_board_schedule_4w.png')
        chk('board-schedule 콘솔 오류 0', len(errs) == 0, errs[:4])

        # ③ index
        errs2 = []
        pg2 = ctx.new_page()
        pg2.on('console', lambda m: errs2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg2.on('pageerror', lambda e: errs2.append('pageerror: ' + str(e)))
        pg2.goto(BASE + 'index.html?v=' + VER, wait_until='domcontentloaded')
        pg2.wait_for_timeout(4000)
        hero = pg2.inner_text('.hx-hero')
        today = pg2.text_content('#hxToday') or ''
        chk('index — 오늘 2026년 12월 23일 (수) 기준', '오늘 2026년 12월 23일 (수) 기준' in today, today)
        chk('index — 지금 접수 중 2027년 1월 1주차 · 게첨 01.04~01.10 · 마감 12.27 / 추첨 12.28',
            ('지금 접수 중' in hero) and ('1월 1주차' in hero) and ('01.04' in hero) and ('12.27' in hero) and ('12.28' in hero), hero[:220])
        chk('index 콘솔 오류 0', len(errs2) == 0, errs2[:4])
        shot(pg2, 'live_index.png')

        # ④ status
        errs3 = []
        pg3 = ctx.new_page()
        pg3.on('console', lambda m: errs3.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg3.on('pageerror', lambda e: errs3.append('pageerror: ' + str(e)))
        pg3.goto(BASE + 'status.html?v=' + VER, wait_until='domcontentloaded')
        pg3.wait_for_timeout(4000)
        stx = pg3.inner_text('main')
        chk('status — 현재 게시 중 12.21 ~ 12.27 · 118건',
            ('현재 게시 중' in stx) and ('12.21 ~ 12.27' in stx) and ('118건' in stx), stx[:200])
        chk('status 콘솔 오류 0', len(errs3) == 0, errs3[:4])
        shot(pg3, 'live_status.png')
        ctx.close()
        b.close()

    m1 = rest_meta()
    print('server after:', m1)
    chk('읽기 전용 — 검증 로드로 공용 DB version 변경 없음 (%s → %s)' % (m0['version'], m1['version']), m1['version'] == m0['version'], (m0['version'], m1['version']))
    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r164 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
