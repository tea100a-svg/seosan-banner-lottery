# -*- coding: utf-8 -*-
"""r165 검증 — 신규 게시대 '고잠교차로' 반영 (2026-12-25).

    python3 seosan-banner-lottery/multipage/verify_r165.py
    python3 seosan-banner-lottery/_deploy/verify_r165.py

[정적]
 1) 캐시 버스터 전 페이지(33개) 20261225r165 · 구버전(20261223r164) 잔존 0
 2) app.js — RAW_PLACES 에 고잠교차로(화·부석면·5열 1대·고정 ID P82) · 부석정류소앞 다음 · 부석중학교 앞
 3) PLACE_META — 고잠교차로 서산-123 · 서산시 부석면 마룡리 277-13 · 마룡리입구 고잠교차로
 4) WORK_ORDER_SEQ — 부석정류소앞 다음·창리사거리 앞
 5) BOARD_MAP_LINKS P82 · BOARD_MAP_LINKS_BY_NAME 고잠교차로 — 카카오 좌표(36.6593882941439,126.38143986076)
 6) 일반 78개소(580면) · 전체 110개소(612면) 표기 · 고정 ID 로 기존 P01~P81 번호 안 밀림
[동작 — Chromium, 공용 서버 동기화 OFF(localStorage 격리)]
 7) 게시대 목록 — 82장, 고잠교차로 P82 (부석면·화·5면·서산-123·주소·위치설명·시연점유 0)
 8) 기존 번호 그대로 — P52 부석정류소앞 · P53 부석중학교 · P55 창리사거리 · P81 오목내사거리
 9) status.html — 목록/지도에 '고잠교차로' 표시 · 콘솔 오류 0
10) 실서버 공용 DB 읽기 전용 회귀 (version 변경 없음)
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

VER = '20261225r165'
OLD = '20261223r164'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r165')

LAT, LNG = '36.6593882941439', '126.38143986076'


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_version():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version', headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['version'] if rows else None


def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad, old = [], []
    for f in pages:
        s = open(f, encoding='utf-8').read()
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        if vs and any(v != VER for v in vs):
            bad.append((os.path.basename(f), sorted(set(vs))))
        if OLD in s:
            old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개) %s' % VER, len(pages) == 33 and not bad, (len(pages), bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % OLD, not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    rp = app.find('var RAW_PLACES = [')
    rp_b = app[rp:app.find('];', rp)]
    i_b = rp_b.find("'부석정류소앞'")
    i_g = rp_b.find("'고잠교차로'")
    i_j = rp_b.find("'부석중학교'")
    chk("RAW_PLACES — 고잠교차로 부석정류소앞 다음·부석중학교 앞, ['화','부석면','고잠교차로',5,1,null,null,'P82']",
        i_b >= 0 and i_g > i_b and i_j > i_g and "['화','부석면','고잠교차로',5,1,null,null,'P82']" in app,
        (i_b, i_g, i_j))
    chk("PLACE_META — 고잠교차로 서산-123 / 서산시 부석면 마룡리 277-13 / 마룡리입구 고잠교차로",
        "'고잠교차로': { code: '서산-123', addr: '서산시 부석면 마룡리 277-13', desc: '마룡리입구 고잠교차로', themes: [] }" in app)
    wq = app.find('var WORK_ORDER_SEQ = [')
    wq_b = app[wq:app.find('];', wq)]
    chk('WORK_ORDER_SEQ — 부석정류소앞 다음·창리사거리 앞',
        wq_b.find("'부석정류소앞'") < wq_b.find("'고잠교차로'") < wq_b.find("'창리사거리'"))
    gid = 'var _legacySeedIdx = 0;' in app and "var pid = r[7] ? String(r[7]) : ('P' + pad2(seedI + 1));" in app
    chk('고정 ID(r[7])로 기존 P01~P81 번호 유지 · 새 게시대 시연 점유 0', gid)

    lines = app.split('\n')
    links = byname = None
    for l in lines:
        if l.startswith('  var BOARD_MAP_LINKS = '):
            links = json.loads(l.split(' = ', 1)[1].rstrip(';'))
        if l.startswith('  var BOARD_MAP_LINKS_BY_NAME = '):
            byname = json.loads(l.split(' = ', 1)[1].rstrip(';'))
    p82 = (links or {}).get('P82') or ['', '']
    nb = (byname or {}).get('고잠교차로') or ['', '']
    chk('BOARD_MAP_LINKS P82 · BY_NAME 고잠교차로 — 좌표(%s,%s) 지도·로드뷰' % (LAT, LNG),
        len(p82) == 2 and p82[0].endswith(',' + LAT + ',' + LNG) and p82[1].endswith(LAT + ',' + LNG)
        and p82 == nb, (p82, nb))
    chk('지도 링크에 고잠교차로 이름(URL 인코딩)',
        '%EA%B3%A0%EC%9E%A0%EA%B5%90%EC%B0%A8%EB%A1%9C' in p82[0])

    whole_txt = ''
    for f in pages:
        whole_txt += open(f, encoding='utf-8').read()
    chk("정적 개소수 표기 — 일반 78개소(580면) · 전체 110개소(612면) · 구 표기(77개소/575면/109개소/81장) 0",
        '일반 78개소(580면)' in whole_txt and '전체 110개소(612면)' in whole_txt
        and not re.search(r'77개소|575면|109개소|81장', whole_txt))


STATE_JS = """() => {
  const s = window.SEOSAN_VERIFY.state();
  const ps = s.placements || [];
  const pick = (id) => { const p = ps.find(x => x.id === id); return p ? { id:p.id, name:p.name, dong:p.dong, day:p.day, cap:p.cap, rows:p.rows, boards:p.boards,
      code:p.code, addr:p.addr, desc:p.desc, inUse:p.inUse, broken: !!p.broken, hot:!!p.hot } : null; };
  return { n: ps.length, g: pick('P82'), p52: pick('P52'), p53: pick('P53'), p55: pick('P55'), p81: pick('P81'),
           p01: pick('P01'), ids: ps.map(x => x.id).join(',') };
}"""


def behavior_checks(browser, base):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.add_init_script("try{localStorage.setItem('seosan-sb-sync-off','1')}catch(e){}")
    pg.goto(base + 'status.html?v=' + VER, wait_until='domcontentloaded')
    pg.wait_for_timeout(3000)
    st = pg.evaluate(STATE_JS)
    g = st['g'] or {}
    _ids = st['ids'].split(',')
    _i52 = _ids.index('P52') if 'P52' in _ids else -1
    chk('게시대 목록 82장 (P01~P52 그대로 + P82 고잠교차로 + P53~P81 그대로 — 중간 삽입, 번호 안 밀림)',
        st['n'] == 82 and _ids[0] == 'P01' and _i52 >= 0 and _ids[_i52:_i52 + 2] == ['P52', 'P82'] and _ids[_i52 + 2] == 'P53'
        and _ids.count('P82') == 1, _ids[48:58])
    chk('고잠교차로 P82 — 부석면 · 화 · 5면(5열 1대) · 서산-123 · 서산시 부석면 마룡리 277-13 · 마룡리입구 고잠교차로 · 시연점유 0 · 고장 아님',
        g.get('name') == '고잠교차로' and g.get('dong') == '부석면' and g.get('day') == '화' and g.get('cap') == 5
        and g.get('rows') == 5 and g.get('boards') == 1 and g.get('code') == '서산-123'
        and g.get('addr') == '서산시 부석면 마룡리 277-13' and g.get('desc') == '마룡리입구 고잠교차로'
        and g.get('inUse') == 0 and g.get('broken') is False, g)
    chk('기존 번호 그대로 — P52 부석정류소앞 · P53 부석중학교 · P55 창리사거리 · P81 오목내사거리',
        (st['p52'] or {}).get('name') == '부석정류소앞' and (st['p53'] or {}).get('name') == '부석중학교'
        and (st['p55'] or {}).get('name') == '창리사거리' and (st['p81'] or {}).get('name') == '오목내사거리',
        (st['p52'], st['p53'], st['p55'], st['p81']))
    pg.evaluate("() => window.scrollTo(0, 1100)")
    pg.wait_for_timeout(400)
    try:
        pg.get_by_text('일반게시대 현황 펼쳐보기').first.click()
        pg.wait_for_timeout(800)
    except Exception:
        pass
    body = pg.evaluate("() => document.body.innerText")
    chk("status.html — 일반게시대 78개소 펼침 목록에 '고잠교차로' 표시 · 부석면 (6)",
        '고잠교차로' in body and '부석면 (6)' in body, body[:200])
    chk('status.html 콘솔 오류 0', len(errs) == 0, errs[:4])
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, 'status_r165.png'), full_page=False)
    except Exception:
        pass
    ctx.close()

    # home
    ctx = browser.new_context(viewport={'width': 1280, 'height': 900})
    pg = ctx.new_page()
    errs2 = []
    pg.on('console', lambda m: errs2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs2.append('pageerror: ' + str(e)))
    pg.add_init_script("try{localStorage.setItem('seosan-sb-sync-off','1')}catch(e){}")
    pg.goto(base + 'index.html?v=' + VER, wait_until='domcontentloaded')
    pg.wait_for_timeout(2500)
    txt = pg.evaluate("() => document.body.innerText")
    chk('index.html — 110개소 표기 · 콘솔 오류 0', '110개소' in txt and len(errs2) == 0, (errs2[:3], txt[:120]))
    ctx.close()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    static_checks()
    v0 = None
    try:
        v0 = rest_version()
    except Exception as e:
        chk('REST /lottery_state?select=id,version → HTTP 200', False, e)
    else:
        chk('REST /lottery_state?select=id,version → HTTP 200', v0 is not None, v0)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior_checks(browser, base)
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass
    if v0 is not None:
        try:
            chk('읽기 전용 회귀 — 우리 로드로 서버 version 변경 없음', rest_version() == v0)
        except Exception as e:
            chk('읽기 전용 회귀 — 우리 로드로 서버 version 변경 없음', False, e)
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r165 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
