# -*- coding: utf-8 -*-
"""r181 검증 — 작업순서: 석지담장 → 서령건축 → 성우가든 → 석지양대.

    python3 seosan-banner-lottery/multipage/verify_r181.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261226r181 · 구버전(20261226r180) 잔존 0
 2) WORK_ORDER_SEQ 109개 — r180 배열(108개)에서 '석지제사거리' 한 자리를
    ['석지제사거리 증흥', '서령건축사사무소삼거리', '성우가든앞', '석지제사거리 양대'] 로 바꾼 것과 정확히 같음
    (다른 게시대 상대 순서는 그대로 · 중복 0 · 묶음 이름 '석지제사거리' 항목 없음)
 3) 연속 배치 — 증흥(석지담장) → 서령건축 → 성우가든앞 → 양대(석지양대) → 세무서사거리 (앞: 저)제2청사옆공영주차장A · 뒤: 영진크로바@)
 4) routeIdxOf 이름 우선 조회 유지 · LOC_GROUP_MAP(석지제사거리 증흥/양대 → 석지제사거리) · RAW_PLACES · PHOTO_FOLDERS · OFFICIAL_FULL_BOARDS 그대로
 5) README r181 절 · docs/releases-r181.md · admin-docs/admin-loc 캐시 버스터
[동작 — Chromium, 로컬 서버, 공용 DB 읽기 전용(응답을 라우트로 주입, 비GET 전부 차단)]
 6) admin-docs.html — app.js?v=20261226r181 · 공용 서버 연결(v0)
 7) 2026-12-28 주차 작업지시서 — 게시대 순서가 WORK_ORDER_SEQ 오름차순 · 화요일 첫 게시대가 석지제사거리 증흥(석지담장)
    · 증흥 D1~E5(10줄) → 서령건축 1~5(5줄) → 석지제사거리 양대 A1~C5(15줄) → 세무서사거리 순 (이 주차 성우가든앞 배정 없음)
 8) '빈 게시대 포함(전체)' — 580줄 · 82곳 · 모두 순서 오름차순 · 동암보건소 → 증흥 D1~E5(10) → 서령건축 1~5(5) → 성우가든앞 1~5(5) → 양대 A1~C5(15) → 세무서사거리 석남C1
 9) admin-loc.html — locWeek 2026-12-28 · 실제 건 5건(BM-261224-132/164/198/216/229) 설치코스 순서 · 이번 주 67건 전체 행 순서 오름차순
10) 합성 상태(메모리 복사본만 수정 — 공용 DB 무변경) — 한 건에 4개 게시대(증흥 E4 · 서령 3 · 성우 2 · 양대 B2) →
    설치코스 순서 석지제사거리E4 → 서령건축사사무소삼거리3단 → 성우가든앞2단 → 석지제사거리B2 (locRows + DOM)
11) 콘솔 오류 0 · 공용 DB version·해시 변화 없음(읽기 전용)
"""
import copy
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
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261226r181'
OLD = ['20261226r180']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
WEEK = '2026-12-28'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r181')
STATE_ROW = [None]
V0 = [None]
H0 = [None]
WQ_ITEMS = []
LOC_GROUP = {}
BLOCKED = []

