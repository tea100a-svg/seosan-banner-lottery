# -*- coding: utf-8 -*-
"""r199 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 (공용 DB 읽기 전용).

  · HTTP 200 — 9개 HTML · assets/app.js · assets/style.css · assets/form-byeolji1.jpg?v=20261231r199
  · 라이브 배경 이미지 sha256 == 로컬 저장소 assets/form-byeolji1.jpg (깨끗한 deskew 본) · 1240×1754 · 수평선 ±0.08° 이내 · 세로 구분선 수직
  · 라이브 admin-report 별지 제1호서식 — 기본 '서식 포함' · 배경 img src ?v=20261231r199 · 신청일 = 오늘(KST) · 28업체/424매
  · 라이브 인쇄 PDF (print_background=False) — 단건 1장(서식 이미지 1240×1754 1개) · 일괄 28장(전 페이지 이미지)
  · 라이브 PDF 옥외광고사업등록번호 글자 — 우측 표 끝선 안쪽
  · 빈칸 전용 토글 — PDF 이미지 0개 · 서식 포함으로 되돌림 · 다른 페이지 정상(홈) · console/page 오류 0 · 공용 DB 비GET 차단
"""
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
import cv2
import numpy as np
import pymupdf as fitz
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261231r199'
OLD = '20261231r198'
OUT = os.environ.get('R199_SHOTS') or '/workspace/evidence/r199'
LOCAL_IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'form-byeolji1.jpg')
import datetime
from zoneinfo import ZoneInfo
KST = ZoneInfo('Asia/Seoul')
TODAY_KST = datetime.datetime.now(KST).strftime('%Y-%m-%d')
RES = []
BLOCKED = []
TBL_RIGHT, DIV_X = 1118.0, 816.0
RULE_Y = {'top_header': 204.0, 'hdr_bottom': 248.2, 'hdr_double': 255.0, 'after_name': 417.0, 'dbl1': 579.0, 'dbl2': 590.4,
          'safety_top1': 939.0, 'safety_top2': 950.6, 'safety_bottom': 1047.0, 'under_para': 1223.6, 'thick_bar': 1603.2}


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:800]))


def rest():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def fetch(url, raw=False):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            b = r.read()
            return (b if raw else b.decode('utf-8', errors='replace')), r.status
    except urllib.error.HTTPError as e:
        return (b'' if raw else ''), e.code


def fit_hline(gray, y0, xr=(150, 1080), half=5, thr=175, iters=3):
    a, b = 0.0, y0
    for _ in range(iters):
        xs, ys = [], []
        for x in range(xr[0], xr[1]):
            yc = a * x + b
            ya, yb = int(round(yc)) - half, int(round(yc)) + half + 1
            col = gray[ya:yb, x].astype(float)
            if col.min() > 200:
                continue
            w = np.clip(thr - col, 0, None)
            if w.sum() < 40:
                continue
            xs.append(x); ys.append((np.arange(ya, yb) * w).sum() / w.sum())
        xs = np.array(xs, float); ys = np.array(ys, float)
        keep = np.ones(len(xs), bool)
        for _ in range(5):
            A = np.polyfit(xs[keep], ys[keep], 1)
            res = ys - (A[0] * xs + A[1])
            s = np.median(np.abs(res[keep])) * 1.4826 + 0.05
            keep = np.abs(res) < max(0.8, 2.5 * s)
        a, b = float(A[0]), float(A[1])
    return a, b


