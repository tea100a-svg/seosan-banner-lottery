# -*- coding: utf-8 -*-
"""r163 검증 — 12/17 게시현황 작업반영본 엑셀 홈페이지 반영 (2026-12-23).

    python3 seosan-banner-lottery/multipage/verify_r163.py

[정적]
 1) 캐시 버스터 전 페이지(33개) 20261223r163 · 구버전(20261222r162) 잔존 0
 2) app.js — EXCEL_SEED_REV = 9 · 부팅 리로딩 표시 BOOT_EXCEL_RELOADED · 공용 서버 올리기
 3) app.js — 엑셀 재적재에도 회원 계정(비밀번호·이메일·임시 비밀번호)과 로그인 세션 보존
 4) data-excel-seed.js — 앱 1536건 · 회원 79곳 · 기간 2026-10-05 ~ 2027-02-01 · 총 5,783매
 5) 주차별 — 12월 4주차(12-21) 118건 409매 · 12월 5주차(12-28) 64건 248매 · 1월 1주차(01-04) 4건 18매 · 1월 4주차·2월 1주차
 6) 현재 게시 주(12-21) 상태 게시중 · 미래 주 입고대기 · 지난 주 게시종료
 7) 접수대장 번호 수식 빈칸(3180~3246) 이어 번호 매김 반영
 8) 접수대장 끝 테스트·무효 행(4844 버리는거 · 5000 #N/A · 5001 임종규) 제외
 9) 공문여부 열(작업반영본에서 19열로 이동) 정상 인식 — 공문 313건 · 12월 4주차 공문 20건 90매
10) 공개 시드 개인정보 마스킹 — 전화·팩스·사업자번호 가운데 0 · 생년월일 ******
11) qty == assignedPlaces 길이 (건마다 배정 면수 일치)
[동작 — Chromium, 공용 서버 동기화 OFF(localStorage 격리)]
12) board-schedule 1주 — 12.21~12.27 · 공문 90칸 · 엑셀 문구(2026-2027겨울테마파크홍보·광고랜드) 게시중 표시
13) board-schedule 4주 — 12.07~01.03 · 12.21~12.27 현재 주(●) 행 · 엑셀 12-21 데이터 표시
14) index — 오늘 2026년 12월 23일(수) 기준 · 회차 안내·접수 중 회차 표시 · 콘솔 오류 0
15) status — 현재 게시 중 12.21 ~ 12.27 표시
16) rev 8 저장 상태로 부팅 → rev 9 리로딩 · 회원 비밀번호/이메일/임시 비밀번호 · 세션 보존
17) 콘솔 오류 0 · 실서버 공용 DB 읽기 전용 회귀 (version 변경 없음)
"""
import glob
import functools
import http.server
import json
import os
import re
import shutil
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