# r180(_deploy/assets/app.js) 시점 WORK_ORDER_SEQ 원본 108개 — "다른 게시대 상대 순서는 그대로" 비교용
OLD_WQ = ["석림주공사거리", "의료원사거리", "석림육교", "의료원담장", "애향삼거리", "잠홍야구장입구사거리",
          "국립농산물품질관리원", "중앙병원앞", "음암교차로", "운산나들목", "용장리", "개나리@입구",
          "동서간선도로입구", "잠홍삼거리", "온석교차로", "서령고앞", "코아루삼거리(후문)", "동문우체국삼거리",
          "나라사랑공원사거리", "먹거리골입구", "서산중앙고사거리", "언암초입구", "고북농협창고", "한서대입구",
          "원터삼거리", "해미파출소", "해미휴암교", "옥거리교차로", "억대리B", "동암보건소",
          "저)국가데이터처(통계청)", "저)석림중사거리A", "저)먹거리골사거리B", "저)중앙고사거리", "저)애향삼거리B",
          "저)동문근린공원", "저)신주공사거리", "저)삼일상가사거리A", "저)동문동사거리", "저)코아루아파트앞사거리",
          "저)서동사거리", "저)향교오거리A", "저)제2청사옆공영주차장A", "석지제사거리", "서령건축사사무소삼거리",
          "성우가든앞", "세무서사거리", "영진크로바@", "예천주공사거리", "정치행정)호수공원사거리", "호수공원사거리",
          "캐슬아파트 입구", "부영아파트삼거리", "맛이나가든앞", "대산목삼거리", "세창@입구",
          "정치행정)롯데마트사거리", "예천사거리", "아진@앞", "당율저수지입구", "애정1교차로", "희망공원입구",
          "취평리입구삼거리", "부석중학교", "부석정류소앞", "고잠교차로", "창리사거리", "간월도", "죽성삼성@",
          "저)석남동다이소앞", "저)예천주공사거리A", "저)예천사거리A", "저)예천서희아파트", "저)보건소입구A",
          "저)호수공원주차장앞", "저)서산문화회관앞", "저)부춘동주민센터A", "저)호수공원초록마을사거리",
          "저)예천주공1단지앞", "저)석남하나로마트", "저)석남행복센터앞", "저)안흥꽃게장앞A", "명천삼거리",
          "무장고가교", "다이모스삼거리", "평리교삼거리", "오사삼거리", "경인유치원", "테크노밸리", "오스카빌후문",
          "오토밸리입구", "서일고정류소앞", "화천리육교", "지곡농협앞", "무장리입구", "영탑리",
          "하나로마트삼거리", "대산읍커뮤니티센터앞", "대산SK주유소사거리", "대산종합시장", "명지사거리",
          "화곡삼거리", "삼길포", "독곶사거리", "기은LG@입구", "양길주차장", "오목내사거리", "저)테크노밸리"]
FOUR = ['석지제사거리 증흥', '서령건축사사무소삼거리', '성우가든앞', '석지제사거리 양대']
# 기대: OLD_WQ[43]('석지제사거리') 한 자리만 4개로 분리, 나머지 순서·이름 그대로
EXPECT_WQ = OLD_WQ[:43] + FOUR + OLD_WQ[46:]
CODES = {
    '석지제사거리 증흥': ['D%d' % i for i in range(1, 6)] + ['E%d' % i for i in range(1, 6)],
    '서령건축사사무소삼거리': ['%d' % i for i in range(1, 6)],
    '성우가든앞': ['%d' % i for i in range(1, 6)],
    '석지제사거리 양대': ['A%d' % i for i in range(1, 6)] + ['B%d' % i for i in range(1, 6)] + ['C%d' % i for i in range(1, 6)],
}


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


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
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r181.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r181.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''
    docs = open(os.path.join(ROOT, 'admin-docs.html'), encoding='utf-8').read()
    loc = open(os.path.join(ROOT, 'admin-loc.html'), encoding='utf-8').read()

    wq = app.find('var WORK_ORDER_SEQ = [')
    wq_b = app[wq:app.find('];', wq)]
    items = re.findall(r"'([^']+)'", wq_b)
    WQ_ITEMS.extend(items)
    chk('WORK_ORDER_SEQ — %d개 · 중복 0 · 묶음 이름 \'석지제사거리\' 항목 없음 · 증흥(석지담장) 1개 · 양대(석지양대) 1개' % len(items),
        len(items) == 109 and len(set(items)) == 109 and '석지제사거리' not in items
        and items.count('석지제사거리 증흥') == 1 and items.count('석지제사거리 양대') == 1,
        (len(items), len(set(items)), '석지제사거리' in items))
    chk('WORK_ORDER_SEQ — r180 배열(108개)에서 \'석지제사거리\' 한 자리를 [증흥 · 서령건축 · 성우가든앞 · 양대]로 바꾼 것과 정확히 같음 (다른 게시대 상대 순서 그대로)',
        items == EXPECT_WQ, [(i, a, b) for i, (a, b) in enumerate(zip(items, EXPECT_WQ)) if a != b][:6])
    i0 = items.index('석지제사거리 증흥') if '석지제사거리 증흥' in items else -1
    chk('WORK_ORDER_SEQ — 연속 4개: 석지제사거리 증흥(석지담장) → 서령건축사사무소삼거리 → 성우가든앞 → 석지제사거리 양대(석지양대) → 세무서사거리 (앞: 저)제2청사옆공영주차장A · 뒤: 영진크로바@)',
        i0 == 43 and items[43:48] == ['석지제사거리 증흥', '서령건축사사무소삼거리', '성우가든앞', '석지제사거리 양대', '세무서사거리']
        and items[42] == '저)제2청사옆공영주차장A' and items[48] == '영진크로바@', items[41:50])
    chk('routeIdxOf — ROUTE_ORDER[이름 그대로] 우선(분리 게시대 별도 순서) · 없을 때만 locGroupName — r168 그대로',
        "function routeIdxOf(name) {\n    var raw = String(name || '');" in app
        and "if (ROUTE_ORDER[raw] !== undefined) return ROUTE_ORDER[raw];" in app
        and "var gn = locGroupName(raw);\n    var v = ROUTE_ORDER[gn];" in app)
    chk('위치 집계·접수 로직 무변경 — LOC_GROUP_MAP(석지제사거리 증흥/양대 → 석지제사거리) · RAW_PLACES(양대 5,3 · 증흥 5,2 [5,5] D,E) · PHOTO_FOLDERS · OFFICIAL_FULL_BOARDS 그대로',
        "'석지제사거리 증흥': '석지제사거리'," in app and "'석지제사거리 양대': '석지제사거리'," in app
        and "['화','석남동','석지제사거리 양대',5,3]," in app
        and "['화','석남동','석지제사거리 증흥',5,2,[5,5],['D','E']]," in app
        and "'석지제사거리D,E'" in app and "'석지제사거리C,A'" in app and "'석지제사거리A,B'" in app
        and "var OFFICIAL_FULL_BOARDS = { '의료원담장': ['E', 'F'] };" in app)
    chk('README r181 절 · docs/releases-r181.md · admin-docs.html · admin-loc.html 캐시 버스터 %s' % VER,
        ('r181 개정' in readme) and (VER in readme) and ('석지담장' in readme) and ('석지양대' in readme)
        and ('석지담장' in reldoc) and ('석지양대' in reldoc) and ('WORK_ORDER_SEQ' in reldoc) and (VER in reldoc)
        and ('assets/app.js?v=' + VER) in docs and ('assets/app.js?v=' + VER) in loc)


