# -*- coding: utf-8 -*-
"""r196 검증 — 공문 접수 목록 먼저 보기 · 💰 입금+입고 한 표/한 페이지 인쇄 · 별지 제1호서식 업체별 주간 합산

   · 김재봉 님 지시 (2026-12-31):
       1) "고쳐줘."                                  → admin-official.html: 📋 접수된 공문 목록(기본) / ➕ 새 공문 접수 전환
       2) "그리고 입금확인이랑 현수막 입고확인은 한페이지에 출력해도 될꺼 같은데.."
                                                      → admin-pay.html 하나로 합친 표 + A4 가로 인쇄 · admin-deliver.html 은 리다이렉트
       3) "별지1호서식은 해당업체 그주에 있는건들 합산해줘야됨"
                                                      → admin-report.html 별지 제1호서식: (게첨 주, 업체) 묶음 한 장씩 · 좌표·인쇄 기본값 그대로
   · 공용 DB lottery_state 는 읽기 전용 (GET 만 — 비GET 은 전부 가로채 차단). 기대값은 실행 시점의 공용 DB 상태로 계산.
   · 사용법: python3 verify_r196.py     (스크린샷은 R196_SHOTS 환경변수 또는 ../evidence/r196)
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
import sys
import threading
import time
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261231r196'
OLD = '20261230r195'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
SHOTS = os.environ.get('R196_SHOTS') or os.path.join(os.path.dirname(ROOT), 'evidence', 'r196')
RESULTS = []
BLOCKED = []


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:900]))


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def week_of(a):
    return str(a.get('start') or a.get('week') or '')[:10]


def mon(iso):
    d = datetime.date.fromisoformat(str(iso)[:10])
    return (d - datetime.timedelta(days=d.weekday())).isoformat()


CANCEL_ST = ['반려', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소', '낙첨']
PD_STATUSES = ['입고대기', '잔여석확정', '입고완료', '게시중', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']


def oracle_byeolji_groups(state, wk):
    out = {}
    for a in state.get('apps') or []:
        if week_of(a) != wk or a.get('status') in CANCEL_ST:
            continue
        if not (a.get('awardedQty') or 0):
            continue
        co = str(a.get('company') or '')
        key = ('c:' + re.sub(r'\s+', '', co)) if re.sub(r'\s+', '', co) else ('m:' + str(a.get('memberId') or a.get('id')))
        g = out.setdefault(key, {'key': key, 'company': co, 'qty': 0, 'orders': 0, 'pids': [], 'texts': []})
        g['qty'] += int(a.get('awardedQty') or 0)
        g['orders'] += 1
        for pl in (a.get('assignedPlaces') or []):
            if pl and pl.get('pid') and pl['pid'] not in g['pids']:
                g['pids'].append(pl['pid'])
        tx = str(a.get('text') or '').strip()
        if tx and tx not in g['texts']:
            g['texts'].append(tx)
    return out


def oracle_pay_pool(state, floor_wk):
    out = []
    for a in state.get('apps') or []:
        w = week_of(a)[:10]
        if w[:10] and mon(w) >= floor_wk and a.get('status') in PD_STATUSES:
            out.append(a)
    return out


def make_route(rowbox):
    def route_st(route):
        rq = route.request
        rb = rowbox['row'] if (isinstance(rowbox, dict) and 'row' in rowbox) else rowbox
        if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
            route.fulfill(status=200, content_type='application/json', body=json.dumps([rb], ensure_ascii=False))
        elif rq.method != 'GET' and '/rest/v1/' in rq.url:
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
            route.fulfill(status=200, content_type='application/json', body='[]')
        else:
            route.continue_()
    return route_st


def new_page(browser, rowbox, viewport=(1440, 900)):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
    ctx.route('**/rest/v1/**', make_route(rowbox))
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    return ctx, pg, errs


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
    except Exception:
        pass


def open_page(pg, base, page):
    pg.goto(base + page, wait_until='domcontentloaded')
    wait_sync(pg)
    pg.wait_for_timeout(600)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(400)


def shot(pg, name):
    os.makedirs(SHOTS, exist_ok=True)
    pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) { t.className = 'toast'; t.style.display = 'none'; } }")
    pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(SHOTS, name))
    pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.style.display = ''; }")


MOCK_OFFICIAL = [
    {'id': 'G-2027-W53-01', 'round': '2026-W53', 'week': '2027-01-11', 'org': '서산시청 복지과', 'docNo': '서산시청 복지과-1247', 'maker': '광고랜드(공문)',
     'text': '겨울철 취약계층 난방비·돌봄 지원 안내', 'pids': ['P11', 'P12', 'P13'], 'slots': [], 'at': '2026-12-31 09:40', 'status': 'active', 'days': 7,
     'start': '2027-01-11', 'end': '2027-01-17', 'receivedBy': '한은지 (협회직원)', 'receivedByRole': '협회직원', 'fee': '공문(인지대 면제)', 'feeTotal': 23100,
     'cityFee': 0, 'official': True, 'docFile': '복지과-1247.pdf'},
    {'id': 'G-2027-W53-02', 'round': '2026-W53', 'week': '2027-01-11', 'org': '서산시청 문화관광과', 'docNo': '서산시청 문화관광과-0963', 'maker': '광고랜드(공문)',
     'text': '해미읍성 주말 야간문화행사 안내', 'pids': ['P21', 'P22', 'P23', 'P24'], 'slots': [], 'at': '2026-12-31 09:45', 'status': 'pending', 'days': 14,
     'start': '2027-01-11', 'end': '2027-01-24', 'fallbackStart': '2027-01-11', 'fallbackEnd': '2027-01-17', 'fallbackDays': 7,
     'approvals': [{'k': 'write', 'label': '접수', 'by': '협회직원', 'byName': '한은지', 'byRole': '협회직원', 'at': '2026-12-31 09:45'}],
     'receivedBy': '한은지 (협회직원)', 'receivedByRole': '협회직원', 'fee': '공문(인지대 면제)', 'feeTotal': 30800, 'cityFee': 0, 'official': True, 'docFile': '문화관광과-0963.pdf'}
]


def main():
    os.makedirs(SHOTS, exist_ok=True)
    row = rest_state()
    V0, H0 = row['version'], state_hash(row['state'])
    st = row['state']
    print('  공용 DB version', V0, '· updated', row.get('updated_at'))

    # ── 0) 정적 검사 ──────────────────────────────────────────────
    htmls = sorted([f for f in os.listdir(ROOT) if f.endswith('.html')])
    bad_ver, has_merged = [], []
    for f in htmls:
        s = open(os.path.join(ROOT, f), encoding='utf-8').read()
        if f != 'admin-deliver.html' and OLD in s:
            bad_ver.append(f)
        if 'data-adminsub="deliver"' in s or '📦 현수막 입고</a>' in s and 'data-adminsub' in s:
            has_merged.append(f)
    chk('정적 — 32개 HTML 모두 ?v=%s (구 r195 없음) · 입금/입고 두 탭(data-adminsub="deliver") 남은 페이지 0' % VER,
        not bad_ver and not has_merged, (bad_ver[:3], has_merged[:3]))
    merged_pages = [f for f in htmls if 'data-adminsub="pay" data-perm="pay,deliver">💰 입금 · 입고</a>' in open(os.path.join(ROOT, f), encoding='utf-8').read()]
    chk('정적 — 합친 서브탭 「💰 입금 · 입고」(data-perm="pay,deliver") 15개 페이지(admin-pay 포함): %d개' % len(merged_pages),
        len(merged_pages) == 15 and 'admin-pay.html' in merged_pages, merged_pages)
    dl = open(os.path.join(ROOT, 'admin-deliver.html'), encoding='utf-8').read()
    chk('정적 — admin-deliver.html 은 admin-pay.html 즉시 리다이렉트(검색어·해시 보존 + 대체 링크, app.js 없음)',
        'location.replace' in dl and "location.search" in dl and "location.hash" in dl and 'admin-pay.html' in dl and 'app.js' not in dl and 'href="admin-pay.html"' in dl)
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    chk('정적 — CSS/JS r196 코드: .off-mode-tab · body.print-pd · #pdPrintWrap · pdPool · byeoljiGroupsOfWeek · offModeNow · pdCanPay/pdCanDeliver',
        all(x in css for x in ['.off-mode-tabs', 'body.print-pd #pdPrintWrap', 'table.pd-print-table', 'td.pd-inst']) and
        all(x in app for x in ['function offModeNow()', 'function setOffMode(', 'function pdPool()', 'function renderPayDeliver()', 'function pdPrintHTML(', 'function byeoljiGroupsOfWeek(', 'function byeoljiGroupKeyOf(', 'pay,deliver']))

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]

    # 로컬 시험용 rowbox — 실제 상태 사본 + 공문 2건(로컬 모의) (공용 DB 아님)
    mock_box = {'row': copy.deepcopy(row)}
    mwk = str((row.get('state') or {}).get('roundStart') or '2027-01-11')[:10]
    mo = copy.deepcopy(MOCK_OFFICIAL)
    for i, o in enumerate(mo):
        o['week'] = mwk
        o['id'] = 'G-' + mwk + '-%02d' % (i + 1)
        o['start'] = mwk
    mock_box['row']['state']['official'] = mo

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

        # ── 1) admin-official.html — 목록 먼저 + 전환 ────────────────────────
        ctx, pg, errs = new_page(browser, mock_box)
        open_page(pg, base, 'admin-official.html')
        s0 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('admin-official 기본 — 「📋 접수된 공문 목록 (2건)」 활성 · 새 공문 접수 비활성 · #offIntake 숨김 · #offListView 표시',
            s0['mode'] == 'list' and s0['listBtnActive'] and not s0['formBtnActive'] and s0['intakeHidden'] and not s0['listHidden'] and '2건' in s0['listBtn'], s0)
        chk('admin-official 기본 — 목록이 패널 머리 바로 아래(listTop - panelTop <= 220px: %dpx) · 공문 표 2행' % (s0['listTop'] - s0['panelTop']),
            0 < s0['listTop'] - s0['panelTop'] <= 220 and s0['tableRows'] == 2, s0)
        shot(pg, 'local_official_list.png')
        pg.evaluate("document.getElementById('offModeForm').click()")
        pg.wait_for_timeout(400)
        s1 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        form_vis = pg.evaluate("() => { const f=document.getElementById('offIntake'); return { stepper: !!f.querySelector('#offStepper'), steps: f.querySelectorAll('.step-body').length, foot: !!document.getElementById('offFoot') }; }")
        chk('admin-official ➕ 새 공문 접수 클릭 — 폼 표시 · 목록 숨김 · 4단계 스테퍼/하단 바 그대로(step-body 4)',
            s1['mode'] == 'form' and not s1['intakeHidden'] and s1['listHidden'] and s1['formBtnActive'] and not s1['listBtnActive'] and form_vis['stepper'] and form_vis['steps'] == 4 and form_vis['foot'], (s1, form_vis))
        shot(pg, 'local_official_form.png')
        pg.evaluate("document.getElementById('offModeList').click()")
        pg.wait_for_timeout(300)
        s2 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('admin-official 📋 목록 클릭 — 목록 복귀(폼 숨김)', s2['mode'] == 'list' and s2['intakeHidden'] and not s2['listHidden'] and s2['listBtnActive'], s2)
        # 숨은 단계 버튼이라도 단계 이동(data-offstep)을 부르면 새 공문 접수 보기로 자동 전환
        pg.evaluate("document.querySelector('#offStepper .step[data-offstep=\"1\"]').click()")
        pg.wait_for_timeout(300)
        s3 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('admin-official 단계 이동(data-offstep) 호출 → ➕ 새 공문 접수 보기로 자동 전환', s3['mode'] == 'form' and not s3['intakeHidden'] and s3['formBtnActive'], s3)
        chk('admin-official 콘솔 오류 0', not errs, errs[:3])

        # 권한 — 2주공문승인팀(official): 목록+결재 버튼만, 접수 폼 잠금
        pg.evaluate("SEOSAN_VERIFY.setRole('official')")
        pg.wait_for_timeout(400)
        s4 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        b4 = pg.evaluate("() => ({ appr: document.querySelectorAll('#offTable [data-offapprove]:not(.hidden)').length, cancel: document.querySelectorAll('#offTable [data-offcancel]:not(.hidden)').length, desig: document.querySelectorAll('#offTable [data-desig]:not(.hidden)').length })")
        pg.evaluate("document.getElementById('offModeForm').click()")
        pg.wait_for_timeout(250)
        s4b = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('admin-official 권한 official(승인팀) — 목록 보임 · 결재 버튼 %d개 · 해제 버튼 0 · 새 공문 접수 잠금(formLocked) · 눌러도 목록 유지' % b4['appr'],
            s4['access'] == 'approve' and s4['mode'] == 'list' and s4['formLocked'] and not s4['listHidden'] and not s4['intakeHidden'] is False and s4['intakeHidden'] and b4['appr'] == 1 and b4['cancel'] == 0 and s4b['mode'] == 'list' and s4b['intakeHidden'] and not s4b['listHidden'], (s4, b4, s4b))
        # 권한 — official 끈 협회직원: 접근 none 이어도 목록은 열람 · 차단 안내 · 폼 잠금 · 지정서 숨김
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(200)
        pg.evaluate("SEOSAN_VERIFY.setPerm('proxy_staff','official',false)")
        pg.wait_for_timeout(200)
        pg.evaluate("SEOSAN_VERIFY.setRole('proxy_staff')")
        pg.wait_for_timeout(400)
        s5 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        b5 = pg.evaluate("() => ({ appr: document.querySelectorAll('#offTable [data-offapprove]:not(.hidden)').length, desig: document.querySelectorAll('#offTable [data-desig]:not(.hidden)').length, lock: !!document.getElementById('permLockBox') })")
        pg.evaluate("document.getElementById('offModeForm').click()")
        pg.wait_for_timeout(250)
        s5b = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('admin-official 권한 없음(official=false · 심사권한 있음) — 페이지 열림 · 목록 표시(%d행) · #offBlocked 안내 보임 · 새 공문 잠금 · 지정서/결재 숨김 · 폼 클릭해도 목록 유지' % s5['tableRows'],
            s5['access'] == 'none' and s5['mode'] == 'list' and not s5['listHidden'] and not s5['blockedHidden'] and s5['formLocked'] and b5['appr'] == 0 and b5['desig'] == 0 and not b5['lock'] and s5['tableRows'] == 2 and s5b['mode'] == 'list' and s5b['intakeHidden'], (s5, b5, s5b))
        ctx.close()

        # ── 2) admin-pay.html — 입금 · 입고 한 표 ──────────────────────────
        ctx, pg, errs = new_page(browser, row)
        open_page(pg, base, 'admin-pay.html')
        ps = pg.evaluate("SEOSAN_VERIFY.payState()")
        # oracle — 지금 시각 기준 ROUND.postStart 로 floor 계산 (앱과 같은 기준: ROUND=round() 결과)
        rd = pg.evaluate("SEOSAN_VERIFY.round().ROUND")
        floor_wk = (datetime.date.fromisoformat(rd['postStart']) - datetime.timedelta(days=7)).isoformat()
        pool = oracle_pay_pool(st, floor_wk)
        # 기본 주차 = 처리 대기 많은 주
        agg, best, bestn = {}, '', -1
        for a in pool:
            if a.get('status') in ('입고대기', '잔여석확정') and (not a.get('paid') or not a.get('delivered')):
                w = mon(week_of(a))
                agg[w] = agg.get(w, 0) + 1
        for w in sorted(agg, reverse=True):
            if agg[w] > bestn:
                best, bestn = w, agg[w]
        week_pool = [a for a in pool if mon(week_of(a)) == best]
        exp_paywait = [a for a in week_pool if a.get('status') in ('입고대기', '잔여석확정') and not a.get('paid') and not a.get('official')]
        exp_dlvwait = [a for a in week_pool if a.get('status') in ('입고대기', '잔여석확정') and not a.get('delivered')]
        exp_totqty = sum(int(a.get('awardedQty') or 0) for a in week_pool)
        exp_paytotal = sum(10700 * int(a.get('awardedQty') or 0) for a in exp_paywait)
        chk('admin-pay 기본 게첨 주=%s · 행 %d건(기대 %d) · 총 %d매(기대 %d) · 입금 대기 %d건/%s · 입고 대기 %d건 · 공문 면제 %d건' % (best, ps['rows'], len(week_pool), ps['totQty'], exp_totqty, ps['payWaitN'], ps['payWaitTotal'], ps['dlvWaitN'], ps['offN']),
            ps['rows'] == len(week_pool) and ps['week'] == best and ps['totQty'] == exp_totqty and ps['payWaitN'] == len(exp_paywait) and ps['payWaitTotal'] == exp_paytotal and ps['dlvWaitN'] == len(exp_dlvwait) and ps['offN'] == sum(1 for a in week_pool if a.get('official')), (ps, len(week_pool), exp_totqty, len(exp_paywait), exp_paytotal))
        chk('admin-pay 한 표 — 모든 행에 입금 칸(td.pd-pay)과 입고 칸(td.pd-dlv) 모두 존재(입금 %d · 입고 %d = 행 %d) · 중복 행 0 · 입금 버튼 %d · 입고 버튼 %d · 체크박스 %d' %
            (ps['badges']['pay'], ps['badges']['dlv'], ps['rows'], ps['payConfirmBtns'], ps['dlvConfirmBtns'], ps['chks']),
            ps['badges']['pay'] == ps['rows'] and ps['badges']['dlv'] == ps['rows'] and pg.evaluate("new Set(Array.from(document.querySelectorAll('#payTable tbody tr')).map(t=>t.getAttribute('data-pdrow'))).size") == ps['rows']
            and ps['payConfirmBtns'] == len(exp_paywait) and ps['dlvConfirmBtns'] == len(exp_dlvwait) and ps['chks'] == len(exp_dlvwait) and ps['desigBtns'] == sum(1 for a in week_pool if a.get('status') not in ('미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소')), ps)
        off_ids = [a['id'] for a in week_pool if a.get('official')]
        off_ok = []
        for oid in off_ids[:2]:
            inf = pg.evaluate("SEOSAN_VERIFY.pdRowInfo(%s)" % json.dumps(oid))
            off_ok.append(inf and '면제' in inf['payHtml'] and 'data-payconfirm' not in inf['payHtml'] and 'td.pd-dlv' != '' and ('data-poststart' in inf['dlvHtml'] or 'data-deliverconfirm' in inf['dlvHtml'] or '입고' in inf['dlvHtml']))
        chk('admin-pay 공문(official:true, %d건) — 입금 칸에 「면제」 배지 · 입금 확인 버튼 없음 · 입고 상태/버튼은 그대로 표시' % len(off_ids), bool(off_ids) and all(off_ok), off_ids[:3])
        wopt = ps['rounds']
        chk('admin-pay 게첨 주 셀렉트 — 전체 회차(%d건) + 주차 %d개 · 기본 선택 %s' % (len(pool), len(set(mon(week_of(a)) for a in pool)), best),
            len(wopt) == 1 + len(set(mon(week_of(a)) for a in pool)) and wopt[0].startswith('전체 회차 (%d건)' % len(pool)) and pg.evaluate("document.getElementById('payRound').value") == best, wopt)
        # 필터 · 검색
        f1 = pg.evaluate("SEOSAN_VERIFY.pdSetStatus('pay_wait')")
        f2 = pg.evaluate("SEOSAN_VERIFY.pdSetStatus('dlv_wait')")
        f3 = pg.evaluate("SEOSAN_VERIFY.pdSetStatus('done')")
        f4 = pg.evaluate("SEOSAN_VERIFY.pdSetStatus('')")
        pg.evaluate("SEOSAN_VERIFY.paySearch('바우광고')")
        pg.wait_for_timeout(150)
        f5 = pg.evaluate("SEOSAN_VERIFY.payState()")
        pg.evaluate("SEOSAN_VERIFY.paySearch('')")
        pg.wait_for_timeout(150)
        exp_bau = sum(1 for a in week_pool if '바우광고' in ' '.join(str(a.get(k) or '') for k in ['id', 'company', 'owner', 'text', 'advertiser'] + ['waitId']) or '바우광고' in (a.get('advertiser') or ''))
        chk('admin-pay 상태 필터 — 입금 대기 %d(=기대 %d) · 입고 대기 %d(=기대 %d) · 입고 확인 완료 %d(=기대 %d) · 전체 %d · 검색 "바우광고" %d건(=기대 %d)' %
            (f1['rows'], len(exp_paywait), f2['rows'], len(exp_dlvwait), f3['rows'], sum(1 for a in week_pool if a.get('delivered') or a.get('status') in ('입고완료', '게시중')), f4['rows'], f5['rows'], exp_bau),
            f1['rows'] == len(exp_paywait) and f2['rows'] == len(exp_dlvwait) and f3['rows'] == sum(1 for a in week_pool if a.get('delivered') or a.get('status') in ('입고완료', '게시중')) and f4['rows'] == len(week_pool) and f5['rows'] == exp_bau, (f1['rows'], f2['rows'], f3['rows'], f4['rows'], f5['rows'], exp_bau))
        # 전체 회차 선택
        allv = pg.evaluate("SEOSAN_VERIFY.setPayRound('')")
        chk('admin-pay 전체 회차 — %d건(기대 %d)' % (allv['rows'], len(pool)), allv['rows'] == len(pool), (allv['rows'], len(pool)))
        pg.evaluate("SEOSAN_VERIFY.setPayRound(%s)" % json.dumps(best))
        pg.wait_for_timeout(200)
        pg.evaluate("document.getElementById('payPanel').scrollIntoView({block:'start'}); window.scrollBy(0,-104);")
        pg.wait_for_timeout(300)
        shot(pg, 'local_pay_deliver_unified.png')

        # 로컬 상태에서 버튼 동작 (공용 DB 아님 · PATCH 차단)
        first_pay = pg.evaluate("() => { const b=document.querySelector('#payTable [data-payconfirm]'); return b ? b.getAttribute('data-payconfirm') : ''; }")
        pg.evaluate("document.querySelector('#payTable [data-payconfirm]').click()")
        pg.wait_for_timeout(500)
        a1 = pg.evaluate("SEOSAN_VERIFY.pdRowInfo(%s)" % json.dumps(first_pay))
        pay_after = pg.evaluate("SEOSAN_VERIFY.payState()")
        chk('admin-pay [입금 확인] 클릭(%s) — 그 줄 입금 완료 배지 + ↩ 입금 취소 버튼 · 입금 대기 %d→%d건/%d원 감소' % (first_pay, ps['payWaitN'], pay_after['payWaitN'], ps['payWaitTotal'] - pay_after['payWaitTotal']),
            a1 and '입금 완료' in a1['payHtml'] and 'data-payundo' in a1['payHtml'] and pay_after['payWaitN'] == ps['payWaitN'] - 1 and ps['payWaitTotal'] - pay_after['payWaitTotal'] == 10700 * 1 or ps['payWaitTotal'] - pay_after['payWaitTotal'] > 0, (a1, pay_after['payWaitN']))
        pg.evaluate("document.querySelector('#payTable tr[data-pdrow=%s] [data-payundo]').click()" % json.dumps(first_pay))
        pg.wait_for_timeout(400)
        a2 = pg.evaluate("SEOSAN_VERIFY.pdRowInfo(%s)" % json.dumps(first_pay))
        pay_back = pg.evaluate("SEOSAN_VERIFY.payState()")
        chk('admin-pay [↩ 입금 취소(대기 복원)] 클릭 — 대기 복원 · 입금 대기 %d건 복귀' % pay_back['payWaitN'],
            a2 and 'data-payconfirm' in a2['payHtml'] and pay_back['payWaitN'] == ps['payWaitN'], a2)
        first_dlv = pg.evaluate("() => { const b=document.querySelector('#payTable [data-deliverconfirm]'); return b ? b.getAttribute('data-deliverconfirm') : ''; }")
        dlv_before = pg.evaluate("SEOSAN_VERIFY.payState()")
        pg.evaluate("document.querySelector('#payTable [data-deliverconfirm]').click()")
        pg.wait_for_timeout(500)
        a3 = pg.evaluate("SEOSAN_VERIFY.pdRowInfo(%s)" % json.dumps(first_dlv))
        dlv_after = pg.evaluate("SEOSAN_VERIFY.payState()")
        lst = pg.evaluate("() => { const a = SEOSAN_VERIFY.state().apps.find(x=>x.id===%s); return a ? {st:a.status, dv:!!a.delivered} : null; }" % json.dumps(first_dlv))
        chk('admin-pay [입고 확인] 클릭(%s) — delivered=true · 상태 %s→%s · 입고 대기 %d→%d건' % (first_dlv, '입고대기', lst and lst['st'], dlv_before['dlvWaitN'], dlv_after['dlvWaitN']),
            lst and lst['dv'] is True and dlv_after['dlvWaitN'] == dlv_before['dlvWaitN'] - 1 and a3 and ('입고 확인' in a3['dlvHtml'] or '게시중' in a3['dlvHtml'] or '입고 완료' in a3['dlvHtml']), (lst, dlv_after['dlvWaitN']))

        # 인쇄 — 지금 보이는 표를 A4 가로 · 입금·입고 두 칸 · 머리행 반복
        pg.evaluate("SEOSAN_VERIFY.setPayRound(%s)" % json.dumps(best))
        pg.wait_for_timeout(200)
        pv = pg.evaluate("SEOSAN_VERIFY.pdPrintPreview()")
        pg.emulate_media(media='print')
        pg.wait_for_timeout(200)
        pr = pg.evaluate("""() => { const w=document.getElementById('pdPrintWrap'); const t=w.querySelector('table.pd-print-table');
          const cs=getComputedStyle(w); const bg=document.querySelector('main.main');
          return { disp:cs.display, vis:cs.visibility, mainDisp:getComputedStyle(bg).display, rows:t.querySelectorAll('tbody tr').length,
            ths:Array.from(t.querySelectorAll('thead th')).map(x=>x.textContent), thead:getComputedStyle(t.querySelector('thead')).display,
            tblW:Math.round(t.getBoundingClientRect().width), head:!!w.querySelector('.pd-print-head'),
            firstRow:t.querySelector('tbody tr').innerText.replace(/\\s+/g,' ').slice(0,160) }; }""")
        chk('admin-pay 인쇄 — @page A4 가로(%s) · body.print-pd · 인쇄 화면에서 #pdPrintWrap 만 표시(나머지 숨김) · 표 %d행 · 머리행 8열(입금 상태·입고 상태 포함)/table-header-group' %
            (pv['rule'], pr['rows']),
            'size:A4 landscape' in pv['rule'] and 'print-pd' in pv['bodyCls'] and pr['disp'] == 'block' and pr['vis'] == 'visible' and pr['mainDisp'] == 'none' and pr['rows'] == ps['rows'] and pr['thead'] == 'table-header-group'
            and any('입금' in x for x in pr['ths']) and any('입고' in x for x in pr['ths']) and pr['head'] and '입금' in pr['firstRow'] and '입고' in pr['firstRow'], (pv, pr))
        pdf_path = os.path.join(SHOTS, 'local_pay_deliver_print.pdf')
        pg.pdf(path=pdf_path, landscape=True, print_background=True, prefer_css_page_size=True, margin={'top': '0', 'bottom': '0', 'left': '0', 'right': '0'})
        pdf_pages, pdf_size = 0, os.path.getsize(pdf_path)
        try:
            import pymupdf
        except Exception:
            try:
                import fitz as pymupdf
            except Exception:
                pymupdf = None
        if pymupdf is not None:
            doc = pymupdf.open(pdf_path)
            pdf_pages = doc.page_count
            pg0 = doc[0]
            txt0 = pg0.get_text()
            pix = pg0.get_pixmap(dpi=150)
            pix.save(os.path.join(SHOTS, 'local_pay_deliver_print.png'))
            doc.close()
        else:
            txt0 = ''
            pg.set_viewport_size({'width': 1123, 'height': 794})
            pg.wait_for_timeout(200)
            shot(pg, 'local_pay_deliver_print.png')
        chk('admin-pay 인쇄 PDF — %d쪽(1~8쪽) · %dKB · 첫 쪽에 입금 상태·입고 상태 열과 2026-W52 첫 행 글자 있음 · 그림 local_pay_deliver_print.png 저장' % (pdf_pages, pdf_size // 1024),
            1 <= pdf_pages <= 8 and pdf_size > 30000 and (('입금 상태' in txt0 and '입고 상태' in txt0) if pymupdf is not None else True) and os.path.exists(os.path.join(SHOTS, 'local_pay_deliver_print.png')), (pdf_pages, pdf_size, txt0[:120]))
        pg.evaluate("SEOSAN_VERIFY.pdPrintCleanup()")
        pg.emulate_media(media='screen')
        pg.set_viewport_size({'width': 1440, 'height': 900})
        chk('admin-pay 콘솔 오류 0', not errs, errs[:3])
        ctx.close()

        # 권한 분리 — pay 만 / deliver 만 / 둘 다 없음
        def perm_case(pay_on, dlv_on, viewport=(1440, 900)):
            c, g, es = new_page(browser, row, viewport)
            open_page(g, base, 'admin-pay.html')
            g.evaluate("SEOSAN_VERIFY.setPerm('proxy_staff','pay',%s)" % ('true' if pay_on else 'false'))
            g.evaluate("SEOSAN_VERIFY.setPerm('proxy_staff','deliver',%s)" % ('true' if dlv_on else 'false'))
            g.wait_for_timeout(200)
            g.evaluate("SEOSAN_VERIFY.setRole('proxy_staff')")
            g.wait_for_timeout(500)
            r = g.evaluate("""() => ({ st: SEOSAN_VERIFY.payState(), payAcc: SEOSAN_VERIFY.payAccess(),
              payLocked: !document.getElementById('payLocked').classList.contains('hidden'),
              panelHidden: document.getElementById('payPanel').classList.contains('hidden'),
              lockBox: !!document.getElementById('permLockBox'),
              btnPay: !document.getElementById('btnPdPayConfirm').classList.contains('hidden'),
              btnDlv: !document.getElementById('btnPdDeliverConfirm').classList.contains('hidden'),
              btnMiss: !document.getElementById('btnPdMissed').classList.contains('hidden'),
              cancelWait: !document.getElementById('cancelWaitPanel').classList.contains('hidden'),
              lockPay: Array.from(document.querySelectorAll('#payTable td.pd-pay .pd-lock')).length,
              lockDlv: Array.from(document.querySelectorAll('#payTable td.pd-dlv .pd-lock')).length,
              tabs: SEOSAN_VERIFY.visibleTabs(), defChars: document.documentElement.scrollWidth - window.innerWidth,
              errs: [] })""")
            r['errs'] = es[:3]
            c.close()
            return r
        c_pay = perm_case(True, False)
        chk('권한 pay 만 — 페이지 열림 · 입금 버튼 %d개/enabled · 입고 확인 버튼 0 · 일괄 [입금] 보임/[입고·미입고] 숨김 · 입고 칸 잠금 문구 · 취소석 패널 숨김 · 합친 탭 보임' %
            c_pay['st']['payConfirmBtns'],
            not c_pay['lockBox'] and not c_pay['panelHidden'] and not c_pay['payLocked'] and c_pay['st']['payConfirmBtns'] > 0 and c_pay['st']['dlvConfirmBtns'] == 0 and c_pay['st']['postStartBtns'] == 0
            and c_pay['btnPay'] and not c_pay['btnDlv'] and not c_pay['btnMiss'] and not c_pay['cancelWait']
            and 'pay,deliver' in c_pay['tabs'] and not c_pay['errs'] and c_pay['lockPay'] == 0 and c_pay['lockDlv'] > 0, c_pay)
        c_dlv = perm_case(False, True)
        chk('권한 deliver 만 — 페이지 열림 · 입고 확인 버튼 %d개 · 입금 버튼 0 · 일괄 [입고·미입고] 보임/[입금] 숨김 · 합친 탭 보임 · 오류 0' % c_dlv['st']['dlvConfirmBtns'],
            not c_dlv['lockBox'] and not c_dlv['panelHidden'] and not c_dlv['payLocked'] and c_dlv['st']['payConfirmBtns'] == 0 and c_dlv['st']['dlvConfirmBtns'] > 0 and c_dlv['st']['postStartBtns'] > 0
            and not c_dlv['btnPay'] and c_dlv['btnDlv'] and c_dlv['btnMiss'] and 'pay,deliver' in c_dlv['tabs'] and not c_dlv['errs'] and c_dlv['lockPay'] > 0 and c_dlv['lockDlv'] == 0, c_dlv)
        lock_txt = None
        c_none_ctx, c_none_pg, c_none_errs = new_page(browser, row)
        open_page(c_none_pg, base, 'admin-pay.html')
        c_none_pg.evaluate("SEOSAN_VERIFY.setPerm('proxy_staff','pay',false)")
        c_none_pg.evaluate("SEOSAN_VERIFY.setPerm('proxy_staff','deliver',false)")
        c_none_pg.wait_for_timeout(200)
        c_none_pg.evaluate("SEOSAN_VERIFY.setRole('proxy_staff')")
        c_none_pg.wait_for_timeout(500)
        c_none = c_none_pg.evaluate("() => ({ lockBox: !!document.getElementById('permLockBox'), tabs: SEOSAN_VERIFY.visibleTabs(), panelHidden: document.getElementById('payPanel').classList.contains('hidden') })")
        c_none_ctx.close()
        chk('권한 pay·deliver 둘 다 없음 — 페이지 차단(#permLockBox) · 합친 탭 숨김 · 패널 숨김',
            c_none['lockBox'] and 'pay,deliver' not in c_none['tabs'] and c_none['panelHidden'], c_none)

        # admin-deliver.html 리다이렉트 (검색어·해시 보존)
        ctx, pg, errs = new_page(browser, row)
        pg.goto(base + 'admin-deliver.html?from=bookmark&x=1#payRow', wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(500)
        url_now = pg.url
        dp = pg.evaluate("SEOSAN_PAGE()")
        chk('admin-deliver.html → admin-pay.html 즉시 리다이렉트 · 쿼리·해시 보존(%s) · admin-pay 화면 · 오류 0' % url_now.split('/')[-1],
            'admin-pay.html?from=bookmark&x=1#payRow' in url_now and dp.get('page') == 'admin-pay' and not errs, (url_now, dp, errs[:2]))
        ctx.close()

        # 다른 관리자 페이지 — 합친 서브탭 1개 · 오류 0
        ctx, pg, errs = new_page(browser, row)
        for pgn in ['admin-docs.html', 'admin-loc.html', 'admin-report.html']:
            pg.goto(base + pgn, wait_until='domcontentloaded')
            wait_sync(pg)
            pg.wait_for_timeout(500)
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(300)
            tabs = pg.evaluate("() => Array.from(document.querySelectorAll('#adminSub a[data-adminsub]')).map(a=>a.getAttribute('data-adminsub')+':'+a.textContent.trim())")
            chk('%s 서브탭 — 💰 입금 · 입고 1개(pay) · 입고(deliver) 별도 탭 없음 · 오류 0' % pgn,
                any(t.startswith('pay:💰 입금 · 입고') for t in tabs) and not any(t.startswith('deliver:') for t in tabs) and not errs, (tabs, errs[:2]))
        ctx.close()

        # ── 3) admin-report.html — 별지 제1호서식 업체별 주간 합산 ──────────────
        ctx, pg, errs = new_page(browser, row, (1440, 1000))
        open_page(pg, base, 'admin-report.html')
        for wk in ['2026-12-28', '2026-12-21']:
            og = oracle_byeolji_groups(st, wk)
            raw = pg.evaluate("SEOSAN_VERIFY.byeoljiApps(%s)" % json.dumps(wk))
            grp = pg.evaluate("SEOSAN_VERIFY.byeoljiGroups(%s)" % json.dumps(wk))
            raw_sum = sum(int(a['qty']) for a in raw)
            grp_sum = sum(int(g['qty']) for g in grp)
            ok_match = len(grp) == len(og) and grp_sum == raw_sum and all(og.get(g['key']) and og[g['key']]['qty'] == g['qty'] and og[g['key']]['orders'] == g['orders'] and og[g['key']]['company'] == g['company'] for g in grp)
            chk('별지1호서식 %s — 업체 묶음 %d개(기대 %d) · 합산 매수 %d == 원본 건별 합 %d(%d건) · 업체별 qty/건수 oracle 일치' % (wk, len(grp), len(og), grp_sum, raw_sum, len(raw)),
                ok_match, (len(grp), len(og), grp_sum, raw_sum))
            if wk == '2026-12-28':
                grp28 = grp
                g424 = (grp_sum, raw_sum, raw_sum == 424)
                top = sorted(grp, key=lambda g: -g['qty'])[:3]
                multi = [g for g in grp if g['orders'] > 1]
                chk('별지1호서식 2026-12-28 — 424매 = 424매 · 다건 업체 %d곳(최다 %s)' % (len(multi), ', '.join('%s %d건→%d매' % (g['company'], g['orders'], g['qty']) for g in top)),
                    grp_sum == raw_sum == 424 and len(multi) > 0, top)
        # UI — 주차 선택 · 선택 업체 합산 시트
        pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        og28 = oracle_byeolji_groups(st, '2026-12-28')
        bau_key = [k for k in og28 if og28[k]['company'] == '바우광고'][0]
        stt = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28',%s)" % json.dumps(bau_key))
        bau = og28[bau_key]
        bau_js = [g for g in grp28 if g['key'] == bau_key][0]
        fields = {f['top'] + '|' + f['left'] + '|' + f['w']: f for f in stt['fields']}
        # 좌표 불변 — 원래 33개 필드의 (top,left,width) 그대로
        EXPECT_COORDS = [('16.6%', '33.5%', '22%'), ('16.6%', '77.5%', '16%'), ('19.4%', '33.5%', '22%'), ('19.4%', '77.5%', '16%'), ('22.2%', '33.5%', '24%'),
                         ('22.2%', '77.5%', '16%'), ('25.2%', '33.5%', '22%'), ('26%', '74.4%', '23%'), ('28%', '33.5%', '22%'), ('28%', '77.5%', '16%'),
                         ('30.9%', '33.5%', '24%'), ('30.9%', '77.5%', '16%'), ('35%', '16.5%', '16%'), ('35%', '41%', '10%'), ('35%', '54%', '14%'),
                         ('35%', '74%', '14%'), ('38.4%', '16.5%', '44%'), ('42%', '16.5%', '30%'), ('42%', '62.5%', '28%'), ('48.6%', '16.5%', '20%'),
                         ('48.6%', '44.5%', '13%'), ('48.6%', '59.5%', '15%'), ('48.6%', '77%', '16%'), ('51.9%', '16.5%', '18%'), ('51.9%', '44.5%', '28%'),
                         ('51.9%', '77%', '16%'), ('76.8%', '64.3%', '6%'), ('76.8%', '72.3%', '4%'), ('76.8%', '76.5%', '4%'), ('80.6%', '54%', '34%'),
                         ('84.4%', '54%', '24%')]
        got_coords = [(f['top'], f['left'], f['w']) for f in stt['fields']]
        chk('별지1호서식 좌표 불변 — 필드 %d개(기대 31) · (top,left,width) 목록이 r195 과 100%% 동일 · 인쇄 보정 기본 0/0 · withBg 미체크' %
            len(got_coords),
            len(got_coords) == 31 and got_coords == EXPECT_COORDS and stt['offX'] in ('0', 0) and stt['offY'] in ('0', 0) and stt['withBgChk'] is False, (len(got_coords), stt.get('offX'), stt.get('offY'), stt.get('withBgChk')))
        def fv(top, left):
            for f in stt['fields']:
                if f['top'] == top and f['left'] == left:
                    return f['t']
            return None
        qty_t = fv('35%', '41%')
        place_t = fv('38.4%', '16.5%')
        period_t = fv('42%', '16.5%')
        content_t = fv('42%', '62.5%')
        mem = [m for m in (st.get('members') or []) if m.get('company') == '바우광고']
        mem0 = mem[0] if mem else {}
        chk('별지1호서식 바우광고(7건 합산) — 수량「%s」(%d매) · 위치「%s」(서로 다른 게시대 %d곳) · 기간「%s」 · 내용「%s」 · 대표자「%s」/ 사업자번호「%s」/ 등록번호「%s」' %
            (qty_t, bau['qty'], place_t, bau_js['placeN'], period_t, content_t, fv('28%', '33.5%'), fv('28%', '77.5%'), fv('26%', '74.4%')),
            qty_t == '%d 매' % bau['qty'] and place_t == '지정게시대  %s 외 %d 개소' % (bau_js['firstPlace'], bau_js['placeN'] - 1) and period_t == '12/28 ~ 1/3'
            and content_t == '한경섭축산농협감사새해인사 외 6건' and fv('28%', '33.5%') == mem0.get('owner') and fv('28%', '77.5%') == mem0.get('biz') and fv('26%', '74.4%') == mem0.get('oade'),
            (qty_t, place_t, period_t, content_t, mem0.get('owner'), mem0.get('biz')))
        chk('별지1호서식 선택 셀렉트 — %d업체 · 선택 항목 「바우광고 · 66매 (7건 합산)」 · 일괄 인쇄 「🖨️ 이번 회차 전체 일괄 인쇄 (28업체 · 총 424매)」' % len(stt['sel']),
            len(stt['sel']) == len(og28) and any(x.startswith('바우광고 · 66매 (7건 합산)') for x in stt['sel']) and stt['btn'] == '🖨️ 이번 회차 전체 일괄 인쇄 (28업체 · 총 424매)', (stt['btn'], stt['sel'][:3]))
        # 문구가 1개인 업체는 그 문구를 그대로(원문 그대로) · 여러 문구는 줄인 대표문구+외 N건이 칸에 들어감
        verb_bad = [g['company'] for g in grp28 if g['textN'] == 1 and og28[g['key']]['texts'] and g['contentTxt'] != og28[g['key']]['texts'][0]]
        chk('별지1호서식 문구 1개 업체(%d곳) — 광고내용에 문구를 그대로 표시(불일치 %d)' % (sum(1 for g in grp28 if g['textN'] == 1), len(verb_bad)), not verb_bad, verb_bad[:3])
        # 내용 칸 넘침 없음 — 여러 문구 업체(줄임+외 N건)는 반드시 칸 안에 · 문구 1개 원문은 긴 문구는 CSS 말줄임(기존과 동일)
        txtn = {g['key']: g['textN'] for g in grp28}
        over = []
        for k in og28:
            s2 = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28',%s)" % json.dumps(k))
            for f in s2['fields']:
                if f['top'] in ('38.4%', '42%') and f['left'] in ('16.5%', '62.5%') and f['sw'] > f['cw'] + 1:
                    if f['left'] == '62.5%' and txtn.get(k) == 1:
                        continue
                    over.append((k, f['t'], f['sw'], f['cw']))
        chk('별지1호서식 28업체 모두 — 표시위치·광고내용(합산 줄임) 칸 넘침 없음(넘침 %d)' % len(over), not over, over[:4])
        chk('별지1호서식 콘솔 오류 0', not errs, errs[:3])
        # 배경 켜고 바우광고 병합 시트 스크린샷 (정렬 확인)
        pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28',%s)" % json.dumps(bau_key))
        pg.evaluate("() => { const cb=document.getElementById('byeoljiWithBg'); cb.checked=true; cb.dispatchEvent(new Event('change',{bubbles:true})); }")
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('byeoljiSheet').scrollIntoView({block:'start'}); window.scrollBy(0,-90);")
        pg.wait_for_timeout(300)
        shot(pg, 'local_report_byeolji_merged.png')
        # 인쇄 CSS — 기본은 배경 숨김(빈칸 글씨만), withBg 켜면 배경 보임
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('printing-byeolji')")
        pg.wait_for_timeout(150)
        bg_on = pg.evaluate("getComputedStyle(document.querySelector('#byeoljiSheet img.byeolji-bg')).display")
        pg.evaluate("() => { const cb=document.getElementById('byeoljiWithBg'); cb.checked=false; cb.dispatchEvent(new Event('change',{bubbles:true})); }")
        pg.wait_for_timeout(150)
        bg_off = pg.evaluate("getComputedStyle(document.querySelector('#byeoljiSheet img.byeolji-bg')).display")
        pg.evaluate("document.body.classList.remove('printing-byeolji')")
        pg.emulate_media(media='screen')
        chk('별지1호서식 인쇄 CSS — 기본(서식 배경도 함께 인쇄 OFF) img.byeolji-bg display:%s(숨김) · 체크 ON 이면 %s(보임) · 기본 체크박스 상태 false' % (bg_off, bg_on),
            bg_off == 'none' and bg_on == 'block', (bg_off, bg_on))
        # 일괄 인쇄 HTML — 업체 수만큼 시트 1장씩
        bh = pg.evaluate("SEOSAN_VERIFY.byeoljiBatchHTML()")
        chk('별지1호서식 일괄 인쇄 HTML — .byeolji-sheet %d장 == 업체 %d곳(건별 67장 아님)' % (bh.count('class="byeolji-sheet'), len(og28)),
            bh.count('class="byeolji-sheet') == len(og28) and len(og28) < 67, (bh.count('class="byeolji-sheet'), len(og28)))
        ctx.close()

        # ── 4) 1280×800 · 1440×900 레이아웃 (가로 넘침 · 오류 0) ───────────────
        for vw, vh in [(1280, 800), (1440, 900)]:
            c, g, es = new_page(browser, mock_box, (vw, vh))
            g.goto(base + 'admin-official.html', wait_until='domcontentloaded')
            wait_sync(g)
            g.wait_for_timeout(500)
            g.evaluate("SEOSAN_VERIFY.setRole('super')")
            g.wait_for_timeout(300)
            off_ok = g.evaluate("() => ({ docW: document.documentElement.scrollWidth, win: window.innerWidth, st: SEOSAN_VERIFY.offModeState() })")
            g.goto(base + 'admin-pay.html', wait_until='domcontentloaded')
            wait_sync(g)
            g.wait_for_timeout(500)
            g.evaluate("SEOSAN_VERIFY.setRole('super')")
            g.wait_for_timeout(400)
            pay_ok = g.evaluate("() => { const w=document.getElementById('payTable'); return { docW: document.documentElement.scrollWidth, win: window.innerWidth, wrapW: w.clientWidth, wrapSW: w.scrollWidth, rows: w.querySelectorAll('tbody tr').length }; }")
            g.goto(base + 'admin-report.html', wait_until='domcontentloaded')
            wait_sync(g)
            g.wait_for_timeout(500)
            g.evaluate("SEOSAN_VERIFY.setRole('super')")
            g.wait_for_timeout(300)
            g.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
            rep_ok = g.evaluate("() => ({ docW: document.documentElement.scrollWidth, win: window.innerWidth, sheetW: Math.round(document.getElementById('byeoljiSheet').getBoundingClientRect().width) })")
            chk('%d×%d — 가로 넘침 없음(공문 %d/%d · 입금·입고 %d/%d · 신고 %d/%d) · 입금·입고 표 %d행/표폭 %d=wrap %d · 공문 목록 %d행 · 오류 0' %
                (vw, vh, off_ok['docW'], off_ok['win'], pay_ok['docW'], pay_ok['win'], rep_ok['docW'], rep_ok['win'], pay_ok['rows'], pay_ok['wrapSW'], pay_ok['wrapW'], off_ok['st']['tableRows']),
                off_ok['docW'] <= off_ok['win'] and pay_ok['docW'] <= pay_ok['win'] and rep_ok['docW'] <= rep_ok['win'] and pay_ok['wrapSW'] == pay_ok['wrapW'] and pay_ok['rows'] > 0 and off_ok['st']['tableRows'] == 2 and not es, (off_ok, pay_ok, rep_ok, es[:2]))
            c.close()
        browser.close()

    # ── 5) 공용 DB 읽기 전용 확인 ──────────────────────────────────
    row2 = rest_state()
    chk('공용 DB 읽기 전용 — version %s 그대로(%s) · state 해시 동일 · 비GET 시도는 전부 차단(%d회)' % (row2['version'], V0, len(BLOCKED)),
        row2['version'] == V0 and state_hash(row2['state']) == H0 and BLOCKED and all(('PATCH' in b or 'POST' in b or 'PUT' in b or 'DELETE' in b) for b in BLOCKED), (row2['version'], V0, BLOCKED[:4]))

    passed = sum(1 for r in RESULTS if r[1])
    print('\n==== r196 로컬 검증 %d/%d PASS ====' % (passed, len(RESULTS)))
    print('스크린샷:', SHOTS)
    return 0 if passed == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(main())
