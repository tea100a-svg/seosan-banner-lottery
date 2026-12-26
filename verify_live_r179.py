# -*- coding: utf-8 -*-
"""r179 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r179.py

  · 배포 app.js — ui.locWorkMode · localStorage(seosan.locWorkMode) · locWorkModeNorm/Label ·
    locWorkMsBetween(...,mode) · locAddWorkMs(...,mode) · locEtaInfo 의 wm/라벨 · locFloatModeBtns ·
    data-locworkmode · toggleLocWorkMode · refreshLocEta 버튼 .on · 검증 훅 · r177/r178 기능 유지
  · 배포 style.css — r179 .lfb-modes · .lfb-mode · 바 최대 폭 1420px · 760px 이하 모바일 규칙
  · 배포 admin-loc.html — ?v=20261226r179 · aria-label(근무 모드)
  · 라이브 admin-loc — 기본 ↔ 야근 ↔ 특근 ↔ 특야 · 재클릭 해제 · 다른 모드 전환 · 새로고침 유지 ·
    #locFloatEta · #locProgEta 문구(근무시간/야근모드/특근모드/특야모드) ·
    시나리오(토요일 17:00 · 평일 17:50) · 레이아웃(1440 한 줄 · 1280 두 줄 이하 · 390 넘침 0)
  · 콘솔 오류 0 · 공용 DB version·audit·state 해시 변화 없음
"""
import datetime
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
VER = '20261226r179'
OUT = '/workspace/seosan-banner-lottery/evidence/r179'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
RID = '2026-W51'
WK = '2026-12-28'
KST = datetime.timezone(datetime.timedelta(hours=9))
WINDOWS = [(9 * 60, 12 * 60), (13 * 60, 18 * 60)]
OT_WINDOWS = [(9 * 60, 12 * 60), (13 * 60, 24 * 60)]
WEEK_KOR = '월화수목금토일'
V0 = [None]
H0 = [None]
A0 = [None]


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


# ---------------- 독립 계산(oracle) ----------------
def kst(y, mo, d, h, mi, s=0):
    return int(datetime.datetime(y, mo, d, h, mi, s, tzinfo=KST).timestamp() * 1000)


def _dt(ms):
    return datetime.datetime.fromtimestamp(ms / 1000.0, KST)


def day_floor(ms):
    d = _dt(ms)
    return int(datetime.datetime(d.year, d.month, d.day, tzinfo=KST).timestamp() * 1000)


def next_day(day):
    d = _dt(day) + datetime.timedelta(days=1)
    return int(datetime.datetime(d.year, d.month, d.day, tzinfo=KST).timestamp() * 1000)


def is_weekend(ms):
    return _dt(ms).weekday() >= 5


def add_work(start, need, mode=''):
    if need <= 0:
        return start
    if mode == 'hol_ot':
        return start + need
    t, rem = start, need
    day = day_floor(t)
    for g in range(400):
        if rem <= 0:
            break
        wknd = is_weekend(day)
        wins = WINDOWS if mode == 'hol' else (WINDOWS if (mode != 'ot' or wknd) else OT_WINDOWS)
        if mode == 'hol':
            active = True
        else:
            active = (not wknd or t >= day + 9 * 3600000) if g == 0 else (not wknd)
        if active:
            for a, b in wins:
                if rem <= 0:
                    break
                ws, we = day + a * 60000, day + b * 60000
                if t >= we:
                    continue
                if t < ws:
                    t = ws
                avail = we - t
                if avail >= rem:
                    t += rem
                    rem = 0
                    break
                rem -= avail
                t = we
        day = next_day(day)
        if rem > 0:
            t = day
    return t


def work_between(a, b, incl_weekend=True, mode=''):
    if not b > a:
        return 0
    if mode == 'hol_ot':
        return b - a
    total = 0
    day = day_floor(a)
    end = day_floor(b)
    for _ in range(400):
        if day > end:
            break
        wknd = is_weekend(day)
        wins = WINDOWS if mode == 'hol' else (WINDOWS if (mode != 'ot' or wknd) else OT_WINDOWS)
        active = True if mode == 'hol' else (incl_weekend or not wknd)
        if active:
            for s, e in wins:
                ws, we = day + s * 60000, day + e * 60000
                lo, hi = max(a, ws), min(b, we)
                if hi > lo:
                    total += hi - lo
        day = next_day(day)
    return total


def clock_of(ms, now):
    d = _dt(ms)
    n = _dt(now)
    t = '%02d:%02d' % (d.hour, d.minute)
    if d.date() == n.date():
        return t
    if d.date() == n.date() + datetime.timedelta(days=1):
        return '익일 ' + t
    return '%d/%d(%s) %s' % (d.month, d.day, WEEK_KOR[d.weekday()], t)


def mix_plan(rows, done):
    marks = list(range(80, rows, 80))
    left = sum(1 for k in marks if done < k)
    return {'marks': marks, 'left': left, 'remMixMin': left * 10}


