# -*- coding: utf-8 -*-
"""r160 검증 — 현수막 게시 지정서 출력·게시기간 수정 (2026-12-17).

    python3 seosan-banner-lottery/multipage/verify_r160.py [--live]

[정적]
 1) 캐시 버스터가 전 페이지(33개) 20261217r160 · 구버전(20261217r159) 잔존 0
 2) 인쇄 헬퍼 printWithStyle — afterprint 때 정리 + fallback 60초
    · 지정서(단건·일괄)·신고표지 인쇄에 600ms 즉시 해제 코드가 남아 있지 않다
 3) desigData — 접수 건(공문 포함)의 게첨 주(weekStart) 기준으로 설치요일 게시기간 계산
 4) designationPageHTML — data-desig-page 로 분리(일괄 모달 클릭이 단건 모달을 덮지 않음)
 5) style.css — 인쇄용 지정서를 position:static + .desig-page 페이지 나눔(avoid/always)
 6) 모달 보조 버튼(인쇄용 새 창 / HTML 저장) 및 그 처리 함수
 7) r158 Supabase 공용 DB 연동 코드 무손상 · 비밀키(sb_secret_/service_role) 없음
[동작 — Chromium, window.print 는 스텁(인쇄 창이 열려 있는 상태)]
 8) admin-desig.html — 2026-W50-28 게시기간 12.22 시작(12.21 주차) · 2026-W49-01 12.14 시작
 9) 단건 모달 게시기간 표기 — 옛 회차(12.29~01.04 등) 오표기 없음
10) 단건 인쇄 — 클릭 1초 뒤에도 body.print-desig 유지 · afterprint 에서만 정리 · 모달 닫으면 정리
11) 일괄 인쇄 — 110건 → PDF 110장(건마다 A4 1장) · 인쇄 클래스 유지
12) 단건 → PDF 1장 · PDF 본문에 접수번호·게시기간
13) 일괄 모달 안 지정서를 눌러도 단건 모달로 바뀌지 않음
14) 인쇄용 새 창 — 지정서 문서가 열리고 스타일시트 적용
15) HTML 저장 — 내려받은 파일에 지정서·스타일 포함
16) mypage-detail.html · admin-draw.html — 단건 모달 기간 정확 · 인쇄 클래스 유지
17) 시청 신고 표지 인쇄 — 인쇄 클래스 유지 · 실제 종이 출력(첫 장에 제목·표)
18) 콘솔 오류 0
[실서버 공용 DB 회귀 — 읽기 전용]
19) /rest/v1/lottery_state?select=id,version → HTTP 200 · 우리 로드로 version 변경 없음
"""
import functools
import glob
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

LIVE = '--live' in sys.argv
LIVE_BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
VER = '20261217r160'
OLD = '20261217r159'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SFX = '_live' if LIVE else ''

# 12.21(월) 주차 접수 건 — 게시대 설치요일이 화(P39)·수(P70·P58)로 섞여 있다
CASE = '2026-W50-28'
CASE_START = '2026-12-22'
CASE_WEEK = ('2026-12-21', '2026-12-27')
CASE2 = '2026-W49-01'
CASE2_START = '2026-12-14'


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:600]))


def rest_get(path, timeout=30):
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + path, method='GET', headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, json.loads(r.read().decode('utf-8') or 'null')


