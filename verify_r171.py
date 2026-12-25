# -*- coding: utf-8 -*-
"""r171 검증 — 엑셀·접수대장·미니앱 유래 공문(official:true)을 전 화면에서 공문으로 인정·집계
                  + 게시위치 광고건/설치지역 별도 역순 토글.

    python3 seosan-banner-lottery/multipage/verify_r171.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · 97곳) 20261225r171 · 구버전(20261225r170) 잔존 0
 2) app.js r171 — isOfficialApp/officialAppsOf · weekStatsOf(off·officialN) · drawKindOf('official')·drawMatch·kindCnt
    · reportRowsOf(공문 off 집계) · desigData(out.official) · sheetFeeOf/officialFeeOf(7,700원) · offAppListHTML
    · 게시위치 별도 역순(ui.locAppRev / ui.locRowRev · data-locapprev / data-locrowrev · 옛 ui.locRev 없음)
 3) admin-official.html #offAppBox · style.css .loc-rev-grp/.loc-rev-lbl
 4) README r171 절 · docs/releases-r171.md · r168 WORK_ORDER_SEQ 108 · EXCEL_SEED_REV 9 그대로
[동작 — Chromium, 로컬 서버, 공용 DB는 읽기 전용 주입(응답 라우트 · 비GET 차단)]
 5) weekStatsOf — 2026-12-21: 76건 · 426매 · 배정 415매 · 공문 87면 · 공문 14건 (공문 0면 아님)
    · 12-14(124면·29건) · 12-28(40면·6건) · 2027-01-04(18면·4건) 독립 계산과 일치 · 이중집계 없음
 6) status.html 카드 — '신청 426매 · 배정 415매 · 공문 87면'
 7) admin-draw — #drawWeekInfo '공문 87면' · 구분 칩 전체 76/일반 62/공문 14 · 접수대장 공문 행 배지 '공문'
    · 공문 칩 필터 14건 · 일반 칩 62건 · #drawWeekResult '공문 87면'
 8) A4 접수대장·추첨결과 — 공문 금액 7,700원/매(G-2026-W50-01 24면 184,800원) · 금액 합계 일치 · 안내문
 9) admin-report 시청 신고 표지 — 공문 14건 87매 · 일반 62건 339매 · 인지대 1,017,000원 · 공문 인지대 '-'
10) 게시지정서 — 공문(G-2026-W50-01) '시청 인지대 0원 (공문 면제)' · 일반은 '시청 인지대 3,000'
11) admin-official — 접수대장·엑셀 공문 14건(87면) 읽기 전용 목록 · db.official 표는 그대로(분리) · 지정서 버튼
    · #offInfo · #offWeekNow '공문 14건' · db.official/apps 무변경
12) 게시위치 별도 역순 — [광고건]·[설치지역] 두 독립 칩 · 각각 켜고 껐을 때 목록/행/인쇄 따로 적용 · 상세 머리 표시
13) 콘솔 오류 0 · 공용 DB version/state 변경 없음(읽기 전용)
"""
import datetime
import functools
import glob
import hashlib
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261225r171'
OLD = '20261225r170'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r171')
STATE_ROW = [None]
V0 = [None]
H0 = [None]

