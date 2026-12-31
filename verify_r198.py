# -*- coding: utf-8 -*-
"""r198 검증 — 별지 제1호서식 「서식 포함 출력」(기본) + 접수(신청) 날짜 오늘(KST) 자동 표시.

   김재봉 님 지시 2026-12-31 —
     ① "홈페이지 별지1호서식 서식포함 출력" → 인쇄 방식 토글 📄 서식 포함 (기본) / ⬜ 빈칸 전용 (글씨만)
     ② "홈페이지 가동전까지 접수날짜는 현재일로 표시" → 서식 「년 월 일」 신청일 = 오늘 날짜(Asia/Seoul KST)
   확인하는 것 —
     · 기본값이 서식 포함(form) · 예전 sbl_byeolji_offset_v1.withBg=false 저장값이 있어도 기본은 form
     · 서식 배경은 <img> 라서 '배경 그래픽'을 끈 PDF(print_background=False)에서도 그대로 찍힌다 (단건·일괄)
     · 단건 1장 · 일괄 28장(=28업체) · 빈 장 없음 · 잘림 없음 · 페이지 1↔일괄 1↔미리보기 좌표 일치
     · 빈칸 전용은 배경 없이(이미지 0장) 글씨 위치 그대로
     · 날짜 = 오늘(KST) — 미리보기 · 단건 PDF · 일괄 PDF 모두 · 로컬 시간대 LA(전날)여도 · 자정 넘김(2027-01-01) 자동
     · r196 합산(28업체/424매)·31개 좌표·다른 보고서 패널 그대로 · 공용 DB 읽기 전용

   사용법: python3 verify_r198.py   (스크린샷/PDF → R198_SHOTS 또는 /workspace/evidence/r198)
"""
import copy
import datetime
import functools
import hashlib
import http.server
import json
import os
import socketserver
import sys
import threading
import urllib.request
from zoneinfo import ZoneInfo

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
import pymupdf as fitz
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261231r198'
OLD = '20261231r197'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
SHOTS = os.environ.get('R198_SHOTS') or os.path.join(os.path.dirname(os.path.dirname(BASE)), 'evidence', 'r198')
RESULTS = []
BLOCKED = []
KST = ZoneInfo('Asia/Seoul')
TODAY_KST = datetime.datetime.now(KST).strftime('%Y-%m-%d')
TODAY_KST_KR = '%s. %d. %d' % (TODAY_KST[:4], int(TODAY_KST[5:7]), int(TODAY_KST[8:10]))
EXPECT_COORDS = [('16.6%', '33.5%', '22%'), ('16.6%', '77.5%', '16%'), ('19.4%', '33.5%', '22%'), ('19.4%', '77.5%', '16%'), ('22.2%', '33.5%', '24%'),
                 ('22.2%', '77.5%', '16%'), ('25.2%', '33.5%', '22%'), ('26%', '74.4%', '23%'), ('28%', '33.5%', '22%'), ('28%', '77.5%', '16%'),
                 ('30.9%', '33.5%', '24%'), ('30.9%', '77.5%', '16%'), ('35%', '16.5%', '16%'), ('35%', '41%', '10%'), ('35%', '54%', '14%'),
                 ('35%', '74%', '14%'), ('38.4%', '16.5%', '44%'), ('42%', '16.5%', '30%'), ('42%', '62.5%', '28%'), ('48.6%', '16.5%', '20%'),
                 ('48.6%', '44.5%', '13%'), ('48.6%', '59.5%', '15%'), ('48.6%', '77%', '16%'), ('51.9%', '16.5%', '18%'), ('51.9%', '44.5%', '28%'),
                 ('51.9%', '77%', '16%'), ('76.8%', '64.3%', '6%'), ('76.8%', '72.3%', '4%'), ('76.8%', '76.5%', '4%'), ('80.6%', '54%', '34%'),
                 ('84.4%', '54%', '24%')]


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


def save_shot(pg, name):
    p = os.path.join(SHOTS, name)
    pg.screenshot(path=p)
    return p


# ── PDF 도우미 ───────────────────────────────────────────────────────────
def gray_of(page, dpi=72):
    pix = page.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY)
    return pix.samples, pix.width, pix.height