def main():
    os.makedirs(OUT, exist_ok=True)
    ts = str(int(time.time()))
    pages = ['index.html', 'admin-official.html', 'admin-pay.html', 'admin-report.html', 'admin-loc.html', 'admin-docs.html', 'board-schedule.html', 'apply.html', 'remain.html']
    hds = {}
    codes = {}
    for p in pages:
        hds[p], codes[p] = fetch(BASE + p + '?x=' + ts)
    app, codes['app.js'] = fetch(BASE + 'assets/app.js?v=' + VER + '&x=' + ts)
    css, codes['style.css'] = fetch(BASE + 'assets/style.css?v=' + VER + '&x=' + ts)
    img_bytes, codes['form-byeolji1.jpg'] = fetch(BASE + 'assets/form-byeolji1.jpg?v=' + VER + '&x=' + ts, raw=True)
    all200 = all(c == 200 for c in codes.values())
    chk('라이브 HTTP 200 — HTML 9개 · app.js · style.css · form-byeolji1.jpg (?v=%s) 모두 200 (%s)' % (VER, {k: v for k, v in codes.items() if v != 200}),
        all200, codes)
    chk('라이브 배포 — 9개 HTML 모두 자산 ?v=%s(구 %s 없음) · app.js BYEOLJI_MODE_KEY·BYEOLJI_USE_TODAY_UNTIL_LAUNCH=true·kstTodayISO(Asia/Seoul)·data-mode · 배경 img src ?v=%s · 요청 좌표(옥외등록번호 66.5%% · 오른쪽 칸 12.5%%/13%% · 광고내용 27.5%%) · style.css .byeolji-mode' % (VER, OLD, VER),
        all(('?v=' + VER) in h and OLD not in h for h in hds.values())
        and "var BYEOLJI_MODE_KEY = 'sbl_byeolji_mode_v1';" in app and 'var BYEOLJI_USE_TODAY_UNTIL_LAUNCH = true;' in app and "timeZone: 'Asia/Seoul'" in app
        and 'byeoljiWithBg' not in app and '.byeolji-mode{' in css and '.byeolji-sheet[data-mode="blank"] img.byeolji-bg{opacity:.35}' in css
        and ('src="assets/form-byeolji1.jpg?v=' + VER + '"') in app and "f(26.0, 66.5, 23, regNo, 'sm-txt')" in app and app.count('77.5, 12.5,') == 5
        and app.count('77.0, 13,') == 2 and 'f(42.0, 62.5, 27.5, contentTxt)' in app)
    chk('라이브 admin-report.html — 인쇄 방식 토글 「📄 서식 포함 (기본)」/「⬜ 빈칸 전용 (글씨만)」 · #byeoljiDateHint · 예전 #byeoljiWithBg 없음',
        all(x in hds['admin-report.html'] for x in ['id="byeoljiModeForm"', 'id="byeoljiModeBlank"', '서식 포함 (기본)', '빈칸 전용 (글씨만)', 'id="byeoljiDateHint"']) and 'byeoljiWithBg' not in hds['admin-report.html'])

    # ── 라이브 배경 이미지 ──────────────────────────────────────────────
    sha_live = hashlib.sha256(img_bytes).hexdigest()
    sha_local = hashlib.sha256(open(LOCAL_IMG, 'rb').read()).hexdigest() if os.path.exists(LOCAL_IMG) else ''
    arr = np.frombuffer(img_bytes, np.uint8)
    gray = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    shp = (gray.shape[1], gray.shape[0]) if gray is not None else (0, 0)
    chk('라이브 배경 form-byeolji1.jpg — %d×%d · %d바이트 · sha256 %s… == 로컬 자산 %s… (일치=%s)' % (shp[0], shp[1], len(img_bytes), sha_live[:16], sha_local[:16], sha_live == sha_local),
        gray is not None and shp == (1240, 1754) and sha_live == sha_local, (shp, sha_live[:16], sha_local[:16]))
    if gray is not None:
        angs = {}
        for k, y0 in RULE_Y.items():
            a, b = fit_hline(gray, y0)
            angs[k] = float(np.degrees(np.arctan2(a, 1)))
        worst = max(angs, key=lambda k: abs(angs[k]))
        chk('라이브 배경 수평 보정 — 11개 규칙선 모두 ±0.08° 이내 (최대 %s %+.4f°)' % (worst, angs[worst]),
            all(abs(v) <= 0.08 for v in angs.values()), angs)
        vv = {}
        for x0 in (264, 816):
            ys, xs = [], []
            xc = x0
            for y in range(300, 560, 10):
                row = gray[y, xc - 6:xc + 7].astype(int)
                i = int(row.argmin())
                if int(row.min()) < 246:
                    ys.append(y); xs.append(xc - 6 + i)
                    if abs((xc - 6 + i) - xc) <= 2:
                        xc = xc - 6 + i
            A = np.polyfit(np.array(ys, float), np.array(xs, float), 1)
            vv[x0] = (float(np.median(xs)), float(np.degrees(np.arctan2(A[0], 1))))
        chk('라이브 배경 세로 구분선 — x=%.0f (%+.3f°) · x=%.0f (%+.3f°) 수직 (|각| ≤ 0.08°)' % (vv[264][0], vv[264][1], vv[816][0], vv[816][1]),
            all(abs(vv[x][1]) <= 0.08 for x in (264, 816)) and abs(vv[264][0] - 264) <= 1 and abs(vv[816][0] - 816) <= 1, vv)

    row = rest()
    V0, H0 = row['version'], state_hash(row['state'])
    print('  공용 DB version', V0, '· updated', row.get('updated_at'), row.get('updated_by'), '· 오늘(KST)', TODAY_KST)

    def guard(route):
        rq = route.request
        if rq.method == 'GET' or '/rest/v1/' not in rq.url:
            route.continue_()
        else:
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
            route.fulfill(status=200, content_type='application/json', body='[]')

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

        # ── 1) 라이브 admin-report — 기본 서식 포함 · 오늘(KST) 날짜 ──────
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route(re.compile(r'/rest/v1/'), guard)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'admin-report.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
        pg.wait_for_timeout(700)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        st0 = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        grp = pg.evaluate("SEOSAN_VERIFY.byeoljiGroups('2026-12-28')")
        bg_info = pg.evaluate("() => { const i = document.querySelector('#byeoljiSheet img.byeolji-bg'); return { src: i.getAttribute('src'), nw: i.naturalWidth, nh: i.naturalHeight }; }")
        chk('라이브 별지 제1호서식 — 기본값 서식 포함(mode=%s · withBg=%s · 배경 opacity=%s) · 배경 img「%s」 %d×%d · 신청일 「%s」 = 오늘 KST %s · 안내 「%s」 · 28업체/424매(실제 %d/%d) · 오류 %d' %
            (st0['mode'], st0['withBg'], st0['bgOpacity'], bg_info['src'], bg_info['nw'], bg_info['nh'], st0['receipt'], TODAY_KST, st0['dateHint'], len(grp), sum(g['qty'] for g in grp), len([e for e in errs if 'Failed to load' not in e])),
            st0['mode'] == 'form' and st0['withBg'] is True and st0['bgOpacity'] == '1' and st0['receipt'] == TODAY_KST and len(grp) == 28 and sum(g['qty'] for g in grp) == 424
            and bg_info['src'] == 'assets/form-byeolji1.jpg?v=' + VER and bg_info['nw'] == 1240 and bg_info['nh'] == 1754
            and not [e for e in errs if 'Failed to load' not in e], (st0.get('mode'), st0.get('receipt'), len(grp), bg_info, errs[:2]))
        # 31개 좌표 · 옥외광고사업등록번호 칸 넘침 0
        coords = [(f['top'], f['left'], f['w']) for f in st0['fields']]
        reg_over = 0
        for g in grp:
            s2 = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28',%s)" % json.dumps(g['key']))
            for f in s2['fields']:
                if f['left'] == '66.5%' and f['sw'] > f['cw'] + 1:
                    reg_over += 1
        pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        pg.wait_for_timeout(250)
        chk('라이브 31개 필드 좌표 — 옥외광고사업등록번호 「26%% 66.5%% 23%%」 · 오른쪽 칸 12.5%%/13%% · 광고내용 27.5%% · 28업체 옥외광고사업등록번호 칸 넘침 %d개' % reg_over,
            len(coords) == 31 and ('26%', '66.5%', '23%') in coords and ('42%', '62.5%', '27.5%') in coords and coords.count(('16.6%', '77.5%', '12.5%')) == 1 and reg_over == 0, (len(coords), coords[:4]))
        pg.evaluate("document.getElementById('byeoljiPanel').scrollIntoView({block:'start'}); window.scrollBy(0,-80);")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, 'r199_live_report_byeolji_form.png'))

        # ── 2) 라이브 단건 PDF (print_background=False) ──────────────────
        def live_pdf(mode, kind):
            if mode == 'blank':
                pg.evaluate("document.getElementById('byeoljiModeBlank').click()")
            else:
                pg.evaluate("document.getElementById('byeoljiModeForm').click()")
            pg.wait_for_timeout(300)
            pg.evaluate("document.getElementById('printPageRule').textContent = '@page{size:A4 portrait;margin:0}'")
            if kind == 'single':
                pg.evaluate("document.body.classList.add('printing-byeolji')")
            else:
                pg.evaluate("() => { document.getElementById('byeoljiBatchPrintWrap').innerHTML = SEOSAN_VERIFY.byeoljiBatchHTML(); document.body.classList.add('printing-byeolji-batch'); }")
            pg.emulate_media(media='print')
            pg.wait_for_timeout(350)
            pdf = pg.pdf(format='A4', print_background=False, prefer_css_page_size=True)
            if kind == 'single':
                pg.evaluate("document.body.classList.remove('printing-byeolji')")
            else:
                pg.evaluate("() => { document.body.classList.remove('printing-byeolji-batch'); document.getElementById('byeoljiBatchPrintWrap').innerHTML = ''; }")
            pg.evaluate("document.getElementById('printPageRule').textContent = ''")
            pg.emulate_media(media='screen')
            pg.wait_for_timeout(150)
            return pdf

        pdf_s = live_pdf('form', 'single')
        sp = os.path.join(OUT, 'r199_live_single_form_pbOFF.pdf')
        open(sp, 'wb').write(pdf_s)
        ds = fitz.open(sp)
        pg1 = ds[0]
        imgs1 = pg1.get_images(full=True)
        emb = ds.extract_image(imgs1[0][0]) if imgs1 else {}
        wtxt = [w[4] for w in sorted(pg1.get_text('words'), key=lambda w: w[0]) if w[1] > 600 and w[1] < 680 and w[4] in (TODAY_KST[:4], TODAY_KST[5:7], TODAY_KST[8:10])]
        chk('라이브 단건 PDF(서식 포함 · print_background=False) — %d장 · %.1f×%.1fpt · 서식 이미지 %d개(%s×%s) · 신청일 글자 %s · png 저장' % (ds.page_count, pg1.rect.width, pg1.rect.height, len(imgs1), emb.get('width'), emb.get('height'), wtxt),
            ds.page_count == 1 and abs(pg1.rect.width - 595) < 1.5 and len(imgs1) == 1 and emb.get('width') == 1240 and emb.get('height') == 1754 and len(wtxt) == 3, (ds.page_count, len(imgs1), emb.get('width'), wtxt))
        pg1.get_pixmap(dpi=110).save(os.path.join(OUT, 'r199_live_single_form_pbOFF_p1.png'))
        # PDF 글자 — 옥외광고사업등록번호가 표 우측 끝(1118px) 안쪽
        PT_PER_PX = pg1.rect.width / 1240.0
        row_y = 26.0 / 100 * pg1.rect.height
        ws = [(w[4], round(w[0], 2), round(w[1], 2), round(w[2], 2)) for w in pg1.get_text('words')]
        rw = [w for w in ws if abs(w[2] - row_y) < 12 and ('4530155' in w[0] or w[0] in ('제', '호'))]
        rx0 = min([w[1] for w in rw], default=-1); rx1 = max([w[3] for w in rw], default=-1)
        div_pt, right_pt = DIV_X * PT_PER_PX, TBL_RIGHT * PT_PER_PX
        chk('라이브 PDF 옥외광고사업등록번호 「제 2006-4530155-08-2-00006 호」 — x %.1f~%.1fpt (구분선 %.1fpt ~ 표 끝 %.1fpt 안쪽, 여유 %.1fpt)' % (rx0, rx1, div_pt, right_pt, right_pt - rx1),
            len(rw) >= 2 and rx0 >= div_pt and rx1 <= right_pt, rw)

        # ── 3) 라이브 일괄 PDF 28장 ─────────────────────────────────────
        pdf_b = live_pdf('form', 'batch')
        bp = os.path.join(OUT, 'r199_live_batch_form_pbOFF_28firms.pdf')
        open(bp, 'wb').write(pdf_b)
        db = fitz.open(bp)
        imgs = [len(db[i].get_images(full=True)) for i in range(db.page_count)]
        chk('라이브 일괄 PDF(서식 포함 · print_background=False) — %d장 == 28업체 · 전 페이지 서식 이미지 1개=%s' % (db.page_count, all(x == 1 for x in imgs)),
            db.page_count == 28 and all(x == 1 for x in imgs), (db.page_count, imgs[:5]))
        db[0].get_pixmap(dpi=110).save(os.path.join(OUT, 'r199_live_batch_form_pbOFF_p1.png'))

        # ── 4) 라이브 빈칸 전용 — 배경 없음, 글씨 그대로 ─────────────────
        pdf_k = live_pdf('blank', 'single')
        kp = os.path.join(OUT, 'r199_live_single_blank_pbOFF.pdf')
        open(kp, 'wb').write(pdf_k)
        dk = fitz.open(kp)
        wa = sorted([(w[4], round(w[0], 1), round(w[3], 1)) for w in pg1.get_text('words')], key=lambda t: (t[0], t[2], t[1]))
        wk = sorted([(w[4], round(w[0], 1), round(w[3], 1)) for w in dk[0].get_text('words')], key=lambda t: (t[0], t[2], t[1]))
        same = len(wa) == len(wk) and all(a[0] == b[0] and abs(a[1] - b[1]) <= 0.6 and abs(a[2] - b[2]) <= 0.6 for a, b in zip(wa, wk))
        chk('라이브 빈칸 전용 PDF — %d장 · 이미지 %d개(배경 없음) · 글자 위치 서식 포함과 동일=%s' % (dk.page_count, len(dk[0].get_images(full=True)), same),
            dk.page_count == 1 and len(dk[0].get_images(full=True)) == 0 and same, (dk.page_count, len(dk[0].get_images(full=True)), len(wa), len(wk)))
        dk[0].get_pixmap(dpi=110).save(os.path.join(OUT, 'r199_live_single_blank_pbOFF_p1.png'))
        pg.evaluate("document.getElementById('byeoljiModeForm').click()")
        pg.wait_for_timeout(250)
        errs2 = [e for e in errs if 'Failed to load' not in e]
        chk('라이브 admin-report console/page 오류 0', not errs2, errs2[:3])
        ctx.close()

        # ── 5) 라이브 홈 정상 ─────────────────────────────────────────────
        ctx = br.new_context(viewport={'width': 1440, 'height': 900})
        ctx.route(re.compile(r'/rest/v1/'), guard)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'index.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
        pg.wait_for_timeout(500)
        ps = pg.evaluate("SEOSAN_VERIFY.perfState()")
        chk('라이브 홈 — 정상 로드 · apps %d(공용 DB %d) · 폴링 %dms · console/page 오류 %d' % (ps['apps'], len(row['state'].get('apps') or []), ps['pollMs'], len(errs)),
            ps['apps'] == len(row['state'].get('apps') or []) and ps['pollMs'] == 30000 and not errs, (ps, errs[:2]))
        ctx.close()
        br.close()

    row2 = rest()
    same_db = (row2['version'] == V0 and state_hash(row2['state']) == H0)
    chk('공용 DB 읽기 전용 — 쓰기 시도 %d회 전부 가로채 차단(%s) · 버전 %s→%s%s' %
        (len(BLOCKED), sorted(set(BLOCKED))[:4], V0, row2['version'], '' if same_db else ' (그 사이 외부 사용자 %s 활동 — 내 요청은 서버에 닿지 않음)' % row2.get('updated_by')),
        all(('PATCH' in b or 'POST' in b or 'PUT' in b or 'DELETE' in b) for b in BLOCKED), (V0, row2['version'], BLOCKED[:4]))
    passed = sum(1 for r in RES if r[1])
    print('\n==== r199 라이브 검증 %d/%d PASS ====' % (passed, len(RES)))
    return 0 if passed == len(RES) else 1


if __name__ == '__main__':
    sys.exit(main())