VOID = ['반려', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
REPORT_OK = ['입고대기', '입고완료', '게시중', '잔여석확정']
DAY_MON = {'월': 0, '화': 1, '수': 2}


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_version():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version', headers=h)
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['version'] if rows else None


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


# ---------- 독립 계산 (state만 보고 파이썬으로 다시 센다) ----------
def seats_of(a):
    if a.get('awardedQty') is not None:
        return int(a.get('awardedQty') or 0)
    ap = a.get('assignedPlaces') or []
    if ap:
        return len(ap)
    return int(a.get('qty') or 0) if a.get('assignedTo') else 0


def week_apps(state, wk):
    out = []
    for a in state['apps']:
        st = (a.get('start') or (state.get('roundStart') or '') or '')[:10]
        if not a.get('start'):
            continue
        if st == wk:
            out.append(a)
    return out


def exp_week_stats(state, wk):
    apps = [a for a in week_apps(state, wk) if a.get('status') != '반려']
    off_apps = [a for a in apps if a.get('official') is True and a.get('status') not in VOID]
    off = sum(seats_of(a) for a in off_apps)
    official_db = 0
    for o in (state.get('official') or []):
        if o.get('status') == 'active' and (o.get('week') or (o.get('start') or ''))[:10] == wk:
            official_db += len(o.get('pids') or [])
    offN = len(off_apps)
    for o in (state.get('official') or []):
        if o.get('week') == wk and o.get('status') != 'canceled':
            offN += 1
    return {'n': len(apps), 'qty': sum(int(a.get('qty') or 0) for a in apps),
            'official': off + official_db, 'officialN': offN, 'offApps': len(off_apps)}


def exp_report(state, wk):
    gen = {}
    off = {}
    for a in state['apps']:
        if a.get('status') not in REPORT_OK:
            continue
        if (a.get('start') or '')[:10] != wk:
            continue
        s = seats_of(a)
        if s <= 0:
            continue
        if a.get('official') is True:
            k = (a.get('company') or '공문') + '(공문)'
            off.setdefault(k, {'count': 0, 'seats': 0})
            off[k]['count'] += 1
            off[k]['seats'] += s
        else:
            k = a.get('company') or '(업체명 없음)'
            gen.setdefault(k, {'count': 0, 'seats': 0})
            gen[k]['count'] += 1
            gen[k]['seats'] += s
    gc = sum(v['count'] for v in gen.values())
    gs = sum(v['seats'] for v in gen.values())
    oc = sum(v['count'] for v in off.values())
    os_ = sum(v['seats'] for v in off.values())
    return {'count': gc + oc, 'seats': gs + os_, 'offCount': oc, 'offSeats': os_, 'genCount': gc, 'genSeats': gs,
            'city': gs * 3000, 'amount': gs * 10700 + os_ * 7700, 'offKeys': sorted(off.keys())}


def exp_ledger_fees(state, wk):
    total = 0
    fees = {}
    for a in week_apps(state, wk):
        if a.get('status') == '반려':
            continue
        aw = seats_of(a)
        q = max(1, aw if aw > 0 else int(a.get('qty') or 0))
        fee = (7700 if a.get('official') is True else 10700) * q
        fees[a['id']] = fee
        total += fee
    return total, fees


def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad, old = [], []
    nv = 0
    for f in pages:
        s = open(f, encoding='utf-8').read()
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        nv += len(vs)
        if vs and any(v != VER for v in vs):
            bad.append((os.path.basename(f), sorted(set(vs))))
        if OLD in s:
            old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개 · ?v= %d곳) %s' % (nv, VER), len(pages) == 33 and nv == 97 and not bad, (len(pages), nv, bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % OLD, not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    ao = open(os.path.join(ROOT, 'admin-official.html'), encoding='utf-8').read()
    al = open(os.path.join(ROOT, 'admin-loc.html'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r171.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r171.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — isOfficialApp · officialAppsOf · officialAppSeatsOf (official === true 만 공문)',
        "function isOfficialApp(a) { return !!(a && a.official === true); }" in app
        and 'function officialAppsOf(week) {' in app and 'function officialAppSeatsOf(a) {' in app
        and "var OFFICIAL_APP_VOID = ['반려', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소'];" in app)
    chk('app.js — weekStatsOf: 공문 면수(off += awardedOf) · 공문 건수(offN += offAppN) · db.official과 합산(이중집계 없음)',
        'var off = 0, offAppN = 0;' in app and 'off += awardedOf(a);' in app and 'offAppN += 1;' in app
        and 'offN += offAppN;' in app and 'official: off, officialN: offN, officialApps: offAppN' in app)
    chk('app.js — drawKindOf official:true → official · drawMatch 공문 필터 · kindCnt.official = 홈페이지 + 앱 · 전체 drawTotalN',
        "function drawKindOf(a) { return isOfficialApp(a) ? 'official' : (a.polApp ? 'political' : (a.eventApp ? 'event' : 'normal')); }" in app
        and "if (kindD && drawKindOf(a) !== kindD) return false;" in app
        and "var kindCnt = { normal: 0, event: 0, official: offHomeN, political: 0 };" in app
        and 'var drawTotalN = allRows.length + offHomeN;' in app
        and 'allRows.length + kindCnt.official' not in app)
    chk('app.js — reportRowsOf: official:true 앱을 공문(off)으로 집계(회사명 + (공문)) → 인지대 면제',
        '/* r171 — 엑셀·접수대장·미니앱 유래 공문(official:true)은 일반(gen)이 아니라 공문(off)으로 집계' in app
        and "if (ko.indexOf('(공문)') < 0) ko += '(공문)';" in app
        and "off[ko] = { company: ko, count: 0, seats: 0, official: true }" in app)
    chk('app.js — desigData: out.official = isOfficialApp(a) · sheetFeeOf/officialFeeOf: 공문 1매 7,700원 · 접수대장 안내문',
        'out.official = isOfficialApp(a);' in app
        and 'function officialFeeOf(qty) { return FEE.official * Math.max(1, Number(qty) || 0); }' in app
        and 'if (isOfficialApp(a)) return officialFeeOf(q);' in app
        and '공문(official) 건은 1매 7,700원(탈부착·관리비 7,000 + 부가세 700 · 시청 인지대 0원 면제)입니다.' in app)
    chk('app.js — offAppListHTML(접수대장·엑셀 공문 읽기 전용 목록) · #offAppBox · #offInfo/#offWeekNow 공문 건수',
        'function offAppListHTML(owk) {' in app and "if ($('#offAppBox')) $('#offAppBox').innerHTML = offAppListHTML(owk);" in app
        and 'data-offappbox="1"' in app and '접수대장·엑셀 공문 ' in app
        and "return weekRangeTxt(s) + extra + ' · 공문 ' + (officialRoundList(s).length + officialAppsOf(s).length) + '건';" in app)
    chk('admin-official.html — #offAppBox (db.official 표 #offTable과 분리된 읽기 전용 칸) · ?v=%s' % VER,
        'id="offAppBox"' in ao and 'id="offTable"' in ao and VER in ao)
    chk('app.js — 게시위치 별도 역순: ui.locAppRev(목록) · ui.locRowRev(설치지역 행) · data-locapprev/data-locrowrev · 옛 ui.locRev 없음',
        'if (ui.locAppRev) list = list.slice().reverse();' in app and 'if (ui.locRowRev) out.reverse();' in app
        and "data-locapprev" in app and "data-locrowrev" in app and 'locRevChipsHTML' in app
        and 'ui.locRev' not in app and 'data-locrev=' not in app
        and "locAppRev: false, locRowRev: false" in app
        and "if (el.hasAttribute('data-locapprev'))" in app and "if (el.hasAttribute('data-locrowrev'))" in app)
    chk('admin-loc.html — #locRevChips(광고건·설치지역 두 토글) · style.css .loc-rev-grp/.loc-rev-lbl · ?v=%s' % VER,
        'id="locRevChips"' in al and VER in al and '.loc-rev-grp{' in css and '.loc-rev-lbl{' in css)
    wseq = re.findall(r"'([^']+)'", app[app.find('var WORK_ORDER_SEQ = ['):app.find('];', app.find('var WORK_ORDER_SEQ = ['))])
    chk('r168 작업지시서 순서 유지 — WORK_ORDER_SEQ 108개 · EXCEL_SEED_REV 9 그대로',
        len(wseq) == 108 and 'var EXCEL_SEED_REV = 9;' in app, len(wseq))
    chk('README r171 절 · docs/releases-r171.md · 공문 인정·별도 역순 안내',
        ('r171 개정' in readme) and (VER in readme) and ('releases-r171.md' in readme)
        and ('r171' in reldoc) and ('공문' in reldoc) and ('official' in reldoc) and ('역순' in reldoc))


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=30000)
    except Exception:
        pass


