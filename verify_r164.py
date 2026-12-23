# -*- coding: utf-8 -*-
"""r164 검증 — 현재 게첨주(2026-12-21)까지 실제 데이터만 반영 (2026-12-23).

    python3 seosan-banner-lottery/multipage/verify_r164.py

[정적]
 1) 캐시 버스터 전 페이지(33개) 20261223r164 · 구버전(20261223r163) 잔존 0
 2) app.js — DRAW_BACKFILL_REV = 3 · 현재 게첨주 이하 시연 접수 제거 필터(wkDemoCut · wkDemoFrom)
 3) bfWeeks 는 현재 게첨주 다음 주(2026-12-28)부터 · locked/poolSeal 추첨 기록(D-2026-W51)은 보존
 4) 과거 회차 시연 이력 생성 중단(wk <= wkDemoCut) · 이번 주 게첨 시연 접수 0(reqCap 0) · 이미 추첨 기록이 있는 중간 주차 건너뜀
 5) drawArchive — 현재 게첨주 이하는 EXCEL_SEED 실데이터 값으로 복원
 6) BOOT_BACKFILL_CLEANED — 부팅 중 정리 결과를 sbAfterInit 에서 공용 서버로 올림 · sbApplyRemote 조건에 drawBackfillRev 포함
 7) EXCEL_SEED_REV 9 · 시드 앱 1536건 · 12-21 118건 409매 그대로
[동작 — Chromium, 공용 서버 동기화 OFF(localStorage 격리)]
 8) 새 로컬 시드(rev 3) — 현재 게첨주 12-21 은 엑셀 118건만(bf 0) · 10-05~12-14 전 주차 bf 0
 9) board-schedule 1주(12.21~12.27) — 공문 90칸 · 확정·게시 319칸(118건 409매) · 콘솔 오류 0
10) status — 현재 게시 중 12.21 ~ 12.27 · 118건
11) rev 2 저장 상태(bf 접수·excel/excel-backfill 추첨·덮어쓴 drawArchive·잠금 자동 추첨) → rev 3 정리
    · 12-21·11-16 시연 bf 접수 제거 · 12-28 시연 접수는 보존 · 잠금 추첨(D-2026-W51) 보존
    · src excel/excel-backfill 추첨 제거 · drawArchive W50 실데이터(118·118·0·시드 없음) 복원
    · 회원 비밀번호·세션·공지·게첨사진·roundStart 보존 · 12-21 엑셀 118건 그대로
12) 콘솔 오류 0 · 실서버 공용 DB 읽기 전용 회귀 (version 변경 없음)
"""
import glob
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.request

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBDIR = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBDIR + ':' + os.environ.get('LD_LIBRARY_PATH', '')

VER = '20261223r164'
OLD = '20261223r163'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
STORE = 'seosan-banner-lottery-v6'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r164')

CUT = '2026-12-21'          # 현재 게첨주 (이하 시연 bf 없음)
NEXT = '2026-12-28'         # 시연 데이터 허용 시작 주


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_version():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version', headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['version'] if rows else None


def load_seed():
    s = open(os.path.join(ROOT, 'assets', 'data-excel-seed.js'), encoding='utf-8').read()
    i = s.index('{', s.index('window.SEED_EXCEL'))
    return json.loads(s[i:s.rindex('}') + 1]), s