# ───────────────────────────── 정적 검사 ─────────────────────────────
def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad_ver, old_ver = [], []
    for f in pages:
        s = open(f, encoding='utf-8').read()
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        if vs and any(v != VER for v in vs):
            bad_ver.append((os.path.basename(f), sorted(set(vs))))
        if OLD in s:
            old_ver.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개) %s' % VER, len(pages) == 33 and not bad_ver, (len(pages), bad_ver[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % OLD, not old_ver, old_ver[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    chk('인쇄 헬퍼 printWithStyle — afterprint 리스너 등록/해제 + fallback 60초',
        ('function printWithStyle(cls, ruleText)' in app)
        and ("window.addEventListener('afterprint', printAfterCleanup)" in app)
        and ("window.removeEventListener('afterprint', printAfterCleanup)" in app)
        and ('printClsTimer = setTimeout(printCleanup, 60000)' in app), 'printWithStyle block')
    m = re.search(r'function printDesignation\(\) \{([\s\S]{0,200}?)\n  \}', app)
    m2 = re.search(r'function printDesignationBatch\(\) \{([\s\S]{0,200}?)\n  \}', app)
    m3 = re.search(r'function printReportCover\(\) \{([\s\S]{0,200}?)\n  \}', app)
    body_ok = all(x and ('printWithStyle(' in x.group(1)) and ('600' not in x.group(1)) for x in (m, m2, m3))
    chk('지정서 단건·일괄·신고표지 인쇄가 printWithStyle 사용 · 600ms 즉시 해제 없음', body_ok,
        [x.group(1) if x else None for x in (m, m2, m3)])
    chk('모달을 닫으면 인쇄 클래스·@page 규칙 정리 (closeModal → printCleanup)',
        'printCleanup();   /* r160' in app, 'closeModal hook')

    chk('desigData — 접수 건 게첨 주(weekStart) 기준 게시기간 계산',
        ('var wkStart = weekStartOf((a && (a.start || a.week)) || (o && (o.start || o.week)) || ROUND.postStart);' in app)
        and ('term: desigTerm(p, wkStart)' in app)
        and ('start: boardPostStart(p, wkStart), end: addDays(boardPostStart(p, wkStart), 6)' in app),
        'desigData week base')
    chk('boardPostStart·desigTerm — 선택적 weekStart 인자(옛 호출 호환)',
        ('function boardPostStart(p, weekStart)' in app)
        and ('var d = weekStartOf(weekStart || ROUND.postStart || ROUND.periodStart), g = 0;' in app)
        and ('function desigTerm(p, weekStart)' in app), 'signature')
    chk('일괄 출력용 지정서는 data-desig-page (전역 [data-desig] 핸들러 대상 아님)',
        ('<div class="desig-page" data-desig-page="' in app)
        and ('data-desig="' + "' + esc(id)" not in app), 'designationPageHTML')

    chk('모달 보조 버튼 — 인쇄용 새 창 / HTML 저장 (단건·일괄)',
        all(x in app for x in ['id="btnDesigNewWin"', 'id="btnDesigSave"',
                               'id="btnDesigBatchNewWin"', 'id="btnDesigBatchSave"',
                               'function openDesigPrintWindow(kind)', 'function saveDesigHTML(kind)']),
        'aux buttons')

    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    chk('인쇄용 지정서 position:static (다중 페이지 나눔)',
        ('body.print-desig #desigBatch{position:static !important' in css)
        and ('body.print-desig #desigPrint{position:static !important' in css)
        and ('body.print-desig #desigBatch{position:absolute' not in css)
        and ('body.print-desig #desigPrint{position:absolute' not in css), 'css position')
    chk('.desig-page — 페이지 안 나눔 + 건마다 새 장 (avoid/always)',
        ('body.print-desig .desig-page{page-break-inside:avoid;break-inside:avoid;page-break-after:always;break-after:page;margin:0 !important}' in css)
        and ('body.print-desig .desig-page:last-child{page-break-after:auto !important;break-after:auto !important}' in css),
        'css break')
    chk('인쇄할 때 모달 안내 박스가 자리를 차지하지 않음',
        'body.print-desig .modal-body > *:not(#desigPrint):not(#desigBatch){display:none !important}' in css, 'callout hide')
    chk('지정서 인쇄 가시성(지정서와 자식 모두 보임) 유지',
        ('body.print-desig #desigPrint, body.print-desig #desigPrint *{visibility:visible}' in css)
        and ('body.print-desig #desigBatch, body.print-desig #desigBatch *{visibility:visible}' in css), 'visibility')

    chk('r158 Supabase 공용 DB 연동 코드 무손상',
        (SB in app) and (KEY in app) and ('/rest/v1/lottery_state' in app) and ('/rest/v1/lottery_audit' in app)
        and ('SB_POLL_MS = 9000' in app) and ('seosan-banner-session' in app)
        and ('공용 서버 연결됨' in app) and ('공용 서버 오프라인' in app) and ('seosan-sb-sync-off' in app),
        'sync strings')
    secret_bad = []
    for pat in ['sb_secret_', 'service_role']:
        for f in pages + [os.path.join(ROOT, 'assets', 'app.js')]:
            if os.path.isfile(f) and pat in open(f, encoding='utf-8').read():
                secret_bad.append((os.path.basename(f), pat))
    chk('비밀키(sb_secret_/service_role) 코드·저장소에 없음', not secret_bad, secret_bad[:4])
    return pages