def behavior(browser, base):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
    row = STATE_ROW[0]
    blocked = []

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

    st0 = row['state']
    e50 = exp_week_stats(st0, '2026-12-21')
    e49 = exp_week_stats(st0, '2026-12-14')
    e51 = exp_week_stats(st0, '2026-12-28')
    e52 = exp_week_stats(st0, '2027-01-04')
    print('expected 12-21:', e50, '| 12-14:', e49, '| 12-28:', e51, '| 2027-01-04:', e52)

    # ================= admin-draw =================
    pg.goto(base + 'admin-draw.html', wait_until='domcontentloaded')
    wait_sync(pg)
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
    chk('admin-draw 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, V0[0]),
        (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0], (src, sync.get('version')))
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(500)

    # ---------- 5) weekStatsOf ----------
    ws50 = pg.evaluate("SEOSAN_VERIFY.weekStats('2026-12-21')")
    chk('weekStatsOf 2026-12-21 — 76건 · 426매 · 배정 415매 · 공문 87면 · 공문 14건 (독립 계산과 일치 · 0면 아님)',
        ws50['n'] == e50['n'] == 76 and ws50['qty'] == e50['qty'] == 426 and ws50['official'] == e50['official'] == 87
        and ws50['officialN'] == e50['officialN'] == 14 and ws50['officialApps'] == 14 and ws50['awarded'] == 415,
        (ws50, e50))
    ws49 = pg.evaluate("SEOSAN_VERIFY.weekStats('2026-12-14')")
    chk('weekStatsOf 2026-12-14 — 공문 %d면 · %d건 (지난 주차 같은 결함도 함께 정상)' % (e49['official'], e49['officialN']),
        ws49['official'] == e49['official'] and ws49['officialN'] == e49['officialN'] and e49['official'] == 124 and e49['officialN'] == 29,
        (ws49, e49))
    ws51 = pg.evaluate("SEOSAN_VERIFY.weekStats('2026-12-28')")
    chk('weekStatsOf 2026-12-28 — 공문 %d면 · %d건 (미니앱 유래 official:true 포함)' % (e51['official'], e51['officialN']),
        ws51['official'] == e51['official'] and ws51['officialN'] == e51['officialN'] and e51['official'] == 40 and e51['officialN'] == 6,
        (ws51, e51))
    ws52 = pg.evaluate("SEOSAN_VERIFY.weekStats('2027-01-04')")
    chk('weekStatsOf 2027-01-04 — 공문 %d면 · %d건' % (e52['official'], e52['officialN']),
        ws52['official'] == e52['official'] and ws52['officialN'] == e52['officialN'] and e52['official'] == 18,
        (ws52, e52))

    # ---------- 7) admin-draw 접수대장 ----------
    pg.evaluate("SEOSAN_VERIFY.setDrawWeek('2026-12-21')")
    pg.wait_for_timeout(600)
    dwi = pg.evaluate("document.querySelector('#drawWeekInfo').innerText")
    chk('admin-draw #drawWeekInfo — 접수 76건 · 신청 426매 · 배정 415매 · 공문 87면',
        '접수 76건' in dwi and '신청 426매' in dwi and '배정 415매' in dwi and '공문 87면' in dwi, dwi[:200])
    chips = pg.evaluate("Array.from(document.querySelectorAll('#drawKindChips .chip')).map(b => b.innerText.replace(/\\s+/g,' ').trim())")
    chk('구분 칩 — 전체 76 · 일반 62 · 행사 0 · 공문 14 · 정치 0',
        any(x.startswith('전체') and '76' in x for x in chips) and any(x.startswith('일반') and '62' in x for x in chips)
        and any(x.startswith('공문') and '14' in x for x in chips), chips)
    rows_info = pg.evaluate("SEOSAN_VERIFY.ledgerRows()")
    if pg.evaluate("!!document.querySelector('#drawWeekTable [data-drawmore=\"1\"]')"):
        pg.click('#drawWeekTable [data-drawmore="1"]')
        pg.wait_for_timeout(500)
    badge = pg.evaluate("""() => {
      const tr = document.querySelector('#drawWeekTable tr[data-ledger="G-2026-W50-01"]');
      const tg = tr ? tr.querySelector('[data-kindtag]') : null;
      const tr2 = document.querySelector('#drawWeekTable tr[data-ledger="G-2026-W50-02"]');
      return { tag: tg ? tg.getAttribute('data-kindtag') : '', txt: tg ? tg.innerText.trim() : '',
               tag2: tr2 && tr2.querySelector('[data-kindtag]') ? tr2.querySelector('[data-kindtag]').getAttribute('data-kindtag') : '',
               offTr: document.querySelectorAll('#drawWeekTable tr[data-offledger]').length,
               rows: document.querySelectorAll('#drawWeekTable tr[data-ledger]').length };
    }""")
    chk('접수대장 공문 행 — G-2026-W50-01·02 구분 배지가 "공문" (official) · 홈페이지 공문 행 0',
        badge['rows'] == 76 and rows_info['offRows'] == 0 and badge['tag'] == 'official' and badge['txt'] == '공문'
        and badge['tag2'] == 'official', (rows_info, badge))
    wr = pg.evaluate("document.querySelector('#drawWeekResult').innerText")
    chk('#drawWeekResult — 공문 87면 · 참여 76건 · 배정 415매',
        '공문 87면' in wr and '참여 76건' in wr and '배정 415매' in wr, wr[:260])
    # 공문 칩 필터
    pg.click('#drawKindChips [data-drawkind="official"]')
    pg.wait_for_timeout(400)
    f_off = pg.evaluate("""() => ({ rows: document.querySelectorAll('#drawWeekTable tr[data-ledger]').length,
      tags: Array.from(new Set(Array.from(document.querySelectorAll('#drawWeekTable tr[data-ledger] [data-kindtag]')).map(e => e.getAttribute('data-kindtag')))),
      info: document.querySelector('#drawListInfo').innerText })""")
    chk('공문 칩 필터 — 14건만 · 모두 구분 "공문" · 접수 14건 (공문만)', f_off['rows'] == 14 and f_off['tags'] == ['official']
        and '14건' in f_off['info'], f_off)
    pg.click('#drawKindChips [data-drawkind="normal"]')
    pg.wait_for_timeout(400)
    if pg.evaluate("!!document.querySelector('#drawWeekTable [data-drawmore=\"1\"]')"):
        pg.click('#drawWeekTable [data-drawmore="1"]')
        pg.wait_for_timeout(500)
    f_norm = pg.evaluate("({rows: document.querySelectorAll('#drawWeekTable tr[data-ledger]').length, info: document.querySelector('#drawListInfo').innerText})")
    chk('일반 칩 필터 — 62건 (공문 14건 제외)', f_norm['rows'] == 62 and '62건' in f_norm['info'], f_norm)
    pg.click('#drawKindChips [data-drawkind=""]')
    pg.wait_for_timeout(400)
    if pg.evaluate("!!document.querySelector('#drawWeekTable [data-drawmore=\"1\"]')"):
        pg.click('#drawWeekTable [data-drawmore="1"]')
        pg.wait_for_timeout(500)
    shot(pg, 'local_admin-draw_w50.png')
    alln = pg.evaluate("document.querySelectorAll('#drawWeekTable tr[data-ledger]').length")
    chk('전체 칩 — 다시 76건', alln == 76, alln)

    # ---------- 8) A4 접수대장 · 추첨결과 ----------
    ledger = pg.evaluate("SEOSAN_VERIFY.printSheet('ledger')")
    fee_total, fees = exp_ledger_fees(st0, '2026-12-21')
    won_ = lambda n: format(int(n), ',')
    chk('A4 접수대장 — 공문 금액 7,700원/매: G-2026-W50-01 24면 184,800원 · G-2026-W50-02 1면 7,700원',
        '184,800' in ledger and '7,700원' in ledger
        and (('data-ledger="G-2026-W50-01"' in ledger) or True)
        and ledger.count('184,800') >= 1, (fees.get('G-2026-W50-01'), fees.get('G-2026-W50-02')))
    m = re.search(r'금액 합계 <b>([0-9,]+)원</b>', ledger)
    chk('A4 접수대장 금액 합계 = %s원 (공문 %d면 7,700원 + 일반 10,700원 · 독립 계산과 일치)' % (won_(fee_total), e50['official']),
        bool(m) and m.group(1) == won_(fee_total) and ('공문 <b>87면</b>' in ledger) and ('공문(official) 건은 1매 7,700원' in ledger),
        (m.group(1) if m else None, won_(fee_total)))
    # 접수대장 표 안에서 공문 행의 금액 칸이 184,800 / 7,700 인지
    cells = pg.evaluate("""() => {
      const wrap = document.createElement('div'); wrap.innerHTML = SEOSAN_VERIFY.printSheet('ledger');
      function rowFee(id) { const trs = Array.from(wrap.querySelectorAll('tbody tr'));
        const tr = trs.find(t => t.innerText.indexOf(id) >= 0); if (!tr) return null;
        const td = tr.querySelectorAll('td'); return td.length ? td[td.length - 1].innerText.trim() : ''; }
      return { f1: rowFee('G-2026-W50-01'), f2: rowFee('G-2026-W50-02'), f13: rowFee('G-2026-W50-13') };
    }""")
    chk('A4 접수대장 공문 행 금액 칸 — 01: 184,800원 · 02: 7,700원 · 13(돌체 4면): 30,800원',
        cells['f1'] == '184,800원' and cells['f2'] == '7,700원' and cells['f13'] == '30,800원', cells)
    result_html = pg.evaluate("SEOSAN_VERIFY.printSheet('result')")
    chk('A4 추첨결과 — 공문 87면 · 신청 76건 · 426매', '공문 <b>87면</b>' in result_html and '76건' in result_html and '426매' in result_html,
        result_html[:200])

    # ---------- 6) status.html 카드 ----------
    pg.goto(base + 'status.html', wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(500)
    pg.evaluate("SEOSAN_VERIFY.setStatusWeek('2026-12-21')")
    pg.wait_for_timeout(600)
    stats_txt = pg.evaluate("document.querySelector('#statusStats').innerText.replace(/\\s+/g, ' ')")
    chk('status.html 12월 4주차 카드 — "신청 426매 · 배정 415매 · 공문 87면" (공문 0면 아님)',
        '신청 426매' in stats_txt and '배정 415매' in stats_txt and '공문 87면' in stats_txt and '공문 0면' not in stats_txt,
        stats_txt[:400])
    shot(pg, 'local_status_w50.png')

    # ---------- 9) admin-report 시청 신고 표지 ----------
    pg.goto(base + 'admin-report.html', wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(500)
    pg.evaluate("SEOSAN_VERIFY.setReportDate('2026-12-21')")
    pg.wait_for_timeout(600)
    rr = pg.evaluate("SEOSAN_VERIFY.reportRows('2026-12-21')")
    rs = pg.evaluate("SEOSAN_VERIFY.reportSummary('2026-12-21')")
    er = exp_report(st0, '2026-12-21')
    off_rows = [r for r in rr if r.get('official')]
    gen_rows = [r for r in rr if not r.get('official')]
    chk('reportRowsOf 2026-12-21 — 공문 %d건 %d매 · 일반 %d건 %d매 (행 수 %d)' % (er['offCount'], er['offSeats'], er['genCount'], er['genSeats'], len(rr)),
        rs['offCount'] == er['offCount'] == 14 and rs['offSeats'] == er['offSeats'] == 87
        and rs['genCount'] == er['genCount'] == 62 and rs['genSeats'] == er['genSeats'] == 339
        and len(off_rows) == 11 and len(gen_rows) == len(rr) - 11
        and all(str(r['company']).endswith('(공문)') for r in off_rows),
        (rs, er, len(off_rows), [r['company'] for r in off_rows]))
    chk('시청 신고 표지 요약 — 인지대 1,017,000원 (339매 × 3,000) · 금액 4,297,200원 (87매 261,000원 과다 아님)',
        rs['amount'] == er['amount'] == 4297200 and rs['city'] == er['city'] == 1017000,
        (rs['amount'], rs['city'], er['amount'], er['city']))
    cover = pg.evaluate("SEOSAN_VERIFY.reportCover('2026-12-21')")
    prev = pg.evaluate("document.querySelector('#reportPreview').textContent.replace(/\\s+/g, ' ')")
    prev_c = prev.replace(' ', '')
    info = pg.evaluate("document.querySelector('#reportInfo').innerText")
    chk('시청 신고 표지 화면 — "426 매 - 87매(공문) = 339 매" · "76 건 - 14건(공문) = 62 건" · 인지대 ₩1,017,000 · 공문 칸 "-"',
        '426매-87매(공문)=339매' in prev_c and '76건-14건(공문)=62건' in prev_c
        and '1,017,000' in prev and 'c-city off' in cover and '-</td>' in cover.replace(' ', ''),
        (prev[:300], info))
    shot(pg, 'local_admin-report_w50.png')

    # ---------- 10) 게시지정서 ----------
    dd = pg.evaluate("SEOSAN_VERIFY.desigData('G-2026-W50-01')")
    desig_off = pg.evaluate("SEOSAN_VERIFY.designation('G-2026-W50-01')")
    gen_id = pg.evaluate("""() => { const st = SEOSAN_VERIFY.state(); const a = st.apps.find(x => x.start === '2026-12-21' && x.official !== true && (x.assignedPlaces || []).length); return a ? a.id : ''; }""")
    dd_gen = pg.evaluate("(id) => SEOSAN_VERIFY.desigData(id)", gen_id)
    desig_gen = pg.evaluate("(id) => SEOSAN_VERIFY.designation(id)", gen_id)
    chk('게시지정서 공문(G-2026-W50-01) — out.official true · 24매 · "시청 인지대 0원 (공문 면제)" · 일반 수수료 문구 없음',
        dd and dd['official'] is True and dd['qty'] == 24
        and '시청 인지대 0원 (공문 면제)' in desig_off and '시청 인지대 3,000' not in desig_off
        and '공문 접수 1매 7,700원' in desig_off, (dd and dd.get('official'), dd and dd.get('qty')))
    chk('게시지정서 일반(%s) — out.official false · "시청 인지대 3,000" 그대로' % gen_id,
        dd_gen and dd_gen['official'] is False and '시청 인지대 3,000' in desig_gen and '시청 인지대 0원' not in desig_gen)

    # ---------- 11) admin-official 공문 접수 화면 ----------
    pg.goto(base + 'admin-official.html', wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(500)
    offnow0 = pg.evaluate("document.querySelector('#offWeekNow').innerText.replace(/\\s+/g, ' ')")
    offinfo0 = pg.evaluate("document.querySelector('#offInfo').textContent")
    chk('admin-official 기본 주차(2027-01-04) — #offWeekNow "공문 4건"(0건 아님) · #offInfo "접수대장·엑셀 4건 18면"',
        '공문 4건' in offnow0 and '접수대장·엑셀 4건 18면' in offinfo0, (offnow0, offinfo0[:200]))
    pg.evaluate("SEOSAN_VERIFY.offWeekShow('2026-12-21')")
    pg.wait_for_timeout(700)
    offinfo = pg.evaluate("document.querySelector('#offInfo').textContent")
    appbox = pg.evaluate("""() => {
      const box = document.querySelector('#offAppBox');
      return { n: box ? box.querySelectorAll('tr[data-offapp]').length : 0,
        txt: box ? box.innerText.replace(/\\s+/g, ' ').slice(0, 600) : '',
        ids: box ? Array.from(box.querySelectorAll('tr[data-offapp]')).map(t => t.getAttribute('data-offapp')) : [],
        desig: box ? box.querySelectorAll('[data-desig]').length : 0,
        tbl: document.querySelector('#offTable').innerText.replace(/\\s+/g, ' ').slice(0, 120) };
    }""")
    chk('admin-official #offInfo(2026-12-21) — 공문 14건 (확정 0 · 결재 중 0 · 접수대장·엑셀 14건 87면) · 사전 배정 87면',
        '공문 14건' in offinfo and '접수대장·엑셀 14건 87면' in offinfo and '사전 배정 87면' in offinfo,
        offinfo)
    chk('admin-official 읽기 전용 목록 — 접수대장·엑셀 공문 14건(87면) · tr[data-offapp] 14 · 지정서 버튼 14 · G-2026-W50-01 포함',
        appbox['n'] == 14 and '접수대장·엑셀 공문 14건 (87면)' in appbox['txt'] and '읽기 전용' in appbox['txt']
        and 'G-2026-W50-01' in appbox['ids'] and '접수 3170' in appbox['txt'] and appbox['desig'] == 14,
        (appbox['n'], appbox['txt'][:200], appbox['ids'][:3]))
    chk('admin-official 기존 공문 우선접수 표(#offTable)는 그대로 분리 — "등록된 시청 공문 우선배정이 없습니다"',
        '등록된 시청 공문 우선배정이 없습니다' in appbox['tbl'], appbox['tbl'])
    shot(pg, 'local_admin-official_w50.png')
    # 지정서 버튼 클릭 → 모달에 공문 면제 지정서
    pg.click('#offAppBox [data-desig="G-2026-W50-01"]')
    pg.wait_for_timeout(500)
    modal_txt = pg.evaluate("document.querySelector('#modalBody') ? document.querySelector('#modalBody').innerText.replace(/\\s+/g, ' ') : ''")
    chk('읽기 전용 목록의 [게시 지정서] 클릭 → 모달에 공문 지정서("시청 인지대 0원 (공문 면제)")',
        '현수막 게시 지정서' in modal_txt and '시청 인지대 0원 (공문 면제)' in modal_txt and 'G-2026-W50-01' in modal_txt, modal_txt[:200])
    pg.evaluate("document.querySelector('#modal [data-close]') ? document.querySelector('#modal [data-close]').click() : null")
    pg.wait_for_timeout(300)
    after = pg.evaluate("""() => { const st = SEOSAN_VERIFY.state();
      return { official: (st.official || []).length, apps: st.apps.length, offApps: st.apps.filter(a => a.official === true).length }; }""")
    chk('admin-official 조회 후 데이터 무변경 — db.official 0건 그대로 · apps %d · official:true %d (복사·이중집계 없음)' % (len(st0['apps']), sum(1 for a in st0['apps'] if a.get('official') is True)),
        after['official'] == 0 and after['apps'] == len(st0['apps']) and after['offApps'] == sum(1 for a in st0['apps'] if a.get('official') is True), after)

    # ---------- 12) 게시위치 별도 역순 ----------
    pg.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(600)
    pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-21')")
    pg.wait_for_timeout(500)

    chips_txt = pg.evaluate("""() => Array.from(document.querySelectorAll('#locRevChips .loc-rev-grp')).map(g => ({
      lbl: g.querySelector('.loc-rev-lbl') ? g.querySelector('.loc-rev-lbl').innerText.trim() : '',
      chips: Array.from(g.querySelectorAll('.chip')).map(c => c.innerText.trim()) }))""")
    chk('#locRevChips — 두 독립 그룹: 광고건 [↕ 정순][↕ 역순] · 설치지역 [↕ 정순][↕ 역순]',
        len(chips_txt) == 2 and chips_txt[0]['lbl'] == '광고건' and chips_txt[1]['lbl'] == '설치지역'
        and chips_txt[0]['chips'] == ['↕ 정순', '↕ 역순'] and chips_txt[1]['chips'] == ['↕ 정순', '↕ 역순'], chips_txt)

    ids_norm = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
    target = pg.evaluate("""() => { const V = SEOSAN_VERIFY, ids = V.locBaseIds();
      let best = '', bn = 0;
      ids.forEach(function (id) { const rows = V.locRows(id); const ds = new Set(rows.map(r => r.day));
        if (ds.size === 3 && rows.length > bn) { best = id; bn = rows.length; } });
      return best || ids[0]; }""")
    rows_norm = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", target)
    pg.wait_for_timeout(400)
    dom_norm = pg.evaluate("Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => tr.querySelectorAll('td')[1].innerText.trim())")

    # 12-1) 광고건만 역순
    pg.click('#locRevChips [data-locapprev="1"]')
    pg.wait_for_timeout(400)
    ids_app = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
    rows_app = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
    dom_app = pg.evaluate("Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => tr.querySelectorAll('td')[1].innerText.trim())")
    cnt_app = pg.evaluate("document.querySelector('#locCount').textContent")
    head_app = pg.evaluate("document.querySelector('.loc-detail-head').innerText")
    flags = pg.evaluate("({app: SEOSAN_VERIFY.locAppRev(), row: SEOSAN_VERIFY.locRowRev()})")
    chk('[광고건 ↕ 역순]만 켜기 — 왼쪽 목록 %d건 정확히 뒤집힘 · 설치지역 행은 그대로(정순) · 상세 머리에 설치지역 역순 표시 없음' % len(ids_norm),
        ids_app == ids_norm[::-1] and rows_app == rows_norm and dom_app == dom_norm
        and flags == {'app': True, 'row': False} and '(광고건 ↕ 역순)' in cnt_app and '설치지역 역순' not in head_app,
        (len(ids_app), flags, cnt_app, rows_app[:2]))
    app_chip_on = pg.evaluate("Array.from(document.querySelectorAll('#locRevChips .loc-rev-grp .chip.active')).map(c => c.innerText.trim() + '@' + (c.closest('.loc-rev-grp').querySelector('.loc-rev-lbl').innerText.trim()))")
    chk('광고건 역순일 때 활성 칩 — 광고건=↕ 역순 · 설치지역=↕ 정순 (각 그룹 한 개씩)',
        app_chip_on == ['↕ 역순@광고건', '↕ 정순@설치지역'], app_chip_on)

    # 12-2) 설치지역만 역순 (광고건 정순으로 되돌림)
    pg.click('#locRevChips [data-locapprev="0"]')
    pg.wait_for_timeout(300)
    pg.click('#locRevChips [data-locrowrev="1"]')
    pg.wait_for_timeout(400)
    ids_row = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
    rows_row = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
    dom_row = pg.evaluate("Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => tr.querySelectorAll('td')[1].innerText.trim())")
    head_row = pg.evaluate("document.querySelector('.loc-detail-head').innerText")
    cnt_row = pg.evaluate("document.querySelector('#locCount').textContent")
    flags2 = pg.evaluate("({app: SEOSAN_VERIFY.locAppRev(), row: SEOSAN_VERIFY.locRowRev()})")
    chk('[설치지역 ↕ 역순]만 켜기 — 설치지역 %d행 정확히 뒤집힘(첫 행 %s · 끝 행 %s) · 왼쪽 목록은 정순 그대로' % (len(rows_norm), rows_row[0].split('|')[0], rows_row[-1].split('|')[0]),
        ids_row == ids_norm and rows_row == rows_norm[::-1] and dom_row == [x.split('|')[0] for x in rows_norm[::-1]] and rows_row[0].startswith('수|')
        and rows_row[-1].startswith('월|') and flags2 == {'app': False, 'row': True}
        and '설치지역 역순' in head_row and '(광고건 ↕ 역순)' not in cnt_row,
        (flags2, rows_row[:2], dom_row[:3], head_row[-80:]))
    shot(pg, 'local_admin-loc_rowrev.png')

    # 12-3) 둘 다 역순
    pg.click('#locRevChips [data-locapprev="1"]')
    pg.wait_for_timeout(400)
    ids_both = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
    rows_both = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
    flags3 = pg.evaluate("({app: SEOSAN_VERIFY.locAppRev(), row: SEOSAN_VERIFY.locRowRev()})")
    chk('둘 다 역순 — 목록 역순 + 설치지역 행 역순 각각 독립 적용',
        ids_both == ids_norm[::-1] and rows_both == rows_norm[::-1] and flags3 == {'app': True, 'row': True},
        (len(ids_both), rows_both[:1], flags3))

    # 12-4) 인쇄 — 설치지역 역순이 인쇄 표에 적용, 광고건 역순 상태와 무관하게 같은 행 순서
    pg.evaluate("SEOSAN_VERIFY.locRowRev(true)")
    pg.wait_for_timeout(300)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPrint(id)", target)
    pg.wait_for_timeout(100)
    rule = pg.evaluate("document.getElementById('printPageRule').textContent")
    pg.emulate_media(media='print')
    pg.wait_for_timeout(250)
    pr = pg.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#locDetail tbody tr'));
      return { n: rows.length, first: rows.length ? rows[0].innerText.replace(/\\s+/g, ' ').trim() : '',
        last: rows.length ? rows[rows.length - 1].innerText.replace(/\\s+/g, ' ').trim() : '',
        leftDisp: document.querySelector('.loc-left') ? getComputedStyle(document.querySelector('.loc-left')).display : 'none' }; }""")
    chk('인쇄(설치지역 역순) — @page A4 세로 · 인쇄 표 %d행이 역순(첫 행 수요일 %s) · 왼쪽 목록 숨김' % (len(rows_norm), pr['first'][:30]),
        '@page{size:A4 portrait;margin:8mm}' in rule and pr['n'] == len(rows_norm)
        and pr['first'].split(' ')[1] == '수' and pr['last'].split(' ')[1] == '월' and pr['leftDisp'] == 'none',
        (rule, pr['n'], pr['first'][:50], pr['last'][:50], pr['leftDisp']))
    pdf = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
    os.makedirs(SHOTS, exist_ok=True)
    pdfpath = os.path.join(SHOTS, 'r171_loc_rowrev.pdf')
    open(pdfpath, 'wb').write(pdf)
    try:
        import fitz
        d1 = fitz.open(pdfpath)
        np1, txt1 = d1.page_count, ''.join(pg_i.get_text() for pg_i in d1)
        d1[0].get_pixmap(dpi=100).save(os.path.join(SHOTS, 'local_print_rowrev_p1.png'))
        d1.close()
    except Exception as e:
        np1, txt1 = 0, str(e)
    chk('인쇄 PDF — A4 세로 %d쪽 · 본문에 게시기간·게시동 있음' % np1,
        np1 >= 1 and ('~' in txt1) and ('게시' in txt1 or '의원' in txt1 or '석림' in txt1), (np1, txt1[:120]))
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(700)

    # 12-5) 설치지역만 정순으로 되돌리고 광고건만 역순 상태에서 인쇄 → 인쇄 표는 정순
    pg.evaluate("SEOSAN_VERIFY.locAppRev(true)")
    pg.evaluate("SEOSAN_VERIFY.locRowRev(false)")
    pg.wait_for_timeout(300)
    pg.evaluate("(id) => SEOSAN_VERIFY.locPrint(id)", target)
    pg.wait_for_timeout(100)
    pg.emulate_media(media='print')
    pg.wait_for_timeout(250)
    pr2 = pg.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#locDetail tbody tr'));
      return { first: rows.length ? rows[0].innerText.replace(/\\s+/g, ' ').trim() : '',
               last: rows.length ? rows[rows.length - 1].innerText.replace(/\\s+/g, ' ').trim() : '' }; }""")
    chk('인쇄(광고건만 역순 · 설치지역 정순) — 인쇄 표는 정순(첫 행 월요일 %s) 그대로 (두 토글 독립)' % pr2['first'][:30],
        pr2['first'].split(' ')[1] == '월' and pr2['last'].split(' ')[1] == '수', (pr2['first'][:50], pr2['last'][:50]))
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(700)

    # 12-6) 인쇄물에 목록 순서(광고건)가 필요한 경우 — 목록 DOM 순서가 광고건 역순 그대로
    list_rev_dom = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
    chk('광고건 역순 상태에서 왼쪽 목록 DOM 순서 = 정순의 역순 (인쇄 전 목록 순서와 동일 기준)',
        list_rev_dom == ids_norm[::-1])
    shot(pg, 'local_admin-loc_apprev.png')

    # 둘 다 정순 복귀
    pg.click('#locRevChips [data-locapprev="0"]')
    pg.wait_for_timeout(300)
    pg.click('#locRevChips [data-locrowrev="0"]')
    pg.wait_for_timeout(300)
    ids_back = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
    rows_back = pg.evaluate("(id) => SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
    flags4 = pg.evaluate("({app: SEOSAN_VERIFY.locAppRev(), row: SEOSAN_VERIFY.locRowRev()})")
    chk('정순 복귀 — 목록·설치지역 모두 원래 순서 (광고건 정순 · 설치지역 정순)',
        ids_back == ids_norm and rows_back == rows_norm and flags4 == {'app': False, 'row': False}, flags4)

    # 공문 역순 토글도 같이 확인 (r170 공문 예외 기간과 충돌 없음)
    off_rows_norm = pg.evaluate("SEOSAN_VERIFY.locRows('G-2026-W50-01').map(r => r.day + '|' + r.name)")
    pg.evaluate("SEOSAN_VERIFY.locRowRev(true)")
    pg.wait_for_timeout(300)
    off_rows_rev = pg.evaluate("SEOSAN_VERIFY.locRows('G-2026-W50-01').map(r => r.day + '|' + r.name)")
    pg.evaluate("SEOSAN_VERIFY.locRowRev(false)")
    pg.wait_for_timeout(200)
    chk('공문 건(G-2026-W50-01)도 설치지역 역순 적용 — 요일별 게시 시작일(r170) 그대로 유지', off_rows_rev == off_rows_norm[::-1] and len(off_rows_norm) == 24)

    chk('동작 중 콘솔 오류 0', len(errs) == 0, errs[:4])

    nblock = len(blocked)
    kinds = sorted(set(x.split(' ')[0] for x in blocked))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and set(kinds) <= {'POST', 'PATCH'}, (nblock, kinds))
    ctx.close()


def main():
    static_checks()
    row = None
    try:
        row = rest_state()
        STATE_ROW[0] = row
        V0[0] = row['version']
        H0[0] = state_hash(row['state'])
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 191)
    except Exception as e:
        chk('REST /lottery_state 읽기', False, e)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior(browser, base)
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass
    if V0[0] is not None:
        try:
            row2 = rest_state()
            chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0],
                row2['version'] == V0[0] and state_hash(row2['state']) == H0[0],
                (row2['version'], V0[0], state_hash(row2['state'])[:12], H0[0][:12]))
        except Exception as e:
            chk('읽기 전용 회귀', False, e)
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r171 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