# ───────────────────────────── 정적 검사 ─────────────────────────────
def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad, old = [], []
    for f in pages:
        s = open(f, encoding='utf-8').read()
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        if vs and any(v != VER for v in vs):
            bad.append((os.path.basename(f), sorted(set(vs))))
        if OLD in s:
            old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개) %s' % VER, len(pages) == 33 and not bad, (len(pages), bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % OLD, not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    chk('DRAW_BACKFILL_REV = 3', 'var DRAW_BACKFILL_REV = 3;' in app)
    chk('현재 게첨주 이하 시연 접수 제거 — wkDemoCut=weekStartOf(CUR.start) · wkDemoFrom=+7일 · bf 만 제거(주차 >= wkDemoFrom 보존)',
        ('var wkDemoCut = weekStartOf(CUR.start);' in app) and ('var wkDemoFrom = addDays(wkDemoCut, 7);' in app)
        and ('return wk >= wkDemoFrom;' in app) and ("if (String(a.origin || '') === 'banner-manager') return true;" in app))
    chk('bfWeeks 는 addDays(weekStartOf(CUR.start), 7)(2026-12-28) 이후부터',
        'for (var bfw = wkDemoFrom; bfw <= weekStartOf(ROUND.postStart); bfw = addDays(bfw, 7)) bfWeeks[weekRoundId(bfw)] = 1;' in app)
    chk('잠금·봉인 추첨 기록(D-2026-W51 자동 추첨)은 지우지 않는다',
        'if (d.locked || d.poolSeal) return true;' in app)
    chk('과거 회차 시연 이력 생성 중단 — wk <= wkDemoCut 이면 건너뜀',
        'if (wk <= wkDemoCut) return;' in app)
    chk('이번 주(현재 게첨주) 게첨 시연 접수 0 — reqCap = (wkLive >= wkDemoFrom) ? … : 0',
        'var reqCap = (wkLive >= wkDemoFrom) ? Math.round(freeTotal * 0.85) : 0;' in app)
    chk('중간 주차(12-28)에 이미 추첨 기록이 있으면 건너뜀',
        'if ((db.draws || []).some(function (dx) { return dx && dx.round === rMid; })) continue;' in app)
    chk('drawArchive — 현재 게첨주 이하는 EXCEL_SEED.drawArchive 실데이터로 복원',
        ('EXCEL_SEED.drawArchive.forEach(function (d) { if (d && d.week) realAr[weekStartOf(d.week)] = d; });' in app)
        and ('if (!d || !d.week || weekStartOf(d.week) > wkDemoCut) return;' in app))
    chk('BOOT_BACKFILL_CLEANED — 부팅 중 정리 표시 + sbAfterInit 에서 공용 서버로 올림',
        ('var BOOT_BACKFILL_CLEANED = false;' in app) and ('BOOT_BACKFILL_CLEANED = true;' in app)
        and bool(re.search(r"if \(BOOT_EXCEL_RELOADED \|\| BOOT_BACKFILL_CLEANED\) \{\s*\n\s*BOOT_EXCEL_RELOADED = false;\s*\n\s*BOOT_BACKFILL_CLEANED = false;\s*\n\s*SYNC\.lastJson = '';\s*\n\s*sbQueueSave\(\);", app)))
    m2 = re.search(r"function sbApplyRemote\(row\) \{([\s\S]{0,2600}?)\n  \}\n  function sbSafeRerender", app)
    b2 = m2.group(1) if m2 else ''
    chk('sbApplyRemote — 원격 state 가 예전 drawBackfillRev 이면 정리·업로드',
        ('Number(db.drawBackfillRev || 0) < DRAW_BACKFILL_REV' in b2) and ('ensureDemoData();' in b2) and ('sbQueueSave();' in b2))
    chk('EXCEL_SEED_REV = 9 그대로 · r163 엑셀 리로딩 보존', 'var EXCEL_SEED_REV = 9;' in app)

    d, raw = load_seed()
    apps = d['apps']
    cur = [a for a in apps if a['week'] == CUT]
    chk('시드 — 앱 1536건 · 12-21 118건 409매 그대로',
        len(apps) == 1536 and len(cur) == 118 and sum(a['qty'] for a in cur) == 409,
        (len(apps), len(cur), sum(a['qty'] for a in cur)))
    arc = {a['round']: a for a in d.get('drawArchive', [])}
    chk('시드 drawArchive — 실데이터 값 (W50 pool 118 · won 118 · lose 0 · seats 409 · 시드 비어 있음)',
        arc['2026-W50']['pool'] == 118 and arc['2026-W50']['won'] == 118 and arc['2026-W50']['lose'] == 0
        and arc['2026-W50']['seats'] == 409 and arc['2026-W50']['seed'] == '', arc.get('2026-W50'))