def mean_abs_diff(a, b):
    n = min(len(a), len(b))
    step = max(1, n // 20000)
    s = 0
    c = 0
    for i in range(0, n, step):
        s += abs(a[i] - b[i])
        c += 1
    return s / max(1, c)


def ink_frac(samples, w, h, y0f, y1f):
    y0, y1 = int(h * y0f), int(h * y1f)
    n = 0
    dark = 0
    for y in range(y0, y1, 2):
        row = samples[y * w:(y + 1) * w]
        for x in range(0, w, 2):
            n += 1
            if row[x] < 190:
                dark += 1
    return dark / max(1, n)


def words_of(page):
    return [(w[4], round(w[0], 2), round(w[1], 2), round(w[2], 2), round(w[3], 2)) for w in page.get_text('words')]


def same_layout(wa, wb, tol=0.6):
    """두 PDF 페이지의 글자 조각(text, 왼쪽 x, 아랫변 y)이 같은 자리에 같은 내용으로 있는지.
    (Chrome 이 만든 Type3 한글 글리프 박스의 윗변은 같은 글자라도 서브셋마다 1pt 남짓 달라질 수 있어 아랫변 기준)"""
    if len(wa) != len(wb):
        return False, ('count', len(wa), len(wb))
    sa = sorted(wa, key=lambda t: (t[0], t[4], t[1]))
    sb = sorted(wb, key=lambda t: (t[0], t[4], t[1]))
    for a, b in zip(sa, sb):
        if a[0] != b[0] or abs(a[1] - b[1]) > tol or abs(a[4] - b[4]) > tol:
            return False, (a, b)
    return True, ''


def main():
    os.makedirs(SHOTS, exist_ok=True)
    row = rest_state()
    V0, H0 = row['version'], state_hash(row['state'])
    print('  공용 DB version', V0, '· updated', row.get('updated_at'), '· 오늘(KST)', TODAY_KST)

    # ── 정적 ────────────────────────────────────────────────────────────
    htmls = sorted([f for f in os.listdir(ROOT) if f.endswith('.html')])
    old_ver = [f for f in htmls if OLD in open(os.path.join(ROOT, f), encoding='utf-8').read() and f != 'admin-deliver.html']
    new_ver = [f for f in htmls if ('?v=' + VER) in open(os.path.join(ROOT, f), encoding='utf-8').read()]
    chk('정적 — 32개 HTML 모두 ?v=%s (구 %s 없음) · admin-deliver.html 은 리다이렉트 전용 제외 · 전체 %d개' % (VER, OLD, len(htmls)),
        not old_ver and len(new_ver) == 32 and 'admin-deliver.html' not in new_ver and len(htmls) == 33, (old_ver[:3], len(new_ver)))
    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    rep_html = open(os.path.join(ROOT, 'admin-report.html'), encoding='utf-8').read()
    chk('정적 app.js — BYEOLJI_MODE_KEY=sbl_byeolji_mode_v1 · BYEOLJI_USE_TODAY_UNTIL_LAUNCH=true · kstTodayISO(Asia/Seoul) · byeoljiReceiptISO · data-mode · 예전 byeoljiWithBg 제거',
        "var BYEOLJI_MODE_KEY = 'sbl_byeolji_mode_v1';" in app and 'var BYEOLJI_USE_TODAY_UNTIL_LAUNCH = true;' in app and 'function kstTodayISO()' in app
        and "timeZone: 'Asia/Seoul'" in app and 'function byeoljiReceiptISO()' in app and "data-mode=\"' + sheetMode + '\"" in app
        and 'byeoljiWithBg' not in app and 'byeoljiWithBg' not in rep_html and (VER in app))
    chk('정적 admin-report.html — 인쇄 방식 토글(📄 서식 포함 (기본) / ⬜ 빈칸 전용 (글씨만)) · 신청일 안내 #byeoljiDateHint · 인쇄 버튼 옆 배치',
        all(x in rep_html for x in ['id="byeoljiModeForm"', 'id="byeoljiModeBlank"', '서식 포함 (기본)', '빈칸 전용 (글씨만)', 'id="byeoljiDateHint"', 'data-byeoljimode="form"', 'data-byeoljimode="blank"'])
        and rep_html.index('btnByeoljiBatchPrint') < rep_html.index('byeoljiModeForm') < rep_html.index('byeoljiBatchPrintWrap'))
    chk('정적 style.css — .byeolji-mode 토글 · [data-mode="blank"] 흐린 안내 · 인쇄 print-color-adjust:exact · with-bg 배경 보임 규칙 유지',
        '.byeolji-mode{' in css and '.byeolji-sheet[data-mode="blank"] img.byeolji-bg{opacity:.35}' in css and 'print-color-adjust:exact' in css
        and 'body.printing-byeolji #byeoljiSheet.with-bg img.byeolji-bg{display:block !important' in css
        and 'body.printing-byeolji-batch #byeoljiBatchPrintWrap .byeolji-sheet.with-bg img.byeolji-bg{display:block !important' in css)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]

    def make_ctx(browser, viewport=(1440, 900), init_js=None, tz=None):
        def route(r):
            rq = r.request
            if '/rest/v1/' in rq.url:
                if rq.method == 'GET' and '/lottery_state' in rq.url:
                    r.fulfill(status=200, content_type='application/json', body=json.dumps([row], ensure_ascii=False))
                elif rq.method != 'GET':
                    BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
                    r.fulfill(status=200, content_type='application/json', body='[]')
                else:
                    r.fulfill(status=200, content_type='application/json', body='[]')
                return
            r.continue_()
        kw = {'viewport': {'width': viewport[0], 'height': viewport[1]}}
        if tz:
            kw['timezone_id'] = tz
        ctx = browser.new_context(**kw)
        if init_js:
            ctx.add_init_script(init_js)
        ctx.route('**/*', route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        return ctx, pg, errs

    def real_errs(errs):
        return [e for e in errs if 'Failed to load resource' not in e and 'ERR_FAILED' not in e]

    def open_report(pg, errs):
        pg.goto(base + 'admin-report.html', wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=45000)
        pg.wait_for_timeout(500)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(350)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

        # ── 1) 기본 상태: 처음 여는 사람은 바로 '서식 포함' ────────────────
        ctx, pg, errs = make_ctx(browser)
        open_report(pg, errs)
        st0 = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        btn_txt = pg.evaluate("() => ({ form: document.getElementById('byeoljiModeForm').textContent.trim(), blank: document.getElementById('byeoljiModeBlank').textContent.trim(), formAria: document.getElementById('byeoljiModeForm').getAttribute('aria-checked'), blankAria: document.getElementById('byeoljiModeBlank').getAttribute('aria-checked'), ls: localStorage.getItem('sbl_byeolji_mode_v1') })")
        chk('기본값 = 서식 포함 — 새 방문자(저장값 없음) mode=%s · withBg=%s · 배경 opacity=%s · 토글 「%s」 켜짐 · 「%s」 꺼짐 · localStorage 없음(%s)' %
            (st0['mode'], st0['withBg'], st0['bgOpacity'], btn_txt['form'], btn_txt['blank'], btn_txt['ls']),
            st0['mode'] == 'form' and st0['withBg'] is True and st0['modeFormOn'] and not st0['modeBlankOn'] and st0['bgOpacity'] == '1'
            and btn_txt['form'] == '📄 서식 포함 (기본)' and btn_txt['blank'] == '⬜ 빈칸 전용 (글씨만)' and btn_txt['formAria'] == 'true' and btn_txt['blankAria'] == 'false' and btn_txt['ls'] is None,
            (st0.get('mode'), st0.get('withBg'), st0.get('bgOpacity'), btn_txt))

        # 31개 좌표·칸 넘침 — r196 그대로
        got_coords = [(f['top'], f['left'], f['w']) for f in st0['fields']]
        grp = pg.evaluate("SEOSAN_VERIFY.byeoljiGroups('2026-12-28')")
        txtn = {g['key']: g['textN'] for g in grp}
        over = []
        for g in grp:
            s2 = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28',%s)" % json.dumps(g['key']))
            for f in s2['fields']:
                if f['top'] in ('38.4%', '42%') and f['left'] in ('16.5%', '62.5%') and f['sw'] > f['cw'] + 1:
                    if f['left'] == '62.5%' and txtn.get(g['key']) == 1:
                        continue
                    over.append((g['company'], f['t'], f['sw'], f['cw']))
        pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        pg.wait_for_timeout(250)
        chk('31개 필드 좌표 100%% 그대로(기대 31) · 28업체 모두 칸 넘침 %d개 · r196 합산 28업체/424매 유지(합산 %d매 == 원본 %d매) · 일괄 버튼 「%s」' %
            (len(over), sum(g['qty'] for g in grp), sum(a['qty'] for a in pg.evaluate("SEOSAN_VERIFY.byeoljiApps('2026-12-28')")), st0['btn']),
            len(got_coords) == 31 and got_coords == EXPECT_COORDS and not over and len(grp) == 28 and sum(g['qty'] for g in grp) == 424
            and st0['btn'] == '🖨️ 이번 회차 전체 일괄 인쇄 (28업체 · 총 424매)', (len(got_coords), over[:3]))

        # ── 2) 신청일 = 오늘(KST) : 미리보기 ─────────────────────────────
        chk('신청일(KST 오늘) 미리보기 — 필드(76.8%% 64.3/72.3/76.5) 「%s %s %s」 = %s · 안내문 「%s」' %
            (st0['receipt'][:4], st0['receipt'][5:7], st0['receipt'][8:10], TODAY_KST, st0['dateHint']),
            st0['receipt'] == TODAY_KST and TODAY_KST_KR in st0['dateHint'])

        # ── 3) 화면 스크린샷 (서식 포함 기본) ────────────────────────────
        pg.evaluate("document.getElementById('byeoljiPanel').scrollIntoView({block:'start'}); window.scrollBy(0,-80);")
        pg.wait_for_timeout(300)
        save_shot(pg, 'r198_report_byeolji_form_1440.png')

        # ── 4) 단건 인쇄 PDF (서식 포함 · 배경 그래픽 끔) ────────────────
        def pdf_print(pg, mode, kind, pb=False):
            """실제 버튼과 같은 방식으로 인쇄 상태를 만들고 PDF를 뽑는다 — 기본 print_background=False."""
            if mode == 'blank':
                pg.evaluate("document.getElementById('byeoljiModeBlank').click()")
                pg.wait_for_timeout(250)
            else:
                pg.evaluate("document.getElementById('byeoljiModeForm').click()")
                pg.wait_for_timeout(250)
            pg.evaluate("() => { document.getElementById('printPageRule').textContent = '@page{size:A4 portrait;margin:0}'; }")
            if kind == 'single':
                pg.evaluate("document.body.classList.add('printing-byeolji')")
            else:
                pg.evaluate("() => { document.getElementById('byeoljiBatchPrintWrap').innerHTML = SEOSAN_VERIFY.byeoljiBatchHTML(); document.body.classList.add('printing-byeolji-batch'); }")
            pg.emulate_media(media='print')
            pg.wait_for_timeout(300)
            return pg.pdf(format='A4', print_background=pb, prefer_css_page_size=True)

        def cleanup_print(pg, kind):
            if kind == 'single':
                pg.evaluate("document.body.classList.remove('printing-byeolji')")
            else:
                pg.evaluate("() => { document.body.classList.remove('printing-byeolji-batch'); document.getElementById('byeoljiBatchPrintWrap').innerHTML = ''; }")
            pg.evaluate("document.getElementById('printPageRule').textContent = ''")
            pg.emulate_media(media='screen')
            pg.wait_for_timeout(120)

        pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        pg.wait_for_timeout(250)
        # 인쇄 전 미디어에서 칸 배치 — 잘림·겹침 확인용
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('printing-byeolji')")
        pg.wait_for_timeout(150)
        geo = pg.evaluate("""() => {
            const sh = document.getElementById('byeoljiSheet'); const sr = sh.getBoundingClientRect();
            const img = sh.querySelector('img.byeolji-bg'); const ir = img.getBoundingClientRect();
            const flds = Array.from(sh.querySelectorAll('.byeolji-field')).map(e => { const r = e.getBoundingClientRect(); return { t: e.textContent, l: r.left - sr.left, tp: r.top - sr.top, r: r.right - sr.left, b: r.bottom - sr.top }; });
            return { sw: sr.width, sh: sr.height, imgW: ir.width, imgH: ir.height, imgOv: getComputedStyle(img).objectFit, imgDisp: getComputedStyle(img).display, imgOp: getComputedStyle(img).opacity,
                     out: flds.filter(f => f.r > sr.width + 0.6 || f.b > sr.height + 0.6 || f.l < -0.6 || f.tp < -0.6).map(f => f.t) };
        }""")
        pg.evaluate("document.body.classList.remove('printing-byeolji')")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(120)
        chk('인쇄 레이아웃(서식 포함) — 시트 %.1f×%.1fpx(A4 210×297mm 비율) · 배경 <img> %.0f×%.0fpx object-fit:%s display:%s opacity:%s · 31칸 모두 시트 안(밖으로 넘친 칸 %d개)' %
            (geo['sw'], geo['sh'], geo['imgW'], geo['imgH'], geo['imgOv'], geo['imgDisp'], geo['imgOp'], len(geo['out'])),
            abs(geo['sw'] / geo['sh'] - 210.0 / 297.0) < 0.01 and geo['imgDisp'] == 'block' and geo['imgOp'] == '1' and geo['imgOv'] == 'fill' and not geo['out'], geo)

        pdf_single_form = pdf_print(pg, 'form', 'single')
        cleanup_print(pg, 'single')
        p1 = os.path.join(SHOTS, 'r198_single_form_pbOFF.pdf')
        open(p1, 'wb').write(pdf_single_form)
        d_sf = fitz.open(p1)
        pg1 = d_sf[0]
        g_sf, w_, h_ = gray_of(pg1)
        chk('단건 인쇄 PDF(서식 포함 · print_background=False — "배경 그래픽" 꺼진 상태) — %d장 · %.1f×%.1fpt(A4) · 서식 이미지 %d개 · 글자 %d개' %
            (d_sf.page_count, pg1.rect.width, pg1.rect.height, len(pg1.get_images(full=True)), len(words_of(pg1))),
            d_sf.page_count == 1 and abs(pg1.rect.width - 595) < 1.5 and abs(pg1.rect.height - 842) < 1.5 and len(pg1.get_images(full=True)) == 1 and ink_frac(g_sf, w_, h_, 0.04, 0.12) > 0.02,
            (d_sf.page_count, pg1.rect, len(pg1.get_images(full=True)), ink_frac(g_sf, w_, h_, 0.04, 0.12)))
        pg1.get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r198_single_form_pbOFF_p1.png'))

        # 배경 그래픽 ON(True)와 픽셀 비교 — 결과가 사실상 같은지
        pdf_single_form_bg = pdf_print(pg, 'form', 'single', pb=True)
        cleanup_print(pg, 'single')
        d_sf_bg = fitz.open(stream=pdf_single_form_bg, filetype='pdf')
        g_sf2, _, _ = gray_of(d_sf_bg[0])
        diff_bg = mean_abs_diff(g_sf, g_sf2)
        chk('단건 — print_background=False 결과가 True 와 픽셀 평균차 %.2f/255 (같은 서식·글씨 · 배경 그래픽 옵션과 무관)' % diff_bg, diff_bg < 1.0, diff_bg)

        # 신청일이 PDF 글자에도
        w_sf = words_of(pg1)
        date_words = [w for w in w_sf if w[2] > 600 and w[0] in (TODAY_KST[:4], TODAY_KST[5:7], TODAY_KST[8:10])]
        ytxt = [w[0] for w in sorted([w for w in w_sf if w[2] > 630 and w[2] < 670], key=lambda t: t[1])]
        chk('단건 PDF 신청일 줄 글자 — %s (기대 %s %s %s) · 오늘(KST) %s' % (ytxt, TODAY_KST[:4], TODAY_KST[5:7], TODAY_KST[8:10], TODAY_KST),
            len(date_words) == 3, (ytxt, date_words))

        # 단건 미리보기 좌표 == PDF 좌표 (칸 % → PDF pt)
        wmap = {}
        for w in w_sf:
            wmap.setdefault(w[0], []).append(w)
        def near(txt, topPct, leftPct, wPct):
            exp_x = float(leftPct.strip('%')) / 100 * pg1.rect.width
            exp_y = float(topPct.strip('%')) / 100 * pg1.rect.height
            return any(abs(x - exp_x) < 3 and abs(y - exp_y) < 4 for (_t, x, y, _x1, _y1) in wmap.get(txt, []))
        loc_ok = near('가람디자인', '19.4%', '33.5%', '22%') and near('2026', '76.8%', '64.3%', '6%') and near('13', '35%', '41%', '10%') and near('710×90', '35%', '54%', '14%')
        chk('미리보기(31칸 % 좌표) ↔ 단건 PDF 위치 일치 — 가람디자인(19.4%·33.5%) · 13(35%·41%) · 710×90(35%·54%) · 2026(76.8%·64.3%) 모두 ±3~4pt 안',
            loc_ok)

        # ── 5) 빈칸 전용 인쇄 — 배경 없이 같은 자리 ──────────────────────
        pdf_single_blank = pdf_print(pg, 'blank', 'single')
        cleanup_print(pg, 'single')
        p2 = os.path.join(SHOTS, 'r198_single_blank_pbOFF.pdf')
        open(p2, 'wb').write(pdf_single_blank)
        d_sb = fitz.open(p2)
        pb1 = d_sb[0]
        g_sb, w2_, h2_ = gray_of(pb1)
        same, why = same_layout(words_of(pg1), words_of(pb1))
        chk('빈칸 전용 단건 PDF — %d장 · 서식 이미지 %d개(배경 없음) · 머리 영역 잉크 %.4f(서식 포함 %.4f) · 글자 위치가 서식 포함 PDF와 100%% 동일=%s' %
            (d_sb.page_count, len(pb1.get_images(full=True)), ink_frac(g_sb, w2_, h2_, 0.04, 0.12), ink_frac(g_sf, w_, h_, 0.04, 0.12), same),
            d_sb.page_count == 1 and len(pb1.get_images(full=True)) == 0 and ink_frac(g_sb, w2_, h2_, 0.04, 0.12) == 0 and same, (why, ink_frac(g_sb, w2_, h2_, 0.04, 0.12)))
        pb1.get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r198_single_blank_pbOFF_p1.png'))

        # ── 6) 일괄 인쇄 PDF (28장) — 서식 포함 ──────────────────────────
        pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        pg.wait_for_timeout(200)
        pdf_batch_form = pdf_print(pg, 'form', 'batch')
        cleanup_print(pg, 'batch')
        p3 = os.path.join(SHOTS, 'r198_batch_form_pbOFF_28firms.pdf')
        open(p3, 'wb').write(pdf_batch_form)
        d_bf = fitz.open(p3)
        imgs_all = [len(d_bf[i].get_images(full=True)) for i in range(d_bf.page_count)]
        ink_all = []
        blank_pages = []
        for i in range(d_bf.page_count):
            gi, wi_, hi_ = gray_of(d_bf[i])
            f = ink_frac(gi, wi_, hi_, 0.04, 0.12)
            ink_all.append(f)
            if f < 0.02:
                blank_pages.append(i + 1)
        same_b1, why_b1 = same_layout(words_of(pg1), words_of(d_bf[0]))
        last_company = grp[-1]['company']
        last_words = [w[0] for w in words_of(d_bf[d_bf.page_count - 1])]
        chk('일괄 인쇄 PDF(서식 포함 · print_background=False) — %d장 == 28업체 · 전 페이지 서식 이미지 1개(%s) · 빈 장 없음(빈 페이지 %s · 머리 잉크 최소 %.3f) · 1쪽=단건 PDF와 동일=%s · 마지막 쪽 「%s」' %
            (d_bf.page_count, 'all 1' if all(x == 1 for x in imgs_all) else imgs_all[:5], blank_pages, min(ink_all), same_b1, last_company),
            d_bf.page_count == 28 and all(x == 1 for x in imgs_all) and not blank_pages and min(ink_all) > 0.02 and same_b1 and last_company in last_words,
            (d_bf.page_count, imgs_all[:3], blank_pages, same_b1, why_b1, last_company, last_words[:5]))
        d_bf[0].get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r198_batch_form_pbOFF_p1.png'))
        d_bf[1].get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r198_batch_form_pbOFF_p2.png'))
        d_bf[d_bf.page_count - 1].get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r198_batch_form_pbOFF_plast.png'))

        # ── 7) 일괄 인쇄 PDF — 빈칸 전용 ─────────────────────────────────
        pdf_batch_blank = pdf_print(pg, 'blank', 'batch')
        cleanup_print(pg, 'batch')
        p4 = os.path.join(SHOTS, 'r198_batch_blank_pbOFF_28firms.pdf')
        open(p4, 'wb').write(pdf_batch_blank)
        d_bb = fitz.open(p4)
        imgs_bb = [len(d_bb[i].get_images(full=True)) for i in range(d_bb.page_count)]
        same_bb, why_bb = same_layout(words_of(d_bf[0]), words_of(d_bb[0]))
        chk('일괄 인쇄 PDF(빈칸 전용 · print_background=False) — %d장 · 서식 이미지 합 %d개(전부 0) · 1쪽 글자 위치가 서식 포함과 동일=%s' %
            (d_bb.page_count, sum(imgs_bb), same_bb),
            d_bb.page_count == 28 and sum(imgs_bb) == 0 and same_bb, (d_bb.page_count, sum(imgs_bb), why_bb))

        # 다시 서식 포함으로 돌려 둠
        pg.evaluate("document.getElementById('byeoljiModeForm').click()")
        pg.wait_for_timeout(250)

        # ── 8) 토글 동작 · 저장 · 다시 열기 ──────────────────────────────
        pg.evaluate("document.getElementById('byeoljiModeBlank').click()")
        pg.wait_for_timeout(300)
        stb = pg.evaluate("SEOSAN_VERIFY.byeoljiState()")
        lsb = pg.evaluate("localStorage.getItem('sbl_byeolji_mode_v1')")
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('printing-byeolji')")
        pg.wait_for_timeout(150)
        disp_blank = pg.evaluate("getComputedStyle(document.querySelector('#byeoljiSheet img.byeolji-bg')).display")
        pg.emulate_media(media='screen')
        pg.evaluate("document.body.classList.remove('printing-byeolji')")
        pg.wait_for_timeout(120)
        save_shot(pg, 'r198_report_byeolji_blank_1440.png')
        pg.evaluate("document.getElementById('byeoljiModeForm').click()")
        pg.wait_for_timeout(250)
        stf = pg.evaluate("SEOSAN_VERIFY.byeoljiState()")
        lsf = pg.evaluate("localStorage.getItem('sbl_byeolji_mode_v1')")
        chk('토글 — ⬜ 빈칸 전용 클릭: mode=%s withBg=%s opacity=%s 저장=%s · 인쇄에서 배경 display=%s  →  📄 서식 포함 클릭: mode=%s opacity=%s 저장=%s' %
            (stb['mode'], stb['withBg'], stb['bgOpacity'], lsb, disp_blank, stf['mode'], stf['bgOpacity'], lsf),
            stb['mode'] == 'blank' and stb['modeBlankOn'] and not stb['withBg'] and stb['bgOpacity'] == '0.35' and lsb == 'blank' and disp_blank == 'none'
            and stf['mode'] == 'form' and stf['modeFormOn'] and stf['withBg'] and stf['bgOpacity'] == '1' and lsf == 'form', (stb['mode'], disp_blank, stf['mode']))

        # 사용자가 빈칸 전용을 골라 두면 다시 열어도 빈칸 전용(명시적 선택 존중)
        pg.evaluate("document.getElementById('byeoljiModeBlank').click()")
        pg.wait_for_timeout(250)
        pg.reload(wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=45000)
        pg.wait_for_timeout(450)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(300)
        str_ = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        chk('저장된 선택 존중 — 빈칸 전용을 고른 뒤 새로고침하면 빈칸 전용(%s)으로 열림 (처음 방문·예전 저장값은 서식 포함)' % str_['mode'], str_['mode'] == 'blank')
        pg.evaluate("document.getElementById('byeoljiModeForm').click()")
        pg.wait_for_timeout(200)

        # ── 9) 예전 저장값(sbl_byeolji_offset_v1 withBg:false) 호환 ────────
        ctx2, pg2, errs2 = make_ctx(browser, init_js="localStorage.setItem('sbl_byeolji_offset_v1', JSON.stringify({x:1.5, y:-1, withBg:false}));")
        open_report(pg2, errs2)
        st2 = pg2.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        tr2 = pg2.evaluate("document.getElementById('byeoljiFieldsLayer').style.transform")
        chk('예전 저장값 호환 — sbl_byeolji_offset_v1={x:1.5,y:-1,withBg:false} 인데도 열자마자 서식 포함(mode=%s · withBg=%s · opacity=%s) · 보정값 유지 x=%s y=%s transform「%s」' %
            (st2['mode'], st2['withBg'], st2['bgOpacity'], st2['offX'], st2['offY'], tr2),
            st2['mode'] == 'form' and st2['withBg'] and st2['bgOpacity'] == '1' and st2['offX'] == '1.5' and st2['offY'] == '-1' and tr2 == 'translate(1.5mm, -1mm)',
            (st2.get('mode'), st2.get('offX'), st2.get('offY'), tr2))
        ctx2.close()

        # ── 10) 로컬 시간대가 이틀 전이어도 오늘(KST) ────────────────────
        la_today = datetime.datetime.now(ZoneInfo('America/Los_Angeles')).strftime('%Y-%m-%d')
        ctx3, pg3, errs3 = make_ctx(browser, tz='America/Los_Angeles')
        open_report(pg3, errs3)
        st3 = pg3.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        tz3 = pg3.evaluate("() => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); }")
        chk('시간대 무관(KST) — 브라우저 로컬 날짜 America/Los_Angeles=%s(어제) 인데도 신청일 「%s」 = 오늘 KST %s' % (tz3, st3['receipt'], TODAY_KST),
            st3['receipt'] == TODAY_KST and la_today != TODAY_KST, (tz3, la_today, st3['receipt']))
        ctx3.close()

        # ── 11) 자정 넘김 — 2026-12-31 15:30 UTC = 2027-01-01 00:30 KST → 내일 날짜 자동 ──
        roll = pg.evaluate("""() => {
            const R = Date; const T1 = Date.parse('2026-12-31T15:30:00Z'); const T0 = Date.parse('2026-12-31T14:30:00Z');
            function mock(T) { return class extends R { constructor(...a) { if (a.length) super(...a); else super(T); } static now() { return T; } }; }
            let out = {};
            window.Date = mock(T1); out.after = SEOSAN_VERIFY.byeoljiReceiptISO(); out.afterToday = SEOSAN_VERIFY.byeoljiTodayKST();
            SEOSAN_VERIFY.byeoljiGo('2026-12-28',''); out.afterReceipt = SEOSAN_VERIFY.byeoljiState().receipt;
            window.Date = mock(T0); out.before = SEOSAN_VERIFY.byeoljiReceiptISO();
            window.Date = R; SEOSAN_VERIFY.byeoljiGo('2026-12-28','');
            return out;
        }""")
        chk('자정 넘김(KST) — 2026-12-31 14:30Z(23:30 KST) 「%s」 → 15:30Z(2027-01-01 00:30 KST) 「%s」 · 서식 필드 「%s」 (바로 다음 날 2027/01/01)' %
            (roll['before'], roll['after'], roll['afterReceipt']),
            roll['before'] == '2026-12-31' and roll['after'] == '2027-01-01' and roll['afterToday'] == '2027-01-01' and roll['afterReceipt'] == '2027-01-01', roll)

        # ── 12) 실제 버튼 클릭 경로 — 인쇄 직전 다시 그려 최신 날짜·모드 반영 ──
        clickres = pg.evaluate("""() => {
            const calls = [];
            window.print = function () { calls.push({ cls: document.body.className, rule: (document.getElementById('printPageRule')||{}).textContent }); };
            const sh = document.getElementById('byeoljiSheet');
            const f = sh.querySelector('.byeolji-field[style*="top:76.8%"][style*="left:64.3%"]');
            f.textContent = 'XXXX';
            document.getElementById('btnByeoljiPrint').click();
            const r = { calls: calls.slice(), restored: document.querySelector('#byeoljiSheet .byeolji-field[style*="top:76.8%"][style*="left:64.3%"]').textContent };
            return r;
        }""")
        pg.wait_for_timeout(900)
        after_single = pg.evaluate("() => ({ cls: document.body.className, rule: document.getElementById('printPageRule').textContent })")
        chk('선택 건 인쇄 버튼 클릭 — 인쇄 직전 미리보기 다시 그림(찍어 둔 XXXX → 「%s」 복원) · 인쇄 중 class「%s」 · @page 「%s」 · 끝나면 정리(class「%s」)' %
            (clickres['restored'], (clickres['calls'][0]['cls'] if clickres['calls'] else ''), (clickres['calls'][0]['rule'] if clickres['calls'] else ''), after_single['cls']),
            clickres['restored'] == '2026' and clickres['calls'] and 'printing-byeolji' in clickres['calls'][0]['cls'] and clickres['calls'][0]['rule'] == '@page{size:A4 portrait;margin:0}'
            and 'printing-byeolji' not in after_single['cls'] and after_single['rule'] == '', (clickres, after_single))

        batchres = pg.evaluate("""() => {
            const calls = [];
            window.print = function () { const w = document.getElementById('byeoljiBatchPrintWrap'); calls.push({ cls: document.body.className, n: w.querySelectorAll('.byeolji-sheet').length, withBg: w.querySelectorAll('.byeolji-sheet.with-bg').length, mode: w.querySelector('.byeolji-sheet') ? w.querySelector('.byeolji-sheet').getAttribute('data-mode') : '' }); };
            document.getElementById('btnByeoljiBatchPrint').click();
            return calls.slice();
        }""")
        pg.wait_for_timeout(1100)
        after_batch = pg.evaluate("() => ({ cls: document.body.className, n: document.getElementById('byeoljiBatchPrintWrap').querySelectorAll('.byeolji-sheet').length, rule: document.getElementById('printPageRule').textContent })")
        chk('일괄 인쇄 버튼 클릭 — 인쇄 중 시트 %d장 · 서식 포함(with-bg) %d장 · data-mode=%s · class「%s」 · 끝나면 정리(시트 %d장 · class「%s」)' %
            (batchres[0]['n'] if batchres else 0, batchres[0]['withBg'] if batchres else 0, batchres[0]['mode'] if batchres else '', batchres[0]['cls'] if batchres else '', after_batch['n'], after_batch['cls']),
            batchres and batchres[0]['n'] == 28 and batchres[0]['withBg'] == 28 and batchres[0]['mode'] == 'form' and 'printing-byeolji-batch' in batchres[0]['cls']
            and after_batch['n'] == 0 and 'printing-byeolji-batch' not in after_batch['cls'] and after_batch['rule'] == '', (batchres, after_batch))

        # ── 13) 다른 보고서·패널 무변 · 오류 0 ────────────────────────────
        reg = pg.evaluate("""() => ({ cover: (document.getElementById('reportPreview')||{}).innerHTML.length, coverTxt: ((document.getElementById('reportPreview')||{}).textContent||'').slice(0, 60), desig: !!document.getElementById('desigBatchPanel'), dateInp: !!document.getElementById('reportDate'), reportInfo: (document.getElementById('reportInfo')||{}).textContent,
            docW: document.documentElement.scrollWidth, win: window.innerWidth })""")
        chk('다른 보고서 그대로 — 시청 신고 표지 미리보기 %d자 · 게시 지정서 일괄 패널 유지 · 표지 날짜 입력칸 유지 · 가로 넘침 없음(%d/%d) · console/page 오류 %d' %
            (reg['cover'], reg['docW'], reg['win'], len(real_errs(errs))),
            reg['cover'] > 500 and reg['desig'] and reg['dateInp'] and reg['docW'] <= reg['win'] and not real_errs(errs), (reg, real_errs(errs)[:2]))

        # 1280 폭에서도 토글·안내가 넘치지 않는지
        pg.set_viewport_size({'width': 1280, 'height': 800})
        pg.wait_for_timeout(350)
        lay = pg.evaluate("""() => { const t = document.getElementById('byeoljiModeTabs').getBoundingClientRect(); const d = document.getElementById('byeoljiDateHint').getBoundingClientRect(); const row = document.getElementById('byeoljiDateHint').parentElement.getBoundingClientRect(); return { docW: document.documentElement.scrollWidth, win: window.innerWidth, tabsW: Math.round(t.width), tabsH: Math.round(t.height), hintInRow: d.right <= row.right + 1 && d.left >= row.left - 1, hintTxt: document.getElementById('byeoljiDateHint').textContent }; }""")
        save_shot(pg, 'r198_report_byeolji_form_1280.png')
        chk('1280×800 — 가로 넘침 없음(%d/%d) · 토글 두 칸 한 줄(%d×%dpx) · 신청일 안내 줄 안에 들어옴=%s' % (lay['docW'], lay['win'], lay['tabsW'], lay['tabsH'], lay['hintInRow']),
            lay['docW'] <= lay['win'] and lay['tabsH'] < 44 and lay['hintInRow'], lay)
        ctx.close()

        browser.close()

    # ── 공용 DB 읽기 전용 ──────────────────────────────────────────────
    row2 = rest_state()
    same_db = (row2['version'] == V0 and state_hash(row2['state']) == H0)
    writes_blocked = len(BLOCKED) > 0 and all(('PATCH' in b or 'POST' in b or 'PUT' in b or 'DELETE' in b) for b in BLOCKED)
    chk('공용 DB 읽기 전용 — 테스트의 비GET 쓰기 시도 %d회 전부 가로채 차단(%s) · 버전 %s→%s%s' %
        (len(BLOCKED), sorted(set(BLOCKED))[:4], V0, row2['version'], '' if same_db else ' · 그 사이 외부 사용자(%s, %s) 활동으로 바뀜 — 내 테스트 요청은 서버에 닿지 않음' % (row2.get('updated_by'), row2.get('updated_at'))),
        writes_blocked and (same_db or (row2.get('updated_by') != '테스트')), (V0, row2['version'], BLOCKED[:4]))

    passed = sum(1 for r in RESULTS if r[1])
    print('\n==== r198 로컬 검증 %d/%d PASS ====' % (passed, len(RESULTS)))
    print('증거 폴더:', SHOTS)
    return 0 if passed == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(main())