VER = '20261223r163'
OLD = '20261222r162'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
STORE = 'seosan-banner-lottery-v6'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r163')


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
    chk('EXCEL_SEED_REV = 9', 'var EXCEL_SEED_REV = 9;' in app)
    chk('부팅 리로딩 표시 BOOT_EXCEL_RELOADED + 공용 서버 업로드',
        ('var BOOT_EXCEL_RELOADED = false;' in app) and ('BOOT_EXCEL_RELOADED = true;' in app)
        and bool(re.search(r"if \(BOOT_EXCEL_RELOADED\) \{\s*\n\s*BOOT_EXCEL_RELOADED = false;\s*\n\s*SYNC\.lastJson = '';\s*\n\s*sbQueueSave\(\);", app)))
    m = re.search(r"if \(\(Number\(db\.seedVersion \|\| 14\) < 15 \|\| Number\(db\.excelSeedRev \|\| 0\) < EXCEL_SEED_REV\) && excelSeedReady\(\)\) \{([\s\S]{0,4000}?)\n    \}", app)
    body = m.group(1) if m else ''
    chk('엑셀 재적재 시 회원 계정 보존 — 업체명/id 로 pw·이메일·임시비밀번호 이어 받기',
        ('keepAcctCo[m.company]' in body) and ('keepAcctId[m.id]' in body) and ('if (acct.pw) m.pw = acct.pw;' in body)
        and ('if (acct.email) m.email = acct.email;' in body) and ('m.mustChangePw = true' in body),
        body[:300])
    chk('엑셀 재적재 시 이 기기 로그인 세션 보존',
        ('var keepSession = db.session || null;' in body) and ('db.session = (keepSession && memberById(keepSession)) ? keepSession : null;' in body))
    chk('재적재 후 회차 기준(db.roundStart) 맞춤', 'db.roundStart = ROUND.postStart;' in body)
    chk('공용 서버 저장 타임아웃 120초 — 약 2MB state PATCH·초기 POST',
        app.count('120000') >= 2 and ('}, 120000).then(function (r) {' in app))
    m2 = re.search(r"function sbApplyRemote\(row\) \{([\s\S]{0,2600}?)\n  \}\n  function sbSafeRerender", app)
    b2 = m2.group(1) if m2 else ''
    chk('원격 state 가 예전 엑셀 개정이면 sbApplyRemote 에서도 리로딩·업로드 (로컬 모드 부팅 대비)',
        ('ensureDemoData();' in b2) and ('Number(db.excelSeedRev || 0) < EXCEL_SEED_REV' in b2) and ('sbQueueSave();' in b2))

    d, raw = load_seed()
    apps = d['apps']
    mem = d['members']
    chk('시드 — 회원 79곳 · 앱 1536건 · 기간 2026-10-05 ~ 2027-02-01',
        len(mem) == 79 and len(apps) == 1536 and d['range'] == {'from': '2026-10-05', 'to': '2027-02-01'},
        (len(mem), len(apps), d['range']))
    chk('시드 — 회원 구성 협회회원 37 · 대행사 21 · 일반광고주 21',
        (d['memberStats']['assoc'], d['memberStats']['agency'], d['memberStats']['general']) == (37, 21, 21), d['memberStats'])
    chk('시드 헤더 — 2026-12-23 r163 · 원본 작업반영본 · 마스킹 안내',
        ('2026-12-23 r163' in raw[:400]) and ('2026-현수막게시현황_261217_작업반영본.xlsx' in raw[:400]) and ('개인정보 마스킹' in raw[:600]))
    chk('시드 — 총 5,783매', sum(a['qty'] for a in apps) == 5783, sum(a['qty'] for a in apps))

    wk = {}
    for a in apps:
        e = wk.setdefault(a['week'], [0, 0])
        e[0] += 1
        e[1] += a['qty']
    expect = {'2026-10-05': (112, 514), '2026-11-30': (117, 377), '2026-12-07': (135, 396), '2026-12-14': (126, 434),
              '2026-12-21': (118, 409), '2026-12-28': (64, 248), '2027-01-04': (4, 18),
              '2027-01-11': (0, 0), '2027-01-18': (0, 0), '2027-01-25': (3, 110), '2027-02-01': (3, 64)}
    ok = all(tuple(wk.get(w, [0, 0])) == tuple(v) for w, v in expect.items())
    chk('주차별 배정 — 12-21 118건 409매 · 12-28 64건 248매 · 01-04 4건 18매 · 01-25 3건 110매 · 02-01 3건 64매',
        ok, {w: wk.get(w) for w in expect})
    cur = [a for a in apps if a['week'] == '2026-12-21']
    fut = [a for a in apps if a['week'] > '2026-12-27']
    past = [a for a in apps if a['week'] < '2026-12-21']
    chk('현재 게시 주(2026-12-21) 전부 게시중 · 이후 주 입고대기 · 지난 주 게시종료',
        all(a['status'] == '게시중' for a in cur) and all(a['status'] == '입고대기' for a in fut)
        and all(a['status'] == '게시종료' for a in past),
        (len(cur), len(fut), len(past)))

    nums = [str(a.get('excelNo') or '') for a in apps]
    newno = [n for n in nums if n.isdigit() and 3180 <= int(n) <= 3246]
    chk('접수대장 수식 빈칸 번호(3180~3246) 이어 매김 반영', len(set(newno)) >= 60, (len(newno), len(set(newno))))
    chk('접수대장 끝 무효 행(4844 버리는거 · 5000 #N/A · 5001 임종규) 제외',
        not any(n in ('4844', '5000', '5001', '4040') for n in nums)
        and not any(str(a.get('company') or '') in ('버리는거', '광고협회') or str(a.get('text') or '').strip() == '키움' for a in apps))
    chk('빈 업체 없음 · 모든 앱에 접수번호(excelNo) 있음',
        all(str(a.get('company') or '').strip() for a in apps) and all(str(a.get('excelNo') or '').strip() for a in apps))

    off = [a for a in apps if a.get('official')]
    offcur = [a for a in cur if a.get('official')]
    chk('공문여부 열(작업반영본 19열) 정상 — 공문 313건 · 12월 4주차 공문 20건 90매',
        len(off) == 313 and len(offcur) == 20 and sum(a['qty'] for a in offcur) == 90
        and all(a['appType'] == 'agency' for a in off),
        (len(off), len(offcur), sum(a['qty'] for a in offcur)))
    chk('시청접수일자(cityDate) 정상 인식', sum(1 for a in apps if a.get('cityDate')) >= 1400,
        sum(1 for a in apps if a.get('cityDate')))

    # 마스킹 — 전화·팩스·사업자번호 가운데 0, 생년월일 ****** (형식이 이상한 원본 값 4건은 예외)
    badm = []
    for m2 in mem:
        for k in ('phone', 'tel', 'fax'):
            v = m2.get(k) or ''
            for mm in re.finditer(r'0\d{1,3}-(\d{2,4})-\d{4}', v):
                if mm.group(1) != '0' * len(mm.group(1)):
                    badm.append((m2['company'], k, v))
        b = m2.get('biz') or ''
        if re.match(r'^\d{3}-\d{2}-\d{5}$', b) and not re.match(r'^\d{3}-00-\d{5}$', b):
            badm.append((m2['company'], 'biz', b))
        if m2.get('birth') and m2['birth'] != '******':
            badm.append((m2['company'], 'birth', m2['birth']))
    chk('개인정보 마스킹 — 회원 전화·팩스·사업자번호 가운데 0 · 생년월일 ******', not badm, badm[:5])
    chk('마스킹 — 앱 레코드에 전화·사업자번호 값 없음',
        not any(a.get('phone') or a.get('advertiserPhone') or a.get('advertiserBiz') for a in apps))

    mism = [a['id'] for a in apps if a['qty'] != len(a.get('assignedPlaces') or [])]
    chk('건마다 qty == 배정 면수 (assignedPlaces 길이)', not mism, mism[:5])
    pids = set()
    for a in apps:
        for x in a.get('assignedPlaces') or []:
            pids.add(x['pid'])
    chk('배정 게시대 — 일반 P01~P81 · 저단 L01~L32 범위 안', all(re.match(r'^(P\d\d|L\d\d)$', p) for p in pids), sorted(pids)[:5])
    chk('접수대장 수식 빈칸 때문에 빠진 번호 없음 — 12월 4주차 공문에 시의회 홍보(3091) 포함',
        any(a.get('excelNo') == '3091' and a['week'] == '2026-12-21' for a in apps))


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


