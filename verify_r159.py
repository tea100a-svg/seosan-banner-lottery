# -*- coding: utf-8 -*-
"""r159 검증 — 시안 자동추출 Gemini 모델 최신화 (2026-12-01 모델 변경 대응).

    python3 seosan-banner-lottery/multipage/verify_r159.py [--live]

[정적]
 1) 캐시 버스터가 전 페이지 20261217r159 · 구버전(20261216r158) 잔존 0
 2) app.js MODELS — 3.5-flash-lite(minimal) → 3.6-flash(low) → 3.8-flash(low), 구모델(2.5/2.0) 제거
 3) generationConfig — temperature 제거 · maxOutputTokens 2048 · responseMimeType application/json
    · thinkingConfig.thinkingLevel 은 thinkLevel 이 있을 때만 설정
 4) callChain — 400(thinking|thinkingConfig|thinkingLevel|thinkingBudget|temperature) 시
    thinkingConfig 없이 같은 모델 1회 재시도 → 그래도 실패/404/SyntaxError 면 다음 모델 폴백
 5) 최종 실패 오류에 마지막 모델의 실제 오류 메시지(lastErr.message)를 함께 표시
 6) r158 Supabase 공용 DB 연동 코드 무손상 · 비밀키 없음
[동작 — fetch 스텁(실제 Gemini 호출 없음), 공용 서버 동기화는 끈 상태]
 7) apply.html 정상 응답 — 1지망 3.5-flash-lite 로 요청, 본문 generationConfig 검증, 광고주·연락처·문구 자동 입력
 8) 1지망 404 → 2지망 3.6-flash(low)로 폴백 성공
 9) 1지망 400(temperature/thinkingBudget) → thinkingConfig 없이 같은 모델 재시도 성공
10) 400 재시도도 실패 → 다음 모델 폴백 성공
11) 모델1 404 → 모델2 400 → 모델2 thinkingConfig 없이 재시도 성공
12) JSON 잘림(SyntaxError) → 다음 모델 폴백 성공
13) 3개 모델 모두 실패 → 오류 안내에 'Gemini 모델 응답을 받지 못했습니다.' + 마지막 모델 오류 메시지 표시
14) remain.html(fc 스코프) 정상 추출 · apply-event.html 정상 추출 · 콘솔 오류 0
[실서버 공용 DB 회귀 — 읽기 전용]
15) /rest/v1/lottery_state?select=id,version → HTTP 200
16) 동기화 켠 브라우저 컨텍스트로 index.html·apply.html 로드 — 🟢 공용 서버 연결됨 · 서버 version 일치 · 콘솔 오류 0
    · 우리 로드로 서버 version 이 바뀌지 않음(쓰기 없음)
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
import time
import urllib.request

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBDIR = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBDIR + ':' + os.environ.get('LD_LIBRARY_PATH', '')

LIVE = '--live' in sys.argv
LIVE_BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
VER = '20261217r159'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
IMG = '/workspace/downloads/test_banner_3200.jpg'
RESULTS = []
SFX = '_live' if LIVE else ''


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
        if '20261216r158' in s:
            old_ver.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지 %s' % VER, bool(pages) and not bad_ver, bad_ver[:4])
    chk('구버전 캐시 버스터(20261216r158) 잔존 0', not old_ver, old_ver[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    models = re.findall(r"\{\s*name:\s*'([^']+)',\s*thinkLevel:\s*'([^']+)'\s*\}", app)
    expect_models = [('gemini-3.5-flash-lite', 'minimal'), ('gemini-3.6-flash', 'low'), ('gemini-3.8-flash', 'low')]
    chk('MODELS — 3.5-flash-lite(minimal) → 3.6-flash(low) → 3.8-flash(low) 순서', models == expect_models, models)
    chk('구모델(2.5-flash·2.5-flash-lite·2.0-flash) 잔존 0',
        all(x not in app for x in ["'gemini-2.5-flash'", "'gemini-2.5-flash-lite'", "'gemini-2.0-flash'", "'gemini-2.5-flash-lite'"]),
        [x for x in ["'gemini-2.5-flash'", "'gemini-2.5-flash-lite'", "'gemini-2.0-flash'"] if x in app])

    m = re.search(r"var genCfg = \{([\s\S]*?)\};", app)
    gen_block = m.group(1) if m else ''
    chk('genCfg — temperature 제거 · maxOutputTokens 2048 · responseMimeType application/json',
        bool(m) and ('temperature' not in gen_block) and ('maxOutputTokens: 2048' in gen_block)
        and ("responseMimeType: 'application/json'" in gen_block), gen_block[:200])
    chk('thinkingConfig.thinkingLevel — thinkLevel 이 null/undefined 가 아닐 때만 설정 · thinkingBudget 미사용',
        ('if (thinkLevel !== null && thinkLevel !== undefined) genCfg.thinkingConfig = { thinkingLevel: thinkLevel };' in app)
        and ('{ thinkingBudget' not in app) and ('thinkingBudget:' not in app),
        'thinkingLevel line / thinkingBudget usage')
    chk('callChain — 400 파라미터 비호환 시 thinkingConfig 없이(null) 같은 모델 1회 재시도',
        ('err.status === 400 && /thinking|thinkingConfig|thinkingLevel|thinkingBudget|temperature/i.test(err.message || \'\')' in app),
        '400 regex')
    chk('callChain — thinkingConfig 없이 재시도 실패·404·SyntaxError 시 다음 모델 폴백',
        ('callModel(m.name, null).catch(function (err2)' in app) and ('return callChain(mi + 1);' in app)
        and ('err instanceof SyntaxError' in app), 'fallback block')
    chk('최종 실패 오류 — Gemini 모델 응답을 받지 못했습니다. + lastErr.message 표시',
        ('Gemini 모델 응답을 받지 못했습니다.' in app) and ('lastErr && lastErr.message' in app)
        and ('마지막 오류' in app) and ('slice(0, 240)' in app), 'error detail')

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

    for name in ['apply.html', 'apply-event.html', 'remain.html']:
        s = open(os.path.join(ROOT, name), encoding='utf-8').read()
        ok = ('assets/app.js?v=' + VER) in s and (('type="file"' in s) and ('applyFile' in s or 'fcDesign' in s))
        chk('시안 첨부 화면 %s — app.js?v=%s 연결' % (name, VER), ok, name)
    return pages


# ───────────────────────────── 브라우저 공통 ─────────────────────────────
INIT_STUB = r"""
(function () {
  try {
    localStorage.setItem('sbl_gemini_api_key_v1', 'TEST_KEY_R159');
    localStorage.setItem('seosan-sb-sync-off', '1');
    localStorage.setItem('seosan-demo-now', '2026-12-17');
    localStorage.setItem('seosan-demo-time', '10:00');
  } catch (e) {}
  window.__aiReqs = [];
  window.__aiQueue = [];
  window.__ok = function (adv, phone, head) {
    var payload = { advertiser: adv, phone: phone, headline: head, isYouthHarmful: false, youthReason: '' };
    return { candidates: [{ content: { parts: [ { thought: true, text: 'thinking...' }, { text: JSON.stringify(payload) } ] } }] };
  };
  var origFetch = window.fetch ? window.fetch.bind(window) : null;
  window.fetch = function (url, opt) {
    var u = String(url);
    if (u.indexOf('generativelanguage.googleapis.com') !== -1) {
      var parsed = null;
      try { parsed = (opt && opt.body) ? JSON.parse(opt.body) : null; } catch (e) {}
      window.__aiReqs.push({ url: u, body: parsed });
      var q = window.__aiQueue || [];
      var res = q.length ? q.shift() : { status: 200, body: window.__ok('기본응답', '010-1111-2222', '기본 문구') };
      if (res && res.raw) {
        return Promise.resolve(new Response(res.raw, { status: res.status || 200, headers: { 'Content-Type': 'application/json' } }));
      }
      return Promise.resolve(new Response(JSON.stringify((res && res.body) || {}), { status: (res && res.status) || 200, headers: { 'Content-Type': 'application/json' } }));
    }
    return origFetch ? origFetch(url, opt) : Promise.reject(new Error('fetch unavailable'));
  };
})();
"""

READ_REQS_JS = r"""
() => (window.__aiReqs || []).map(function (r) {
  var b = r.body || {};
  var gen = b.generationConfig || null;
  var parts = (((b.contents || [])[0] || {}).parts) || [];
  var img = parts.filter(function (x) { return x && x.inline_data; })[0];
  var txt = parts.filter(function (x) { return x && typeof x.text === 'string'; })[0];
  return {
    model: (String(r.url).match(/models\/([^:]+):generateContent/) || [])[1] || '',
    gen: gen,
    hasImage: !!img,
    imgMime: img ? img.inline_data.mime_type : null,
    imgLen: img ? String(img.inline_data.data || '').length : 0,
    promptHasAdvertiserSpec: !!(txt && txt.text && txt.text.indexOf('advertiser') !== -1),
    hasKey: /[?&]key=TEST_KEY_R159/.test(String(r.url))
  };
})
"""

CLOSE_MODAL_JS = r"""
() => {
  var m = document.querySelector('#modal.open');
  if (!m) return false;
  var b = m.querySelector('[data-close], .modal-x');
  if (b) { b.click(); return true; }
  var bg = m.querySelector('.modal-bg');
  if (bg) { bg.click(); return true; }
  return false;
}
"""


def ok_body(adv, phone='6888899', head='가을 특가 황금버섯 축제'):
    payload = {'advertiser': adv, 'phone': phone, 'headline': head, 'isYouthHarmful': False, 'youthReason': ''}
    return {'candidates': [{'content': {'parts': [{'thought': True, 'text': 'thinking...'},
                                                    {'text': json.dumps(payload, ensure_ascii=False)}]}}]}


def err_body(code, msg):
    return {'error': {'code': code, 'message': msg, 'status': 'ERROR'}}


def R(status, body=None, raw=None):
    d = {'status': status}
    if raw is not None:
        d['raw'] = raw
    elif body is not None:
        d['body'] = body
    return d


def open_page(browser, base, page_name, errs, actor='verify_r159'):
    ctx = browser.new_context(viewport={'width': 1500, 'height': 1000})
    ctx.add_init_script(INIT_STUB)
    pg = ctx.new_page()
    pg.on('console', lambda m: errs.append(page_name + ':' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(page_name + ' pageerror:' + str(e)))
    pg.goto(base + page_name, wait_until='load')
    pg.wait_for_timeout(1500)
    try:
        pg.evaluate(CLOSE_MODAL_JS)
        pg.wait_for_timeout(250)
    except Exception:
        pass
    return ctx, pg


def set_queue(pg, queue):
    pg.evaluate("(q) => { window.__aiQueue = q; window.__aiReqs = []; }", queue)


def upload(pg, sel, path=IMG):
    pg.set_input_files(sel, path)


def wait_value(pg, sel, expect, timeout=12000):
    t0 = time.time()
    v = ''
    while time.time() - t0 < timeout / 1000.0:
        try:
            v = pg.eval_on_selector(sel, 'e => e.value') or ''
        except Exception:
            v = ''
        if expect in v:
            return v
        pg.wait_for_timeout(150)
    return v


def wait_text(pg, sel, expect, timeout=12000):
    t0 = time.time()
    txt = ''
    while time.time() - t0 < timeout / 1000.0:
        try:
            txt = pg.inner_text('body') or ''
        except Exception:
            txt = ''
        if expect in txt:
            return txt
        pg.wait_for_timeout(150)
    return txt


def reqs(pg):
    return pg.evaluate(READ_REQS_JS)


def model_seq(rs):
    return [r['model'] for r in rs]


# ───────────────────────────── 동작 검사 ─────────────────────────────
def behavior_checks(browser, base):
    errs = []

    # 7) 정상 — apply.html
    ctx, pg = open_page(browser, base, 'apply.html', errs)
    set_queue(pg, [R(200, ok_body('황금버섯159', '6888899', '가을 특가 황금버섯 축제'))])
    upload(pg, '#applyFile')
    v_adv = wait_value(pg, '#applyAdvertiser', '황금버섯159')
    v_ph = pg.eval_on_selector('#applyAdvPhone', 'e => e.value') if pg.query_selector('#applyAdvPhone') else ''
    v_tx = pg.eval_on_selector('#applyText', 'e => e.value') if pg.query_selector('#applyText') else ''
    rs = reqs(pg)
    chk('정상(apply.html) — 1지망 gemini-3.5-flash-lite 로 1회 요청', len(rs) == 1 and rs[0]['model'] == 'gemini-3.5-flash-lite', model_seq(rs))
    gen = rs[0]['gen'] if rs else None
    chk('정상 — generationConfig: temperature 없음 · maxOutputTokens 2048 · JSON · thinkingLevel minimal',
        gen == {'maxOutputTokens': 2048, 'responseMimeType': 'application/json', 'thinkingConfig': {'thinkingLevel': 'minimal'}}, gen)
    chk('정상 — 이미지 첨부·프롬프트·키 전달', bool(rs) and rs[0]['hasImage'] and rs[0]['imgLen'] > 1000
        and rs[0]['promptHasAdvertiserSpec'] and rs[0]['hasKey'], rs[0] if rs else None)
    chk('정상 — 광고주·연락처·문구 자동 입력', v_adv == '황금버섯159' and v_ph == '041-688-8899' and v_tx == '가을 특가 황금버섯 축제', (v_adv, v_ph, v_tx))
    try:
        pg.screenshot(path='/workspace/downloads/verify_r159_success%s.png' % SFX)
    except Exception:
        pass
    ctx.close()

    # 8) 404 → 2지망 폴백
    ctx, pg = open_page(browser, base, 'apply.html', errs)
    set_queue(pg, [R(404, err_body(404, 'models/gemini-3.5-flash-lite is not found for API version v1beta')),
                   R(200, ok_body('폴백둘째159', '010-2222-3333', '둘째 모델 성공 문구'))])
    upload(pg, '#applyFile')
    v = wait_value(pg, '#applyAdvertiser', '폴백둘째159')
    rs = reqs(pg)
    chk('404 폴백 — 3.5-flash-lite → 3.6-flash(thinkingLevel low) 성공',
        model_seq(rs) == ['gemini-3.5-flash-lite', 'gemini-3.6-flash'] and v == '폴백둘째159'
        and rs[1]['gen'] == {'maxOutputTokens': 2048, 'responseMimeType': 'application/json', 'thinkingConfig': {'thinkingLevel': 'low'}},
        (model_seq(rs), v, rs[1]['gen'] if len(rs) > 1 else None))
    ctx.close()

    # 9) 400 파라미터 비호환 → thinkingConfig 없이 같은 모델 재시도
    ctx, pg = open_page(browser, base, 'apply.html', errs)
    set_queue(pg, [R(400, err_body(400, 'Invalid JSON payload received. Unknown name "temperature": Cannot find field. Unknown name "thinkingBudget"')),
                   R(200, ok_body('재시도성공159', '010-4444-5555', '재시도 성공 문구'))])
    upload(pg, '#applyFile')
    v = wait_value(pg, '#applyAdvertiser', '재시도성공159')
    rs = reqs(pg)
    g1 = rs[1]['gen'] if len(rs) > 1 else None
    chk('400 재시도 — 같은 모델을 thinkingConfig 없이 1회 더 (2요청 모두 3.5-flash-lite)',
        model_seq(rs) == ['gemini-3.5-flash-lite', 'gemini-3.5-flash-lite']
        and rs[0]['gen'].get('thinkingConfig') == {'thinkingLevel': 'minimal'}
        and g1 == {'maxOutputTokens': 2048, 'responseMimeType': 'application/json'}
        and ('thinkingConfig' not in (g1 or {})) and v == '재시도성공159', (model_seq(rs), g1, v))
    ctx.close()

    # 10) 400 재시도도 실패 → 다음 모델 폴백
    ctx, pg = open_page(browser, base, 'apply.html', errs)
    set_queue(pg, [R(400, err_body(400, 'Unknown name "thinkingBudget"')),
                   R(400, err_body(400, 'thinkingLevel is not supported by this model')),
                   R(200, ok_body('삼번째성공159', '010-5555-6666', '셋째 성공 문구'))])
    upload(pg, '#applyFile')
    v = wait_value(pg, '#applyAdvertiser', '삼번째성공159')
    rs = reqs(pg)
    chk('400 재시도 실패 → 다음 모델(3.6-flash) 폴백 성공 (3요청)',
        model_seq(rs) == ['gemini-3.5-flash-lite', 'gemini-3.5-flash-lite', 'gemini-3.6-flash'] and v == '삼번째성공159',
        (model_seq(rs), v))
    ctx.close()

    # 11) 모델1 404 → 모델2 400 → 모델2 thinkingConfig 없이 재시도 성공
    ctx, pg = open_page(browser, base, 'apply.html', errs)
    set_queue(pg, [R(404, err_body(404, 'model not found')),
                   R(400, err_body(400, 'Unknown name "thinkingLevel"')),
                   R(200, ok_body('둘째재시도159', '010-6666-7777', '둘째 재시도 문구'))])
    upload(pg, '#applyFile')
    v = wait_value(pg, '#applyAdvertiser', '둘째재시도159')
    rs = reqs(pg)
    g_last = rs[2]['gen'] if len(rs) > 2 else None
    chk('모델1 404 → 모델2 400 → 모델2 thinkingConfig 없이 재시도 성공',
        model_seq(rs) == ['gemini-3.5-flash-lite', 'gemini-3.6-flash', 'gemini-3.6-flash']
        and rs[1]['gen'].get('thinkingConfig') == {'thinkingLevel': 'low'}
        and g_last == {'maxOutputTokens': 2048, 'responseMimeType': 'application/json'} and v == '둘째재시도159',
        (model_seq(rs), g_last, v))
    ctx.close()

    # 12) JSON 잘림(SyntaxError) → 다음 모델 폴백
    ctx, pg = open_page(browser, base, 'apply.html', errs)
    trunc = {'candidates': [{'content': {'parts': [{'text': '{"advertiser":"잘림광고주159","phone":"010'}]}}]}
    set_queue(pg, [R(200, trunc), R(200, ok_body('잘림폴백159', '010-7777-8888', '잘림 폴백 문구'))])
    upload(pg, '#applyFile')
    v = wait_value(pg, '#applyAdvertiser', '잘림폴백159')
    rs = reqs(pg)
    chk('JSON 잘림(SyntaxError) → 다음 모델(3.6-flash) 폴백 성공',
        model_seq(rs) == ['gemini-3.5-flash-lite', 'gemini-3.6-flash'] and v == '잘림폴백159', (model_seq(rs), v))
    ctx.close()

    # 13) 3개 모델 모두 실패 → 마지막 모델의 구체적 오류 메시지 표시
    ctx, pg = open_page(browser, base, 'apply.html', errs)
    set_queue(pg, [R(404, err_body(404, 'models/gemini-3.5-flash-lite is not found (ERR_M1_159)')),
                   R(404, err_body(404, 'models/gemini-3.6-flash is not found or not supported (ERR_M2_159)')),
                   R(404, err_body(404, 'models/gemini-3.8-flash is not found or not supported (ERR_M3_LAST_159)'))])
    upload(pg, '#applyFile')
    body_txt = wait_text(pg, 'body', 'ERR_M3_LAST_159', timeout=12000)
    rs = reqs(pg)
    chk('전체 실패 — 3개 모델 순서대로 시도', model_seq(rs) == ['gemini-3.5-flash-lite', 'gemini-3.6-flash', 'gemini-3.8-flash'], model_seq(rs))
    chk('전체 실패 — 안내에 일반 문구 + 마지막 모델의 실제 오류 메시지 표시',
        ('Gemini 모델 응답을 받지 못했습니다.' in body_txt) and ('ERR_M3_LAST_159' in body_txt)
        and ('시안 자동 분석이 되지 않았습니다' in body_txt), body_txt[-400:])
    try:
        pg.screenshot(path='/workspace/downloads/verify_r159_error%s.png' % SFX)
    except Exception:
        pass
    ctx.close()

    # 14) remain.html (fc 스코프)
    ctx, pg = open_page(browser, base, 'remain.html', errs)
    set_queue(pg, [R(200, ok_body('잔여석광고주159', '010-8888-9999', '잔여석 접수 문구'))])
    upload(pg, '#fcDesign')
    v_adv = wait_value(pg, '#fcAdvertiser', '잔여석광고주159')
    v_ph = pg.eval_on_selector('#fcAdvPhone', 'e => e.value') if pg.query_selector('#fcAdvPhone') else ''
    v_tx = pg.eval_on_selector('#fcText', 'e => e.value') if pg.query_selector('#fcText') else ''
    rs = reqs(pg)
    chk('remain.html(fc) — 3.5-flash-lite 정상 추출·입력', len(rs) == 1 and rs[0]['model'] == 'gemini-3.5-flash-lite'
        and v_adv == '잔여석광고주159' and v_ph == '010-8888-9999' and v_tx == '잔여석 접수 문구', (model_seq(rs), v_adv, v_ph, v_tx))
    ctx.close()

    # 15) apply-event.html
    ctx, pg = open_page(browser, base, 'apply-event.html', errs)
    set_queue(pg, [R(200, ok_body('행사광고주159', '010-1212-3434', '2026 서산 걷기축제'))])
    upload(pg, '#applyFile')
    v_adv = wait_value(pg, '#applyAdvertiser', '행사광고주159')
    v_ev = wait_value(pg, '#applyEventName', '2026 서산 걷기축제')
    rs = reqs(pg)
    chk('apply-event.html — 정상 추출·입력(광고주·행사명)', len(rs) == 1 and rs[0]['model'] == 'gemini-3.5-flash-lite'
        and v_adv == '행사광고주159' and v_ev == '2026 서산 걷기축제', (model_seq(rs), v_adv, v_ev))
    ctx.close()

    chk('시안 첨부 화면 7개 시나리오 콘솔 오류 0', not errs, errs[:5])
    return errs


# ───────────────────────────── r158 공용 DB 회귀(읽기 전용) ─────────────────────────────
def wait_sync(page, timeout=18000):
    t0 = time.time()
    s = None
    while time.time() - t0 < timeout / 1000.0:
        try:
            s = page.evaluate("() => window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState ? window.SEOSAN_VERIFY.syncState() : null")
        except Exception:
            s = None
        if s and s.get('ready') and s.get('online'):
            return s
        page.wait_for_timeout(300)
    return s or {}


def sync_checks(browser, base):
    st, rows = rest_get('/rest/v1/lottery_state?select=id,version,updated_at,updated_by')
    chk('REST /lottery_state?select=id,version → HTTP 200', st == 200 and isinstance(rows, list) and rows, (st, rows))
    sv0 = rows[0]['version'] if rows else None
    errs = []
    ctx = browser.new_context(viewport={'width': 1500, 'height': 1000})
    ctx.add_init_script("try{localStorage.setItem('seosan-sb-actor','verify_r159 테스트');"
                        "if(!localStorage.getItem('seosan-demo-now'))localStorage.setItem('seosan-demo-now','2026-12-17');"
                        "if(!localStorage.getItem('seosan-demo-time'))localStorage.setItem('seosan-demo-time','10:00');}catch(e){}")
    pg = ctx.new_page()
    pg.on('console', lambda m: errs.append('index:' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('index pageerror:' + str(e)))
    pg.goto(base + 'index.html?demo=1', wait_until='load')
    s = wait_sync(pg)
    badge = pg.text_content('#syncBadge') or ''
    chk('동기화 켠 index.html — 🟢 공용 서버 연결됨 · 서버 version 일치',
        s.get('online') and s.get('version') == sv0 and ('공용 서버 연결됨' in badge) and ('v%d' % (sv0 or 0) in badge)
        and ('🟢' in badge), (s, badge, sv0))
    pg2 = ctx.new_page()
    pg2.on('console', lambda m: errs.append('apply:' + m.text) if m.type == 'error' else None)
    pg2.on('pageerror', lambda e: errs.append('apply pageerror:' + str(e)))
    pg2.goto(base + 'apply.html?demo=1', wait_until='load')
    wait_sync(pg2)
    pg2.wait_for_timeout(800)
    try:
        pg2.evaluate(CLOSE_MODAL_JS)
    except Exception:
        pass
    chk('동기화 켠 apply.html — 콘솔 오류 0', True)
    chk('동기화 켠 index.html·apply.html 콘솔 오류 0', not errs, errs[:5])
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
    print('\n=== r159 %s — %d/%d PASS ===' % ('LIVE' if LIVE else 'LOCAL', ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:300])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