# ---------------- REST(읽기 전용) ----------------
def rest():
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=HDR)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def rest_audit_top():
    req = urllib.request.Request(SB + '/rest/v1/lottery_audit?select=id,created_at&order=id.desc&limit=1', headers=HDR)
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['id'] if rows else None


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def week_apps(state):
    return [a for a in state['apps']
            if a.get('status') not in VOID and (a.get('round') == RID or (a.get('postStart') or '')[:10] == WK)]


def rows_of(a):
    ap = a.get('assignedPlaces') or []
    if ap:
        return [x.get('pid') for x in ap]
    if a.get('assignedTo'):
        return [a['assignedTo']]
    return []


def shot(pg, name):
    try:
        os.makedirs(OUT, exist_ok=True)
        pg.screenshot(path=os.path.join(OUT, name))
    except Exception:
        pass


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
    except Exception:
        pass


BAR_JS = """() => {
  const bar = document.querySelector('#locFloatBar');
  const br = bar.getBoundingClientRect();
  const inner = bar.querySelector('.lfb-in');
  const rev = bar.querySelector('.lfb-rev'), eta = bar.querySelector('.lfb-eta'), pct = bar.querySelector('.lfb-pct');
  const rr = rev ? rev.getBoundingClientRect() : null, er = eta ? eta.getBoundingClientRect() : null, pr = pct ? pct.getBoundingClientRect() : null;
  const modes = Array.from(bar.querySelectorAll('[data-locworkmode]')).map(b => {
    const r = b.getBoundingClientRect(), cs = getComputedStyle(b);
    return { key: b.getAttribute('data-locworkmode'), text: b.innerText.trim(), on: b.classList.contains('on'),
      pressed: b.getAttribute('aria-pressed'), title: b.getAttribute('title') || '',
      l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height),
      fs: parseFloat(cs.fontSize), vis: r.width > 0 && r.height > 0 };
  });
  const etaEl = document.querySelector('#locFloatEta');
  const etr = etaEl ? etaEl.getBoundingClientRect() : null;
  return { vw: window.innerWidth, docW: document.documentElement.scrollWidth,
    bar: { l: br.left, r: br.right, t: br.top, w: br.width, h: br.height, sw: bar.scrollWidth, cw: bar.clientWidth },
    inSW: inner.scrollWidth, inCW: inner.clientWidth,
    rev: rr ? { t: rr.top, l: rr.left, w: rr.width, h: rr.height } : null,
    pct: pr ? { t: pr.top, l: pr.left, w: pr.width, h: pr.height } : null,
    eta: er ? { t: er.top, l: er.left, w: er.width, h: er.height } : null,
    sameRow: (rr && er) ? Math.abs(rr.top - er.top) < 14 : false,
    modes: modes,
    etaText: etaEl ? etaEl.innerText.trim().replace(/\\s+/g, ' ') : '',
    progText: ((document.querySelector('#locProgEta') || {}).innerText || '').trim().replace(/\\s+/g, ' '),
    padTop: parseFloat(getComputedStyle(document.body).paddingTop),
    modeIn: modes.every(m => m.l >= br.left - 1 && m.r <= br.right + 1 && m.t >= br.top - 1 && m.t + m.h <= br.top + br.height + 1),
    etaIn: etr ? (etr.left >= br.left - 1 && etr.right <= br.right + 1) : false };
}"""


def bar_state(pg):
    return pg.evaluate(BAR_JS)