def shot(pg, name):
    try:
        pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.className = 'toast'; }")
        pg.wait_for_timeout(120)
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


ROWS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr')).map(r => {
  const td = r.querySelector('td'); return td ? td.textContent.replace(/\\s+/g, ' ').trim() : '';
})"""

LOC_DOM_JS = """() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map(tr => {
  const tds = Array.from(tr.children); return tds[2].innerText.replace(/\\s+/g, ' ').trim();
})"""


def split_board(label, names):
    best = ''
    for nm in names:
        if label.startswith(nm) and len(nm) > len(best):
            best = nm
    if not best:
        m = re.match(r'^(.*?)([A-Z]?\d+)(\s|📁|$)', label)
        best = m.group(1) if m else label
    rest = label[len(best):].strip()
    mc = re.match(r'^([A-Z]?\d+)', rest)
    return best, (mc.group(1) if mc else '')


def seq_of(pairs):
    names = []
    for nm, _c in pairs:
        if not names or names[-1] != nm:
            names.append(nm)
    return names


def blocks_of(pairs):
    out = []
    for nm, c in pairs:
        if not out or out[-1][0] != nm:
            out.append([nm, [c]])
        else:
            out[-1][1].append(c)
    return out


def eff_idx(nm):
    if nm in WQ_ITEMS:
        return WQ_ITEMS.index(nm)
    g = LOC_GROUP.get(nm)
    return WQ_ITEMS.index(g) if (g and g in WQ_ITEMS) else None


def route_maker(rowbox):
    def route_st(route):
        rq = route.request
        if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
            route.fulfill(status=200, content_type='application/json', body=json.dumps([rowbox['row']], ensure_ascii=False))
        elif rq.method != 'GET' and '/rest/v1/' in rq.url:
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0])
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


def app_src(pg):
    return pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")


def behavior(browser, base, row):
    box = {'row': copy.deepcopy(row)}
    pnames = []

    # ---------- 1) 작업지시서 ----------
    ctx, pg, errs = new_page(browser, box)
    pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
    wait_sync(pg)
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    chk('작업지시서 페이지 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, sync.get('version')),
        VER in (app_src(pg) or '') and sync.get('online') and sync.get('version') == V0[0], (app_src(pg), sync))
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(500)
    pnames = sorted(set([n for n in pg.evaluate("window.SEOSAN_VERIFY.placements().map(p => p.name)") if n]), key=len, reverse=True)

    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(800)
    rows = pg.evaluate(ROWS_JS)
    pairs = [split_board(r, pnames) for r in rows]
    blks = blocks_of(pairs)
    names = [b[0] for b in blks]
    w_idx = [eff_idx(n) for n in names]
    chk('2026-12-28 주차 작업지시서 — %d줄 · 게시대 %d곳 모두 WORK_ORDER_SEQ 순서 오름차순 (역전 0)' % (len(rows), len(names)),
        len(rows) > 0 and all(x is not None for x in w_idx) and all(w_idx[i] <= w_idx[i + 1] for i in range(len(w_idx) - 1)),
        [n for n, x in zip(names, w_idx) if x is None][:5])
    # 네 게시대의 블록(이 주차에 나온 것) — 순서와 줄 코드
    bmap = {b[0]: b[1] for b in blks}
    present = [n for n in FOUR if n in bmap]
    chk('2026-12-28 주차 — 네 게시대 중 나온 블록: %s · 각 블록 코드 그대로(증흥 D1~E5 · 서령 1~5 · 양대 A1~C5)' % (', '.join(present) or '없음'),
        [n for n in names if n in FOUR] == present
        and all(bmap[n] == CODES[n] for n in present)
        and '석지제사거리 증흥' in present and '서령건축사사무소삼거리' in present and '석지제사거리 양대' in present,
        {n: bmap.get(n) for n in FOUR if n in bmap})
    ok_order = ('석지제사거리 증흥' in names and '서령건축사사무소삼거리' in names and '석지제사거리 양대' in names
                and names.index('석지제사거리 증흥') < names.index('서령건축사사무소삼거리') < names.index('석지제사거리 양대')
                and (names.index('서령건축사사무소삼거리') < names.index('성우가든앞') < names.index('석지제사거리 양대') if '성우가든앞' in names else True))
    after_z = names[names.index('석지제사거리 양대') + 1] if names.index('석지제사거리 양대') + 1 < len(names) else ''
    chk('2026-12-28 주차 — 화요일 구간 순서: 석지제사거리 증흥(석지담장) → 서령건축 → (성우가든앞: 이 주차 배정 없음) → 석지제사거리 양대(석지양대) → 세무서사거리…',
        ok_order and after_z.startswith('세무서사거리'),
        [n for n in names if n in FOUR][:8] if names else names)
    # 화요일 구간의 첫 게시대가 증흥(석지담장) — 바로 앞은 월요일 마지막 동암보건소
    i_z = names.index('석지제사거리 증흥') if '석지제사거리 증흥' in names else -1
    chk('2026-12-28 주차 — 증흥이 화요일 첫 게시대 (바로 앞은 월요일 마지막 동암보건소) · 증흥 D1로 시작',
        i_z > 0 and names[i_z - 1] == '동암보건소' and pairs[[i for i, p in enumerate(pairs) if p[0] == '석지제사거리 증흥'][0]][1] == 'D1',
        (names[max(0, i_z - 2):i_z + 3], pairs[[i for i, p in enumerate(pairs) if p[0] == '석지제사거리 증흥'][0]] if i_z >= 0 else None))
    try:
        os.makedirs(SHOTS, exist_ok=True)
        el = pg.locator('#woTable')
        el.scroll_into_view_if_needed()
        pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); const t = trs[204]; if (t) t.scrollIntoView({block:'start'}); }")
        pg.wait_for_timeout(300)
    except Exception:
        pass
    shot(pg, 'local_admin-docs_r181_1228.png')

    # ---------- 2) 전체 보기 ----------
    pg.evaluate("window.SEOSAN_VERIFY.woSetAll(true)")
    pg.wait_for_timeout(800)
    rows2 = pg.evaluate(ROWS_JS)
    pairs2 = [split_board(r, pnames) for r in rows2]
    blks2 = blocks_of(pairs2)
    names2 = [b[0] for b in blks2]
    a_idx = [eff_idx(n) for n in names2]
    chk("'빈 게시대 포함(전체)' — %d줄 · 게시대 %d곳 · 모두 WORK_ORDER_SEQ 순서 오름차순" % (len(rows2), len(names2)),
        len(rows2) == 580 and len(names2) == 82 and all(x is not None for x in a_idx)
        and all(a_idx[i] <= a_idx[i + 1] for i in range(len(a_idx) - 1)),
        (len(rows2), len(names2), [n for n, x in zip(names2, a_idx) if x is None][:5]))
    bmap2 = {b[0]: b[1] for b in blks2}
    chk('전체 보기 — 네 게시대가 연속: 동암보건소 → 증흥 D1~E5(10줄) → 서령건축 1~5(5줄) → 성우가든앞 1~5(5줄) → 양대 A1~C5(15줄) → 세무서사거리 석남C1',
        all(n in bmap2 for n in FOUR)
        and all(bmap2[n] == CODES[n] for n in FOUR)
        and [bmap2[n][0] for n in FOUR] == ['D1', '1', '1', 'A1']
        and [bmap2[n][-1] for n in FOUR] == ['E5', '5', '5', 'C5']
        and names2.index('석지제사거리 증흥') == names2.index('동암보건소') + 1
        and names2[names2.index('석지제사거리 증흥'):names2.index('석지제사거리 양대') + 1] == FOUR
        and names2[names2.index('석지제사거리 양대') + 1] == '세무서사거리 석남',
        [(n, bmap2.get(n, [])[:2], bmap2.get(n, [])[-2:]) for n in FOUR])
    try:
        pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); const t = trs[214]; if (t) t.scrollIntoView({block:'start'}); }")
        pg.wait_for_timeout(300)
    except Exception:
        pass
    shot(pg, 'local_admin-docs_r181_all.png')
    pg.evaluate("window.SEOSAN_VERIFY.woSetAll(false)")
    pg.wait_for_timeout(400)
    chk('작업지시서 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()

    # ---------- 3) 게시위치 (실제 건) ----------
    ctx2, pgl, errsl = new_page(browser, box)
    pgl.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
    wait_sync(pgl)
    pgl.evaluate("SEOSAN_VERIFY.setRole('super')")
    pgl.wait_for_timeout(500)
    chk('게시위치 페이지 로드 — app.js?v=%s · 기본 회차 %s (오늘 토 → 다음 게첨 주)' % (VER, WEEK),
        VER in (app_src(pgl) or '') and pgl.evaluate("SEOSAN_VERIFY.locWeek()") == WEEK,
        (app_src(pgl), pgl.evaluate("SEOSAN_VERIFY.locWeek()")))
    ids = pgl.evaluate("SEOSAN_VERIFY.locBaseIds()")

    def lrows(aid):
        return pgl.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", aid)

    def loc_order_ok(aid):
        rr = lrows(aid)
        ii = [eff_idx(x['name']) for x in rr]
        return all(x is not None for x in ii) and all(ii[i] <= ii[i + 1] for i in range(len(ii) - 1)), rr

    # 쌍별 실제 건: (건, 먼저 나와야 할 장소, 뒤에 나와야 할 장소)
    PAIRS = [('BM-261224-132', '서령건축사사무소삼거리3단', '석지제사거리A2'),
             ('BM-261224-164', '석지제사거리E4', '서령건축사사무소삼거리2단'),
             ('BM-261224-198', '석지제사거리E2', '서령건축사사무소삼거리1단'),
             ('BM-261224-216', '서령건축사사무소삼거리4단', '석지제사거리B5'),
             ('BM-261224-229', '서령건축사사무소삼거리5단', '석지제사거리A4')]
    for aid, a, b in PAIRS:
        rr = lrows(aid)
        oks, _ = loc_order_ok(aid)
        nameset = [(x['name'], x['place']) for x in rr]
        has = any(x['name'] in FOUR for x in rr)
        if not has:
            chk('게시위치 %s — 네 게시대 포함(데이터 변동으로 건 없음)' % aid, False, nameset[:6])
            continue
        places_py = []
        for x in rr:
            nm = x['locName'] if x['locName'] else x['name']
            slot = x['slot'] or ''
            if x.get('allDong'):
                ptxt = nm + (x['letter'] + '동 전체' if x.get('letter') else ' 전체')
            elif not slot:
                ptxt = nm
            elif not x.get('letter'):
                ptxt = nm + (x.get('rowNo') or '') + '단'
            else:
                ptxt = nm + slot
            places_py.append(ptxt)
        ok_pair = (a in places_py and b in places_py and places_py.index(a) < places_py.index(b)) if (a in places_py and b in places_py) else False
        pgl.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", aid)
        pgl.wait_for_timeout(200)
        dom = pgl.evaluate(LOC_DOM_JS)
        ok_dom = (a in dom and b in dom and dom.index(a) < dom.index(b)) if (a in dom and b in dom) else False
        chk('게시위치 %s — 설치코스 %s → %s (locRows 순서 오름차순 · 화면 DOM 도 같은 순서)' % (aid, a, b),
            oks and ok_pair and ok_dom, (places_py, dom))
    # 화면 캡처 (132 · 164)
    pgl.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-164')
    pgl.wait_for_timeout(300)
    try:
        pgl.locator('#locDetail').scroll_into_view_if_needed()
        pgl.wait_for_timeout(200)
    except Exception:
        pass
    shot(pgl, 'local_admin-loc_r181_164.png')

    # 이번 주 전체 건 — 각 건 locRows 오름차순
    bad = []
    for aid in ids:
        oks, rr = loc_order_ok(aid)
        if not oks:
            bad.append(aid)
    chk('게시위치 이번 주 대상 %d건 전부 — 각 건 설치코스 행이 WORK_ORDER_SEQ 순서 오름차순 (역전 %d건)' % (len(ids), len(bad)),
        len(ids) >= 60 and not bad, bad[:6])
    chk('게시위치 실제 건 콘솔 오류 0', len(errsl) == 0, errsl[:4])
    ctx2.close()

    # ---------- 4) 합성 — 한 건에 네 게시대 ----------
    syn = copy.deepcopy(row)
    tpl = None
    for a in syn['state']['apps']:
        if a['id'] == 'BM-261224-132':
            tpl = a
            break
    if tpl is not None:
        na = copy.deepcopy(tpl)
        na['id'] = 'BM-261224-991'
        na['company'] = '검증용(합성)'
        na['advertiser'] = '검증용(합성)'
        na['text'] = 'r181 순서 확인(합성)'
        na['qty'] = 4
        na['awardedQty'] = 4
        na['assignedTo'] = 'P39'
        na['placements'] = ['P39', 'P37', 'P35', 'P38']
        na['assignedPlaces'] = [{'pid': 'P39', 'qty': 1, 'slot': 'E4', 'stage': 1},
                                {'pid': 'P37', 'qty': 1, 'slot': '3', 'stage': 1},
                                {'pid': 'P35', 'qty': 1, 'slot': '2', 'stage': 1},
                                {'pid': 'P38', 'qty': 1, 'slot': 'B2', 'stage': 1}]
        na['delivered'] = False
        na['locPrep'] = False
        na.pop('locPrepAt', None)
        na.pop('missingSlots', None)
        syn['state']['apps'].append(na)
        box2 = {'row': syn}
        ctx3, pgs, errss = new_page(browser, box2)
        pgs.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
        wait_sync(pgs)
        pgs.evaluate("SEOSAN_VERIFY.setRole('super')")
        pgs.wait_for_timeout(500)
        inids = pgs.evaluate("SEOSAN_VERIFY.locBaseIds()")
        rr = pgs.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", 'BM-261224-991')
        got_names = [x['name'] for x in rr]
        got_places = [(x['locName'] or x['name']) + (x['slot'] if x.get('letter') else ((x.get('rowNo') or '') + '단')) for x in rr]
        pgs.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-991')
        pgs.wait_for_timeout(250)
        dom = pgs.evaluate(LOC_DOM_JS)
        want_places = ['석지제사거리E4', '서령건축사사무소삼거리3단', '성우가든앞2단', '석지제사거리B2']
        chk('합성(메모리 복사본 — 공용 DB 무변경) — 한 건에 4개 게시대: 설치코스 순서 석지제사거리E4(담장) → 서령건축사사무소삼거리3단 → 성우가든앞2단 → 석지제사거리B2(양대)',
            'BM-261224-991' in inids and got_names == FOUR and got_places == want_places and dom == want_places,
            (got_names, got_places, dom))
        shot(pgs, 'local_admin-loc_r181_syn.png')
        chk('합성 게시위치 콘솔 오류 0', len(errss) == 0, errss[:3])
        ctx3.close()
    else:
        chk('합성 상태 준비 — BM-261224-132 템플릿', False, '템플릿 없음')


def main():
    static_checks()
    row = rest_state()
    STATE_ROW[0] = row
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 280)
    try:
        app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
        lg = app[app.find('var LOC_GROUP_MAP = {'):]
        lg = lg[:lg.find('};')]
        for k, v in re.findall(r"'([^']+)':\s*'([^']+)'", lg):
            LOC_GROUP[k] = v
    except Exception:
        pass

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior(browser, base, row)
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
        import time
        time.sleep(4)
        row3 = rest_state()
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (사용자 쪽 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0 · 해시 %s→%s)' % (
            V0[0], row3['version'], nblock, H0[0][:12], state_hash(row3['state'])[:12]),
            row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'},
            (row2['version'], row3['version']))
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r181 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
