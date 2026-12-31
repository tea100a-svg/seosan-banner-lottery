# -*- coding: utf-8 -*-
"""r199 검증 — 별지 제1호서식 배경 스캔 수평 기울기 보정(deskew) + 옥외광고사업등록번호 우측 넘침 정리.

   김재봉 님 지적 2026-12-31 — "1호서직 조금 삐뚤어 진거 같은디" (r198 라이브 PDF 캡처 #66157)
   확인하는 것 —
     · 배경 assets/form-byeolji1.jpg (1240×1754) — 보정 후 모든 수평선 ±0.08° 이내 · 두 세로 구분선 수직(0.0°) ·
       표 중심 620±4px · 폭 1000±4px · 가장자리 순백 · 보정 전(백업)과 다름
     · 31개 필드가 보정된 표·칸 안에 안착 (칸 넘침은 종전과 같은 긴 주소·광고내용만) ·
       옥외광고사업등록번호(제 2006-4530155-08-2-00006 호)가 우측 표 끝선(1118px) 안쪽 (DOM·PDF 글자 좌표 둘 다)
     · r198 기능 그대로 — 📄 서식 포함(기본) / ⬜ 빈칸 전용 토글 · 신청일 오늘(KST) 자동 · <img> 배경(print_background=False에서도 인쇄)
     · 단건 1장 · 일괄 28장(=28업체/424매) · 빈 장 없음 · 페이지 1↔일괄 1↔미리보기 좌표 일치
     · 캐시 버스터 20261231r199 (32 HTML · app.js · 배경 이미지 URL ?v=20261231r199) · 공용 DB 읽기 전용

   사용법: python3 verify_r199.py   (스크린샷/PDF → R199_SHOTS 또는 /workspace/evidence/r199)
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
import cv2
import numpy as np
import pymupdf as fitz
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261231r199'
OLD = '20261231r198'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
SHOTS = os.environ.get('R199_SHOTS') or os.path.join(os.path.dirname(os.path.dirname(BASE)), 'evidence', 'r199')
BACKUP = '/workspace/work/r199/form-byeolji1.orig.jpg'
RESULTS = []
BLOCKED = []
KST = ZoneInfo('Asia/Seoul')
TODAY_KST = datetime.datetime.now(KST).strftime('%Y-%m-%d')
TODAY_KST_KR = '%s. %d. %d' % (TODAY_KST[:4], int(TODAY_KST[5:7]), int(TODAY_KST[8:10]))
# r199 — 31개 필드 좌표 (r198 대비: 옥외광고사업등록번호 left 74.4%→66.5%, 오른쪽 칸 필드 폭 16%→12.5% / 16%→13%)
EXPECT_COORDS = [('16.6%', '33.5%', '22%'), ('16.6%', '77.5%', '12.5%'), ('19.4%', '33.5%', '22%'), ('19.4%', '77.5%', '12.5%'),
                 ('22.2%', '33.5%', '24%'), ('22.2%', '77.5%', '12.5%'), ('25.2%', '33.5%', '22%'), ('26%', '66.5%', '23%'),
                 ('28%', '33.5%', '22%'), ('28%', '77.5%', '12.5%'), ('30.9%', '33.5%', '24%'), ('30.9%', '77.5%', '12.5%'),
                 ('35%', '16.5%', '16%'), ('35%', '41%', '10%'), ('35%', '54%', '14%'), ('35%', '74%', '14%'),
                 ('38.4%', '16.5%', '44%'), ('42%', '16.5%', '30%'), ('42%', '62.5%', '27.5%'), ('48.6%', '16.5%', '20%'),
                 ('48.6%', '44.5%', '13%'), ('48.6%', '59.5%', '15%'), ('48.6%', '77%', '13%'), ('51.9%', '16.5%', '18%'),
                 ('51.9%', '44.5%', '28%'), ('51.9%', '77%', '13%'), ('76.8%', '64.3%', '6%'), ('76.8%', '72.3%', '4%'),
                 ('76.8%', '76.5%', '4%'), ('80.6%', '54%', '34%'), ('84.4%', '54%', '24%')]
# 보정 후 배경(1240×1754) 기준 — 표 테두리·구분선 실측값(px)
TBL_RIGHT = 1118.0
TBL_LEFT = 119.0
DIV_X = (264.0, 816.0)
# 수평 규칙선 11개 (보정 후 y@x620) — fit_line 초기 추정
RULE_NAMES = ['top_header', 'hdr_bottom', 'hdr_double', 'after_name', 'dbl1', 'dbl2', 'safety_top1', 'safety_top2', 'safety_bottom', 'under_para', 'thick_bar']
RULE_Y = {'top_header': 204.0, 'hdr_bottom': 248.2, 'hdr_double': 255.0, 'after_name': 417.0, 'dbl1': 579.0, 'dbl2': 590.4,
          'safety_top1': 939.0, 'safety_top2': 950.6, 'safety_bottom': 1047.0, 'under_para': 1223.6, 'thick_bar': 1603.2}
RULE_Y_ORIG = {'top_header': 204.0, 'hdr_bottom': 248.3, 'hdr_double': 255.0, 'after_name': 417.1, 'dbl1': 579.3, 'dbl2': 590.5,
               'safety_top1': 939.3, 'safety_top2': 950.6, 'safety_bottom': 1047.0, 'under_para': 1223.6, 'thick_bar': 1603.2}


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


def sha256_file(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def save_shot(pg, name):
    p = os.path.join(SHOTS, name)
    pg.screenshot(path=p)
    return p


# ── 배경 기울기 측정 도우미 ─────────────────────────────────────────────
def fit_hline(gray, a0, b0, xr=(150, 1080), half=5, thr=175, iters=4):
    """수평 규칙선 y = a*x + b — 추정선 ±half 안의 어두운 정도(darkness) 무게중심으로 서브픽셀 피팅."""
    a, b = a0, b0
    nk = n = 0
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
        a, b = float(A[0]), float(A[1]); nk, n = int(keep.sum()), len(xs)
    return a, b, nk, n


def measure_rules(gray, guesses):
    out = {}
    for k in RULE_NAMES:
        y0 = guesses[k]
        a, b, nk, n = fit_hline(gray, 0.0, y0)
        # 두 번째 패스 — 첫 측정선을 추정으로
        a, b, nk, n = fit_hline(gray, a, b - a * 0.0, half=5)
        out[k] = {'a': a, 'b': b, 'angle': float(np.degrees(np.arctan2(a, 1))), 'y620': a * 620 + b, 'dY1000': a * 1000.0, 'n': nk}
    return out


def measure_vdividers(gray, xg=(264, 816)):
    out = {}
    for x0 in xg:
        ys, xs = [], []
        xc = x0
        for y in range(300, 560, 10):
            row = gray[y, xc - 6:xc + 7].astype(int)
            i = int(row.argmin())
            if int(row.min()) < 246:
                ys.append(y); xs.append(xc - 6 + i)
                if abs((xc - 6 + i) - xc) <= 2:
                    xc = xc - 6 + i
        ys = np.array(ys, float); xs = np.array(xs, float)
        A = np.polyfit(ys, xs, 1)
        out[x0] = {'x_med': float(np.median(xs)), 'x_min': int(xs.min()), 'x_max': int(xs.max()), 'dxdy': float(A[0]),
                   'angle': float(np.degrees(np.arctan2(A[0], 1))), 'n': len(xs)}
    return out


def table_extent(gray, ys):
    rows = []
    for k, yc in ys.items():
        y0 = int(round(yc))
        band = np.clip(235 - gray[y0 - 6:y0 + 7, :].astype(float), 0, None)
        cs = np.convolve(band.max(axis=0), np.ones(9) / 9, 'same')
        thr = max(10, np.median(cs[200:900]) * 0.45)
        idx = np.where(cs > thr)[0]
        rows.append({'line': k, 'xL': int(idx.min()), 'xR': int(idx.max()), 'w': int(idx.max() - idx.min()), 'c': float((idx.min() + idx.max()) / 2)})
    return rows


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
        s += abs(a[i] - b[i]); c += 1
    return s / max(1, c)


def ink_frac(samples, w, h, y0f, y1f):
    y0, y1 = int(h * y0f), int(h * y1f)
    n = 0; dark = 0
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
    chk('정적 app.js — BYEOLJI_MODE_KEY=sbl_byeolji_mode_v1 · BYEOLJI_USE_TODAY_UNTIL_LAUNCH=true · kstTodayISO(Asia/Seoul) · data-mode · 예전 byeoljiWithBg 제거 · 배경 img src 에 ?v=%s' % VER,
        "var BYEOLJI_MODE_KEY = 'sbl_byeolji_mode_v1';" in app and 'var BYEOLJI_USE_TODAY_UNTIL_LAUNCH = true;' in app and 'function kstTodayISO()' in app
        and "timeZone: 'Asia/Seoul'" in app and 'function byeoljiReceiptISO()' in app and "data-mode=\"' + sheetMode" in app
        and 'byeoljiWithBg' not in app and 'byeoljiWithBg' not in rep_html and (VER in app)
        and ('src="assets/form-byeolji1.jpg?v=' + VER + '"') in app and 'form-byeolji1.jpg"' not in app)
    chk('정적 app.js — r199 좌표: 옥외광고사업등록번호 f(26.0, 66.5, 23, regNo, sm-txt) · 오른쪽 칸 폭 77.5%→12.5% (5개) · 77.0%→13% (2개) · 광고내용 62.5%→27.5% (1개) · 나머지 그대로',
        "f(26.0, 66.5, 23, regNo, 'sm-txt')" in app and app.count('77.5, 12.5,') == 5 and app.count('77.0, 13,') == 2 and 'f(42.0, 62.5, 27.5, contentTxt)' in app and '62.5, 28,' not in app
        and "f(16.6, 33.5, 22, repName)" in app and "f(84.4, 54.0, 24, repName)" in app and app.count("f(26.0, 66.5, 23, regNo, 'sm-txt')") == 1
        and 'f(26.0, 74.4' not in app and '77.5, 16,' not in app and '77.0, 16,' not in app)
    chk('정적 admin-report.html — 인쇄 방식 토글(📄 서식 포함 (기본) / ⬜ 빈칸 전용 (글씨만)) · 신청일 안내 #byeoljiDateHint · 인쇄 버튼 옆 배치',
        all(x in rep_html for x in ['id="byeoljiModeForm"', 'id="byeoljiModeBlank"', '서식 포함 (기본)', '빈칸 전용 (글씨만)', 'id="byeoljiDateHint"', 'data-byeoljimode="form"', 'data-byeoljimode="blank"'])
        and rep_html.index('btnByeoljiBatchPrint') < rep_html.index('byeoljiModeForm') < rep_html.index('byeoljiBatchPrintWrap'))
    chk('정적 style.css — .byeolji-mode 토글 · [data-mode="blank"] 흐린 안내 · 인쇄 print-color-adjust:exact · with-bg 배경 보임 규칙 유지',
        '.byeolji-mode{' in css and '.byeolji-sheet[data-mode="blank"] img.byeolji-bg{opacity:.35}' in css and 'print-color-adjust:exact' in css
        and 'body.printing-byeolji #byeoljiSheet.with-bg img.byeolji-bg{display:block !important' in css
        and 'body.printing-byeolji-batch #byeoljiBatchPrintWrap .byeolji-sheet.with-bg img.byeolji-bg{display:block !important' in css)

    # ── 배경 이미지 (deskew) 측정 ─────────────────────────────────────────
    bg_path = os.path.join(ROOT, 'assets', 'form-byeolji1.jpg')
    bg = cv2.imread(bg_path, cv2.IMREAD_GRAYSCALE)
    bgb = cv2.imread(bg_path)
    ori = cv2.imread(BACKUP, cv2.IMREAD_GRAYSCALE) if os.path.exists(BACKUP) else None
    sha_new = sha256_file(bg_path)
    sha_old = sha256_file(BACKUP) if os.path.exists(BACKUP) else ''
    chk('배경 assets/form-byeolji1.jpg — %d×%d (A4 비율 1240×1754 그대로) · %d바이트 · sha256 %s… · 보정 전 백업 %s… 와 다름' %
        (bgb.shape[1], bgb.shape[0], os.path.getsize(bg_path), sha_new[:12], sha_old[:12]),
        bg is not None and bgb.shape[:2] == (1754, 1240) and sha_new != sha_old and os.path.exists(BACKUP) and ori.shape == (1754, 1240))

    mr = measure_rules(bg, RULE_Y)
    worst_k = max(RULE_NAMES, key=lambda k: abs(mr[k]['angle']))
    chk('배경 수평 보정 — 11개 규칙선 모두 ±0.08° 이내 (최대 %s %+.4f° = 1000px 당 %.2fpx) · 나머지 %s' %
        (worst_k, mr[worst_k]['angle'], mr[worst_k]['dY1000'], ' '.join('%s%+.3f°' % (k.split('_')[0][:4] + '.', mr[k]['angle']) for k in RULE_NAMES if k != worst_k)),
        all(abs(mr[k]['angle']) <= 0.08 for k in RULE_NAMES) and all(mr[k]['n'] >= 80 for k in RULE_NAMES),
        {k: (round(mr[k]['angle'], 4), mr[k]['n']) for k in RULE_NAMES})
    if ori is not None:
        mo = measure_rules(ori, RULE_Y_ORIG)
        chk('배경 수평 보정 전(백업) — 위쪽 규칙선 +%.3f°(top_header) ~ 아래쪽 +%.3f°(thick_bar) 로 기울어져 있었고 보정 후 %+.4f° ~ %+.4f°' %
            (mo['top_header']['angle'], mo['thick_bar']['angle'], mr['top_header']['angle'], mr['thick_bar']['angle']),
            mo['top_header']['angle'] > 0.5 and mo['thick_bar']['angle'] > 0.05 and mr['top_header']['angle'] < 0.08 and mr['thick_bar']['angle'] < 0.08,
            (mo['top_header']['angle'], mo['thick_bar']['angle']))
    mv = measure_vdividers(bg, (264, 816))
    chk('배경 세로 구분선 — x=%.0f (%+.3f°, x %d..%d) · x=%.0f (%+.3f°, x %d..%d) 로 수직 (|각| ≤ 0.08°) · 보정 전 약 -0.49°' %
        (mv[264]['x_med'], mv[264]['angle'], mv[264]['x_min'], mv[264]['x_max'], mv[816]['x_med'], mv[816]['angle'], mv[816]['x_min'], mv[816]['x_max']),
        all(abs(mv[x]['angle']) <= 0.08 for x in (264, 816)) and abs(mv[264]['x_med'] - 264) <= 1 and abs(mv[816]['x_med'] - 816) <= 1, mv)
    ext = table_extent(bg, {k: mr[k]['y620'] for k in RULE_NAMES})
    cmin, cmax = min(r['c'] for r in ext), max(r['c'] for r in ext)
    wmin, wmax = min(r['w'] for r in ext), max(r['w'] for r in ext)
    chk('배경 가운데 정렬 — 표 중심 %.1f ~ %.1fpx (평균 %.1f · 용지 중심 620.0, 보정 전 608~617) · 표 폭 %d~%dpx(≈1000) · 좌 %d~%d / 우 %d~%dpx' %
        (cmin, cmax, sum(r['c'] for r in ext) / len(ext), wmin, wmax, min(r['xL'] for r in ext), max(r['xL'] for r in ext), min(r['xR'] for r in ext), max(r['xR'] for r in ext)),
        all(abs(r['c'] - 620) <= 4 for r in ext) and all(abs(r['w'] - 1000) <= 5 for r in ext), ext)
    # 가장자리 빈 곳은 순백(cv2.remap BORDER_CONSTANT 255) — 보정으로 내용이 안쪽으로 밀려 빈 맨 윗줄·맨 왼쪽 열이 흰색인지
    top_row = bg[0].astype(float); left_col = bg[:, 0].astype(float)
    blank_frac = float(((bg[0] >= 250).mean() + (bg[:, 0] >= 250).mean()) / 2.0)
    chk('배경 가장자리 순백 — 맨 윗줄 평균 %.2f(최소 %d) · 맨 왼쪽 열 평균 %.2f(최소 %d) · 250 이상 비율 %.1f%% (보정 전 백업은 왼쪽 열 평균 %.1f·최소 %d 로 내용이 가장자리까지 닿았음)' %
        (top_row.mean(), int(top_row.min()), left_col.mean(), int(left_col.min()), blank_frac * 100, (ori[:, 0].astype(float).mean() if ori is not None else -1), (int(ori[:, 0].min()) if ori is not None else -1)),
        top_row.mean() >= 254.8 and left_col.mean() >= 254.8 and blank_frac >= 0.99, (top_row.min(), left_col.min(), blank_frac))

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
        btn_txt = pg.evaluate("() => ({ form: document.getElementById('byeoljiModeForm').textContent.trim(), blank: document.getElementById('byeoljiModeBlank').textContent.trim(), formAria: document.getElementById('byeoljiModeForm').getAttribute('aria-checked'), blankAria: document.getElementById('byeoljiModeBlank').getAttribute('aria-checked'), ls: localStorage.getItem('sbl_byeolji_mode_v1'), src: document.querySelector('#byeoljiSheet img.byeolji-bg').getAttribute('src'), nw: document.querySelector('#byeoljiSheet img.byeolji-bg').naturalWidth, nh: document.querySelector('#byeoljiSheet img.byeolji-bg').naturalHeight, ok: document.querySelector('#byeoljiSheet img.byeolji-bg').complete })")
        chk('기본값 = 서식 포함 — 새 방문자(저장값 없음) mode=%s · withBg=%s · 배경 opacity=%s · 토글 「%s」 켜짐 · 「%s」 꺼짐 · localStorage 없음(%s) · 배경 img src「%s」 %d×%d' %
            (st0['mode'], st0['withBg'], st0['bgOpacity'], btn_txt['form'], btn_txt['blank'], btn_txt['ls'], btn_txt['src'], btn_txt['nw'], btn_txt['nh']),
            st0['mode'] == 'form' and st0['withBg'] is True and st0['modeFormOn'] and not st0['modeBlankOn'] and st0['bgOpacity'] == '1'
            and btn_txt['form'] == '📄 서식 포함 (기본)' and btn_txt['blank'] == '⬜ 빈칸 전용 (글씨만)' and btn_txt['formAria'] == 'true' and btn_txt['blankAria'] == 'false' and btn_txt['ls'] is None
            and btn_txt['src'] == 'assets/form-byeolji1.jpg?v=' + VER and btn_txt['nw'] == 1240 and btn_txt['nh'] == 1754 and btn_txt['ok'],
            (st0.get('mode'), st0.get('withBg'), st0.get('bgOpacity'), btn_txt))

        # 31개 좌표·칸 넘침 — r199 새 좌표
        got_coords = [(f['top'], f['left'], f['w']) for f in st0['fields']]
        grp = pg.evaluate("SEOSAN_VERIFY.byeoljiGroups('2026-12-28')")
        txtn = {g['key']: g['textN'] for g in grp}
        over = []
        reg_over = []
        max_end = 0
        for g in grp:
            s2 = pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28',%s)" % json.dumps(g['key']))
            for f in s2['fields']:
                if f['sw'] > f['cw'] + 1:
                    over.append((g['company'], f['top'], f['left'], f['w'], f['sw'], f['cw']))
                    if f['left'] == '66.5%':
                        reg_over.append((g['company'], f['sw'], f['cw']))
        pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        pg.wait_for_timeout(250)
        # 종전(r196~r198)부터 있던 '긴 주소·광고내용 …' 만 넘침으로 남고, 나머지 칸(등록번호 포함)은 0
        over_kinds = sorted(set((o[1], o[2], o[3]) for o in over))
        chk('31개 필드 좌표 r199 그대로(기대 31) · 28업체 모두 칸 넘침 %d개(긴 주소·광고내용만: %s) · 옥외광고사업등록번호 칸 넘침 %d개 · r196 합산 28업체/424매 유지(%d매 == 원본 %d매) · 일괄 버튼 「%s」' %
            (len(over), over_kinds, len(reg_over), sum(g['qty'] for g in grp), sum(a['qty'] for a in pg.evaluate("SEOSAN_VERIFY.byeoljiApps('2026-12-28')")), st0['btn']),
            len(got_coords) == 31 and got_coords == EXPECT_COORDS and not reg_over
            and all(k in [('22.2%', '33.5%', '24%'), ('30.9%', '33.5%', '24%'), ('42%', '62.5%', '27.5%'), ('51.9%', '44.5%', '28%'), ('80.6%', '54%', '34%')] for k in over_kinds)
            and len(grp) == 28 and sum(g['qty'] for g in grp) == 424
            and st0['btn'] == '🖨️ 이번 회차 전체 일괄 인쇄 (28업체 · 총 424매)', (len(got_coords), over[:6]))

        # 31개 필드가 보정된 표·칸 안에 — 인쇄 미디어에서 1240×1754 시트 px 로 환산해 확인
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('printing-byeolji')")
        pg.wait_for_timeout(150)
        geo_f = pg.evaluate("""() => {
            const sh = document.getElementById('byeoljiSheet'); const sr = sh.getBoundingClientRect();
            const sx = 1240 / sr.width, sy = 1754 / sr.height;
            return Array.from(sh.querySelectorAll('.byeolji-field')).map(e => {
                const r = e.getBoundingClientRect(); const rg = document.createRange(); rg.selectNodeContents(e); const rr = rg.getBoundingClientRect();
                return { top: e.style.top, left: e.style.left, w: e.style.width, t: e.textContent, x0: (r.left - sr.left) * sx, x1: (r.right - sr.left) * sx, y0: (r.top - sr.top) * sy, y1: (r.bottom - sr.top) * sy, tw: rr.width * sx, sw: e.scrollWidth, cw: e.clientWidth };
            });
        }""")
        pg.evaluate("document.body.classList.remove('printing-byeolji')")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(120)
        # 칸(행) 경계: 보정 후 표 규칙선 실측 y (x=620 기준) — 16.6%~30.9% 최상단 블록 6행, 35%~51.9% 둘째 블록 6행
        rows_edge = [(255.0, 309.0), (309.0, 363.0), (363.0, 417.0), (417.0, 471.0), (471.0, 525.0), (525.0, 579.0),
                     (590.0, 646.0), (646.0, 702.0), (702.0, 758.0), (758.0, 814.0), (814.0, 877.0), (877.0, 939.0)]
        bad = []
        for f in geo_f:
            tp = float(f['top'].rstrip('%')); lp = float(f['left'].rstrip('%')); wp = float(f['w'].rstrip('%'))
            y_ink = f['y0'] + 4.0; y_ink2 = f['y0'] + 13.0
            if tp < 70:
                # 행 안에 들어가는지 (세 줄 안쪽 여백 ±2px; 26.0% 는 3행(417~471)의 둘째 줄)
                rr = [r for r in rows_edge if r[0] <= y_ink <= r[1] - 2 and r[0] <= y_ink2 <= r[1] + 3]
                if not rr:
                    bad.append((f['top'], f['left'], 'row', round(y_ink, 1)))
                # 가로: 표 좌우 끝 안쪽인지 (텍스트 실제 끝, 잘린 경우 박스 끝)
                if f['x1'] > TBL_RIGHT + 0.6 and f['sw'] <= f['cw'] + 1:
                    bad.append((f['top'], f['left'], 'box>right', round(f['x1'], 1)))
                if f['x0'] + min(f['tw'], f['cw']) > TBL_RIGHT + 0.6:
                    bad.append((f['top'], f['left'], 'text>right', round(f['x0'] + min(f['tw'], f['cw']), 1)))
                if f['x0'] < TBL_LEFT - 0.6:
                    bad.append((f['top'], f['left'], 'left', round(f['x0'], 1)))
            # 위쪽 3행 블록의 세로 구분선(264·816)과 글자 겹침 없음 — 왼쪽 값 칸 필드는 264~816, 오른쪽 칸은 816~1118
            if tp < 16.0 and abs(lp - 33.5) < 0.01 and f['x0'] + min(f['tw'], f['cw']) > DIV_X[1] - 2:
                bad.append((f['top'], 'value>divider', round(f['x0'] + min(f['tw'], f['cw']), 1)))
        chk('31개 필드 인쇄 좌표 — 모두 보정된 표(좌 119 ~ 우 1118px) 안 · 행 규칙선 안 · 세로 구분선(264·816) 침범 %d건 · 텍스트 끝 최대 %.1fpx ≤ 표 우측 끝 %.0fpx' %
            (len(bad), max(f['x0'] + min(f['tw'], f['cw']) for f in geo_f), TBL_RIGHT), not bad, bad[:6])
        reg_f = [f for f in geo_f if f['top'] == '26%'][0]
        chk('옥외광고사업등록번호(가람디자인 「%s」) — 박스 x %.1f~%.1fpx (구분선 816 ~ 표 끝 1118 안) · 글자 끝 %.1fpx ≤ %.0fpx · 구분선·표 끝 여유 각각 %.1f / %.1fpx' %
            (reg_f['t'], reg_f['x0'], reg_f['x1'], reg_f['x0'] + min(reg_f['tw'], reg_f['cw']), TBL_RIGHT, reg_f['x0'] - DIV_X[1], TBL_RIGHT - (reg_f['x0'] + min(reg_f['tw'], reg_f['cw']))),
            reg_f['x0'] >= DIV_X[1] and reg_f['x1'] <= TBL_RIGHT and reg_f['x0'] + min(reg_f['tw'], reg_f['cw']) <= TBL_RIGHT and reg_f['sw'] <= reg_f['cw'] + 1, reg_f)

        # ── 2) 신청일 = 오늘(KST) : 미리보기 ─────────────────────────────
        chk('신청일(KST 오늘) 미리보기 — 필드(76.8%% 64.3/72.3/76.5) 「%s %s %s」 = %s · 안내문 「%s」' %
            (st0['receipt'][:4], st0['receipt'][5:7], st0['receipt'][8:10], TODAY_KST, st0['dateHint']),
            st0['receipt'] == TODAY_KST and TODAY_KST_KR in st0['dateHint'])

        # ── 3) 화면 스크린샷 (서식 포함 기본) ────────────────────────────
        pg.evaluate("document.getElementById('byeoljiPanel').scrollIntoView({block:'start'}); window.scrollBy(0,-80);")
        pg.wait_for_timeout(300)
        save_shot(pg, 'r199_report_byeolji_form_1440.png')

        # ── 4) 단건 인쇄 PDF (서식 포함 · 배경 그래픽 끔) ────────────────
        def pdf_print(pg, mode, kind, pb=False):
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
        p1 = os.path.join(SHOTS, 'r199_single_form_pbOFF.pdf')
        open(p1, 'wb').write(pdf_single_form)
        d_sf = fitz.open(p1)
        pg1 = d_sf[0]
        g_sf, w_, h_ = gray_of(pg1)
        imgs1 = pg1.get_images(full=True)
        xref = imgs1[0][0] if imgs1 else 0
        emb = d_sf.extract_image(xref) if xref else {}
        chk('단건 인쇄 PDF(서식 포함 · print_background=False) — %d장 · %.1f×%.1fpt(A4) · 서식 이미지 %d개(%s×%s · %s) · 글자 %d개' %
            (d_sf.page_count, pg1.rect.width, pg1.rect.height, len(imgs1), emb.get('width'), emb.get('height'), emb.get('ext'), len(words_of(pg1))),
            d_sf.page_count == 1 and abs(pg1.rect.width - 595) < 1.5 and abs(pg1.rect.height - 842) < 1.5 and len(imgs1) == 1
            and emb.get('width') == 1240 and emb.get('height') == 1754 and ink_frac(g_sf, w_, h_, 0.04, 0.12) > 0.02,
            (d_sf.page_count, pg1.rect, len(imgs1), emb.get('width'), emb.get('height'), ink_frac(g_sf, w_, h_, 0.04, 0.12)))
        pg1.get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r199_single_form_pbOFF_p1.png'))

        # 배경 그래픽 ON(True)와 픽셀 비교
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
        chk('미리보기(31칸 % 좌표) ↔ 단건 PDF 위치 일치 — 가람디자인(19.4%·33.5%) · 13(35%·41%) · 710×90(35%·54%) · 2026(76.8%·64.3%) 모두 ±3~4pt 안', loc_ok)

        # 옥외광고사업등록번호 PDF 글자 — 구분선(816px)과 표 끝선(1118px) 안쪽
        PT_PER_PX = pg1.rect.width / 1240.0
        reg_words = [w for w in w_sf if '4530155' in w[0] or w[0] in ('제', '호')]
        # 같은 줄(y 219~227pt 부근)의 '제 … 호' 만
        row_y = 26.0 / 100 * pg1.rect.height
        reg_words = [w for w in w_sf if abs(w[2] - row_y) < 12 and ('4530155' in w[0] or w[0] in ('제', '호'))]
        reg_x0 = min([w[1] for w in reg_words], default=-1); reg_x1 = max([w[3] for w in reg_words], default=-1)
        div_pt, right_pt = DIV_X[1] * PT_PER_PX, TBL_RIGHT * PT_PER_PX
        r198_x1 = reg_x1 + (74.4 - 66.5) / 100.0 * pg1.rect.width
        chk('옥외광고사업등록번호 PDF 글자 「제 2006-4530155-08-2-00006 호」 — x %.1f~%.1fpt (구분선 %.1fpt ~ 표 우측 끝 %.1fpt 안쪽, 여유 %.1fpt) · r198 위치(74.4%%)였다면 우측 끝 %.1fpt 밖으로 %.1fpt 넘쳤음' %
            (reg_x0, reg_x1, div_pt, right_pt, right_pt - reg_x1, r198_x1, r198_x1 - right_pt),
            len(reg_words) >= 2 and reg_x0 >= div_pt and reg_x1 <= right_pt and r198_x1 > right_pt, [w[:4] for w in reg_words])

        # ── 5) 빈칸 전용 인쇄 — 배경 없이 같은 자리 ──────────────────────
        pdf_single_blank = pdf_print(pg, 'blank', 'single')
        cleanup_print(pg, 'single')
        p2 = os.path.join(SHOTS, 'r199_single_blank_pbOFF.pdf')
        open(p2, 'wb').write(pdf_single_blank)
        d_sb = fitz.open(p2)
        pb1 = d_sb[0]
        g_sb, w2_, h2_ = gray_of(pb1)
        same, why = same_layout(words_of(pg1), words_of(pb1))
        chk('빈칸 전용 단건 PDF — %d장 · 서식 이미지 %d개(배경 없음) · 머리 영역 잉크 %.4f(서식 포함 %.4f) · 글자 위치가 서식 포함 PDF와 100%% 동일=%s' %
            (d_sb.page_count, len(pb1.get_images(full=True)), ink_frac(g_sb, w2_, h2_, 0.04, 0.12), ink_frac(g_sf, w_, h_, 0.04, 0.12), same),
            d_sb.page_count == 1 and len(pb1.get_images(full=True)) == 0 and ink_frac(g_sb, w2_, h2_, 0.04, 0.12) == 0 and same, (why, ink_frac(g_sb, w2_, h2_, 0.04, 0.12)))
        pb1.get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r199_single_blank_pbOFF_p1.png'))

        # ── 6) 일괄 인쇄 PDF (28장) — 서식 포함 ──────────────────────────
        pg.evaluate("SEOSAN_VERIFY.byeoljiGo('2026-12-28','')")
        pg.wait_for_timeout(200)
        pdf_batch_form = pdf_print(pg, 'form', 'batch')
        cleanup_print(pg, 'batch')
        p3 = os.path.join(SHOTS, 'r199_batch_form_pbOFF_28firms.pdf')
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
        d_bf[0].get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r199_batch_form_pbOFF_p1.png'))
        d_bf[1].get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r199_batch_form_pbOFF_p2.png'))
        d_bf[d_bf.page_count - 1].get_pixmap(dpi=110).save(os.path.join(SHOTS, 'r199_batch_form_pbOFF_plast.png'))

        # 일괄 28쪽 모두 옥외광고사업등록번호가 표 끝선 안쪽인지 PDF 글자로 확인
        reg_bad = []
        for i in range(d_bf.page_count):
            ws = words_of(d_bf[i])
            rw = [w for w in ws if abs(w[2] - row_y) < 12 and ('제' == w[0] or '호' == w[0] or '-' in w[0])]
            # 그 줄에서 가장 오른쪽 글자 끝
            if rw:
                x1 = max(w[3] for w in rw)
                x0 = min(w[1] for w in rw)
                if x0 < div_pt - 0.5 or x1 > right_pt + 0.5:
                    reg_bad.append((i + 1, round(x0, 1), round(x1, 1)))
            else:
                reg_bad.append((i + 1, 'no-words'))
        chk('일괄 28쪽 옥외광고사업등록번호 글자 — 모두 구분선 %.1fpt ~ 표 끝 %.1fpt 안쪽 (밖으로 나간 쪽 %d개 %s)' % (div_pt, right_pt, len(reg_bad), reg_bad[:4]),
            not reg_bad, reg_bad[:6])

        # ── 7) 일괄 인쇄 PDF — 빈칸 전용 ─────────────────────────────────
        pdf_batch_blank = pdf_print(pg, 'blank', 'batch')
        cleanup_print(pg, 'batch')
        p4 = os.path.join(SHOTS, 'r199_batch_blank_pbOFF_28firms.pdf')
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
        save_shot(pg, 'r199_report_byeolji_blank_1440.png')
        pg.evaluate("document.getElementById('byeoljiModeForm').click()")
        pg.wait_for_timeout(250)
        stf = pg.evaluate("SEOSAN_VERIFY.byeoljiState()")
        lsf = pg.evaluate("localStorage.getItem('sbl_byeolji_mode_v1')")
        chk('토글 — ⬜ 빈칸 전용 클릭: mode=%s withBg=%s opacity=%s 저장=%s · 인쇄에서 배경 display=%s  →  📄 서식 포함 클릭: mode=%s opacity=%s 저장=%s' %
            (stb['mode'], stb['withBg'], stb['bgOpacity'], lsb, disp_blank, stf['mode'], stf['bgOpacity'], lsf),
            stb['mode'] == 'blank' and stb['modeBlankOn'] and not stb['withBg'] and stb['bgOpacity'] == '0.35' and lsb == 'blank' and disp_blank == 'none'
            and stf['mode'] == 'form' and stf['modeFormOn'] and stf['withBg'] and stf['bgOpacity'] == '1' and lsf == 'form', (stb['mode'], disp_blank, stf['mode']))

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
            window.print = function () { const w = document.getElementById('byeoljiBatchPrintWrap'); calls.push({ cls: document.body.className, n: w.querySelectorAll('.byeolji-sheet').length, withBg: w.querySelectorAll('.byeolji-sheet.with-bg').length, mode: w.querySelector('.byeolji-sheet') ? w.querySelector('.byeolji-sheet').getAttribute('data-mode') : '', src: w.querySelector('.byeolji-sheet img.byeolji-bg') ? w.querySelector('.byeolji-sheet img.byeolji-bg').getAttribute('src') : '' }); };
            document.getElementById('btnByeoljiBatchPrint').click();
            return calls.slice();
        }""")
        pg.wait_for_timeout(1100)
        after_batch = pg.evaluate("() => ({ cls: document.body.className, n: document.getElementById('byeoljiBatchPrintWrap').querySelectorAll('.byeolji-sheet').length, rule: document.getElementById('printPageRule').textContent })")
        chk('일괄 인쇄 버튼 클릭 — 인쇄 중 시트 %d장 · 서식 포함(with-bg) %d장 · data-mode=%s · img src「%s」 · class「%s」 · 끝나면 정리(시트 %d장 · class「%s」)' %
            (batchres[0]['n'] if batchres else 0, batchres[0]['withBg'] if batchres else 0, batchres[0]['mode'] if batchres else '', batchres[0]['src'] if batchres else '', batchres[0]['cls'] if batchres else '', after_batch['n'], after_batch['cls']),
            batchres and batchres[0]['n'] == 28 and batchres[0]['withBg'] == 28 and batchres[0]['mode'] == 'form' and batchres[0]['src'] == 'assets/form-byeolji1.jpg?v=' + VER
            and 'printing-byeolji-batch' in batchres[0]['cls'] and after_batch['n'] == 0 and 'printing-byeolji-batch' not in after_batch['cls'] and after_batch['rule'] == '', (batchres, after_batch))

        # ── 13) 다른 보고서·패널 무변 · 오류 0 ────────────────────────────
        reg = pg.evaluate("""() => ({ cover: (document.getElementById('reportPreview')||{}).innerHTML.length, coverTxt: ((document.getElementById('reportPreview')||{}).textContent||'').slice(0, 60), desig: !!document.getElementById('desigBatchPanel'), dateInp: !!document.getElementById('reportDate'), reportInfo: (document.getElementById('reportInfo')||{}).textContent,
            docW: document.documentElement.scrollWidth, win: window.innerWidth })""")
        chk('다른 보고서 그대로 — 시청 신고 표지 미리보기 %d자 · 게시 지정서 일괄 패널 유지 · 표지 날짜 입력칸 유지 · 가로 넘침 없음(%d/%d) · console/page 오류 %d' %
            (reg['cover'], reg['docW'], reg['win'], len(real_errs(errs))),
            reg['cover'] > 500 and reg['desig'] and reg['dateInp'] and reg['docW'] <= reg['win'] and not real_errs(errs), (reg, real_errs(errs)[:2]))

        pg.set_viewport_size({'width': 1280, 'height': 800})
        pg.wait_for_timeout(350)
        lay = pg.evaluate("""() => { const t = document.getElementById('byeoljiModeTabs').getBoundingClientRect(); const d = document.getElementById('byeoljiDateHint').getBoundingClientRect(); const row = document.getElementById('byeoljiDateHint').parentElement.getBoundingClientRect(); return { docW: document.documentElement.scrollWidth, win: window.innerWidth, tabsW: Math.round(t.width), tabsH: Math.round(t.height), hintInRow: d.right <= row.right + 1 && d.left >= row.left - 1, hintTxt: document.getElementById('byeoljiDateHint').textContent }; }""")
        save_shot(pg, 'r199_report_byeolji_form_1280.png')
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
    print('\n==== r199 로컬 검증 %d/%d PASS ====' % (passed, len(RESULTS)))
    print('증거 폴더:', SHOTS)
    return 0 if passed == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(main())