def behavior_checks(browser, base):
    # ① board-schedule — 1주 / 4주
    ctx, pg, errs = new_ctx(browser)
    pg.goto(base + 'board-schedule.html?v=' + VER, wait_until='domcontentloaded')
    pg.wait_for_timeout(2800)
    st = pg.evaluate("() => { const s = window.SEOSAN_VERIFY.state(); const c = {}; s.apps.filter(a => a.start === '2026-12-21').forEach(a => c[a.status] = (c[a.status]||0)+1); const ex = s.apps.filter(a => a.start === '2026-12-21' && a.excelNo); return {excelSeedRev: s.excelSeedRev, apps: s.apps.length, cur: window.SEOSAN_VERIFY.round().CUR.start, st: c, exN: ex.length, exSeats: ex.reduce((n,a) => n + a.qty, 0)}; }")
    chk('로컬 시드 rev 9 적재 — excelSeedRev 9 · 앱 1791건(엑셀 1536 + 백필 시연) · 현재 주 12-21',
        st['excelSeedRev'] == 9 and st['apps'] == 1791 and st['cur'] == '2026-12-21', st)
    chk('12월 4주차 엑셀 배정 — 118건 409매', st['exN'] == 118 and st['exSeats'] == 409, (st['exN'], st['exSeats']))
    legend1 = (pg.text_content('.xl-legend') or '')
    chk('게시현황 1주 — 12.21(월) ~ 12.27(일) · 1주간 (109개소)', ('12.21(월) ~ 12.27(일)' in legend1) and ('1주간' in legend1) and ('109개소' in legend1), legend1[:120])
    chk('기본 날짜칸이 현재 게시 주(2026-12-21)', pg.input_value('#bsDatePick') == '2026-12-21', pg.input_value('#bsDatePick'))
    pg.click('[data-bsfoldtoggle="normal"]')
    pg.wait_for_timeout(600)
    cnts = pg.locator('.xl-tbl .xl-slot').evaluate_all("els => { const c = {}; els.forEach(e => { const k = (e.className||'').replace('xl-slot','').trim(); c[k]=(c[k]||0)+1; }); return c; }")
    chk('1주 표 — 공문·협회 90칸(12월 4주차 공문 90매) · 확정·게시 431칸',
        cnts.get('official') == 90 and cnts.get('confirmed') == 431, cnts)
    t1 = pg.text_content('#bsScheduleRoot') or ''
    chk('1주 표 — 엑셀 12월 4주차 문구·업체가 게시중으로 표시 (2026-2027겨울테마파크홍보 · 광고랜드)',
        ('2026-2027겨울테마파크홍보' in t1) and ('광고랜드' in t1) and ('게시중' in t1) and ('서산시의회홍보의정단체상수상' in t1),
        [k for k in ('2026-2027겨울테마파크홍보', '광고랜드', '게시중', '서산시의회홍보의정단체상수상') if k not in t1])
    chk('1주 표 — 공문 배정 칸(정치행정 의료원 제외 저단 포함) 표시', pg.locator('.xl-tbl .xl-slot.official[title*="의회홍보"]').count() >= 1,
        pg.locator('.xl-tbl .xl-slot.official').count())
    shot(pg, 'r163_local_board_schedule_1w.png')

    pg.click('[data-bsmode="4w"]')
    pg.wait_for_timeout(900)
    legend4 = (pg.text_content('.xl-legend') or '')
    chk('게시현황 4주 — 12.07(월) ~ 01.03(일) · 4주간', ('12.07(월) ~ 01.03(일)' in legend4) and ('4주간' in legend4), legend4[:120])
    cur_rows = pg.locator('.xl-4w-tbl tr.is-cur').count()
    t4 = pg.text_content('#bsScheduleRoot') or ''
    chk('4주 표 — 12.21 ~ 12.27 현재 주(●) 행 존재 · 엑셀 12-21 문구·게시중 표시',
        cur_rows >= 50 and ('12.21 ~ 12.27' in t4) and ('2026-2027겨울테마파크홍보' in t4) and ('게시중' in t4), cur_rows)
    chk('board-schedule 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()

    # ② index.html
    ctx, pg, errs = new_ctx(browser)
    pg.goto(base + 'index.html?v=' + VER, wait_until='domcontentloaded')
    pg.wait_for_timeout(2400)
    today_txt = pg.text_content('#hxToday') or ''
    hero = pg.inner_text('.hx-hero')
    chk('index — 오늘 2026년 12월 23일 (수) 기준', '오늘 2026년 12월 23일 (수) 기준' in today_txt, today_txt)
    chk('index — 이번 주 게시 끝나고 다음 주(12.28~01.03 게첨) 추첨 대기 안내 · 지금 접수 중 1월 1주차',
        ('12.28(월) ~ 01.03(일)' in hero) and ('지금 접수 중' in hero) and ('1월 1주차' in hero) and ('01.04~01.10' in hero), hero[:200])
    chk('index — 게시현황(1·4주) 탭 링크 그대로', pg.locator('a[href^="board-schedule.html"]').count() >= 1)
    chk('index 콘솔 오류 0', len(errs) == 0, errs[:4])
    shot(pg, 'r163_local_index.png')
    ctx.close()

    # ③ status.html
    ctx, pg, errs = new_ctx(browser)
    pg.goto(base + 'status.html?v=' + VER, wait_until='domcontentloaded')
    pg.wait_for_timeout(2200)
    stx = pg.inner_text('main')
    chk('status — 현재 게시 중 12.21 ~ 12.27 표시', ('현재 게시 중' in stx) and ('12.21 ~ 12.27' in stx), stx[:120])
    chk('status 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()

    # ④ rev 8 저장 상태 → rev 9 리로딩 · 계정/세션 보존
    ctx, pg, errs = new_ctx(browser)
    pg.goto(base + 'board-schedule.html?v=' + VER, wait_until='domcontentloaded')
    pg.wait_for_timeout(2500)
    pg.evaluate("""() => {
        const s = window.SEOSAN_VERIFY.state();
        const m = s.members.filter(x => x.id === 'M-3005')[0];
        m.pw = 'Tmp9x2'; m.mustChangePw = true; m.tempPwAt = '2026-12-22 10:11'; m.tempPwBy = '협회직원 한은지';
        m.pwResetCnt = 1; m.email = 'test-member@example.com';
        s.excelSeedRev = 8;                       /* 예전 개정 상태로 되돌려 둔다 */
        s.apps = s.apps.filter(a => a.excelNo);   /* 예전에는 백필 시연분이 없었던 것처럼 */
        localStorage.setItem('seosan-banner-lottery-v6', JSON.stringify(s));
        localStorage.setItem('seosan-banner-session', 'M-3005');
    }""")
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_timeout(3000)
    st2 = pg.evaluate("() => { const s = window.SEOSAN_VERIFY.state(); const m = s.members.filter(x => x.id === 'M-3005')[0]; return {rev: s.excelSeedRev, apps: s.apps.length, session: s.session, pw: m.pw, must: !!m.mustChangePw, email: m.email, tempAt: m.tempPwAt, rounds: s.roundStart}; }")
    chk('rev 8 저장 상태로 열면 rev 9 로 다시 적재 (앱 1791건 · 엑셀 1536건 기준)',
        st2['rev'] == 9 and st2['apps'] == 1791, st2)
    chk('리로딩 뒤에도 회원 비밀번호·임시 비밀번호 상태·이메일 보존 (M-3005 광고랜드)',
        st2['pw'] == 'Tmp9x2' and st2['must'] and st2['email'] == 'test-member@example.com' and st2['tempAt'] == '2026-12-22 10:11', st2)
    chk('리로딩 뒤에도 이 기기 로그인 세션 보존', st2['session'] == 'M-3005', st2['session'])
    # 리로딩 뒤 자동 추첨(12월 5주차)이 바로 돌면 2027-01-04 로 넘어간다 — 둘 다 정상
    chk('리로딩 뒤 회차 기준(roundStart) 2026-12-28 이상 (자동 추첨 시 2027-01-04)', st2['rounds'] in ('2026-12-28', '2027-01-04'), st2['rounds'])
    chk('리로딩 콘솔 오류 0', len(errs) == 0, errs[:4])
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
    print('\n=== r163 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
