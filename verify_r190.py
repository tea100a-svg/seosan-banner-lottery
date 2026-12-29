# -*- coding: utf-8 -*-
"""r190 검증 — '🔁 이어 게시' 표시를 철거(회수) 칸 → 설치(게시) 칸으로 이동 + 게시위치(admin-loc) 출력

   · 김재봉 님 지시(2026-12-29): "이어게시는 철거쪽이 아니라 설치쪽에 있어야는거 아니니?
     기왕 표시 하는거 게시위치 페이지에도 출력해줘"
   · 작업지시서(admin-docs) — 이어 게시 줄은 '회수 할 현수막' 두 칸이 빈 칸(wo-cont-blank),
     '게시 할 현수막' 두 칸에 🔁 이어 게시 배지 + 파란 글씨 #1d4ed8 · title '🔁 이어 게시 <원문>'
   · 게시위치(admin-loc) — 왼쪽 목록 🔁 이어 게시 N매(.li-cont) · 상세 요약(.loc-cont-head) ·
     설치코스 표 해당 행(tr.loc-row-cont) 게시장소 배지(.loc-cont-mark) + 파란 글씨 · 인쇄 포함

    python3 seosan-banner-lottery/_deploy/verify_r190.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261229r190 · 구버전(20261229r189) 잔존 0
 2) app.js — r190 코드(이어 게시 설치 칸 이동 · 게시위치 locContinueKeysOf 등) · 예전 회수 칸 배지 제거
 3) style.css — r190 규칙(화면·인쇄 · 게시위치) · 기존 r182/r183/r185/r186/r188 규칙 유지
 4) admin-docs.html · admin-loc.html 안내 문구 갱신 · README r190 · docs/releases-r190.md
[공용 DB — 읽기 전용]
 5) lottery_state REST 200 · version >= 320 · 검증 중 version/hash 그대로
[동작 — Chromium, 로컬 서버, 공용 DB 응답 주입(비GET 전부 차단 · DB 무변경)]
 6) admin-docs 2026-12-28 — 580줄 · 이어 게시 9행(oracle) · 회수 칸 빈 칸 · 게시 칸 배지+파란글씨+title
 7) admin-docs 요약 줄 — 철거 417 · 이어 게시 9매는 회수 제외 · 설치 424
 8) admin-docs 「빈 게시대 포함(전체)」 해제 — 453줄 · 이어 게시 9행 그대로
 9) r186 회수요청 보라 · r183 미입고 빨강 그대로 · 이어 게시 칸 한 줄 말줄임 스타일 유지
10) 합성 — 이어 게시 + ⚠️ 미입고 겹침: 빨간 글씨 + 배지/태그 둘 다 · 회수 칸 빈 칸 유지
11) 합성 — 이어 게시 + 직접설치 겹침: 직접설치 배지 + 이어 게시 배지 함께 표시
12) 인쇄(@media print · body.print-wo) — 게시 칸 배지 파란색·배경 · 회수 칸 흰 바탕 · 이어 게시 파란 글씨
13) admin-loc 2027-01-04(기본 주) — oracle 1건 1매 · 목록 배지 · 상세 요약 · 표 행 배지+파란글씨
14) admin-loc 2026-12-28 — oracle 2건(7매·2매) · 부분(2/7) 표시 · 상세 표 행 일치
15) admin-loc 2026-12-21 — oracle 4건 14매 · 상세 9매(의료원사거리 A1 등) 일치
16) 인쇄(@media print · body.print-loc) — 이어 게시 행 배지·파란 글씨·행 배경
17) 콘솔 오류 0
"""
import copy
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
import time
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261229r190'
OLD = ['20261229r189']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r190')
V0 = [None]
H0 = [None]
BLOCKED = []

WO_CASES = ['2026-12-28', '2026-12-21', '2027-01-04']
LOC_CASES = ['2027-01-04', '2026-12-28', '2026-12-21']
PREV_STATUS = ['게시중', '입고완료', '게시종료']
HIDE_STATUS = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


# ---------- Python oracle — r190 이어 게시 규칙 (woSameBanner / woData 와 같음) ----------
def _norm(s):
    return re.sub(r'\s+', '', str(s if s is not None else '')).strip()


def same_banner(a, b):
    ta, tb = _norm(a.get('text')), _norm(b.get('text'))
    if not ta or ta != tb:
        return False
    ca = _norm(a.get('company') or a.get('advertiser'))
    cb = _norm(b.get('company') or b.get('advertiser'))
    return (not ca) or (not cb) or ca == cb


def mon(iso):
    d = datetime.date.fromisoformat(str(iso)[:10])
    return (d - datetime.timedelta(days=d.weekday())).isoformat()