# ───────────────────────────── 동작 검사 ─────────────────────────────
def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name), full_page=False)
    except Exception:
        pass


def new_ctx(browser):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.add_init_script("try{localStorage.setItem('seosan-sb-sync-off','1')}catch(e){}")
    return ctx, pg, errs


STATE_JS = """() => {
  const s = window.SEOSAN_VERIFY.state();
  const wk = {};
  s.apps.forEach(a => { const w = String(a.start || '').slice(0, 10); const e = wk[w] = wk[w] || {n:0, bf:0, ex:0};
    e.n++; if (a.bf) e.bf++; if (a.excelNo) e.ex++; });
  return { rev: s.drawBackfillRev, sr: s.excelSeedRev, nApps: s.apps.length, rs: s.roundStart,
    draws: (s.draws || []).map(d => ({id:d.id, round:d.round, src:d.src||null, locked:!!d.locked, pool:(d.poolIds||[]).length, awarded:d.awarded})),
    archive: (s.drawArchive || []).map(d => ({r:d.round, pool:d.pool, won:d.won, lose:d.lose, seats:d.seats, seed:d.seed})),
    weeks: wk, cur: window.SEOSAN_VERIFY.round().CUR.start };
}"""


def behavior_checks(browser, base):
    # ① 새 로컬 시드(rev 3) — board-schedule 1주
    ctx, pg, errs = new_ctx(browser)
    pg.goto(base + 'board-schedule.html?v=' + VER, wait_until='domcontentloaded')
    pg.wait_for_timeout(2800)
    st = pg.evaluate(STATE_JS)
    pre = [w for w in st['weeks'] if w <= CUT]
    chk('새 시드 rev 3 — excelSeedRev 9 · 현재 주 12-21 · 10-05~12-21 전 주차 bf 0',
        st['sr'] == 9 and st['rev'] == 3 and st['cur'] == CUT and len(pre) == 12 and all(st['weeks'][w]['bf'] == 0 for w in pre),
        {w: st['weeks'].get(w) for w in pre})
    chk('12-21 은 엑셀 실데이터 118건만 (n 118 · ex 118) · 전 주차 엑셀 건수 그대로',
        st['weeks'][CUT]['n'] == 118 and st['weeks'][CUT]['ex'] == 118 and st['weeks'][CUT]['bf'] == 0
        and st['weeks']['2026-10-05']['ex'] == 112 and st['weeks']['2026-12-14']['ex'] == 126, st['weeks'][CUT])
    legend1 = (pg.text_content('.xl-legend') or '')
    chk('게시현황 1주 — 12.21(월) ~ 12.27(일) · 1주간 (109개소)', ('12.21(월) ~ 12.27(일)' in legend1) and ('1주간' in legend1) and ('109개소' in legend1), legend1[:120])
    pg.click('[data-bsfoldtoggle="normal"]')
    pg.wait_for_timeout(600)
    cnts = pg.locator('.xl-tbl .xl-slot').evaluate_all("els => { const c = {}; els.forEach(e => { const k = (e.className||'').replace('xl-slot','').trim(); c[k]=(c[k]||0)+1; }); return c; }")
    chk('1주 표 — 공문 90칸 · 확정·게시 319칸 (118건 409매 − 공문 90) · 시연 접수 0', cnts.get('official') == 90 and cnts.get('confirmed') == 319, cnts)
    t1 = pg.text_content('#bsScheduleRoot') or ''
    chk('1주 표 — 엑셀 12월 4주차 문구·업체 게시중 표시 (2026-2027겨울테마파크홍보 · 광고랜드)',
        ('2026-2027겨울테마파크홍보' in t1) and ('광고랜드' in t1) and ('게시중' in t1), '')
    shot(pg, 'r164_local_board_schedule_1w.png')
    pg.click('[data-bsmode="4w"]')
    pg.wait_for_timeout(900)
    legend4 = (pg.text_content('.xl-legend') or '')
    chk('게시현황 4주 — 12.07(월) ~ 01.03(일) · 4주간', ('12.07(월) ~ 01.03(일)' in legend4) and ('4주간' in legend4), legend4[:120])
    chk('board-schedule 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()

    # ② status — 현재 게시 중 12.21 ~ 12.27 · 118건
    ctx, pg, errs = new_ctx(browser)
    pg.goto(base + 'status.html?v=' + VER, wait_until='domcontentloaded')
    pg.wait_for_timeout(2400)
    stx = pg.inner_text('main')
    chk('status — 현재 게시 중 12.21 ~ 12.27 · 118건',
        ('현재 게시 중' in stx) and ('12.21 ~ 12.27' in stx) and ('118건' in stx), stx[:200])
    chk('status 콘솔 오류 0', len(errs) == 0, errs[:4])
    shot(pg, 'r164_local_status.png')
    ctx.close()

    # ③ rev 2 상태 주입 → rev 3 정리 (bf 제거 · 보존 확인)
    ctx, pg, errs = new_ctx(browser)
    pg.goto(base + 'board-schedule.html?v=' + VER, wait_until='domcontentloaded')
    pg.wait_for_timeout(2600)
    made = pg.evaluate("""() => {
      const s = window.SEOSAN_VERIFY.state();
      s.drawBackfillRev = 2;
      s.members[0].pw = 'Tmp9x2'; s.members[0].email = 'keep-me@example.com'; s.members[0].mustChangePw = true;
      const baseApp = { company:'시연업체', owner:'', phone:'', appType:'direct', qty:2, awardedQty:0,
        placements:['P01'], priority1:['P01'], priority2:[], priority3:[], priority1Slots:[], priority2Slots:[], priority3Slots:[],
        p1:'P01', p2:'', p3:'', eco:false, text:'시연 문구', days:7, bf:1, assignedPlaces:[] };
      s.apps.push(Object.assign({}, baseApp, { id:'2026-W50-901', round:'2026-W50', waitId:'W-2026-W50-90', start:'2026-12-21', week:'2026-12-21', status:'게시중', assignedQty:2, assignedTo:'P01', drawId:'D-2026-W50-14' }));
      s.apps.push(Object.assign({}, baseApp, { id:'2026-W50-902', round:'2026-W50', waitId:'W-2026-W50-91', start:'2026-12-21', week:'2026-12-21', status:'낙첨' }));
      s.apps.push(Object.assign({}, baseApp, { id:'2026-W46-901', round:'2026-W46', waitId:'W-2026-W46-90', start:'2026-11-16', week:'2026-11-16', status:'낙첨' }));
      s.apps.push(Object.assign({}, baseApp, { id:'W-2026-W51-98', round:'2026-W51', waitId:'W-2026-W51-98', start:'2026-12-28', week:'2026-12-28', status:'시안심사중' }));
      const curX = s.apps.filter(a => a.start === '2026-12-21' && a.excelNo).length;
      const nextBf = s.apps.filter(a => a.start === '2026-12-28' && a.bf).length;
      s.draws = (s.draws || []).filter(d => !d.locked && !d.poolSeal);
      s.draws.push({ id:'D-2026-W50-14', round:'2026-W50', src:'excel-backfill', poolIds:['W-2026-W50-90','W-2026-W50-91','2026-W46-901'], pool:3, awarded:1, seats:2, losers:2, result:{}, seedHex:'DEADBEEF' });
      s.draws.push({ id:'D-2026-W51-9999', round:'2026-W51', locked:true, poolSeal:'SEAL', poolIds:['W-2026-W51-98'], pool:1, awarded:1, seats:2, result:{'W-2026-W51-98':'P01'}, seedHex:'AA11BB22' });
      const a50 = (s.drawArchive || []).find(d => d.round === '2026-W50');
      if (a50) { a50.pool = 999; a50.won = 1; a50.lose = 99; a50.seed = 'DEADBEEF'; a50.seats = 1; }
      window.__before = { curX, nextBf, nApps: s.apps.length, roundStart: s.roundStart };
      localStorage.setItem('seosan-banner-lottery-v6', JSON.stringify(s));
      return window.__before;
    }""")
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_timeout(3000)
    st2 = pg.evaluate(STATE_JS)
    chk('rev 2 → rev 3 정리 — drawBackfillRev 3', st2['rev'] == 3, st2['rev'])
    chk('주입한 12-21·11-16 시연 bf 접수 제거 (bf 0) · 12-28 시연 접수는 보존',
        all(st2['weeks'][w]['bf'] == 0 for w in st2['weeks'] if w <= CUT) and st2['weeks'].get(NEXT, {}).get('bf', 0) >= made['nextBf'],
        (st2['weeks'].get(CUT), st2['weeks'].get('2026-11-16'), st2['weeks'].get(NEXT)))
    chk('12-21 엑셀 실데이터 118건 그대로 (주입 전과 같은 수)', st2['weeks'][CUT]['ex'] == 118 and st2['weeks'][CUT]['n'] == 118, st2['weeks'][CUT])
    dids = [d['id'] for d in st2['draws']]
    chk('src excel-backfill(D-2026-W50-14) 추첨 제거 · 잠금 자동 추첨(D-2026-W51-9999) 보존',
        ('D-2026-W50-14' not in dids) and ('D-2026-W51-9999' in dids)
        and not any(d['src'] in ('excel', 'excel-backfill') for d in st2['draws']), st2['draws'])
    a50 = [a for a in st2['archive'] if a['r'] == '2026-W50'][0]
    chk('drawArchive W50 실데이터 복원 (pool 118 · won 118 · lose 0 · seats 409 · 시드 없음)',
        a50['pool'] == 118 and a50['won'] == 118 and a50['lose'] == 0 and a50['seats'] == 409 and a50['seed'] == '', a50)
    kept = pg.evaluate("""() => { const s = window.SEOSAN_VERIFY.state(); const m = s.members[0];
        return { pw:m.pw, email:m.email, must:!!m.mustChangePw, rs:s.roundStart, photos:(s.photos||[]).length, notices:(s.notices||[]).length,
          curEx: s.apps.filter(a => a.start==='2026-12-21' && a.excelNo).length, curBf: s.apps.filter(a => a.start==='2026-12-21' && a.bf).length }; }""")
    chk('회원 비밀번호·이메일·임시비밀번호 · roundStart · 게첨사진 · 공지사항 보존',
        kept['pw'] == 'Tmp9x2' and kept['email'] == 'keep-me@example.com' and kept['must'] and kept['rs'] == made['roundStart']
        and kept['photos'] == 104 and kept['notices'] == 3 and kept['curEx'] == 118 and kept['curBf'] == 0, kept)
    chk('rev 2 → rev 3 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()


def main():
    static_checks()
    v0 = None
    try:
        v0 = rest_version()
    except Exception as e:
        chk('REST /lottery_state?select=id,version → HTTP 200', False, e)
    else:
        chk('REST /lottery_state?select=id,version → HTTP 200', v0 is not None, v0)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior_checks(browser, base)
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass
    if v0 is not None:
        try:
            chk('읽기 전용 회귀 — 우리 로드로 서버 version 변경 없음', rest_version() == v0)
        except Exception as e:
            chk('읽기 전용 회귀 — 우리 로드로 서버 version 변경 없음', False, e)
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r164 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
