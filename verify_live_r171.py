# -*- coding: utf-8 -*-
"""r171 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

  · 배포 app.js / admin-official.html / style.css r171 내용
  · 라이브 admin-draw — 공문 87면 · 구분 칩(전체 76/일반 62/공문 14) · 공문 배지 · 공문 칩 14건 · A4 접수대장 7,700원
  · 라이브 status — 12월 4주차 카드 "공문 87면"
  · 라이브 admin-report — 공문 14건 87매 · 인지대 1,017,000원
  · 라이브 admin-official — 접수대장·엑셀 공문 14건(87면) 읽기 전용 목록 · 지정서 모달
  · 라이브 게시지정서 — 시청 인지대 0원 (공문 면제)
  · 라이브 admin-loc — 광고건/설치지역 별도 역순 토글 독립 동작 · 인쇄 PDF
  · 콘솔 오류 0 · 공용 DB version·audit·state 해시 변화 없음 (비GET 요청 차단)

    python3 seosan-banner-lottery/_deploy/verify_live_r171.py
"""
import hashlib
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
VER = '20261225r171'
OUT = '/workspace/seosan-banner-lottery/evidence/r171'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
VOID = ['반려', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
APP_JS = '/workspace/seosan-banner-lottery/multipage/assets/app.js'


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


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def seats_of(a):
    if a.get('awardedQty') is not None:
        return int(a.get('awardedQty') or 0)
    ap = a.get('assignedPlaces') or []
    if ap:
        return len(ap)
    return int(a.get('qty') or 0) if a.get('assignedTo') else 0


def exp_week(state, wk):
    apps = [a for a in state['apps'] if (a.get('start') or '')[:10] == wk and a.get('status') != '반려']
    off = [a for a in apps if a.get('official') is True and a.get('status') not in VOID]
    offN = len(off)
    offS = sum(seats_of(a) for a in off)
    for o in (state.get('official') or []):
        if o.get('status') == 'active' and (o.get('week') or (o.get('start') or ''))[:10] == wk:
            offS += len(o.get('pids') or [])
        if o.get('week') == wk and o.get('status') != 'canceled':
            offN += 1
    return {'n': len(apps), 'qty': sum(int(a.get('qty') or 0) for a in apps), 'off': offS, 'offN': offN}


def exp_ledger_total(state, wk):
    t = 0
    for a in state['apps']:
        if (a.get('start') or '')[:10] != wk or a.get('status') == '반려':
            continue
        aw = seats_of(a)
        q = max(1, aw if aw > 0 else int(a.get('qty') or 0))
        t += (7700 if a.get('official') is True else 10700) * q
    return t


def exp_report(state, wk):
    gc = gs = oc = os_ = 0
    for a in state['apps']:
        if a.get('status') not in ('입고대기', '입고완료', '게시중', '잔여석확정') or (a.get('start') or '')[:10] != wk:
            continue
        s = seats_of(a)
        if s <= 0:
            continue
        if a.get('official') is True:
            oc += 1; os_ += s
        else:
            gc += 1; gs += s
    return {'genCount': gc, 'genSeats': gs, 'offCount': oc, 'offSeats': os_, 'city': gs * 3000,
            'amount': gs * 10700 + os_ * 7700}


def wait_sync(pg, timeout=40000):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online && !s.saving; }", timeout=timeout)
    except Exception:
        pass