# ───────────────────────────── 브라우저 공통 ─────────────────────────────
INIT_STUB = r"""
(function () {
  try {
    localStorage.setItem('seosan-sb-sync-off', '1');
    localStorage.setItem('seosan-demo-now', '2026-12-17');
    localStorage.setItem('seosan-demo-time', '10:00');
  } catch (e) {}
})();
"""

# 인쇄 창이 열려 있는 상태를 흉내 낸다 — 헤드리스 Chromium 은 window.print() 를
# 동기적으로 처리하며 곧바로 afterprint 를 보내므로, 그대로 두면 실제 휴대폰과 다르다.
PRINT_STUB = """
() => { window.__printCalls = 0; window.print = function () { window.__printCalls += 1; }; }
"""

PERIOD_JS = """
(id) => {
  var d = window.SEOSAN_VERIFY.desigData(id);
  if (!d) return null;
  return { start: d.start, end: d.end, qty: d.qty,
           rows: d.rows.map(function (r) { return { pid: r.pid, term: r.term, start: r.start, end: r.end }; }) };
}
"""


def open_page(browser, base, page_name, errs, viewport=(1400, 1000)):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]}, accept_downloads=True)
    ctx.add_init_script(INIT_STUB)
    pg = ctx.new_page()
    pg.on('console', lambda m: errs.append(page_name + ':' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(page_name + ' pageerror:' + str(e)))
    pg.on('dialog', lambda d: d.dismiss())
    pg.goto(base + page_name, wait_until='load')
    pg.wait_for_timeout(2200)
    pg.evaluate(PRINT_STUB)
    return ctx, pg


def modal_period(pg):
    return pg.evaluate("""() => {
      var t = document.querySelector('#desigPrint');
      if (!t) return '';
      var m = (t.textContent || '').match(/게\\s*시\\s*기\\s*간[\\s\\S]{0,40}?([0-9]{2}\\.[0-9]{2})\\s*~\\s*([0-9]{2}\\.[0-9]{2})/);
      return m ? (m[1] + ' ~ ' + m[2]) : '';
    }""")


def pdf_pages(pg, path):
    data = pg.pdf(format='A4', print_background=True)
    open(path, 'wb').write(data)
    import pypdf
    return len(pypdf.PdfReader(path).pages), pypdf.PdfReader(path)


def close_modal(pg):
    try:
        pg.evaluate("() => { var b=document.querySelector('#modal [data-close]'); if (b) b.click(); }")
        pg.wait_for_timeout(200)
    except Exception:
        pass


# ───────────────────────────── 동작 검사 ─────────────────────────────
def behavior_checks(browser, base):
    errs = []
    ctx, pg = open_page(browser, base, 'admin-desig.html', errs)

    d1 = pg.evaluate(PERIOD_JS, CASE)
    ok1 = bool(d1) and d1['start'] == CASE_START and all(
        CASE_WEEK[0] <= r['start'] <= CASE_WEEK[1] for r in d1['rows'])
    chk('%s — 게시기간이 12.21 주차(설치요일) 기준으로 계산' % CASE, ok1,
        d1 and {'start': d1['start'], 'end': d1['end'], 'rows': d1['rows'][:3]})
    d2 = pg.evaluate(PERIOD_JS, CASE2)
    chk('%s — 지난 회차(12.14 주차) 건도 자기 주차 기준' % CASE2,
        bool(d2) and d2['start'] == CASE2_START
        and all('2026-12-14' <= r['start'] <= '2026-12-20' for r in d2['rows']),
        d2 and {'start': d2['start'], 'rows': d2['rows'][:3]})

    # 단건 모달
    pg.evaluate("(id) => window.SEOSAN_VERIFY.showDesig(id)", CASE)
    pg.wait_for_timeout(400)
    per = modal_period(pg)
    chk('단건 모달 게시기간 — 12.22 시작 표기', per.startswith('12.22'), per)
    chk('단건 모달 게시기간 — 현재 회차(12.28~01.03) 오표기 없음', ('01.03' not in per) and ('12.29 ~ 01' not in per), per)
    chk('모달 보조 버튼 노출 — 인쇄용 새 창 / HTML 저장',
        pg.query_selector('#btnDesigNewWin') is not None and pg.query_selector('#btnDesigSave') is not None,
        pg.evaluate("() => (document.querySelector('#modalFoot')||{}).textContent"))

    # 인쇄 — 클릭 1초 뒤에도 클래스 유지
    pg.click('#btnDesigPrint')
    pg.wait_for_timeout(1200)
    keep = pg.evaluate("() => document.body.classList.contains('print-desig')")
    rule = pg.evaluate("() => (document.querySelector('#printPageRule')||{}).textContent || ''")
    calls = pg.evaluate("() => window.__printCalls")
    chk('단건 인쇄 — 클릭 1초 뒤에도 body.print-desig 유지 (조기 해제 없음)',
        keep and ('A4 portrait' in rule) and calls >= 1, {'class': keep, 'rule': rule, 'calls': calls})
    pg.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    pg.wait_for_timeout(200)
    chk('단건 인쇄 — afterprint 에서 클래스·@page 규칙 정리',
        (not pg.evaluate("() => document.body.classList.contains('print-desig')"))
        and (pg.evaluate("() => (document.querySelector('#printPageRule')||{}).textContent || ''") == ''),
        'afterprint cleanup')

    # 인쇄 상태에서 PDF 1장
    pg.click('#btnDesigPrint')
    pg.wait_for_timeout(600)
    n1, rd = pdf_pages(pg, '/tmp/verify_r160_single%s.pdf' % SFX)
    txt = (rd.pages[0].extract_text() or '').replace(' ', '')
    chk('단건 — 실제 인쇄(PDF) 1장', n1 == 1, n1)
    chk('단건 PDF — 접수번호·게시기간 본문 포함',
        (CASE.replace('-', '') in txt.replace('-', '')) and ('12.22' in txt) and ('현수막게시지정서' in txt),
        txt[:160])
    pg.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    pg.wait_for_timeout(150)

    # 모달 닫기 → 정리
    pg.click('#btnDesigPrint')
    pg.wait_for_timeout(300)
    close_modal(pg)
    chk('모달을 닫으면 인쇄 클래스·@page 규칙 정리',
        (not pg.evaluate("() => document.body.classList.contains('print-desig')"))
        and (pg.evaluate("() => (document.querySelector('#printPageRule')||{}).textContent || ''") == ''),
        'close cleanup')

    # 인쇄용 새 창
    pg.evaluate("(id) => window.SEOSAN_VERIFY.showDesig(id)", CASE)
    pg.wait_for_timeout(300)
    before = len(ctx.pages)
    pg.click('#btnDesigNewWin')
    pg.wait_for_timeout(1600)
    newp = ctx.pages[-1] if len(ctx.pages) > before else None
    okwin = bool(newp) and newp.evaluate("() => !!document.querySelector('#desigPrint .desig')")
    okcss = bool(newp) and newp.evaluate("() => document.styleSheets.length > 0")
    okper = bool(newp) and ('12.22' in newp.evaluate("() => document.body.innerText || ''"))
    chk('인쇄용 새 창 — 지정서 문서·스타일시트·게시기간', okwin and okcss and okper,
        {'win': bool(newp), 'desig': okwin, 'css': okcss, 'period': okper})
    if newp:
        try:
            newp.close()
        except Exception:
            pass

    # HTML 저장
    saved = '/tmp/verify_r160_saved%s.html' % SFX
    try:
        with pg.expect_download(timeout=10000) as dl:
            pg.click('#btnDesigSave')
        dl.value.save_as(saved)
        raw = open(saved, encoding='utf-8').read()
        okdl = ('.desig' in raw) and ('<style>' in raw) and ('@page' in raw) and ('현수막 게시 지정서' in raw)
    except Exception as e:
        okdl = False
        raw = str(e)
    chk('HTML 저장 — 내려받은 파일에 지정서·인쇄 스타일 포함', okdl, str(raw)[:200])

    # 일괄 출력
    close_modal(pg)
    pg.evaluate("() => { var b = document.querySelector('#btnDesigBatchAllPrint'); if (b) b.click(); }")
    pg.wait_for_timeout(900)
    n_items = pg.evaluate("() => document.querySelectorAll('#desigBatch .desig-page').length")
    chk('일괄 출력 모달 — 이번 회차 배정 건 수만큼 페이지 생성', n_items > 0, n_items)
    chk('일괄 모달 안 지정서는 data-desig-page (단건 클릭 핸들러 대상 아님)',
        pg.evaluate("() => document.querySelectorAll('#desigBatch [data-desig]').length") == 0
        and pg.evaluate("() => document.querySelectorAll('#desigBatch [data-desig-page]').length") == n_items,
        {'desig': pg.evaluate("() => document.querySelectorAll('#desigBatch [data-desig]').length"), 'items': n_items})

    title_before = pg.evaluate("() => (document.querySelector('#modalTitle')||{}).textContent || ''")
    try:
        pg.evaluate("() => { var el = document.querySelector('#desigBatch .desig-page'); if (el) el.click(); }")
        pg.wait_for_timeout(300)
    except Exception:
        pass
    title_after = pg.evaluate("() => (document.querySelector('#modalTitle')||{}).textContent || ''")
    chk('일괄 모달 안 지정서를 눌러도 단건 모달로 덮어쓰지 않음',
        title_before == title_after and '일괄' in title_after, (title_before, title_after))

    pg.click('#btnDesigBatchPrint')
    pg.wait_for_timeout(1200)
    bkeep = pg.evaluate("() => document.body.classList.contains('print-desig')")
    chk('일괄 인쇄 — 클릭 1초 뒤에도 body.print-desig 유지', bkeep, bkeep)
    nb, _ = pdf_pages(pg, '/tmp/verify_r160_batch%s.pdf' % SFX)
    chk('일괄 — PDF 장수 = 지정서 건수 (건마다 A4 1장)', nb == n_items, {'pdf': nb, 'items': n_items})
    chk('일괄 모달 보조 버튼 — 인쇄용 새 창 / HTML 저장',
        pg.query_selector('#btnDesigBatchNewWin') is not None and pg.query_selector('#btnDesigBatchSave') is not None,
        'aux')
    close_modal(pg)
    ctx.close()

    # mypage-detail · admin-draw
    for name in ['mypage-detail.html', 'admin-draw.html']:
        ctx2, pg2 = open_page(browser, base, name, errs)
        pg2.evaluate("(id) => window.SEOSAN_VERIFY.showDesig(id)", CASE)
        pg2.wait_for_timeout(400)
        per2 = modal_period(pg2)
        pg2.click('#btnDesigPrint')
        pg2.wait_for_timeout(1100)
        keep2 = pg2.evaluate("() => document.body.classList.contains('print-desig')")
        chk('%s — 단건 게시기간 12.22 시작 · 인쇄 클래스 유지' % name,
            per2.startswith('12.22') and keep2, {'period': per2, 'class': keep2})
        pg2.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
        ctx2.close()

    # 시청 신고 표지
    ctx3, pg3 = open_page(browser, base, 'admin-report.html', errs)
    opened = pg3.evaluate("() => { var b = document.querySelector('#btnReportShow'); if (b) { b.click(); return true; } return false; }")
    pg3.wait_for_timeout(700)
    if opened:
        pg3.click('#btnReportPrint')
        pg3.wait_for_timeout(1100)
        rkeep = pg3.evaluate("() => document.body.classList.contains('print-report')")
        nr, rd3 = pdf_pages(pg3, '/tmp/verify_r160_report%s.pdf' % SFX)
        rt = (rd3.pages[0].extract_text() or '').replace(' ', '')
        chk('시청 신고 표지 인쇄 — 클래스 유지 · 실제 종이 출력(첫 장에 제목·표)',
            rkeep and nr >= 1 and ('현수막접수현황' in rt) and ('인지대' in rt), {'class': rkeep, 'pdf': nr, 'head': rt[:60]})
        pg3.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    else:
        chk('시청 신고 표지 인쇄 — 클래스 유지 · 실제 종이 출력(첫 장에 제목·표)', False, '#btnReportShow 없음')
    ctx3.close()

    chk('지정서 화면 4종 콘솔 오류 0', not errs, errs[:5])
    return errs


# ───────────────────────────── 실서버 공용 DB 회귀(읽기 전용) ─────────────────────────────
def sync_checks(browser, base):
    st, rows = rest_get('/rest/v1/lottery_state?select=id,version,updated_at,updated_by')
    chk('REST /lottery_state?select=id,version → HTTP 200', st == 200 and isinstance(rows, list) and rows, (st, rows))
    sv0 = rows[0]['version'] if rows else None
    errs = []
    ctx = browser.new_context(viewport={'width': 1500, 'height': 1000})
    ctx.add_init_script("try{if(!localStorage.getItem('seosan-demo-now'))localStorage.setItem('seosan-demo-now','2026-12-17');"
                        "if(!localStorage.getItem('seosan-demo-time'))localStorage.setItem('seosan-demo-time','10:00');}catch(e){}")
    pg = ctx.new_page()
    pg.on('console', lambda m: errs.append('index:' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('index pageerror:' + str(e)))
    pg.on('dialog', lambda d: d.dismiss())
    pg.goto(base + 'index.html?demo=1', wait_until='load')
    pg.wait_for_timeout(3500)
    chk('동기화 켠 index.html — 콘솔 오류 0', not errs, errs[:5])
    st2, rows2 = rest_get('/rest/v1/lottery_state?select=id,version,updated_at,updated_by')
    sv2 = rows2[0]['version'] if rows2 else None
    chk('읽기 전용 회귀 — 우리 로드로 서버 version 변경 없음', st2 == 200 and sv2 == sv0, (sv0, sv2))
    ctx.close()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    static_checks()
    socketserver.TCPServer.allow_reuse_address = True
    httpd = None
    if LIVE:
        base = LIVE_BASE
    else:
        httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior_checks(browser, base)
            sync_checks(browser, base)
            browser.close()
    finally:
        if httpd:
            try:
                httpd.shutdown()
            except Exception:
                pass
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r160 %s — %d/%d PASS ===' % ('LIVE' if LIVE else 'LOCAL', ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:300])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