def oracle_loc_cont(state, wk):
    """{app_id: ['pid:slot', ...]} — 게시위치(admin-loc) 기준 이어 게시 자리 (배정된 접수 건만)"""
    apps = state.get('apps') or []
    placements = {p['id']: p for p in (state.get('placements') or [])}
    prev = (datetime.date.fromisoformat(wk) - datetime.timedelta(days=7)).isoformat()
    prevlist = []
    for b in apps:
        if b.get('status') not in PREV_STATUS:
            continue
        stw = b.get('start') or b.get('week')
        if not stw or mon(stw) != prev:
            continue
        for pl in (b.get('assignedPlaces') or []):
            if not pl or not pl.get('pid'):
                continue
            prevlist.append((pl['pid'], str(pl.get('slot') or ''), b))
    exp = {}
    for a in apps:
        stw = a.get('start') or a.get('week')
        if not stw or mon(stw) != wk:
            continue
        if a.get('status') in HIDE_STATUS:
            continue
        ap = a.get('assignedPlaces') or []
        if not ap:
            continue
        keys = []
        for pl in ap:
            r_slot = str(pl.get('slot') or '')
            p = placements.get(pl['pid'])
            if p and p.get('broken'):
                continue
            for (pid, xs, b) in prevlist:
                if b is a or pid != pl['pid']:
                    continue
                if not same_banner(a, b):
                    continue
                if r_slot and xs and r_slot != xs:
                    continue
                keys.append(pl['pid'] + ':' + r_slot)
                break
        if keys:
            exp[a['id']] = keys
    return exp


def oracle_wo_cont(state, wk):
    """작업지시서(woData) 기준 이어 게시 — { 'pid:slot': app_id } (전주 게시분 id)"""
    apps = state.get('apps') or []
    placements = {p['id']: p for p in (state.get('placements') or [])}
    prev = (datetime.date.fromisoformat(wk) - datetime.timedelta(days=7)).isoformat()
    post = {}
    WO_STATUS = ['입고대기', '입고완료', '게시중', '잔여석확정']
    for a in apps:
        stw = a.get('start') or a.get('week')
        if not stw or mon(stw) != wk:
            continue
        if a.get('status') not in WO_STATUS:
            continue
        for pl in (a.get('assignedPlaces') or []):
            if not pl or not pl.get('pid') or pl['pid'] not in placements:
                continue
            post.setdefault(pl['pid'], []).append((a, str(pl.get('slot') or '')))
    out = {}
    for a in apps:
        stw = a.get('start') or a.get('week')
        if not stw or mon(stw) != prev:
            continue
        if a.get('status') not in PREV_STATUS:
            continue
        for pl in (a.get('assignedPlaces') or []):
            if not pl or not pl.get('pid') or pl['pid'] not in placements:
                continue
            slot = str(pl.get('slot') or '')
            same = False
            for (b, bslot) in post.get(pl['pid'], []):
                if b is a or not same_banner(a, b):
                    continue
                if (not slot) or (not bslot) or slot == bslot:
                    same = True
            if same:
                out[pl['pid'] + ':' + slot] = a.get('id')
    return out