def main():
    row0 = rest()
    v0 = row0['version']
    h0 = state_hash(row0['state'])
    a0 = rest_audit_top()
    print('server before: version %s · audit top id %s' % (v0, a0))
    e50 = exp_week(row0['state'], '2026-12-21')
    fee_total = exp_ledger_total(row0['state'], '2026-12-21')
    er = exp_report(row0['state'], '2026-12-21')
    print('expected 12-21:', e50, 'ledger total', fee_total, 'report', er)

    # 배포 정적 파일 내용 확인
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        chk('배포 app.js — r171 isOfficialApp/officialAppsOf · weekStatsOf(off += awardedOf) · drawKindOf official · reportRowsOf 공문 · officialFeeOf · offAppListHTML · locAppRev/locRowRev (ui.locRev 없음)',
            "function isOfficialApp(a) { return !!(a && a.official === true); }" in js
            and 'function officialAppsOf(week) {' in js and 'off += awardedOf(a);' in js and 'offN += offAppN;' in js
            and "function drawKindOf(a) { return isOfficialApp(a) ? 'official' :" in js
            and "if (ko.indexOf('(공문)') < 0) ko += '(공문)';" in js
            and 'out.official = isOfficialApp(a);' in js
            and 'function officialFeeOf(qty) { return FEE.official * Math.max(1, Number(qty) || 0); }' in js
            and 'function offAppListHTML(owk) {' in js
            and 'if (ui.locAppRev) list = list.slice().reverse();' in js and 'if (ui.locRowRev) out.reverse();' in js
            and 'data-locapprev' in js and 'data-locrowrev' in js and 'ui.locRev' not in js,
            len(js))
        with urllib.request.urlopen(BASE + 'admin-official.html?v=' + VER, timeout=60) as r:
            ao = r.read().decode('utf-8', 'replace')
        chk('배포 admin-official.html — #offAppBox · ?v=%s' % VER, 'id="offAppBox"' in ao and VER in ao)
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            al = r.read().decode('utf-8', 'replace')
        chk('배포 admin-loc.html — #locRevChips · app.js?v=%s' % VER, 'id="locRevChips"' in al and 'app.js?v=' + VER in al)
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            cs = r.read().decode('utf-8', 'replace')
        chk('배포 style.css — .loc-rev-grp · .loc-rev-lbl', '.loc-rev-grp{' in cs and '.loc-rev-lbl{' in cs)
    except Exception as e:
        chk('배포 파일 확인', False, e)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        blocked = []

        def guard(route):
            if route.request.method == 'GET':
                route.continue_()
            else:
                blocked.append(route.request.method + ' ' + route.request.url.split('?')[0])
                route.fulfill(status=200, content_type='application/json', body='[]')   # 서버로 보내지 않고 브라우저에서만 응답
        ctx.route(re.compile(r'/rest/v1/'), guard)
        errs = []
        pg = ctx.new_page()
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        os.makedirs(OUT, exist_ok=True)

        # ============ 1) admin-draw ============
        pg.goto(BASE + 'admin-draw.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(600)
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-draw — app.js?v=%s · 공용 서버 연결(v%s) · 저장 중 아님' % (VER, sync.get('version')),
            (VER in (src or '')) and sync.get('online') and not sync.get('saving') and sync.get('version') == v0, (src, sync.get('version')))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        ws = pg.evaluate("SEOSAN_VERIFY.weekStats('2026-12-21')")
        chk('라이브 weekStats 2026-12-21 — %d건 · %d매 · 공문 %d면 · 공문 %d건' % (e50['n'], e50['qty'], e50['off'], e50['offN']),
            ws['n'] == e50['n'] == 76 and ws['qty'] == e50['qty'] == 426 and ws['official'] == e50['off'] == 87
            and ws['officialN'] == e50['offN'] == 14 and ws['awarded'] == 415, (ws, e50))
        pg.evaluate("SEOSAN_VERIFY.setDrawWeek('2026-12-21')")
        pg.wait_for_timeout(600)
        dwi = pg.evaluate("document.querySelector('#drawWeekInfo').innerText")
        chk('라이브 #drawWeekInfo — 접수 76건 · 신청 426매 · 배정 415매 · 공문 87면',
            '접수 76건' in dwi and '배정 415매' in dwi and '공문 87면' in dwi, dwi[:200])
        chips = pg.evaluate("Array.from(document.querySelectorAll('#drawKindChips .chip')).map(b => b.innerText.replace(/\\s+/g,' ').trim())")
        chk('라이브 구분 칩 — 전체 76 · 일반 62 · 공문 14',
            any(x.startswith('전체') and '76' in x for x in chips) and any(x.startswith('일반') and '62' in x for x in chips)
            and any(x.startswith('공문') and '14' in x for x in chips), chips)
        if pg.evaluate("!!document.querySelector('#drawWeekTable [data-drawmore=\"1\"]')"):
            pg.click('#drawWeekTable [data-drawmore="1"]')
            pg.wait_for_timeout(500)
        badge = pg.evaluate("""() => { const tr = document.querySelector('#drawWeekTable tr[data-ledger="G-2026-W50-01"]');
          const tg = tr ? tr.querySelector('[data-kindtag]') : null;
          return { tag: tg ? tg.getAttribute('data-kindtag') : '', txt: tg ? tg.innerText.trim() : '',
            rows: document.querySelectorAll('#drawWeekTable tr[data-ledger]').length, off: document.querySelectorAll('#drawWeekTable tr[data-offledger]').length }; }""")
        chk('라이브 접수대장 — G-2026-W50-01 구분 배지 "공문" · 전체 76행 · 홈페이지 공문 행 0',
            badge['tag'] == 'official' and badge['txt'] == '공문' and badge['rows'] == 76 and badge['off'] == 0, badge)
        pg.screenshot(path=os.path.join(OUT, 'live_admin-draw_w50.png'))
        pg.click('#drawKindChips [data-drawkind="official"]')
        pg.wait_for_timeout(400)
        fo = pg.evaluate("({rows: document.querySelectorAll('#drawWeekTable tr[data-ledger]').length, tags: Array.from(new Set(Array.from(document.querySelectorAll('#drawWeekTable tr[data-ledger] [data-kindtag]')).map(e => e.getAttribute('data-kindtag'))))})")
        chk('라이브 공문 칩 필터 — 14건 · 모두 official', fo['rows'] == 14 and fo['tags'] == ['official'], fo)
        pg.click('#drawKindChips [data-drawkind=""]')
        pg.wait_for_timeout(400)
        wr = pg.evaluate("document.querySelector('#drawWeekResult').innerText")
        chk('라이브 #drawWeekResult — 공문 87면 · 참여 76건 · 배정 415매', '공문 87면' in wr and '참여 76건' in wr, wr[:200])
        ledger = pg.evaluate("SEOSAN_VERIFY.printSheet('ledger')")
        m = re.search(r'금액 합계 <b>([0-9,]+)원</b>', ledger)
        chk('라이브 A4 접수대장 — 184,800원(G-2026-W50-01) · 금액 합계 %s원 · 공문 7,700원 안내' % format(fee_total, ','),
            '184,800' in ledger and bool(m) and m.group(1) == format(fee_total, ',') and '공문 <b>87면</b>' in ledger
            and '공문(official) 건은 1매 7,700원' in ledger, (m.group(1) if m else None, format(fee_total, ',')))

        # ============ 2) status ============
        pg.goto(BASE + 'status.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        pg.evaluate("SEOSAN_VERIFY.setStatusWeek('2026-12-21')")
        pg.wait_for_timeout(600)
        st_txt = pg.evaluate("document.querySelector('#statusStats').innerText.replace(/\\s+/g, ' ')")
        chk('라이브 status 12월 4주차 카드 — "신청 426매 · 배정 415매 · 공문 87면" ("공문 0면" 아님)',
            '신청 426매' in st_txt and '배정 415매' in st_txt and '공문 87면' in st_txt and '공문 0면' not in st_txt, st_txt[:300])
        pg.screenshot(path=os.path.join(OUT, 'live_status_w50.png'))

        # ============ 3) admin-report ============
        pg.goto(BASE + 'admin-report.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        pg.evaluate("SEOSAN_VERIFY.setReportDate('2026-12-21')")
        pg.wait_for_timeout(600)
        rs = pg.evaluate("SEOSAN_VERIFY.reportSummary('2026-12-21')")
        rinfo = pg.evaluate("document.querySelector('#reportInfo').innerText")
        prev = pg.evaluate("document.querySelector('#reportPreview').textContent.replace(/\\s+/g, ' ')")
        prev_c = prev.replace(' ', '')
        chk('라이브 시청 신고 표지 — 공문 %d건 %d매 · 일반 %d건 %d매 · 인지대 %s원 · 금액 %s원' % (
            er['offCount'], er['offSeats'], er['genCount'], er['genSeats'], format(er['city'], ','), format(er['amount'], ',')),
            rs['offCount'] == er['offCount'] == 14 and rs['offSeats'] == er['offSeats'] == 87
            and rs['genCount'] == er['genCount'] == 62 and rs['genSeats'] == er['genSeats'] == 339
            and rs['city'] == er['city'] == 1017000 and rs['amount'] == er['amount'] == 4297200
            and ('인지대 ₩1,017,000원' in rinfo) and ('426매-87매(공문)=339매' in prev_c) and ('76건-14건(공문)=62건' in prev_c),
            (rs, rinfo, prev[:200]))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-report_w50.png'))

        # ============ 4) admin-official ============
        pg.goto(BASE + 'admin-official.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        n0 = pg.evaluate("document.querySelectorAll('#offAppBox tr[data-offapp]').length")
        nw0 = pg.evaluate("document.querySelector('#offWeekNow').innerText.replace(/\\s+/g, ' ')")
        chk('라이브 admin-official 기본 주차 — 읽기 전용 공문 목록 %d건 · #offWeekNow "공문 %d건" (0건 아님)' % (n0, n0),
            n0 >= 1 and ('공문 %d건' % n0) in nw0, (n0, nw0))
        pg.evaluate("SEOSAN_VERIFY.offWeekShow('2026-12-21')")
        pg.wait_for_timeout(700)
        oi = pg.evaluate("document.querySelector('#offInfo').textContent")
        box = pg.evaluate("""() => { const b = document.querySelector('#offAppBox');
          return { n: b ? b.querySelectorAll('tr[data-offapp]').length : 0, desig: b ? b.querySelectorAll('[data-desig]').length : 0,
            txt: b ? b.innerText.replace(/\\s+/g, ' ').slice(0, 300) : '',
            tbl: document.querySelector('#offTable').innerText.replace(/\\s+/g, ' ').slice(0, 120) }; }""")
        chk('라이브 admin-official 2026-12-21 — #offInfo "공문 14건 … 접수대장·엑셀 14건 87면 … 사전 배정 87면"',
            '공문 14건' in oi and '접수대장·엑셀 14건 87면' in oi and '사전 배정 87면' in oi, oi[:260])
        chk('라이브 읽기 전용 목록 — 접수대장·엑셀 공문 14건 (87면) · tr[data-offapp] 14 · 지정서 버튼 14 · 기존 #offTable 분리',
            box['n'] == 14 and box['desig'] == 14 and '접수대장·엑셀 공문 14건 (87면)' in box['txt'] and '읽기 전용' in box['txt']
            and '등록된 시청 공문 우선배정이 없습니다' in box['tbl'], (box['n'], box['txt'][:160], box['tbl']))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-official_w50.png'))
        pg.click('#offAppBox [data-desig="G-2026-W50-01"]')
        pg.wait_for_timeout(500)
        mt = pg.evaluate("document.querySelector('#modalBody') ? document.querySelector('#modalBody').innerText.replace(/\\s+/g, ' ') : ''")
        chk('라이브 지정서 모달(공문) — "시청 인지대 0원 (공문 면제)" · G-2026-W50-01', '현수막 게시 지정서' in mt and '시청 인지대 0원 (공문 면제)' in mt and 'G-2026-W50-01' in mt, mt[:200])
        pg.evaluate("document.querySelector('#modal [data-close]') ? document.querySelector('#modal [data-close]').click() : null")
        pg.wait_for_timeout(300)

        # ============ 5) 게시지정서 ============
        dd = pg.evaluate("SEOSAN_VERIFY.desigData('G-2026-W50-01')")
        des = pg.evaluate("SEOSAN_VERIFY.designation('G-2026-W50-01')")
        chk('라이브 게시지정서 G-2026-W50-01 — out.official true · 24매 · 시청 인지대 0원 (공문 면제)',
            dd and dd['official'] is True and dd['qty'] == 24 and '시청 인지대 0원 (공문 면제)' in des and '시청 인지대 3,000' not in des,
            (dd and dd.get('official'), dd and dd.get('qty')))

        # ============ 6) admin-loc 별도 역순 ============
        pg.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(600)
        pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-21')")
        pg.wait_for_timeout(500)
        chips_txt = pg.evaluate("""() => Array.from(document.querySelectorAll('#locRevChips .loc-rev-grp')).map(g => ({
          lbl: g.querySelector('.loc-rev-lbl') ? g.querySelector('.loc-rev-lbl').innerText.trim() : '',
          chips: Array.from(g.querySelectorAll('.chip')).map(c => c.innerText.trim()) }))""")
        chk('라이브 #locRevChips — 광고건 [↕ 정순][↕ 역순] · 설치지역 [↕ 정순][↕ 역순] 두 그룹',
            len(chips_txt) == 2 and chips_txt[0]['lbl'] == '광고건' and chips_txt[1]['lbl'] == '설치지역'
            and chips_txt[0]['chips'] == ['↕ 정순', '↕ 역순'] and chips_txt[1]['chips'] == ['↕ 정순', '↕ 역순'], chips_txt)
        ids_norm = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
        target = pg.evaluate("""() => { const V = window.SEOSAN_VERIFY, ids = V.locBaseIds();
          let best = '', bn = 0;
          ids.forEach(function (id) { const rows = V.locRows(id); const ds = new Set(rows.map(r => r.day));
            if (ds.size === 3 && rows.length > bn) { best = id; bn = rows.length; } });
          return best || ids[0]; }""")
        rows_norm = pg.evaluate("(id) => window.SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
        pg.evaluate("(id) => window.SEOSAN_VERIFY.locPick(id)", target)
        pg.wait_for_timeout(300)
        dom_norm = pg.evaluate("Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => tr.querySelectorAll('td')[1].innerText.trim())")

        pg.click('#locRevChips [data-locapprev="1"]')
        pg.wait_for_timeout(400)
        ids_app = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
        rows_app = pg.evaluate("(id) => window.SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
        dom_app = pg.evaluate("Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => tr.querySelectorAll('td')[1].innerText.trim())")
        cnt_app = pg.evaluate("document.querySelector('#locCount').textContent")
        head_app = pg.evaluate("document.querySelector('.loc-detail-head').innerText")
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_apprev.png'))
        chk('라이브 [광고건 ↕ 역순]만 — 목록 %d건 정확한 역순 · 설치지역 행은 정순 그대로 · 머리에 설치지역 역순 없음' % len(ids_norm),
            ids_app == ids_norm[::-1] and rows_app == rows_norm and dom_app == dom_norm
            and '(광고건 ↕ 역순)' in cnt_app and '설치지역 역순' not in head_app, (len(ids_app), cnt_app, rows_app[:1]))

        pg.click('#locRevChips [data-locapprev="0"]')
        pg.wait_for_timeout(300)
        pg.click('#locRevChips [data-locrowrev="1"]')
        pg.wait_for_timeout(400)
        ids_row = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
        rows_row = pg.evaluate("(id) => window.SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
        dom_row = pg.evaluate("Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => tr.querySelectorAll('td')[1].innerText.trim())")
        head_row = pg.evaluate("document.querySelector('.loc-detail-head').innerText")
        chk('라이브 [설치지역 ↕ 역순]만 — 설치지역 %d행 정확히 역순(첫 행 수 · 끝 행 월) · 목록은 정순 그대로 · 머리 "↕ 설치지역 역순"' % len(rows_norm),
            ids_row == ids_norm and rows_row == rows_norm[::-1] and dom_row == [x.split('|')[0] for x in rows_norm[::-1]]
            and rows_row[0].startswith('수|') and rows_row[-1].startswith('월|') and '설치지역 역순' in head_row
            and '(광고건 ↕ 역순)' not in pg.evaluate("document.querySelector('#locCount').textContent"),
            (rows_row[:2], dom_row[:3], head_row[-80:]))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_rowrev.png'))

        pg.click('#locRevChips [data-locapprev="1"]')
        pg.wait_for_timeout(400)
        ids_both = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
        rows_both = pg.evaluate("(id) => window.SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
        chk('라이브 둘 다 역순 — 목록 역순 + 설치지역 행 역순', ids_both == ids_norm[::-1] and rows_both == rows_norm[::-1])

        pg.evaluate("(id) => window.SEOSAN_VERIFY.locPrint(id)", target)
        pg.wait_for_timeout(120)
        pg.emulate_media(media='print')
        pg.wait_for_timeout(300)
        pr = pg.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#locDetail tbody tr'));
          return { n: rows.length, first: rows.length ? rows[0].innerText.replace(/\\s+/g, ' ').trim() : '',
            last: rows.length ? rows[rows.length - 1].innerText.replace(/\\s+/g, ' ').trim() : '',
            left: document.querySelector('.loc-left') ? getComputedStyle(document.querySelector('.loc-left')).display : 'none' }; }""")
        chk('라이브 인쇄(설치지역 역순) — 인쇄 표 %d행 역순(첫 행 수요일 · 끝 행 월요일) · 왼쪽 목록 숨김' % len(rows_norm),
            pr['n'] == len(rows_norm) and pr['first'].split(' ')[1] == '수' and pr['last'].split(' ')[1] == '월' and pr['left'] == 'none', pr)
        pdf = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
        pp = os.path.join(OUT, 'live_r171_loc_rowrev.pdf')
        open(pp, 'wb').write(pdf)
        try:
            import fitz
            d = fitz.open(pp)
            npg = d.page_count
            sz = (round(d[0].rect.width), round(d[0].rect.height))
            txt = ''.join(x.get_text() for x in d)
            d[0].get_pixmap(dpi=100).save(os.path.join(OUT, 'live_print_rowrev_p1.png'))
            d.close()
        except Exception as e:
            npg, sz, txt = 0, (0, 0), str(e)
        chk('라이브 인쇄 PDF — A4 세로 %s · %d쪽 · 게시기간 텍스트 있음' % (sz, npg),
            sz == (595, 842) and npg >= 1 and ('~' in txt and '/' in txt), (sz, npg))
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(700)

        pg.evaluate("window.SEOSAN_VERIFY.locRowRev(false)")
        pg.wait_for_timeout(300)
        rows_off = pg.evaluate("(id) => window.SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.period)", target)
        chk('라이브 설치지역 정순 복귀 (광고건 역순은 그대로) — 행이 원래 순서로 돌아옴 · 목록은 역순 유지',
            rows_off == rows_norm
            and pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))") == ids_norm[::-1])
        pg.evaluate("window.SEOSAN_VERIFY.locAppRev(false)")
        pg.wait_for_timeout(300)

        chk('라이브 동작 중 콘솔 오류 0', len(errs) == 0, errs[:5])
        chk('라이브 읽기 전용 — 비GET 요청 차단(%d건)' % len(blocked), len(blocked) >= 1 and all(b.split(' ')[0] in ('POST', 'PATCH') for b in blocked), blocked[:5])
        ctx.close()
        br.close()

    try:
        row1 = rest()
        a1 = rest_audit_top()
        chk('라이브 읽기 전용 회귀 — 공용 DB version %s 그대로 · state 해시 그대로 · 감사 로그 최신 id %s 그대로' % (v0, a0),
            row1['version'] == v0 and state_hash(row1['state']) == h0 and a1 == a0,
            (row1['version'], v0, state_hash(row1['state'])[:12], h0[:12], a1, a0))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r171 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
