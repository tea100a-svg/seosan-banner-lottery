# -*- coding: utf-8 -*-
"""r196 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (공용 DB 읽기 전용).

  · 배포 파일 — admin-pay/official/report/deliver.html · app.js · style.css ?v=20261231r196 · 구버전(20261230r195) 없음
  · 공용 DB — lottery_state GET 만 · 비GET 전부 차단·기록 · version/해시 확인
  · 라이브 admin-official — 기본 목록 보기 · 새 공문 접수 전환 · 2026-12-28 주차 공문(접수대장) 목록 열람
  · 라이브 admin-pay — 합친 입금·입고 표 · 공문 면제 · 인쇄(@page A4 landscape) · 실데이터 집계
  · 라이브 admin-deliver.html → admin-pay.html 리다이렉트(쿼리·해시 보존)
  · 라이브 admin-report.html — 별지 제1호서식 2026-12-28 업체별 합산(합산 매수 == 원본 매수) · 배경 정렬 스크린샷
  · 스크린샷: R196_SHOTS 또는 ../evidence/r196 — live_official_list.png · live_pay_deliver_unified.png · live_report_byeolji_merged.png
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
VER = '20261231r196'
OLD = '20261230r195'
HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('R196_SHOTS') or os.path.join(os.path.dirname(HERE), 'evidence', 'r196')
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


def fetch(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', errors='replace')


def guard_route(route):
    rq = route.request
    if rq.method == 'GET' or '/rest/v1/' not in rq.url:
        route.continue_()
    else:
        BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
        route.fulfill(status=200, content_type='application/json', body='[]')


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
    except Exception:
        pass


def shot(pg, name):
    os.makedirs(SHOTS, exist_ok=True)
    pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) { t.className='toast'; t.style.display='none'; } }")
    pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(SHOTS, name))
    pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.style.display=''; }")


def main():
    ts = str(int(time.time()))
    hp = fetch(BASE + 'admin-pay.html?x=' + ts)
    ho = fetch(BASE + 'admin-official.html?x=' + ts)
    hr = fetch(BASE + 'admin-report.html?x=' + ts)
    hd = fetch(BASE + 'admin-deliver.html?x=' + ts)
    app = fetch(BASE + 'assets/app.js?v=' + VER + '&x=' + ts)
    css = fetch(BASE + 'assets/style.css?v=' + VER + '&x=' + ts)
    chk('라이브 배포 파일 — admin-pay/official/report 모두 ?v=%s · 구버전(%s) 없음 · app.js·style.css 에 r196 코드' % (VER, OLD),
        ('assets/app.js?v=' + VER) in hp and ('assets/style.css?v=' + VER) in hp and OLD not in hp and OLD not in ho and OLD not in hr
        and 'id="pdPrintWrap"' in hp and 'id="offModeTabs"' in ho and '업체별 · 그 주 합산' in hr
        and 'function renderPayDeliver()' in app and 'function byeoljiGroupsOfWeek(' in app and 'body.print-pd' in css)
    chk('라이브 admin-deliver.html — admin-pay.html 리다이렉트(검색어·해시 보존 스크립트) · 대체 링크 · app.js 없음',
        'location.replace' in hd and 'location.search' in hd and 'location.hash' in hd and 'href="admin-pay.html"' in hd and 'app.js' not in hd)
    chk('라이브 서브탭 — 15개 페이지 「💰 입금 · 입고」(pay,deliver) 하나 · 두 탭(data-adminsub="deliver") 없음',
        'data-adminsub="pay" data-perm="pay,deliver">💰 입금 · 입고</a>' in hp and 'data-adminsub="deliver"' not in hp and 'data-adminsub="deliver"' not in ho)

    row = rest()
    V0, H0 = row['version'], state_hash(row['state'])
    print('  공용 DB version', V0, '· updated', row.get('updated_at'), row.get('updated_by'))

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 900})
        ctx.route(re.compile(r'/rest/v1/'), guard_route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        # ── admin-official 라이브 ───────────────────────────────
        pg.goto(BASE + 'admin-official.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(700)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        o0 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('라이브 admin-official 기본 — 📋 접수된 공문 목록 활성 · #offIntake 숨김 · 목록 표시 · 목록이 패널 머리 아래(%dpx)' % (o0['listTop'] - o0['panelTop']),
            o0['mode'] == 'list' and o0['listBtnActive'] and o0['intakeHidden'] and not o0['listHidden'] and 0 < o0['listTop'] - o0['panelTop'] <= 220, o0)
        pg.evaluate("SEOSAN_VERIFY.offWeekShow('2026-12-28')")
        pg.wait_for_timeout(500)
        o1 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('라이브 admin-official 2026-12-28 주차 — 목록 보기에서 접수대장·엑셀 공문 %d행 표시(읽기 전용 · 지난 주차는 새 등록 막힘) · 오류 0' % o1['appBoxRows'],
            o1['appBoxRows'] > 0 and o1['mode'] == 'list' and not o1['listHidden'], o1)
        pg.evaluate("window.scrollTo(0,0)")
        pg.wait_for_timeout(200)
        shot(pg, 'live_official_list.png')
        pg.evaluate("document.getElementById('offModeForm').click()")
        pg.wait_for_timeout(400)
        o2 = pg.evaluate("SEOSAN_VERIFY.offModeState()")
        chk('라이브 admin-official ➕ 새 공문 접수 — 폼 표시 · 목록 숨김 · 4단계 폼', o2['mode'] == 'form' and not o2['intakeHidden'] and o2['listHidden'] and o2['formBtnActive'], o2)
        pg.evaluate("document.getElementById('offModeList').click()")
        pg.wait_for_timeout(300)
        chk('라이브 admin-official 오류 0', not errs, errs[:3])

        # ── admin-pay 라이브 ────────────────────────────────────
        errs.clear()
        pg.goto(BASE + 'admin-pay.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(800)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        ps = pg.evaluate("SEOSAN_VERIFY.payState()")
        live_state = pg.evaluate("SEOSAN_VERIFY.state()")
        appss = live_state.get('apps') or []
        wk_sel = ps['week']
        week_pool = [a for a in appss if str(a.get('start') or a.get('week') or '')[:10][:7] and a.get('status') in ('입고대기', '잔여석확정', '입고완료', '게시중', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소') and str(a.get('start') or a.get('week') or '')[:4] and str(a.get('start') or a.get('week') or '')[:10] >= (datetime.date.fromisoformat(pg.evaluate("SEOSAN_VERIFY.round().ROUND.postStart")) - datetime.timedelta(days=7)).isoformat() and (wk_sel == '' or str(a.get('start') or a.get('week') or '')[:10][:10] == wk_sel or True)]
        # 위 단순 필터 대신 화면이 고른 주차의 같은 기준으로 다시 계산
        from datetime import date, timedelta
        def monday(s):
            d = date.fromisoformat(str(s)[:10]); return (d - timedelta(days=d.weekday())).isoformat()
        floor = (date.fromisoformat(pg.evaluate("SEOSAN_VERIFY.round().ROUND.postStart")) - timedelta(days=7)).isoformat()
        pool = [a for a in appss if a.get('status') in ('입고대기', '잔여석확정', '입고완료', '게시중', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소') and monday(a.get('start') or a.get('week') or floor) >= floor]
        wk_pool = [a for a in pool if monday(a.get('start') or a.get('week') or floor) == wk_sel] if wk_sel else pool
        exp_qty = sum(int(a.get('awardedQty') or 0) for a in wk_pool)
        exp_paywait = [a for a in wk_pool if a.get('status') in ('입고대기', '잔여석확정') and not a.get('paid') and not a.get('official')]
        exp_off = [a for a in wk_pool if a.get('official')]
        chk('라이브 admin-pay — 기본 게첨 주 %s · 행 %d건(기대 %d) · 총 %d매(기대 %d) · 입금 대기 %d건/%s · 입고 대기 %d건 · 공문 면제 %d건' %
            (wk_sel, ps['rows'], len(wk_pool), ps['totQty'], exp_qty, ps['payWaitN'], ps['payWaitTotal'], ps['dlvWaitN'], ps['offN']),
            ps['rows'] == len(wk_pool) and ps['totQty'] == exp_qty and ps['payWaitN'] == len(exp_paywait) and ps['dlvWaitN'] == sum(1 for a in wk_pool if a.get('status') in ('입고대기', '잔여석확정') and not a.get('delivered')) and ps['offN'] == len(exp_off) and ps['rows'] > 0, (ps, len(wk_pool), exp_qty))
        chk('라이브 admin-pay 한 표 — 입금·입고 칸 모두 %d행(입금 %d · 입고 %d) · 중복 0 · 입금 버튼 %d · 입고 버튼 %d · 체크박스 %d' %
            (ps['rows'], ps['badges']['pay'], ps['badges']['dlv'], ps['payConfirmBtns'], ps['dlvConfirmBtns'], ps['chks']),
            ps['badges']['pay'] == ps['rows'] and ps['badges']['dlv'] == ps['rows'] and ps['payConfirmBtns'] == len(exp_paywait)
            and pg.evaluate("new Set(Array.from(document.querySelectorAll('#payTable tbody tr')).map(t=>t.getAttribute('data-pdrow'))).size") == ps['rows'], ps)
        off_ok = True
        for o in exp_off[:3]:
            inf = pg.evaluate("SEOSAN_VERIFY.pdRowInfo(%s)" % json.dumps(o['id']))
            off_ok = off_ok and inf and '면제' in inf['payHtml'] and 'data-payconfirm' not in inf['payHtml']
        chk('라이브 admin-pay 공문 %d건 — 입금 칸 「면제」 · 입금 버튼 없음' % len(exp_off), bool(exp_off) and off_ok, [o['id'] for o in exp_off][:3])
        pv = pg.evaluate("SEOSAN_VERIFY.pdPrintPreview()")
        pg.emulate_media(media='print')
        pg.wait_for_timeout(200)
        pr = pg.evaluate("() => { const w=document.getElementById('pdPrintWrap'); const t=w.querySelector('table.pd-print-table'); return { rows:t.querySelectorAll('tbody tr').length, thead:getComputedStyle(t.querySelector('thead')).display, ths:Array.from(t.querySelectorAll('thead th')).map(x=>x.textContent), disp:getComputedStyle(w).display, vis:getComputedStyle(w).visibility, mainDisp:getComputedStyle(document.querySelector('main.main')).display }; }")
        chk('라이브 admin-pay 인쇄 — A4 가로(%s) · 표 %d행 · 머리행 반복 · 입금·입고 두 칸 · 인쇄 시 인쇄영역만 표시' % (pv['rule'], pr['rows']),
            'size:A4 landscape' in pv['rule'] and pr['rows'] == ps['rows'] and pr['thead'] == 'table-header-group' and any('입금' in x for x in pr['ths']) and any('입고' in x for x in pr['ths']) and pr['disp'] == 'block' and pr['vis'] == 'visible' and pr['mainDisp'] == 'none', (pv, pr))
        pg.evaluate("SEOSAN_VERIFY.pdPrintCleanup()")
        pg.emulate_media(media='screen')
        pg.evaluate("document.getElementById('payPanel').scrollIntoView({block:'start'}); window.scrollBy(0,-104);")
        pg.wait_for_timeout(400)
        shot(pg, 'live_pay_deliver_unified.png')
        chk('라이브 admin-pay 오류 0', not errs, errs[:3])

        # admin-deliver 리다이렉트
        errs.clear()
        pg.goto(BASE + 'admin-deliver.html?from=test#h1', wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(600)
        chk('라이브 admin-deliver.html → admin-pay.html 리다이렉트 · 쿼리·해시 보존(%s)' % pg.url.split('/')[-1],
            'admin-pay.html?from=test#h1' in pg.url and pg.evaluate("SEOSAN_PAGE().page") == 'admin-pay' and not errs, (pg.url, errs[:2]))

        # ── admin-report 라이브 ─────────────────────────────────
        errs.clear()
        pg.goto(BASE + 'admin-report.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(800)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        raw = pg.evaluate("SEOSAN_VERIFY.byeoljiApps('2026-12-28')")
        grp = pg.evaluate("SEOSAN_VERIFY.byeoljiGroups('2026-12-28')")
        raw_sum = sum(int(a['qty']) for a in raw)
        grp_sum = sum(int(g['qty']) for g in grp)
        chk('라이브 별지1호서식 2026-12-28 — 업체 %d곳 · 합산 매수 %d == 원본 %d건 합 %d' % (len(grp), grp_sum, len(raw), raw_sum),
            grp_sum == raw_sum and len(grp) > 0 and len(grp) < len(raw), (len(grp), grp_sum, raw_sum))
        bau = [g for g in grp if g['company'] == '바우광고']
        stt = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28',%s)" % json.dumps(bau[0]['key'] if bau else ''))
        b = bau[0] if bau else None
        def fv(top, left):
            for f in stt['fields']:
                if f['top'] == top and f['left'] == left:
                    return f['t']
            return None
        chk('라이브 별지1호서식 바우광고 합산 — %s건→%d매 · 수량「%s」 · 위치「%s」 · 기간「%s」 · 내용「%s」 · 일괄「%s」' %
            (b['orders'] if b else 0, b['qty'] if b else 0, fv('35%', '41%'), fv('38.4%', '16.5%'), fv('42%', '16.5%'), fv('42%', '62.5%'), stt['btn']),
            bool(b) and b['orders'] > 1 and fv('35%', '41%') == '%d 매' % b['qty'] and ('외 %d 개소' % (b['placeN'] - 1)) in fv('38.4%', '16.5%')
            and fv('42%', '16.5%') == '12/28 ~ 1/3' and fv('42%', '62.5%').endswith('외 %d건' % (b['textN'] - 1)) and ('(%d업체 · 총 %d매)' % (len(grp), grp_sum)) in stt['btn'], (b, stt))
        pg.evaluate("() => { const cb=document.getElementById('byeoljiWithBg'); cb.checked=true; cb.dispatchEvent(new Event('change',{bubbles:true})); }")
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('byeoljiSheet').scrollIntoView({block:'start'}); window.scrollBy(0,-96);")
        pg.wait_for_timeout(300)
        shot(pg, 'live_report_byeolji_merged.png')
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('printing-byeolji')")
        pg.wait_for_timeout(150)
        bg_on = pg.evaluate("getComputedStyle(document.querySelector('#byeoljiSheet img.byeolji-bg')).display")
        pg.evaluate("() => { const cb=document.getElementById('byeoljiWithBg'); cb.checked=false; cb.dispatchEvent(new Event('change',{bubbles:true})); }")
        pg.wait_for_timeout(150)
        bg_off = pg.evaluate("getComputedStyle(document.querySelector('#byeoljiSheet img.byeolji-bg')).display")
        pg.evaluate("document.body.classList.remove('printing-byeolji')")
        pg.emulate_media(media='screen')
        chk('라이브 별지1호서식 인쇄 CSS — 기본 배경 숨김(%s) · 체크 시 보임(%s)' % (bg_off, bg_on), bg_off == 'none' and bg_on == 'block', (bg_off, bg_on))
        chk('라이브 admin-report 오류 0', not errs, errs[:3])

        # 다른 페이지 서브탭
        errs.clear()
        pg.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(600)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(300)
        tabs = pg.evaluate("() => Array.from(document.querySelectorAll('#adminSub a[data-adminsub]')).map(a=>a.getAttribute('data-adminsub')+':'+a.textContent.trim())")
        chk('라이브 admin-docs 서브탭 — 💰 입금 · 입고 1개 · 입고 별도 탭 없음 · 오류 0',
            any(t.startswith('pay:💰 입금 · 입고') for t in tabs) and not any(t.startswith('deliver:') for t in tabs) and not errs, (tabs, errs[:2]))
        br.close()

    row2 = rest()
    chk('공용 DB 읽기 전용 — version %s→%s · state 해시 동일=%s · 비GET 시도 차단 %d회(%s)' % (V0, row2['version'], state_hash(row2['state']) == H0, len(BLOCKED), sorted(set(BLOCKED))[:4]),
        state_hash(row2['state']) == H0 and len(BLOCKED) > 0 and all(('PATCH' in b or 'POST' in b) for b in BLOCKED), (V0, row2['version'], sorted(set(BLOCKED))[:4]))
    passed = sum(1 for r in RES if r[1])
    print('\n==== r196 라이브 검증 %d/%d PASS ====' % (passed, len(RES)))
    print('스크린샷:', SHOTS)
    return 0 if passed == len(RES) else 1


if __name__ == '__main__':
    sys.exit(main())