def kst_today():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date()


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
        for oi in OLD:
            if oi in s:
                old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개 · ?v= %d곳) %s' % (nv, VER), len(pages) == 33 and nv == 97 and not bad, (len(pages), nv, bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % '/'.join(OLD), not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r190.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''
    hdocs = open(os.path.join(ROOT, 'admin-docs.html'), encoding='utf-8').read()
    hloc = open(os.path.join(ROOT, 'admin-loc.html'), encoding='utf-8').read()

    chk('app.js — r190 이어 게시 판정·표시(게시위치 locPrevWeekPostList · locContinueKeysOf · locContinuePlaceTxt · woSameBanner 사용)',
        "function locPrevWeekPostList(wk) {" in app
        and "function locContinueKeysOf(a, wk, prevList, rowsAt) {" in app
        and "function locContinuePlaceTxt(keys) {" in app
        and "if (!woSameBanner(a, x.app)) continue;" in app
        and "var LOC_PREV_POST_STATUS = ['게시중', '입고완료', '게시종료'];" in app)
    chk('app.js — 작업지시서: 이어 게시 줄 회수 칸 빈 칸(wo-cont-blank) · 게시 칸에만 🔁 이어 게시 배지 · 예전 회수 칸 배지 제거',
        "? '<td class=\"wo-cell blank wo-cont-blank\"></td>' +\n            '<td class=\"wo-cell blank wo-cont-blank\"></td>'" in app
        and "esc('🔁 이어 게시 ' + rmTxt)" not in app
        and "var psShow = pa || (ct && ct.app) || null;" in app
        and "(ct ? '<span class=\"wo-cont-badge\">🔁 이어 게시</span> ' : '')" in app
        and "var psTagTxt = (ct ? '🔁 이어 게시 ' : '')" in app
        and "var psCoTitle = psShow ? ((ct ? '🔁 이어 게시 ' : '') + psNmTxt) : '';" in app
        and "(ct ? ' wo-cont-cell' : '')" in app)
    chk('app.js — 게시위치 목록·상세: li-cont(🔁 이어 게시 N매·data-loccont) · loc-cont-head · loc-row-cont/loc-cont-mark/data-loccont',
        "class=\"li-cont\"" in app and "\">🔁 이어 게시 ' + contN + '매</b>'" in app and app.count("\">🔁 이어 게시 ' + contN + '매</b>'") >= 2
        and "data-loccont=\"' + contN + '\">" in app
        and "class=\"loc-cont-head\"" in app
        and "(cont ? ' loc-row-cont' : '')" in app
        and "' data-loccont=\"1\"'" in app
        and "(cont ? ' <span class=\"loc-cont-mark\">🔁 이어 게시</span>' : '')" in app)
    chk('style.css — r190 규칙(작업지시서 wo-cont-blank/wo-cont-cell/wo-cont-badge · 게시위치 loc-row-cont/loc-cont-mark/li-cont/loc-cont-head · 인쇄 포함)',
        '#woTable tbody tr.wo-row-cont > td.wo-cont-blank{' in css
        and '#woTable tbody tr.wo-row-cont > td.wo-cont-cell{background:#f4f7fd !important' in css
        and '#woTable tbody tr.wo-row-cont > td.wo-cont-cell .wo-cont-badge{display:inline-block' in css
        and 'body.print-wo #woTable tbody tr.wo-row-cont > td.wo-cont-cell .wo-cont-badge{color:#1d4ed8 !important' in css
        and '.loc-table tr.loc-row-cont td{background:#f4f7fd' in css
        and '.loc-table tr.loc-row-cont td.loc-place b{color:#1d4ed8}' in css
        and '.loc-cont-mark{display:inline-block' in css
        and '.loc-item .li-sub b.li-cont{color:#1d4ed8' in css
        and '.loc-cont-head{color:#1d4ed8' in css
        and 'body.print-loc .loc-table tr.loc-row-cont td.loc-place b{color:#1d4ed8 !important}' in css
        and 'body.print-loc .loc-cont-mark{color:#1d4ed8 !important' in css)
    chk('기존 규칙 회귀 없음 — r182 이어 게시 판정(woData·woSameBanner) · r183 미입고(woMissingAt·wo-miss-cell) · r185 말줄임 · r186 회수요청(wo-ret-cell) · r188 게시완료(PHOTO_DONE_STATUS·hasPhotoForSlot)',
        'function woSameBanner(a, b) {' in app and 'function woMissingAt(a, pid, code) {' in app
        and 'wo-miss-cell' in css and 'table-layout:fixed;width:100%' in css and 'td.wo-cell{white-space:nowrap' in css
        and 'wo-ret-cell' in css and "var PHOTO_DONE_STATUS = '게시완료';" in app and 'function hasPhotoForSlot(week, pid, slot) {' in app
        and '.wo-cont-badge' in css and '.wo-miss-tag' in css and '.wo-ret-tag' in css and '.wo-photo-tag' in css)
    chk('안내 문구 — admin-docs: 게시 할 현수막 칸에 배지+파란 글씨·회수 칸 비움 · admin-loc: 목록 🔁 이어 게시 N매·설치코스 표 배지',
        '2주 연속(🔁 이어 게시)은 <b>게시 할 현수막 칸</b>에 <b>🔁 이어 게시 배지 + 파란 글씨</b>로 표시되고(회수 할 현수막 칸은 비웁니다)' in hdocs
        and '직전 주차와 같은 자리에 같은 현수막이 이어 게시되는 자리는 왼쪽 목록의 <b>🔁 이어 게시 N매</b> · 설치코스 표의 <b>🔁 이어 게시</b> 배지 + 파란 글씨로 표시됩니다' in hloc)
    chk('README r190 절 · docs/releases-r190.md 존재 · 캐시 버스터 %s 기재' % VER,
        'r190' in readme and VER in readme and '이어 게시' in readme
        and len(reldoc) > 500 and 'r190' in reldoc and VER in reldoc, (len(reldoc), os.path.exists(rel)))


def shot(pg, name):
    try:
        pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.className = 'toast'; }")
        pg.wait_for_timeout(120)
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def route_maker(rowbox):
    def route_st(route):
        rq = route.request
        if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
            route.fulfill(status=200, content_type='application/json', body=json.dumps([rowbox['row']], ensure_ascii=False))
        elif rq.method != 'GET' and '/rest/v1/' in rq.url:
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
            route.fulfill(status=200, content_type='application/json', body='[]')
        else:
            route.continue_()
    return route_st