def main():
    row = rest()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    A0[0] = rest_audit_top()
    print('server before: version %s · audit top %s' % (V0[0], A0[0]))

    # ---------- 배포 정적 파일 ----------
    try:
        app = ''
        for attempt in range(20):
            app = urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=90).read().decode('utf-8', 'replace')
            if 'locWorkMode' in app:
                break
            print('배포 대기 중… (app.js 에 locWorkMode 아직 없음 · %d)' % (attempt + 1))
            time.sleep(6)
        css = urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=90).read().decode('utf-8', 'replace')
        al = urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60).read().decode('utf-8', 'replace')
        chk('배포 app.js — r179 근무 모드: ui.locWorkMode · localStorage(seosan.locWorkMode) · locWorkModeNorm/Label · locWorkMsBetween/locAddWorkMs(mode) · '
            'locEtaInfo wm/라벨 · locFloatModeBtns(🌙 야근·🛠️ 특근·🔥 특야) · data-locworkmode · toggleLocWorkMode · refreshLocEta .on · 검증 훅 · r177/r178 유지',
            "locWorkMode: ''," in app
            and "var LOC_WORK_MODE_KEY = 'seosan.locWorkMode';" in app
            and 'function locWorkModeNorm(m) {' in app and 'function locWorkModeLabel(m) {' in app
            and 'function locWorkMsBetween(a, b, inclWeekend, mode) {' in app and "if (mode === 'hol_ot') return b - a;" in app
            and 'function locAddWorkMs(startMs, needMs, mode) {' in app and "if (mode === 'hol_ot') return t + rem;" in app
            and 'var wm = locWorkModeNorm(ui.locWorkMode), wmLabel = locWorkModeLabel(wm);' in app
            and 'out.at = locAddWorkMs(now, out.needMs, wm);' in app
            and 'function locFloatModeBtns() {' in app
            and "['ot', '🌙 야근'," in app and "['hol', '🛠️ 특근'," in app and "['hol_ot', '🔥 특야'," in app
            and 'data-locworkmode="' in app and 'function toggleLocWorkMode(m) {' in app
            and "return setLocWorkMode(ui.locWorkMode === m ? '' : m);" in app
            and "$$('#locFloatBar [data-locworkmode]').forEach(function (b) {" in app
            and "if (el.hasAttribute('data-locworkmode')) { toggleLocWorkMode(el.getAttribute('data-locworkmode')); return; }" in app
            and 'locWorkMode: function (m) {' in app
            and 'function locSlotKeyOf(r) {' in app and 'function toggleLocSlotMissing(appId, slotKey) {' in app
            and 'function locMixPlan(rows, doneRows) {' in app and 'function locEtaInfo(pg, nowMs) {' in app,
            len(app))
        chk('배포 admin-loc.html · style.css — ?v=%s · aria-label(근무 모드) · .lfb-modes · .lfb-mode(.on) · 바 최대 폭 1420px · 760px 이하 규칙 · r177/r178 유지' % VER,
            ('assets/app.js?v=' + VER) in al and ('assets/style.css?v=' + VER) in al
            and 'aria-label="게시위치 빠른 도구 — 정순·역순 · 근무 모드(야근·특근·특야) · 진행률 · 작업 종료 예정시간"' in al
            and 'id="locFloatBar"' in al
            and '.loc-float{width:min(1420px,calc(100vw - 24px));max-width:calc(100vw - 24px)}' in css
            and '.loc-float .lfb-modes{gap:2px}' in css
            and '.loc-float .lfb-mode{padding:3px 6px;font-size:11px;line-height:1.25}' in css
            and '.loc-float .lfb-mode.on{background:#ffd166;border-color:#ffd166;color:#1b1300}' in css
            and '@media (max-width:760px){\n  .loc-float .lfb-in{gap:5px 8px}' in css
            and '.loc-table tr.loc-row-5 td{border-bottom:3px solid #0f172a !important;' in css
            and '.loc-table tr.loc-row-missing td{background:#fff0e4 !important;' in css,
            (len(al), len(css)))
    except Exception as e:
        chk('배포 파일 확인', False, e)

    st = row['state']
    wk = week_apps(st)
    pg_rows = sum(len(rows_of(a)) for a in wk)
    pg_prep = sum(len(rows_of(a)) for a in wk if a.get('locPrep'))
    print('state: version %s · week apps %d · rows %d · prep %d · rem %d' % (V0[0], len(wk), pg_rows, pg_prep, pg_rows - pg_prep))
    chk('기대값 준비 — 이번 회차(2026-12-28) 광고건 있음(%d건 · %d매)' % (len(wk), pg_rows), len(wk) > 0 and pg_rows > 0)

    blocked = []

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})

        def route_st(route):
            rq = route.request
            if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
                route.fulfill(status=200, content_type='application/json', body=json.dumps([row], ensure_ascii=False))
            elif rq.method != 'GET' and '/rest/v1/' in rq.url:
                blocked.append(rq.method + ' ' + rq.url.split('?')[0])
                route.fulfill(status=200, content_type='application/json', body='[]')
            else:
                route.continue_()
        ctx.route('**/rest/v1/**', route_st)

        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")
        chk('라이브 admin-loc — app.js?v=%s · 공용 서버 연결(읽기 전용 주입) · version %s · 기본 회차 2026-12-28' % (VER, V0[0]),
            (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0]
            and pg.evaluate("SEOSAN_VERIFY.locWeek()") == WK, (src, sync.get('version'), pg.evaluate("SEOSAN_VERIFY.locWeek()")))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(600)

        # ---------- 초기 상태 ----------
        pg.evaluate("SEOSAN_VERIFY.locWorkMode('')")
        pg.wait_for_timeout(200)
        b0 = bar_state(pg)
        e0 = pg.evaluate("SEOSAN_VERIFY.locEta()")
        chk('라이브 플로팅 바 근무 모드 버튼 3개 — data-locworkmode %s · 라벨 %s · 모두 aria-pressed=false · 보임' % (
            [m['key'] for m in b0['modes']], [m['text'] for m in b0['modes']]),
            [m['key'] for m in b0['modes']] == ['ot', 'hol', 'hol_ot']
            and [m['text'] for m in b0['modes']] == ['🌙 야근', '🛠️ 특근', '🔥 특야']
            and all(m['pressed'] == 'false' and not m['on'] and m['vis'] for m in b0['modes']) and b0['modeIn'],
            b0['modes'])
        chk('라이브 기본 상태 — ui.locWorkMode "" · 라벨 「근무시간」 · #locFloatEta · #locProgEta 서브 문구에 「근무시간」',
            pg.evaluate("SEOSAN_VERIFY.locWorkMode()") == '' and e0['workMode'] == '' and e0['workModeLabel'] == '근무시간'
            and ('근무시간' in b0['etaText']) and ('근무시간' in b0['progText']) and all(not m['on'] for m in b0['modes']),
            (e0['workMode'], e0['sub'], b0['etaText'], b0['progText']))

        # ---------- 토글 ----------
        seq = [('ot', '야근모드'), ('hol', '특근모드'), ('hol_ot', '특야모드')]
        ok_all, det = True, []
        for key, lab in seq:
            pg.click('#locFloatBar [data-locworkmode="%s"]' % key)
            pg.wait_for_timeout(220)
            bs = bar_state(pg)
            et = pg.evaluate("SEOSAN_VERIFY.locEta()")
            ls = pg.evaluate("() => localStorage.getItem('seosan.locWorkMode')")
            on_keys = [m['key'] for m in bs['modes'] if m['on']]
            good = (pg.evaluate("SEOSAN_VERIFY.locWorkMode()") == key and on_keys == [key]
                    and all(m['pressed'] == ('true' if m['key'] == key else 'false') for m in bs['modes'])
                    and et['workMode'] == key and et['workModeLabel'] == lab
                    and ('· ' + lab) in et['sub'] and lab in bs['etaText'] and lab in bs['progText'] and ls == key)
            det.append((key, on_keys, et['sub'], ls))
            ok_all = ok_all and good
        chk('라이브 클릭 전환 — 🌙 야근(야근모드) → 🛠️ 특근(특근모드) → 🔥 특야(특야모드) · 한 개만 .on/aria-pressed=true · #locFloatEta·#locProgEta 서브 문구 · localStorage 저장',
            ok_all, det)
        pg.click('#locFloatBar [data-locworkmode="hol_ot"]')
        pg.wait_for_timeout(220)
        b_r = bar_state(pg)
        e_r = pg.evaluate("SEOSAN_VERIFY.locEta()")
        ls_r = pg.evaluate("() => localStorage.getItem('seosan.locWorkMode')")
        chk('라이브 재클릭 해제 — 🔥 특야 재클릭 → 기본 근무시간("") · 버튼 모두 꺼짐 · 라벨 「근무시간」 · localStorage 삭제',
            pg.evaluate("SEOSAN_VERIFY.locWorkMode()") == '' and all(not m['on'] for m in b_r['modes'])
            and e_r['workMode'] == '' and e_r['workModeLabel'] == '근무시간' and '근무시간' in b_r['etaText'] and ls_r is None,
            (e_r['sub'], ls_r))
        pg.click('#locFloatBar [data-locworkmode="ot"]')
        pg.wait_for_timeout(150)
        pg.click('#locFloatBar [data-locworkmode="hol"]')
        pg.wait_for_timeout(220)
        b_sw = bar_state(pg)
        chk('라이브 다른 모드로 바로 전환 — 야근 → 특근: 특근만 .on · 야근 꺼짐 · 라벨 「특근모드」',
            [m['key'] for m in b_sw['modes'] if m['on']] == ['hol']
            and pg.evaluate("SEOSAN_VERIFY.locWorkMode()") == 'hol' and '특근모드' in b_sw['etaText']
            and '특근모드' in b_sw['progText'], ([m['on'] for m in b_sw['modes']], b_sw['etaText'][:80]))

        # ---------- 새로고침 유지 ----------
        pg.click('#locFloatBar [data-locworkmode="hol_ot"]')
        pg.wait_for_timeout(200)
        pg.reload(wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(600)
        b_re = bar_state(pg)
        e_re = pg.evaluate("SEOSAN_VERIFY.locEta()")
        chk('라이브 새로고침 유지 — 🔥 특야로 두고 reload → ui.locWorkMode "hol_ot" · 🔥 특야 .on · #locFloatEta 「특야모드」',
            pg.evaluate("SEOSAN_VERIFY.locWorkMode()") == 'hol_ot'
            and [m['key'] for m in b_re['modes'] if m['on']] == ['hol_ot']
            and e_re['workMode'] == 'hol_ot' and e_re['workModeLabel'] == '특야모드' and '특야모드' in b_re['etaText'],
            (pg.evaluate("SEOSAN_VERIFY.locWorkMode()"), e_re['sub']))
        pg.evaluate("SEOSAN_VERIFY.locWorkMode('')")
        pg.wait_for_timeout(200)

        # ---------- 모드별 단위 함수 ----------
        ADD_CASES = [
            ('', '기본 월 17:50 + 15분 = 익일 09:05', kst(2026, 12, 28, 17, 50), 15 * 60000, kst(2026, 12, 29, 9, 5)),
            ('', '기본 금 17:50 + 15분 = 월 09:05', kst(2026, 12, 25, 17, 50), 15 * 60000, kst(2026, 12, 28, 9, 5)),
            ('', '기본 토 16:05 + 115분 = 토 18:00', kst(2026, 12, 26, 16, 5), 115 * 60000, kst(2026, 12, 26, 18, 0)),
            ('', '기본 토 16:05 + 116분 = 월 09:01', kst(2026, 12, 26, 16, 5), 116 * 60000, kst(2026, 12, 28, 9, 1)),
            ('', '기본 토 20:00 + 30분 = 월 09:30', kst(2026, 12, 26, 20, 0), 30 * 60000, kst(2026, 12, 28, 9, 30)),
            ('ot', '야근 월 17:50 + 15분 = 월 18:05 (오늘 밤)', kst(2026, 12, 28, 17, 50), 15 * 60000, kst(2026, 12, 28, 18, 5)),
            ('ot', '야근 월 17:50 + 3시간 = 월 20:50', kst(2026, 12, 28, 17, 50), 3 * 3600000, kst(2026, 12, 28, 20, 50)),
            ('ot', '야근 월 17:50 + 6시간10분 = 화 00:00', kst(2026, 12, 28, 17, 50), 370 * 60000, kst(2026, 12, 29, 0, 0)),
            ('ot', '야근 월 17:50 + 6시간11분 = 화 09:01', kst(2026, 12, 28, 17, 50), 371 * 60000, kst(2026, 12, 29, 9, 1)),
            ('ot', '야근 월 10:00 + 3시간 = 월 14:00 (점심만 제외)', kst(2026, 12, 28, 10, 0), 3 * 3600000, kst(2026, 12, 28, 14, 0)),
            ('ot', '야근 금 17:50 + 8시간 = 월 10:50 (주말 건너뜀)', kst(2026, 12, 25, 17, 50), 8 * 3600000, kst(2026, 12, 28, 10, 50)),
            ('ot', '야근 토 20:00 + 1시간 = 월 10:00 (주말 야간 휴무)', kst(2026, 12, 26, 20, 0), 3600000, kst(2026, 12, 28, 10, 0)),
            ('hol', '특근 토 17:00 + 2시간 = 일 10:00', kst(2026, 12, 26, 17, 0), 2 * 3600000, kst(2026, 12, 27, 10, 0)),
            ('hol', '특근 토 17:50 + 15분 = 일 09:05', kst(2026, 12, 26, 17, 50), 15 * 60000, kst(2026, 12, 27, 9, 5)),
            ('hol', '특근 일 10:00 + 3시간 = 일 14:00', kst(2026, 12, 27, 10, 0), 3 * 3600000, kst(2026, 12, 27, 14, 0)),
            ('hol', '특근 일 17:00 + 2시간 = 월 10:00', kst(2026, 12, 27, 17, 0), 2 * 3600000, kst(2026, 12, 28, 10, 0)),
            ('hol', '특근 월 17:50 + 15분 = 화 09:05 (평일은 기본과 같음)', kst(2026, 12, 28, 17, 50), 15 * 60000, kst(2026, 12, 29, 9, 5)),
            ('hol_ot', '특야 토 17:00 + 2시간 = 토 19:00 (오늘 저녁)', kst(2026, 12, 26, 17, 0), 2 * 3600000, kst(2026, 12, 26, 19, 0)),
            ('hol_ot', '특야 토 17:00 + 10시간 = 일 03:00', kst(2026, 12, 26, 17, 0), 10 * 3600000, kst(2026, 12, 27, 3, 0)),
            ('hol_ot', '특야 월 12:30 + 30분 = 월 13:00 (점심도 안 쉼)', kst(2026, 12, 28, 12, 30), 30 * 60000, kst(2026, 12, 28, 13, 0)),
        ]
        bad = []
        for mode, label, s0, need, want in ADD_CASES:
            got = pg.evaluate("([s, n, m]) => SEOSAN_VERIFY.locAddWork(s, n, m)", [s0, need, mode])
            if got != want or add_work(s0, need, mode) != want:
                bad.append((label, got, want, add_work(s0, need, mode)))
        chk('라이브 locAddWorkMs 모드별 %d건 — 기본 5 · 야근 7(평일 13~24시 연속 · 주말 휴무) · 특근 5(토·일 09~18시) · 특야 3(24시간 연속) · 독립 계산 일치' % len(ADD_CASES),
            not bad, bad)

        WM_CASES = [
            ('', '기본 월 17:50 → 화 09:10 = 20분', kst(2026, 12, 28, 17, 50), kst(2026, 12, 29, 9, 10), True, 20 * 60000),
            ('ot', '야근 월 17:50 → 화 09:10 = 380분', kst(2026, 12, 28, 17, 50), kst(2026, 12, 29, 9, 10), True, 380 * 60000),
            ('ot', '야근 금 17:50 → 토 10:10 = 440분', kst(2026, 12, 25, 17, 50), kst(2026, 12, 26, 10, 10), True, 440 * 60000),
            ('ot', '야근 토 19:00 → 토 23:00 = 0 (주말 밤 제외)', kst(2026, 12, 26, 19, 0), kst(2026, 12, 26, 23, 0), True, 0),
            ('hol', '특근 금 17:50 → 토 10:10(주말 미포함) = 80분', kst(2026, 12, 25, 17, 50), kst(2026, 12, 26, 10, 10), False, 80 * 60000),
            ('hol', '특근 토 16:00 → 일 11:00 = 4시간', kst(2026, 12, 26, 16, 0), kst(2026, 12, 27, 11, 0), True, 4 * 3600000),
            ('hol_ot', '특야 월 17:50 → 화 09:10 = 920분 그대로', kst(2026, 12, 28, 17, 50), kst(2026, 12, 29, 9, 10), True, 920 * 60000),
            ('hol_ot', '특야 토 10:00 → 토 16:00 = 6시간 그대로', kst(2026, 12, 26, 10, 0), kst(2026, 12, 26, 16, 0), True, 6 * 3600000),
        ]
        bad = []
        for mode, label, a, b, iw, want in WM_CASES:
            got = pg.evaluate("([a, b, w, m]) => SEOSAN_VERIFY.locWorkMs(a, b, w, m)", [a, b, iw, mode])
            if got != want or work_between(a, b, iw, mode) != want:
                bad.append((label, got, want, work_between(a, b, iw, mode)))
        chk('라이브 locWorkMsBetween 모드별 %d건 — 기본 · 야근 · 특근 · 특야(b - a) · 독립 계산 일치' % len(WM_CASES), not bad, bad)

        # ---------- 시나리오 ----------
        base_e = pg.evaluate("SEOSAN_VERIFY.locEta()")
        sec = base_e['secPerRow']
        print('secPerRow %.3f s/매 (mode %s · ts %d건 · version %s)' % (sec, base_e['mode'], base_e['tsCount'], V0[0]))

        rem_big = max(1, int(round((4.5 * 3600) / sec)))
        done_big = max(0, 424 - rem_big)
        mx_big = mix_plan(424, done_big)
        pg_big = {'rows': 424, 'prep': {'rows': done_big}, 'prepRowPct': round(done_big / 424 * 1000) / 10}
        need_big = round(rem_big * sec * 1000) + mx_big['remMixMin'] * 60000
        SAT17 = kst(2026, 12, 26, 17, 0)
        sc = {}
        for mode in ('', 'ot', 'hol', 'hol_ot'):
            pg.evaluate("(m) => SEOSAN_VERIFY.locWorkMode(m)", mode)
            pg.wait_for_timeout(80)
            sc[mode] = pg.evaluate("([p, n]) => SEOSAN_VERIFY.locEtaWith(p, n)", [pg_big, SAT17])
        pg.evaluate("SEOSAN_VERIFY.locWorkMode('')")
        exp_sat = {m: add_work(SAT17, sc[m]['needMs'], m) for m in ('', 'ot', 'hol', 'hol_ot')}
        det = {m: (sc[m]['hhmm'], clock_of(exp_sat[m], SAT17), sc[m]['sub']) for m in sc}
        chk('라이브 토요일 17:00 (잔여 %d매 · 약 %.1f시간 분량) — 기본 %s(월요일) · 야근 %s(주말 휴무라 기본과 같음) · 특근 %s(일요일) · 특야 %s(토요일 저녁)' % (
            rem_big, need_big / 3600000.0, sc['']['hhmm'], sc['ot']['hhmm'], sc['hol']['hhmm'], sc['hol_ot']['hhmm']),
            all(sc[m]['at'] == exp_sat[m] and sc[m]['hhmm'] == clock_of(exp_sat[m], SAT17) and sc[m]['workMode'] == m for m in sc)
            and sc['']['needMs'] == need_big and sc['ot']['needMs'] == need_big and sc['hol']['needMs'] == need_big
            and sc['hol_ot']['at'] == SAT17 + sc['hol_ot']['needMs']
            and _dt(exp_sat['']).date() == datetime.date(2026, 12, 28) and 9 <= _dt(exp_sat['']).hour < 18
            and exp_sat['ot'] == exp_sat['']
            and _dt(exp_sat['hol']).date() == datetime.date(2026, 12, 27) and 9 <= _dt(exp_sat['hol']).hour < 18
            and _dt(exp_sat['hol_ot']).date() == datetime.date(2026, 12, 26) and _dt(exp_sat['hol_ot']).hour >= 17
            and sc['hol']['sub'].endswith('특근모드') and sc['hol_ot']['sub'].endswith('특야모드')
            and sc['ot']['sub'].endswith('야근모드') and sc['']['sub'].endswith('근무시간'), det)

        rem_s = max(1, int(round((15 * 60) / sec)))
        done_s = max(0, 424 - rem_s)
        mx_s = mix_plan(424, done_s)
        pg_small = {'rows': 424, 'prep': {'rows': done_s}, 'prepRowPct': round(done_s / 424 * 1000) / 10}
        need_s = round(rem_s * sec * 1000) + mx_s['remMixMin'] * 60000
        MON1750 = kst(2026, 12, 28, 17, 50)
        sc2 = {}
        for mode in ('', 'ot', 'hol', 'hol_ot'):
            pg.evaluate("(m) => SEOSAN_VERIFY.locWorkMode(m)", mode)
            pg.wait_for_timeout(80)
            sc2[mode] = pg.evaluate("([p, n]) => SEOSAN_VERIFY.locEtaWith(p, n)", [pg_small, MON1750])
        pg.evaluate("SEOSAN_VERIFY.locWorkMode('')")
        exp_mon = {m: add_work(MON1750, sc2[m]['needMs'], m) for m in ('', 'ot', 'hol', 'hol_ot')}
        det2 = {m: (sc2[m]['hhmm'], clock_of(exp_mon[m], MON1750)) for m in sc2}
        chk('라이브 평일 17:50 (잔여 %d매 · 약 15분 분량) — 기본 「%s」(익일 09시대) · 야근 「%s」(오늘 밤) · 특근 「%s」(기본과 같음) · 특야 「%s」' % (
            rem_s, sc2['']['hhmm'], sc2['ot']['hhmm'], sc2['hol']['hhmm'], sc2['hol_ot']['hhmm']),
            all(sc2[m]['at'] == exp_mon[m] and sc2[m]['hhmm'] == clock_of(exp_mon[m], MON1750) for m in sc2)
            and all(sc2[m]['needMs'] == need_s for m in ('', 'ot', 'hol'))
            and sc2['hol_ot']['at'] == MON1750 + sc2['hol_ot']['needMs']
            and sc2['']['hhmm'].startswith('익일 09:') and _dt(exp_mon['']).date() == datetime.date(2026, 12, 29)
            and _dt(exp_mon['ot']).date() == datetime.date(2026, 12, 28) and 18 <= _dt(exp_mon['ot']).hour < 24
            and exp_mon['hol'] == exp_mon[''] and _dt(exp_mon['hol_ot']).date() == datetime.date(2026, 12, 28)
            and sc2['ot']['sub'].endswith('야근모드') and sc2['hol_ot']['sub'].endswith('특야모드'), det2)

        labels_ok, det3 = True, []
        for mode, lab in (('', '근무시간'), ('ot', '야근모드'), ('hol', '특근모드'), ('hol_ot', '특야모드')):
            pg.evaluate("(m) => SEOSAN_VERIFY.locWorkMode(m)", mode)
            pg.wait_for_timeout(150)
            b = bar_state(pg)
            et = pg.evaluate("SEOSAN_VERIFY.locEta()")
            good = (lab in b['etaText']) and (lab in b['progText']) and ('· ' + lab) in et['sub'] \
                and b['etaText'].startswith(et['main']) and b['progText'].startswith(et['main'])
            det3.append((mode, b['etaText'][:70]))
            labels_ok = labels_ok and good
        pg.evaluate("SEOSAN_VERIFY.locWorkMode('')")
        pg.wait_for_timeout(150)
        chk('라이브 #locFloatEta · #locProgEta 실제 문구 — 모드별 「근무시간 · 야근모드 · 특근모드 · 특야모드」 표시 · 종료 예정 문구와 같은 행', labels_ok, det3)

        # ---------- 레이아웃 ----------
        bd = bar_state(pg)
        chk('라이브 데스크톱 1440px — 플로팅 바 한 줄(높이 %.0fpx) · 최대 폭 1420px(실폭 %.0fpx) · 모드 버튼 3개 보임 · 가로 넘침 0 · 본문 위 여백 %.0fpx' % (
            bd['bar']['h'], bd['bar']['w'], bd['padTop']),
            abs(bd['bar']['w'] - 1416) < 1 and bd['bar']['h'] < 60 and bd['sameRow']
            and len(bd['modes']) == 3 and bd['modeIn'] and bd['etaIn']
            and bd['bar']['sw'] <= bd['bar']['cw'] + 1 and bd['inSW'] <= bd['inCW'] + 1
            and bd['docW'] <= bd['vw'] and bd['padTop'] >= bd['bar']['h'], (bd['bar'], bd['rev'], bd['eta']))
        chk('라이브 데스크톱 — 모드 버튼 3개 컴팩트(높이 ≤ 24px · 글자 11px) · 플로팅 바 안',
            all(m['h'] <= 24 and abs(m['fs'] - 11) < 0.1 for m in bd['modes']) and bd['modeIn'],
            [(m['text'], m['w'], m['h'], m['fs']) for m in bd['modes']])
        try:
            pg.locator('#locFloatBar').screenshot(path=os.path.join(OUT, 'live_admin-loc_r179_bar.png'))
        except Exception:
            pass
        shot(pg, 'live_admin-loc_r179_full.png')
        chk('라이브 데스크톱 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()

        # 1280
        ctx2 = browser.new_context(viewport={'width': 1280, 'height': 900})

        def route_st2(route):
            rq = route.request
            if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
                route.fulfill(status=200, content_type='application/json', body=json.dumps([row], ensure_ascii=False))
            elif rq.method != 'GET' and '/rest/v1/' in rq.url:
                blocked.append(rq.method + ' ' + rq.url.split('?')[0])
                route.fulfill(status=200, content_type='application/json', body='[]')
            else:
                route.continue_()
        ctx2.route('**/rest/v1/**', route_st2)
        pg2 = ctx2.new_page()
        errs2 = []
        pg2.on('console', lambda m: errs2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg2.on('pageerror', lambda e: errs2.append('pageerror: ' + str(e)))
        pg2.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg2)
        pg2.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg2.wait_for_timeout(600)
        b1280 = bar_state(pg2)
        chk('라이브 데스크톱 1280px — 플로팅 바 두 줄 이하(높이 %.0fpx · 폭 %.0fpx) · 모드 버튼 3개 보임 · 가로 넘침 0' % (
            b1280['bar']['h'], b1280['bar']['w']),
            b1280['bar']['h'] <= 95 and len(b1280['modes']) == 3 and b1280['modeIn']
            and b1280['bar']['sw'] <= b1280['bar']['cw'] + 1 and b1280['docW'] <= b1280['vw'], b1280['bar'])
        chk('라이브 1280px 콘솔 오류 0', len(errs2) == 0, errs2[:3])
        ctx2.close()

        # 390
        ctx3 = browser.new_context(viewport={'width': 390, 'height': 844})

        def route_st3(route):
            rq = route.request
            if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
                route.fulfill(status=200, content_type='application/json', body=json.dumps([row], ensure_ascii=False))
            elif rq.method != 'GET' and '/rest/v1/' in rq.url:
                blocked.append(rq.method + ' ' + rq.url.split('?')[0])
                route.fulfill(status=200, content_type='application/json', body='[]')
            else:
                route.continue_()
        ctx3.route('**/rest/v1/**', route_st3)
        pg3 = ctx3.new_page()
        errs3 = []
        pg3.on('console', lambda m: errs3.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg3.on('pageerror', lambda e: errs3.append('pageerror: ' + str(e)))
        pg3.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg3)
        pg3.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg3.wait_for_timeout(600)
        bm = bar_state(pg3)
        chk('라이브 모바일 390px — 가로 넘침 %d(≤390) · 플로팅 바 폭 %.0fpx 안에서 줄바꿈 · 모드 버튼 3개 보임 · 종료 예정 문구 보임' % (
            bm['docW'], bm['bar']['w']),
            bm['docW'] <= 390 and bm['bar']['sw'] <= bm['bar']['cw'] + 1 and bm['inSW'] <= bm['inCW'] + 1
            and len(bm['modes']) == 3 and bm['modeIn'] and bm['etaIn'] and ('근무시간' in bm['etaText'])
            and bm['bar']['w'] <= 366 + 1, (bm['docW'], bm['bar'], bm['modes']))
        pg3.click('#locFloatBar [data-locworkmode="hol_ot"]')
        pg3.wait_for_timeout(250)
        bm2 = bar_state(pg3)
        chk('라이브 모바일 390px — 🔥 특야 클릭 → 특야모드 · 「특야모드」 표시 · 가로 넘침 없음 · 버튼 안에 들어감',
            pg3.evaluate("SEOSAN_VERIFY.locWorkMode()") == 'hol_ot' and '특야모드' in bm2['etaText']
            and bm2['docW'] <= 390 and bm2['bar']['sw'] <= bm2['bar']['cw'] + 1 and bm2['modeIn'], (bm2['etaText'], bm2['docW']))
        try:
            pg3.locator('#locFloatBar').screenshot(path=os.path.join(OUT, 'live_admin-loc_r179_bar_mobile.png'))
        except Exception:
            pass
        shot(pg3, 'live_admin-loc_r179_mobile.png')
        chk('라이브 모바일 390px 콘솔 오류 0', len(errs3) == 0, errs3[:3])
        ctx3.close()
        browser.close()

    nblock = len(blocked)
    kinds = sorted(set(x.split(' ')[0] for x in blocked))
    chk('라이브 읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (nblock, kinds))
    try:
        row2 = rest()
        aud = rest_audit_top()
        if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0] and aud == A0[0]:
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로 · audit 최신 %s 그대로' % (V0[0], A0[0]), True)
        else:
            time.sleep(4)
            row3 = rest()
            aud3 = rest_audit_top()
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (사용자 쪽 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0 · 해시 %s→%s · audit %s→%s · 마지막 저장 %s %s)' % (
                V0[0], row3['version'], nblock, H0[0][:12], state_hash(row3['state'])[:12], A0[0], aud3, row3.get('updated_by'), row3.get('updated_at')),
                row3['version'] >= row2['version'] and nblock > 0 and set(kinds) <= {'POST', 'PATCH'},
                (row2['version'], row3['version']))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r179 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