def new_page(browser, rowbox, viewport=(1440, 1000)):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
    ctx.route('**/rest/v1/**', route_maker(rowbox))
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
    pg.wait_for_timeout(700)


def main():
    static_checks()
    row = rest_state()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], int(row.get('version') or 0) >= 320)
    st = row['state']

    wo_or = {w: oracle_wo_cont(st, w) for w in WO_CASES}
    loc_or = {w: oracle_loc_cont(st, w) for w in LOC_CASES}
    print('  oracle 작업지시서 이어 게시:', {w: len(wo_or[w]) for w in WO_CASES})
    print('  oracle 게시위치 이어 게시:', {w: (sum(len(v) for v in loc_or[w].values()), {k: len(v) for k, v in loc_or[w].items()}) for w in LOC_CASES})

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])

            # ============ admin-docs ============
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-docs.html')
            # 6) 기본 주차 — 오늘 요일 규칙(일~수 이번 주 · 목~토 다음 주)
            today = kst_today()
            off = [1, 0, -1, -2, 4, 3, 2][today.weekday()]
            exp_def = (today + datetime.timedelta(days=off))
            exp_def = (exp_def - datetime.timedelta(days=exp_def.weekday())).isoformat()
            got_def = pg.evaluate("SEOSAN_VERIFY.woWeek()")
            chk('admin-docs 기본 게첨 주(%s) — %s' % (today.isoformat(), exp_def), got_def == exp_def, got_def)

            pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-28')")
            pg.wait_for_timeout(600)
            exp28 = wo_or['2026-12-28']
            d28 = pg.evaluate("""(exp) => {
                const trs = Array.from(document.querySelectorAll('#woTable tbody tr'));
                const cont = trs.filter(tr => tr.hasAttribute('data-cont'));
                const rows = cont.map(tr => {
                    const td = Array.from(tr.querySelectorAll('td'));
                    const badge = td[3].querySelector('.wo-cont-badge');
                    const ok = [
                        td.length === 5,
                        tr.classList.contains('wo-row-cont'),
                        td[1].classList.contains('wo-cont-blank') && td[2].classList.contains('wo-cont-blank'),
                        td[1].innerText.trim() === '' && td[2].innerText.trim() === '',
                        !td[1].querySelector('.wo-cont-badge') && !td[2].querySelector('.wo-cont-badge'),
                        td[1].getAttribute('title') === null && td[2].getAttribute('title') === null,
                        !!badge && badge.textContent === '🔁 이어 게시',
                        td[3].classList.contains('wo-cont-cell') && td[4].classList.contains('wo-cont-cell'),
                        td[3].innerText.indexOf('2027년해맞이행사개최') >= 0 || td[3].innerText.indexOf('트리븐서산특별분양') >= 0,
                        getComputedStyle(td[3]).color === 'rgb(29, 78, 216)',
                        getComputedStyle(td[4]).color === 'rgb(29, 78, 216)',
                        getComputedStyle(td[3]).backgroundColor === 'rgb(244, 247, 253)',
                        (td[3].getAttribute('title') || '').indexOf('🔁 이어 게시 ') === 0,
                        (td[4].getAttribute('title') || '').indexOf('🔁 이어 게시 ') === 0,
                        getComputedStyle(td[3]).whiteSpace === 'nowrap' && getComputedStyle(td[3]).textOverflow === 'ellipsis' && getComputedStyle(td[3]).overflow === 'hidden'
                    ];
                    return {slot: (tr.querySelector('.wo-slot') || {}).innerText || '', ok: ok, bad: ok.map((v,i)=>v?null:i).filter(x=>x!==null),
                        title: td[3].getAttribute('title'), co: td[4].innerText.trim(), cont: !!tr.getAttribute('data-cont')};
                });
                const nonCont = trs.filter(tr => !tr.hasAttribute('data-cont'));
                const nonContCell = nonCont.filter(tr => tr.querySelector('.wo-cont-badge, .wo-cont-cell')).length;
                const lines = document.querySelector('#woLines').innerText.replace(/\\s+/g, ' ');
                const miss = trs.filter(tr => tr.hasAttribute('data-wo-miss'));
                const ret = trs.filter(tr => tr.hasAttribute('data-wo-ret'));
                return {total: trs.length, cont: cont.length, rows: rows, nonContCell: nonContCell, lines: lines,
                    miss: miss.length, missColor: miss.length ? getComputedStyle(miss[0].children[3]).color : '',
                    ret: ret.length, retColor: ret.length ? getComputedStyle(ret[0].children[1]).color : '',
                    retBg: ret.length ? getComputedStyle(ret[0].children[1]).backgroundColor : '',
                    expN: Object.keys(exp).length};
            }""", exp28)
            chk('admin-docs 2026-12-28 — 580줄 · 이어 게시 %d행(oracle %d) — 회수 두 칸 빈 칸(wo-cont-blank·배지/제목 없음) · 게시 두 칸 배지+원문+업체+파란 글씨 #1d4ed8(배경 #f4f7fd·한 줄 말줄임) · title "🔁 이어 게시 …" (불량 %d)'
                % (d28['cont'], d28['expN'], sum(1 for r in d28['rows'] if r['bad'])),
                d28['total'] == 580 and d28['cont'] == d28['expN'] and d28['expN'] == 9
                and all(len(r['bad']) == 0 for r in d28['rows']) and d28['nonContCell'] == 0,
                (d28['total'], d28['cont'], d28['expN'], [r for r in d28['rows'] if r['bad']][:3], d28['nonContCell']))
            chk('admin-docs 2026-12-28 요약 줄 — 철거 417매 · 🔁 이어 게시 9매는 회수 제외 (전주 게시 426매 중) · 설치 424매 그대로',
                '총 417매' in d28['lines'] and '월 168매, 화 156매, 수 93매' in d28['lines'] and '🔁 이어 게시 9매는 회수 제외' in d28['lines']
                and '전주 게시 426매 중' in d28['lines'] and '총 424매' in d28['lines'], d28['lines'][:260])
            chk('r186 회수요청 보라 강조(%d행 · 글씨 %s · 배경 %s) · r183 미입고 빨강 강조(%d행 · 글씨 %s) 그대로 — 이어 게시 파랑과 구별'
                % (d28['ret'], d28['retColor'], d28['retBg'], d28['miss'], d28['missColor']),
                d28['ret'] >= 6 and d28['retColor'] == 'rgb(91, 33, 182)' and d28['retBg'] == 'rgb(243, 232, 255)'
                and d28['miss'] >= 1 and d28['missColor'] == 'rgb(220, 38, 38)', d28)
            shot(pg, 'local_admin-docs_r190_cont.png')

            # 8) 빈 게시대 포함(전체) 해제
            pg.evaluate("SEOSAN_VERIFY.woSetAll(false)")
            pg.wait_for_timeout(400)
            d28b = pg.evaluate("""() => ({ rows: document.querySelectorAll('#woTable tbody tr').length,
                cont: document.querySelectorAll('#woTable tbody tr[data-cont="1"]').length })""")
            chk('admin-docs 2026-12-28 「빈 게시대 포함(전체)」 해제 — 453줄 · 이어 게시 9행 그대로',
                d28b['rows'] == 453 and d28b['cont'] == 9, d28b)
            pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
            pg.wait_for_timeout(300)

            # 12) 인쇄
            pg.emulate_media(media='print')
            pg.evaluate("document.body.classList.add('print-wo')")
            pg.wait_for_timeout(200)
            pr = pg.evaluate("""() => {
                const tr = document.querySelector('#woTable tbody tr[data-cont="1"]');
                const td = Array.from(tr.querySelectorAll('td'));
                const b = td[3].querySelector('.wo-cont-badge');
                return {badgeColor: b ? getComputedStyle(b).color : '', badgeBg: b ? getComputedStyle(b).backgroundColor : '',
                    badgeBorder: b ? getComputedStyle(b).borderColor : '',
                    cellColors: [getComputedStyle(td[3]).color, getComputedStyle(td[4]).color],
                    cellBgs: [getComputedStyle(td[3]).backgroundColor, getComputedStyle(td[4]).backgroundColor],
                    blankBgs: [getComputedStyle(td[1]).backgroundColor, getComputedStyle(td[2]).backgroundColor],
                    blankText: td[1].innerText.trim() + '|' + td[2].innerText.trim()};
            }""")
            chk('인쇄(@media print · body.print-wo) — 게시 칸 배지 파랑(#1d4ed8)/배경(#e8efff)/테두리(#93b4f5) · 게시 칸 글씨 파랑·배경 #f4f7fd · 회수 두 칸 흰 바탕·빈 칸',
                pr['badgeColor'] == 'rgb(29, 78, 216)' and pr['badgeBg'] == 'rgb(232, 239, 255)' and pr['badgeBorder'] == 'rgb(147, 180, 245)'
                and pr['cellColors'] == ['rgb(29, 78, 216)', 'rgb(29, 78, 216)']
                and pr['cellBgs'] == ['rgb(244, 247, 253)', 'rgb(244, 247, 253)']
                and pr['blankBgs'] == ['rgb(255, 255, 255)', 'rgb(255, 255, 255)'] and pr['blankText'] == '|', pr)
            shot(pg, 'local_admin-docs_r190_print.png')
            pg.emulate_media(media='screen')
            pg.evaluate("document.body.classList.remove('print-wo')")

            # 10) 합성 — 이어 게시 + ⚠️ 미입고 겹침
            syn = pg.evaluate("""() => {
                const st = SEOSAN_VERIFY.state();
                const a = st.apps.find(x => x.id === 'BM-261224-247');
                if (!a) return {ok: false, why: 'app 없음'};
                a.missingSlots = ['P08:C1'];
                SEOSAN_VERIFY.woSetWeek('2026-12-28');
                return {ok: true, slot: 'P08:C1'};
            }""")
            pg.wait_for_timeout(500)
            ms = pg.evaluate("""() => {
                const trs = Array.from(document.querySelectorAll('#woTable tbody tr[data-cont="1"]'));
                const tr = trs.find(t => (t.querySelector('.wo-slot').innerText || '').indexOf('잠홍삼거리C1') >= 0);
                if (!tr) return {found: false};
                const td = Array.from(tr.querySelectorAll('td'));
                const b = td[3].querySelector('.wo-cont-badge');
                const mt = td[3].querySelector('.wo-miss-tag');
                return {found: true, cls: tr.className, missAttr: tr.getAttribute('data-wo-miss'),
                    hasBadge: !!b, hasMissTag: !!mt && mt.textContent.indexOf('⚠️ 미입고') >= 0,
                    color: getComputedStyle(td[3]).color, coColor: getComputedStyle(td[4]).color,
                    blank: td[1].innerText.trim() === '' && td[2].innerText.trim() === '',
                    text: td[3].innerText.replace(/\\s+/g, ' ').slice(0, 80)};
            }""")
            chk('합성 — 이어 게시 + ⚠️ 미입고 겹침: 게시 칸 빨간 글씨(#dc2626) · 🔁 이어 게시 배지와 ⚠️ 미입고 태그 함께 · 회수 칸 빈 칸 유지',
                ms.get('found') and ms['missAttr'] == '1' and ms['hasBadge'] and ms['hasMissTag']
                and ms['color'] == 'rgb(220, 38, 38)' and ms['coColor'] == 'rgb(220, 38, 38)' and ms['blank'], ms)

            # 11) 합성 — 이어 게시 + 직접설치 겹침
            syn2 = pg.evaluate("""() => {
                const st = SEOSAN_VERIFY.state();
                const a = st.apps.find(x => x.id === 'BM-261224-216');
                if (!a) return {ok: false};
                a.directInstall = true;
                SEOSAN_VERIFY.woSetWeek('2026-12-28');
                return {ok: true};
            }""")
            pg.wait_for_timeout(500)
            ds = pg.evaluate("""() => {
                const trs = Array.from(document.querySelectorAll('#woTable tbody tr[data-cont="1"]'));
                const tr = trs.find(t => (t.querySelector('.wo-slot').innerText || '').indexOf('석지제사거리 양대B5') >= 0);
                if (!tr) return {found: false};
                const td = Array.from(tr.querySelectorAll('td'));
                const inst = td[3].querySelector('.wo-inst');
                const b = td[3].querySelector('.wo-cont-badge');
                return {found: true, inst: inst ? inst.textContent : '', badge: b ? b.textContent : '',
                    text: td[3].innerText.replace(/\\s+/g, ' ').slice(0, 100), blank: td[1].innerText.trim() === '' && td[2].innerText.trim() === ''};
            }""")
            chk('합성 — 이어 게시 + 직접설치 겹침: 직접설치 배지와 🔁 이어 게시 배지 함께 · 회수 칸 빈 칸 유지',
                ds.get('found') and ds['inst'] == '직접설치' and ds['badge'] == '🔁 이어 게시' and ds['blank'], ds)
            chk('admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()

            # ============ admin-loc ============
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-loc.html')
            exp_loc_def = (today - datetime.timedelta(days=today.weekday()) + datetime.timedelta(days=7)).isoformat()
            got_loc_def = pg.evaluate("SEOSAN_VERIFY.locWeek()")
            chk('admin-loc 기본 회차(%s) — %s' % (today.isoformat(), exp_loc_def), got_loc_def == exp_loc_def, got_loc_def)

            for wk in LOC_CASES:
                pg.evaluate("(wk) => SEOSAN_VERIFY.locWeek(wk)", wk)
                pg.wait_for_timeout(450)
                exp = loc_or[wk]
                lst = pg.evaluate("""() => Array.from(document.querySelectorAll('#locList .loc-item')).filter(b => Number(b.getAttribute('data-loccont') || 0) > 0)
                    .map(b => ({id: b.getAttribute('data-locpick'), n: Number(b.getAttribute('data-loccont')),
                        txt: (b.querySelector('.li-cont') || {}).textContent || '',
                        color: b.querySelector('.li-cont') ? getComputedStyle(b.querySelector('.li-cont')).color : '',
                        title: b.querySelector('.li-cont') ? (b.querySelector('.li-cont').getAttribute('title') || '') : '',
                        isCont: b.classList.contains('is-cont')}))""")
                got = {x['id']: x['n'] for x in lst}
                wnt = {k: len(v) for k, v in exp.items()}
                ok_list = got == wnt and all(x['txt'] == '🔁 이어 게시 ' + str(x['n']) + '매' and x['color'] == 'rgb(29, 78, 216)'
                                             and x['title'].startswith('직전 주차 같은 자리에 같은 현수막이 이어 게시됩니다') and x['isCont'] for x in lst)
                chk('admin-loc %s 왼쪽 목록 — 이어 게시 %d건 %d매(oracle %s) · 🔁 이어 게시 N매 배지(#1d4ed8) · title 안내'
                    % (wk, len(got), sum(got.values()), wnt), ok_list, lst[:4])

            # 13) 2027-01-04 — 기본 주 상세
            pg.evaluate("SEOSAN_VERIFY.locWeek('2027-01-04')")
            pg.wait_for_timeout(400)
            exp01 = loc_or['2027-01-04']
            aid01 = list(exp01.keys())[0] if exp01 else ''
            pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", aid01)
            pg.wait_for_timeout(350)
            d01 = pg.evaluate("""(exp) => {
                const det = document.querySelector('#locDetail');
                const trs = Array.from(det.querySelectorAll('.loc-table tbody tr'));
                const ctr = trs.filter(tr => tr.hasAttribute('data-loccont'));
                const h = det.querySelector('.loc-cont-head');
                const mark = ctr.length ? ctr[0].querySelector('.loc-cont-mark') : null;
                const pb = ctr.length ? ctr[0].querySelector('.loc-place b') : null;
                return {head: h ? h.textContent : '', headColor: h ? getComputedStyle(h).color : '',
                    rows: trs.length, cont: ctr.length,
                    marks: ctr.map(tr => (tr.querySelector('.loc-cont-mark') || {}).textContent || ''),
                    placeColor: pb ? getComputedStyle(pb).color : '', rowBg: ctr.length ? getComputedStyle(ctr[0].querySelector('.loc-place')).backgroundColor : '',
                    firstPlace: ctr.length ? ctr[0].querySelector('.loc-place').innerText.replace(/\\s+/g, ' ') : '',
                    expN: exp ? exp.length : 0,
                    nonContMark: trs.filter(tr => !tr.hasAttribute('data-loccont')).filter(tr => tr.querySelector('.loc-cont-mark')).length};
            }""", exp01.get(aid01))
            chk('admin-loc 2027-01-04 상세(%s) — 상단 요약 "🔁 이어 게시 1매"(#1d4ed8) · 표 %d행 중 이어 게시 %d행(배지 🔁 이어 게시 · 게시장소 파란 글씨 #1d4ed8 · 행 배경 #f4f7fd) · 일반 행 배지 0'
                % (aid01, d01['rows'], d01['cont']),
                aid01 == 'G-2026-W52-04' and d01['head'] == '🔁 이어 게시 1매' and d01['headColor'] == 'rgb(29, 78, 216)'
                and d01['cont'] == 1 and d01['expN'] == 1 and d01['marks'] == ['🔁 이어 게시']
                and d01['placeColor'] == 'rgb(29, 78, 216)' and d01['rowBg'] == 'rgb(244, 247, 253)' and d01['nonContMark'] == 0, d01)
            shot(pg, 'local_admin-loc_r190_20270104.png')

            # 14) 2026-12-28 — 7매 전체 · 2매 부분(2/7)
            pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-28')")
            pg.wait_for_timeout(400)
            exp28l = loc_or['2026-12-28']
            d28a = None
            d28b = None
            for aid in ['BM-261224-247', 'BM-261224-216']:
                if aid not in exp28l:
                    continue
                pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", aid)
                pg.wait_for_timeout(350)
                info = pg.evaluate("""() => {
                    const det = document.querySelector('#locDetail');
                    const trs = Array.from(det.querySelectorAll('.loc-table tbody tr'));
                    const h = det.querySelector('.loc-cont-head');
                    const ctr = trs.filter(tr => tr.hasAttribute('data-loccont'));
                    return {head: h ? h.textContent : '', rows: trs.length, cont: ctr.length,
                        places: ctr.map(tr => (tr.querySelector('.loc-place b') || {}).textContent || ''),
                        colors: ctr.map(tr => getComputedStyle(tr.querySelector('.loc-place b')).color),
                        marks: ctr.map(tr => (tr.querySelector('.loc-cont-mark') || {}).textContent || ''),
                        nonContMark: trs.filter(tr => !tr.hasAttribute('data-loccont')).filter(tr => tr.querySelector('.loc-cont-mark')).length};
                }""")
                for k in info['colors']:
                    pass
                info['okColors'] = all(c == 'rgb(29, 78, 216)' for c in info['colors'])
                if aid == 'BM-261224-247':
                    d28a = info
                else:
                    d28b = info
            chk('admin-loc 2026-12-28 상세 BM-261224-247(광고랜드) — 7행 모두 이어 게시 7매 · 요약 "🔁 이어 게시 7매" · 게시장소 배지+파란 글씨',
                d28a and d28a['rows'] == 7 and d28a['cont'] == 7 and d28a['head'] == '🔁 이어 게시 7매' and d28a['okColors']
                and all(m == '🔁 이어 게시' for m in d28a['marks']) and d28a['nonContMark'] == 0, d28a)
            chk('admin-loc 2026-12-28 상세 BM-261224-216(이십일세기) — 7행 중 이어 게시 2행(석지제사거리B5 · 세무서사거리B2) · 요약 "🔁 이어 게시 2매" · 나머지 5행 배지 0',
                d28b and d28b['rows'] == 7 and d28b['cont'] == 2 and d28b['head'] == '🔁 이어 게시 2매' and d28b['okColors']
                and d28b['places'] == ['석지제사거리B5', '세무서사거리B2'] and d28b['nonContMark'] == 0, d28b)
            shot(pg, 'local_admin-loc_r190_20261228.png')

            # 15) 2026-12-21 — 14매
            pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-21')")
            pg.wait_for_timeout(400)
            exp21 = loc_or['2026-12-21']
            pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'G-2026-W50-01')
            pg.wait_for_timeout(350)
            d21 = pg.evaluate("""() => {
                const det = document.querySelector('#locDetail');
                const trs = Array.from(det.querySelectorAll('.loc-table tbody tr'));
                const h = det.querySelector('.loc-cont-head');
                return {head: h ? h.textContent : '', rows: trs.length, cont: trs.filter(tr => tr.hasAttribute('data-loccont')).length,
                    first: trs.filter(tr => tr.hasAttribute('data-loccont')).slice(0, 2).map(tr => (tr.querySelector('.loc-place b') || {}).textContent || '')};
            }""")
            row21 = len((next((x for x in st.get('apps', []) if x.get('id') == 'G-2026-W50-01'), {}) or {}).get('assignedPlaces') or [])
            chk('admin-loc 2026-12-21 상세 G-2026-W50-01 — 상단 요약 "🔁 이어 게시 9매" · 표 %d행 중 이어 게시 9행(oracle 9) · 앞 두 자리 %s'
                % (d21['rows'], d21['first']),
                d21['head'] == '🔁 이어 게시 9매' and d21['cont'] == 9 and d21['rows'] == row21
                and len(exp21.get('G-2026-W50-01', [])) == 9 and d21['first'] == ['의료원사거리A1', '석림육교C2'], d21)

            # 16) 인쇄 — admin-loc
            pg.emulate_media(media='print')
            pg.evaluate("document.body.classList.add('print-loc')")
            pg.wait_for_timeout(200)
            pl = pg.evaluate("""() => {
                const tr = document.querySelector('#locDetail tr[data-loccont="1"]');
                if (!tr) return null;
                const b = tr.querySelector('.loc-cont-mark');
                const pb = tr.querySelector('.loc-place b');
                return {markColor: b ? getComputedStyle(b).color : '', markBg: b ? getComputedStyle(b).backgroundColor : '',
                    markBorder: b ? getComputedStyle(b).borderColor : '', placeColor: getComputedStyle(pb).color,
                    rowBg: getComputedStyle(tr.querySelector('.loc-place')).backgroundColor,
                    display: b ? getComputedStyle(b).display : ''};
            }""")
            chk('인쇄(@media print · body.print-loc) — 이어 게시 행 배지(#1d4ed8·#e8efff·#93b4f5) · 게시장소 파란 글씨 · 행 배경 #f4f7fd · 숨김 아님',
                pl and pl['markColor'] == 'rgb(29, 78, 216)' and pl['markBg'] == 'rgb(232, 239, 255)' and pl['markBorder'] == 'rgb(147, 180, 245)'
                and pl['placeColor'] == 'rgb(29, 78, 216)' and pl['rowBg'] == 'rgb(244, 247, 253)' and pl['display'] != 'none', pl)
            shot(pg, 'local_admin-loc_r190_print.png')
            pg.emulate_media(media='screen')
            pg.evaluate("document.body.classList.remove('print-loc')")

            chk('admin-loc 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass

    nblock = len(BLOCKED)
    kinds = sorted(set(x.split(' ')[0] for x in BLOCKED))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (nblock, kinds))
    row2 = rest_state()
    if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0]:
        chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0], True)
    else:
        time.sleep(4)
        row3 = rest_state()
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%s → v%s (다른 기기 저장 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], nblock),
            row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r190 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
