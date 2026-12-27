# -*- coding: utf-8 -*-
"""r183 검증 — 작업지시서·게시위치 게시동 순서(테크노밸리 C→A→B · 오사삼거리 A→B→C) ·
본문 큰 분할표 제거 + 플로팅 바 상시 노출 · 2주 연속(이어 게시) 파란 글씨 · 일부 미입고 빨간 글씨.

    python3 seosan-banner-lottery/multipage/verify_r183.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261227r183 · 구버전(20261226r182) 잔존 0
 2) app.js — r183 WO_DONG_ORDER(테크노밸리 C→A→B · 오사삼거리 A→B→C) · woDongOrderOf/woDongRank/woBoardRankOf ·
    woMissingAt · renderWorkOrder 정렬에 woBoardRankOf·woDongRank · locRowsOf 에 woDongRank ·
    woInstallSumHTML 분할표 제거(#woSplit·.wo-split-bar·.wo-sum-help 없음) · woFloatSync 상시 표시·--wof-space
 3) style.css r183 규칙(#1d4ed8 · #dc2626 · .wo-miss-tag · --wof-space · @media print #woSplitFloat 숨김) · admin-docs.html 안내 문구
 4) 회귀 — WORK_ORDER_SEQ 109개(r181: 석지담장 → 서령건축 → 성우가든 → 석지양대) 그대로 · PHOTO_FOLDERS 사진 폴더 순서 그대로
    (오사삼거리B,C · 오사삼거리A · 테크노밸리C,A · 테크노밸리B) · DONG_PRIORITY 그대로
 5) README r183 절 · docs/releases-r183.md
[동작 — Chromium, 로컬 서버, 공용 DB 읽기 전용(응답을 라우트로 주입, 비GET 전부 차단)]
 6) 2026-12-28 작업지시서 — 테크노밸리: 주거지역 C1~C5 → 주거지역 A1~A5 → 상업지역 B1~B5 / 오사삼거리: A1~A5 → B1~B5 → C1~C5
    · '빈 게시대 포함(전체)' 580줄 · 82곳 — 같은 순서 · 게시대 블록 순서 WORK_ORDER_SEQ 오름차순(회귀 0)
 7) r182 회귀 — 철거 417(월168·화156·수93) · 이어 게시 9매 · 설치 424(월177·화156·수91) · 표 453줄 · 옛 현수막 0줄
 8) 본문 큰 분할표 제거 — #woSplit · .wo-split-bar · .wo-sum-help · #woSplitTbl 없음 · #woSumLine 요약 한 줄 유지
 9) 플로팅 #woSplitFloat — scroll 0 에서부터 항상 표시(머리말 아래 +6px · fixed · 폭 1180) · 스크롤 후에도 표시
    · --wof-space = 바 높이 + 14 · main padding-top = 26 + --wof-space (맨 위에서 제목을 가리지 않음)
10) 등분 선택 칩(해제·5등분·4등분·3등분)은 플로팅 바에서 — 5등분 15행 / 4등분 12행 / 3등분 9행 경계 · 누적 일치 · localStorage 유지
    · 켜진 칩 다시 누르면 해제 · 새로고침 유지
11) 인쇄(@media print + body.print-wo) — 플로팅 숨김 · 묶음 경계 표시 유지 · 파란/빨간 글씨 색 유지 · main padding-top 26px
12) 강조 색 — 2주 연속(이어 게시) 9행 파란 글씨 rgb(29,78,216) · 일부 미입고 BM-261224-197(P03:2) 빨간 글씨 rgb(220,38,38) + ⚠️ 미입고 태그
13) 합성(메모리 복사본만 수정 — 공용 DB 무변경) — ① 공문 이어 게시(🔁 이어 게시 + 게시 칸 (공문)) 줄 파란 글씨
    · ② 게시위치(admin-loc) 합성 — 오사삼거리 A1→B1→C1 → 테크노밸리 C1→A1→B1 (locRows + 화면 DOM)
14) 게시위치 이번 주 67건 — 행 순서 WORK_ORDER_SEQ 오름차순 회귀 없음
15) 콘솔 오류 0 · 공용 DB version·해시 변화 없음(읽기 전용)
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
VER = '20261227r183'
OLD = ['20261226r182']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
WEEK = '2026-12-28'
WEEK_PREV = '2026-12-21'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r183')
V0 = [None]
H0 = [None]
BLOCKED = []

WQ_EXPECT = ['석림주공사거리', '의료원사거리', '석림육교', '의료원담장', '애향삼거리', '잠홍야구장입구사거리', '국립농산물품질관리원',
             '중앙병원앞', '음암교차로', '운산나들목', '용장리', '개나리@입구', '동서간선도로입구', '잠홍삼거리', '온석교차로', '서령고앞',
             '코아루삼거리(후문)', '동문우체국삼거리', '나라사랑공원사거리', '먹거리골입구', '서산중앙고사거리', '언암초입구', '고북농협창고',
             '한서대입구', '원터삼거리', '해미파출소', '해미휴암교', '옥거리교차로', '억대리B', '동암보건소', '저)국가데이터처(통계청)',
             '저)석림중사거리A', '저)먹거리골사거리B', '저)중앙고사거리', '저)애향삼거리B', '저)동문근린공원', '저)신주공사거리',
             '저)삼일상가사거리A', '저)동문동사거리', '저)코아루아파트앞사거리', '저)서동사거리', '저)향교오거리A', '저)제2청사옆공영주차장A',
             '석지제사거리 증흥', '서령건축사사무소삼거리', '성우가든앞', '석지제사거리 양대', '세무서사거리', '영진크로바@', '예천주공사거리',
             '정치행정)호수공원사거리', '호수공원사거리', '캐슬아파트 입구', '부영아파트삼거리', '맛이나가든앞', '대산목삼거리', '세창@입구',
             '정치행정)롯데마트사거리', '예천사거리', '아진@앞', '당율저수지입구', '애정1교차로', '희망공원입구', '취평리입구삼거리', '부석중학교',
             '부석정류소앞', '고잠교차로', '창리사거리', '간월도', '죽성삼성@', '저)석남동다이소앞', '저)예천주공사거리A', '저)예천사거리A',
             '저)예천서희아파트', '저)보건소입구A', '저)호수공원주차장앞', '저)서산문화회관앞', '저)부춘동주민센터A',
             '저)호수공원초록마을사거리', '저)예천주공1단지앞', '저)석남하나로마트', '저)석남행복센터앞', '저)안흥꽃게장앞A', '명천삼거리',
             '무장고가교', '다이모스삼거리', '평리교삼거리', '오사삼거리', '경인유치원', '테크노밸리', '오스카빌후문', '오토밸리입구',
             '서일고정류소앞', '화천리육교', '지곡농협앞', '무장리입구', '영탑리', '하나로마트삼거리', '대산읍커뮤니티센터앞',
             '대산SK주유소사거리', '대산종합시장', '명지사거리', '화곡삼거리', '삼길포', '독곶사거리', '기은LG@입구', '양길주차장',
             '오목내사거리', '저)테크노밸리']

TECHNO_ORDER = ['테크노밸리 주거지역C%d' % i for i in range(1, 6)] + ['테크노밸리 주거지역A%d' % i for i in range(1, 6)] + \
               ['테크노밸리 상업지역B%d' % i for i in range(1, 6)]
OSA_ORDER = ['오사삼거리A%d' % i for i in range(1, 6)] + ['오사삼거리B%d' % i for i in range(1, 6)] + \
            ['오사삼거리C%d' % i for i in range(1, 6)]
CASTLE_ORDER = ['캐슬아파트 입구A%d' % i for i in range(1, 6)] + ['캐슬아파트 입구B%d' % i for i in range(1, 6)]
TAX_ORDER = ['세무서사거리 석남C%d' % i for i in range(1, 6)] + ['세무서사거리 석남D%d' % i for i in range(1, 6)] + \
            ['세무서사거리 수석B%d' % i for i in range(1, 6)] + ['세무서사거리 수석A%d' % i for i in range(1, 6)]
YANGDAE_ORDER = ['석지제사거리 양대C%d' % i for i in range(1, 6)] + ['석지제사거리 양대A%d' % i for i in range(1, 6)] + \
                ['석지제사거리 양대B%d' % i for i in range(1, 6)]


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
    hd = open(os.path.join(ROOT, 'admin-docs.html'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r183.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r183.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk('app.js — r183 게시동 순서표 WO_DONG_ORDER: 테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B · woDongOrderOf / woDongRank / woBoardRankOf',
        "var WO_DONG_ORDER = {" in app and "'테크노밸리': ['C', 'A', 'B']" in app and "'오사삼거리': ['A', 'B', 'C']" in app
        and "'캐슬아파트 입구': ['A', 'B']" in app and "'세무서사거리': ['C', 'D', 'B', 'A']" in app
        and "'석지제사거리 양대': ['C', 'A', 'B']" in app
        and 'function woDongOrderOf(name)' in app and 'function woDongRank(name, letter)' in app and 'function woBoardRankOf(p)' in app)
    chk('app.js — renderWorkOrder 정렬에 woBoardRankOf(게시대 순서) · woDongRank(게시동 순서) 적용 · locRowsOf 에 woDongRank 적용',
        'var wx = woBoardRankOf(x), wy = woBoardRankOf(y);' in app
        and 'var dx = woDongRank(p.name, lx), dy = woDongRank(p.name, ly);' in app
        and 'var dx = woDongRank(x.name, x.letter), dy = woDongRank(y.name, y.letter);' in app)
    chk('app.js — woMissingAt (a.missingSlots 자리 판정) · 게시 할 현수막 칸 wo-miss-cell · ⚠️ 미입고 태그 · data-wo-miss',
        'function woMissingAt(a, pid, code)' in app and 'wo-miss-cell' in app and '⚠️ 미입고</span>' in app
        and "r.miss ? ' data-wo-miss=\"1\"' : ''" in app)
    # 분할표 본문 블록 제거 — woInstallSumHTML 안에 #woSplit / wo-split-bar / wo-sum-help 가 없어야 한다
    i0 = app.find('function woInstallSumHTML(d)')
    i1 = app.find('function renderWorkOrder()', i0)
    body = app[i0:i1]
    chk('app.js — 6등분(6묶음) 추가: WO_SPLIT_N [6,5,4,3] · woSplitSelNorm 에 \'6\' · 칩 [해제][6등분][5등분][4등분][3등분] · 안내 문구',
        'var WO_SPLIT_N = [6, 5, 4, 3];' in app and "v === '6' || v === '5' || v === '4' || v === '3'" in app
        and "[['', '해제'], ['6', '6등분'], ['5', '5등분'], ['4', '4등분'], ['3', '3등분']]" in app
        and '6등분 · 5등분 · 4등분 · 3등분' in app and '6등분 · 5등분 · 4등분 · 3등분' in hd)
    chk('app.js — 작업지시서 사진 폴더 표시 삭제(📁 photoFolderName 출력 제거 · wo-folder 없음) — 게첨사진 화면의 photoFolderName 은 그대로',
        'wo-folder' not in app and 'function photoFolderName(ph)' in app)
    chk('app.js — woInstallSumHTML 이 설치 요약 한 줄(#woSumLine)만 — #woSplit · .wo-split-bar · .wo-sum-help · data-wosplit 없음',
        'id="woSum"' in body and 'id="woSumLine"' in body and 'wo-split-bar' not in body and 'wo-sum-help' not in body
        and 'id="woSplit"' not in body and 'data-wosplit' not in body)
    j0 = app.find('function renderWoFloat(d)')
    j1 = app.find('function printWorkOrder()', j0)
    fbody = app[j0:j1]
    chk('app.js — woFloatSync 상시 표시(스크롤 조건 삭제) · --wof-space 반영 · 인쇄(print-wo)에서만 숨김',
        "var show = ui.woSplit !== false && !!document.body && !document.body.classList.contains('print-wo');" in fbody
        and "--wof-space" in fbody and "$('#woSplit')" not in fbody and 'window.pageYOffset' not in fbody)
    chk('style.css — r183 규칙(파란글씨 #1d4ed8 · 빨간글씨 #dc2626 · .wo-miss-tag · --wof-space · 인쇄 #woSplitFloat 숨김)',
        '#1d4ed8' in css and '#dc2626' in css and '.wo-miss-tag' in css and '--wof-space' in css
        and 'tr.wo-row-cont>td{color:#1d4ed8' in css.replace(' ', '')
        and 'td.wo-miss-cell' in css and 'body[data-page="admin-docs"] .main{padding-top:calc(26px + var(--wof-space,0px))}' in css)
    chk('admin-docs.html — r183 안내 문구(항상 떠 있는 플로팅 바 · 파란 글씨 · 빨간 글씨) · app.js?v=%s' % VER,
        '항상 떠 있는 플로팅 바' in hd and '파란 글씨' in hd and '빨간 글씨' in hd and ('assets/app.js?v=' + VER) in hd)

    a = app.find('var WORK_ORDER_SEQ = [')
    b = app.find('];', a)
    wq = re.findall(r"'([^']+)'", app[a:b])
    chk('회귀 — WORK_ORDER_SEQ 109개 r181 그대로 (석지담장=석지제사거리 증흥 → 서령건축 → 성우가든앞 → 석지양대=석지제사거리 양대) · 중복 0',
        len(wq) == 109 and wq == WQ_EXPECT and len(set(wq)) == 109, (len(wq), [x for i, x in enumerate(wq) if i >= len(WQ_EXPECT) or x != WQ_EXPECT[i]][:5]))
    chk('회귀 — 사진 폴더 순서 PHOTO_FOLDERS 그대로 (오사삼거리B,C · 오사삼거리A · 테크노밸리C,A · 테크노밸리B) — 사진 업로드 폴더 순서는 건드리지 않음',
        all(x in app for x in ["'테크노밸리C,A','테크노밸리B'", "'오사삼거리B,C','오사삼거리A'"]))
    chk('회귀 — 접수·배정 게시동 우선순위 DONG_PRIORITY 그대로 (오토밸리입구 B→A · 테크노밸리 주거지역 C→A)',
        "var DONG_PRIORITY = { '오토밸리입구': ['B', 'A'], '테크노밸리 주거지역': ['C', 'A'] };" in app)
    chk('README r183 절 · docs/releases-r183.md 존재',
        'r183' in readme and '20261227r183' in readme and len(reldoc) > 500 and 'r183' in reldoc, (os.path.exists(rel), len(reldoc)))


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


ROWS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr')).map(r => {
  const td = r.querySelector('td');
  return { txt: td ? td.textContent.replace(/\\s+/g, ' ').trim() : '', cls: r.className, day: r.dataset.woDay || '',
    assoc: r.dataset.woAssoc === '1', cont: r.dataset.cont === '1', miss: r.dataset.woMiss === '1',
    bundle: r.classList.contains('wo-bundle-mark') };
})"""

MARKS_JS = """() => {
  const trs = Array.from(document.querySelectorAll('#woTable tbody tr'));
  let cum = {'월':0,'화':0,'수':0}, bad = [], marks = [], nEnd = 0, nAssoc = 0;
  for (let i = 0; i < trs.length; i++) {
    const tr = trs[i];
    if (tr.classList.contains('wo-bundle-mark')) {
      const day = tr.dataset.bundleDay, t = +tr.dataset.bundleTarget;
      marks.push({day: day, n: +tr.dataset.bundleN, k: +tr.dataset.bundleK, t: t, v: tr.dataset.bundleVal, cum: +tr.dataset.bundleCum,
        prevCum: cum[day], txt: tr.innerText.replace(/\\s+/g, ' ').trim(),
        prevEnd: !!(trs[i-1] && trs[i-1].dataset && trs[i-1].dataset.bundleEnd === '1')});
      if (cum[day] !== t) bad.push([day, tr.dataset.bundleK, t, cum[day]]);
      continue;
    }
    if (tr.dataset.woAssoc === '1') { cum[tr.dataset.woDay] += 1; nAssoc += 1; }
    if (tr.dataset.bundleEnd === '1') nEnd += 1;
  }
  return {marks: marks, bad: bad, cum: cum, nEnd: nEnd, nAssoc: nAssoc, rows: trs.length};
}"""

FLOAT_JS = """() => {
  const b = document.querySelector('#woSplitFloat'); if (!b) return null;
  const r = b.getBoundingClientRect(), hd = document.querySelector('.site-header').getBoundingClientRect();
  return {shown: window.SEOSAN_VERIFY.woFloatShown(), hidden: b.hidden, top: Math.round(r.top), bottom: Math.round(r.bottom),
    hdrBottom: Math.round(hd.bottom), w: Math.round(r.width), h: Math.round(r.height), pos: getComputedStyle(b).position,
    rows: b.querySelectorAll('tbody tr').length, sel: b.querySelectorAll('tr.ws-sel').length,
    chips: Array.from(b.querySelectorAll('[data-wosplitn]')).map(x => x.textContent + '|' + x.getAttribute('data-wosplitn') + '|' + x.getAttribute('aria-pressed')),
    txt: b.innerText.replace(/\\s+/g, ' ').trim().slice(0, 160)};
}"""


def block_codes(rows, prefix_list):
    """연속된 게시대 블록에서 코드 순서를 뽑는다 — 예: ['테크노밸리 주거지역C1', ...]"""
    out = []
    for r in rows:
        t = r['txt']
        hit = None
        for nm in prefix_list:
            if t.startswith(nm):
                hit = nm
                break
        if hit:
            rest = t[len(hit):]
            mc = re.match(r'^([A-Z]?\d+)', rest)
            out.append(hit + (mc.group(1) if mc else ''))
    return out


def behavior(browser, base, row):
    box = {'row': copy.deepcopy(row)}
    ctx, pg, errs = new_page(browser, box)
    pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
    wait_sync(pg)
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    chk('작업지시서 페이지 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, sync.get('version')),
        VER in (app_src(pg) or '') and sync.get('online') and sync.get('version') == V0[0], (app_src(pg), sync))
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(500)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(700)

    # ---------- 1) 게시동 순서 — 테크노밸리 C→A→B · 오사삼거리 A→B→C ----------
    rows = pg.evaluate(ROWS_JS)
    data_rows = [r for r in rows if not r['bundle']]
    tech = block_codes(data_rows, ['테크노밸리 주거지역', '테크노밸리 상업지역'])
    osa = block_codes(data_rows, ['오사삼거리'])
    chk('2026-12-28 작업지시서 — 테크노밸리 15줄: 주거지역 C1~C5 → 주거지역 A1~A5 → 상업지역 B1~B5 (C → A → B)',
        tech == TECHNO_ORDER, tech)
    chk('2026-12-28 작업지시서 — 오사삼거리 15줄: A1~A5 → B1~B5 → C1~C5 (A → B → C)',
        osa == OSA_ORDER, osa)
    castle = block_codes(data_rows, ['캐슬아파트 입구'])
    chk('2026-12-28 작업지시서 — 캐슬아파트 입구 10줄: A1~A5 → B1~B5 (A → B)',
        castle == CASTLE_ORDER, castle)
    i_c = next(i for i, r in enumerate(data_rows) if r['txt'].startswith('캐슬아파트 입구A1'))
    chk('캐슬아파트 입구 — 앞은 호수공원사거리, 뒤는 부영아파트삼거리 (동선 자리 그대로)',
        data_rows[i_c - 1]['txt'].startswith('호수공원사거리') and data_rows[i_c + 10]['txt'].startswith('부영아파트삼거리'),
        (data_rows[i_c - 1]['txt'][:20], data_rows[i_c + 10]['txt'][:20]))
    tax = block_codes(data_rows, ['세무서사거리 석남', '세무서사거리 수석'])
    chk('2026-12-28 작업지시서 — 세무서사거리 20줄: 석남 C1~C5 → 석남 D1~D5 → 수석 B1~B5 → 수석 A1~A5 (C → D → B → A)',
        tax == TAX_ORDER, tax)
    yang = block_codes(data_rows, ['석지제사거리 양대'])
    chk('2026-12-28 작업지시서 — 석지제사거리 양대 15줄: C1~C5 → A1~A5 → B1~B5 (C → A → B)',
        yang == YANGDAE_ORDER, yang)
    i_x = next(i for i, r in enumerate(data_rows) if r['txt'].startswith('세무서사거리 석남C1'))
    chk('세무서사거리 — 앞은 석지제사거리 양대B5(양대 마지막 줄·C→A→B), 뒤는 영진크로바@ (동선 자리 그대로)',
        data_rows[i_x - 1]['txt'].startswith('석지제사거리 양대B5') and data_rows[i_x + 20]['txt'].startswith('영진크로바@'),
        (data_rows[i_x - 1]['txt'][:20], data_rows[i_x + 20]['txt'][:20]))
    i_t = next(i for i, r in enumerate(data_rows) if r['txt'].startswith('테크노밸리 주거지역C1'))
    chk('테크노밸리 — 주거지역(C·A) 다음 상업지역(B) 연속 · 앞은 경인유치원5, 뒤는 오스카빌후문B1 (동선 자리 그대로)',
        data_rows[i_t - 1]['txt'].startswith('경인유치원5') and data_rows[i_t + 14]['txt'].startswith('테크노밸리 상업지역B5')
        and data_rows[i_t + 15]['txt'].startswith('오스카빌후문B1'),
        (data_rows[i_t - 1]['txt'][:20], data_rows[i_t + 14]['txt'][:26], data_rows[i_t + 15]['txt'][:20]))
    i_o = next(i for i, r in enumerate(data_rows) if r['txt'].startswith('오사삼거리A1'))
    chk('오사삼거리 — 앞은 평리교삼거리, 뒤는 경인유치원1 (동선 자리 그대로)',
        data_rows[i_o - 1]['txt'].startswith('평리교삼거리') and data_rows[i_o + 15]['txt'].startswith('경인유치원1'),
        (data_rows[i_o - 1]['txt'][:20], data_rows[i_o + 15]['txt'][:20]))
    # 사진 폴더 표시 삭제 — 표 어디에도 📁·_오사삼거리·wo-folder 가 없다
    chk('작업지시서 본문 — 사진 폴더 표시(📁 폴더명 · .wo-folder) 삭제됨 (0행) · 사진 폴더 순서 PHOTO_FOLDERS 는 그대로',
        all('📁' not in r['txt'] for r in rows) and pg.evaluate("document.querySelectorAll('#woTable .wo-folder').length") == 0
        and not any('_오사삼거리' in r['txt'] or '_테크노밸리' in r['txt'] for r in rows),
        [r['txt'] for r in rows if '📁' in r['txt']][:3])

    # 전체 보기
    pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
    pg.wait_for_timeout(800)
    rows_all = pg.evaluate(ROWS_JS)
    data_all = [r for r in rows_all if not r['bundle']]
    pnames = sorted(set(pg.evaluate("window.SEOSAN_VERIFY.placements().map(p => p.name)")), key=len, reverse=True)
    blocks = []
    for r in data_all:
        t = r['txt'].strip()
        nm = next((x for x in pnames if t.startswith(x)), t)
        if not blocks or blocks[-1][0] != nm:
            blocks.append([nm, 1])
        else:
            blocks[-1][1] += 1
    tech_all = block_codes(data_all, ['테크노밸리 주거지역', '테크노밸리 상업지역'])
    osa_all = block_codes(data_all, ['오사삼거리'])
    castle_all = block_codes(data_all, ['캐슬아파트 입구'])
    tax_all = block_codes(data_all, ['세무서사거리 석남', '세무서사거리 수석'])
    yang_all = block_codes(data_all, ['석지제사거리 양대'])
    names_all = [b[0] for b in blocks]
    wq_idx = {n: i for i, n in enumerate(WQ_EXPECT)}
    GRP = {'테크노밸리 주거지역': '테크노밸리', '테크노밸리 상업지역': '테크노밸리',
           '세무서사거리 석남': '세무서사거리', '세무서사거리 수석': '세무서사거리'}
    def eff(nm):
        if nm in wq_idx:
            return wq_idx[nm]
        return wq_idx.get(GRP.get(nm, ''))
    eidx = [eff(n) for n in names_all]
    chk("'빈 게시대 포함(전체)' — %d줄 · 게시대 %d곳 · 테크노밸리 15줄 C→A→B · 오사삼거리 15줄 A→B→C · 캐슬아파트 입구 10줄 A→B · 세무서사거리 20줄 C→D→B→A · 석지제사거리 양대 15줄 C→A→B" % (len(data_all), len(names_all)),
        len(data_all) == 580 and len(names_all) == 82 and tech_all == TECHNO_ORDER and osa_all == OSA_ORDER and castle_all == CASTLE_ORDER and tax_all == TAX_ORDER and yang_all == YANGDAE_ORDER,
        (len(data_all), len(names_all), tech_all[:3], osa_all[:3], castle_all[:3], tax_all[:4], yang_all[:4]))
    chk("전체 보기 — 게시대 블록 순서 WORK_ORDER_SEQ 오름차순 (역전 0 · 테크노밸리 주거지역 → 테크노밸리 상업지역 → 오스카빌후문)",
        all(x is not None for x in eidx) and all(eidx[i] <= eidx[i + 1] for i in range(len(eidx) - 1))
        and names_all.index('테크노밸리 주거지역') + 1 == names_all.index('테크노밸리 상업지역')
        and names_all[names_all.index('테크노밸리 상업지역') + 1] == '오스카빌후문'
        and names_all[names_all.index('평리교삼거리') + 1] == '오사삼거리'
        and names_all[names_all.index('오사삼거리') + 1] == '경인유치원'
        and names_all[names_all.index('호수공원사거리') + 1] == '캐슬아파트 입구'
        and names_all[names_all.index('캐슬아파트 입구') + 1] == '부영아파트삼거리'
        and names_all[names_all.index('세무서사거리 석남') + 1] == '세무서사거리 수석'
        and names_all[names_all.index('세무서사거리 수석') + 1] == '영진크로바@',
        [n for n, x in zip(names_all, eidx) if x is None][:5])
    shot(pg, 'local_admin-docs_r183_all.png')
    pg.evaluate("SEOSAN_VERIFY.woSetAll(false)")
    pg.wait_for_timeout(500)

    # ---------- 2) r182 회귀 — 철거 417 · 이어 게시 9 · 설치 424 · 453줄 ----------
    o = pg.evaluate("""() => {
      const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
      const sm = SEOSAN_VERIFY.woSummary(); const lines = document.querySelector('#woLines').innerText;
      const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)'));
      const cont = rows.filter(tr => tr.dataset.cont === '1').map(tr => Array.from(tr.children).map(td => td.innerText.replace(/\\s+/g, ' ').trim()));
      const stale = rows.filter(tr => /총무훈련|자살예방민간단체|명절인사현수막지원|디에보/.test(tr.children[1] ? tr.children[1].innerText : '')).length;
      return {rc: rc, pc: pc, sm: sm, lines: lines, nrows: rows.length, cont: cont, continuing: d.continuing, stale: stale};
    }""")
    chk('r182 회귀 — 2026-12-28 철거(회수) 417매 (월 168 · 화 156 · 수 93) · 🔁 이어 게시 9매 제외 (전주 게시 426매 중)',
        o['rc']['total'] == 417 and o['rc']['byDay'] == {'월': 168, '화': 156, '수': 93} and o['continuing'] == 9
        and ('총 417매' in o['lines'] and '월 168매, 화 156매, 수 93매' in o['lines'] and '이어 게시 9매' in o['lines']),
        (o['rc'], o['continuing']))
    chk('r182 회귀 — 설치(게시) 424매 (월 177 · 화 156 · 수 91) · 협회 424 / 직접 0 · 표 453줄 · 이어 게시 9행 · 옛 현수막 0줄',
        o['pc']['total'] == 424 and o['pc']['byDay'] == {'월': 177, '화': 156, '수': 91}
        and o['sm']['total'] == 424 and o['sm']['assoc']['total'] == 424 and o['sm']['direct']['total'] == 0
        and o['nrows'] == 453 and len(o['cont']) == 9 and o['stale'] == 0
        and sum(1 for x in o['cont'] if '🔁 이어 게시' in x[1]) == 9
        and sum(1 for x in o['cont'] if '광고랜드' in x[2]) == 7 and sum(1 for x in o['cont'] if '이십일세기' in x[2]) == 2,
        (o['pc'], o['sm'], o['nrows'], len(o['cont']), o['stale']))
    # 12-21 주차 회귀
    pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-21')")
    pg.wait_for_timeout(600)
    prev = pg.evaluate("""() => { const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
      return {rc: rc, pc: pc, cont: d.continuing}; }""")
    chk('r182 회귀 — 2026-12-21 주차: 철거 420매 (월 156 · 화 155 · 수 109) · 이어 게시 14매 · 설치 426매 (월 170 · 화 162 · 수 94)',
        prev['rc']['total'] == 420 and prev['rc']['byDay'] == {'월': 156, '화': 155, '수': 109} and prev['cont'] == 14
        and prev['pc']['total'] == 426 and prev['pc']['byDay'] == {'월': 170, '화': 162, '수': 94}, prev)
    pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-28')")
    pg.wait_for_timeout(600)

    # ---------- 3) 본문 큰 분할표 제거 ----------
    slim = pg.evaluate("""() => {
      const sum = document.querySelector('#woSum');
      return {sum: !!sum, line: sum ? (sum.querySelector('#woSumLine') || {}).innerText || '' : '',
        h: sum ? Math.round(sum.getBoundingClientRect().height) : -1,
        split: !!document.querySelector('#woSplit'), bar: !!document.querySelector('.wo-split-bar'),
        help: !!document.querySelector('.wo-sum-help'), tbl: !!document.querySelector('#woSplitTbl'),
        sheetTbl: document.querySelectorAll('#woSheet table.wo-split-tbl').length,
        btn: !!document.querySelector('#woSum .wo-split-btn')};
    }""")
    chk('본문 상단 큰 묶음(박스) 분할표 박스 제거 — #woSplit · .wo-split-bar · .wo-sum-help · #woSplitTbl · 접기 버튼 없음 · #woSum 높이 %dpx' % slim['h'],
        slim['sum'] and slim['h'] < 60 and not slim['split'] and not slim['bar'] and not slim['help'] and not slim['tbl']
        and slim['sheetTbl'] == 0 and not slim['btn'], slim)
    chk('설치 요약 한 줄 유지 — "총 424매 설치 / 협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 ) / 직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )"',
        '총 424매 설치' in slim['line'] and '협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 )' in slim['line']
        and '직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )' in slim['line'], slim['line'])

    # ---------- 4) 플로팅 바 — 처음부터 항상 ----------
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(300)
    f0 = pg.evaluate(FLOAT_JS)
    sp0 = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--wof-space').trim()")
    pt0 = pg.evaluate("getComputedStyle(document.querySelector('main.main')).paddingTop")
    chk('플로팅 #woSplitFloat — 맨 위(scroll 0)에서부터 표시(hidden=false) · position:fixed · 머리말 아래 +6px · 폭 1180 · 칩 5개(해제·6등분·5등분·4등분·3등분)',
        bool(f0) and f0['shown'] and not f0['hidden'] and f0['pos'] == 'fixed' and f0['w'] == 1180
        and abs(f0['top'] - (f0['hdrBottom'] + 6)) < 3 and f0['chips'] == ['해제||true', '6등분|6|false', '5등분|5|false', '4등분|4|false', '3등분|3|false']
        and '협회설치 · 월 177매 · 화 156매 · 수 91매' in f0['txt'], f0)
    chk('본문 위 여백 — --wof-space %s = 바 높이 + 14 · main padding-top %s = 26px + --wof-space (맨 위에서 제목·요약을 가리지 않음)' % (sp0, pt0),
        sp0 == '%dpx' % (f0['h'] + 14) and pt0 == '%dpx' % (26 + f0['h'] + 14), (sp0, pt0, f0['h']))
    shot(pg, 'local_admin-docs_r183_top.png')
    pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); for (const t of trs) { if (t.textContent.indexOf('테크노밸리 주거지역C1') >= 0) { t.scrollIntoView({block: 'center'}); break; } } }")
    pg.wait_for_timeout(400)
    f1 = pg.evaluate(FLOAT_JS)
    chk('스크롤해도 플로팅 바 그대로 표시 — 머리말 아래 +6px 고정 · 테크노밸리 줄이 보이는 위치에서도 표시',
        f1['shown'] and not f1['hidden'] and abs(f1['top'] - (f1['hdrBottom'] + 6)) < 3, f1)
    shot(pg, 'local_admin-docs_r183_techno.png')

    # ---------- 5) 등분 선택 → 묶음 경계 (플로팅 바에서) ----------
    EXPEC = {
        '6': {'days': {'월': [30, 59, 89, 118, 148, 177], '화': [26, 52, 78, 104, 130, 156], '수': [15, 30, 46, 61, 76, 91]}, 'sel': 6},
        '5': {'days': {'월': [35, 71, 106, 142, 177], '화': [31, 62, 94, 125, 156], '수': [18, 36, 55, 73, 91]}, 'sel': 5},
        '4': {'days': {'월': [44, 89, 133, 177], '화': [39, 78, 117, 156], '수': [23, 46, 68, 91]}, 'sel': 4},
        '3': {'days': {'월': [59, 118, 177], '화': [52, 104, 156], '수': [30, 61, 91]}, 'sel': 3},
    }
    chk('처음엔 등분 선택 없음 — 경계 0행 · 플로팅 바에 선택 등분 표 0행',
        pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '' and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0
        and pg.evaluate("document.querySelectorAll('#woSplitFloat tbody tr').length") == 0)
    for n in ('6', '5', '4', '3'):
        pg.click('#woSplitFloat [data-wosplitn="%s"]' % n)
        pg.wait_for_timeout(500)
        mk = pg.evaluate(MARKS_JS)
        fl = pg.evaluate(FLOAT_JS)
        want = [t for d in ('월', '화', '수') for t in EXPEC[n]['days'][d]]
        got = [m['t'] for m in mk['marks']]
        chk('플로팅 바 %s등분 클릭 → 플로팅 표 %s행 강조(.ws-sel) · 표 안 📦 묶음 경계 %d행 · 목표 %s · 누적 일치(어긋남 %d) · 켜진 칩 active · localStorage=%s' % (
                n, EXPEC[n]['sel'], len(want), want, len(mk['bad']), n),
            got == want and not mk['bad'] and fl['rows'] == EXPEC[n]['sel'] and fl['sel'] == EXPEC[n]['sel'] and mk['nEnd'] == len(want)
            and all(m['prevEnd'] for m in mk['marks'])
            and ('%s등분|%s|true' % (n, n)) in fl['chips'] and pg.evaluate("localStorage.getItem('seosan.woSplitSel')") == n
            and pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == n,
            (got, mk['bad'], fl['rows'], fl['sel'], mk['nEnd']))
        if n == '5':
            chk('5등분 경계 문구 — 첫 행 "📦 1묶음 끝 (35매 / 35.4매) · 월" · 마지막 월 "📦 5묶음 끝 — 월요일 전체 177매"',
                mk['marks'][0]['txt'].startswith('📦 1묶음 끝 (35매 / 35.4매) · 월') and '월요일 전체 177매' in mk['marks'][4]['txt'],
                (mk['marks'][0]['txt'], mk['marks'][4]['txt']))
            shot(pg, 'local_admin-docs_r183_sel5.png')
        if n == '6':
            chk('6등분(6묶음) 경계 문구 — 첫 행 "📦 1묶음 끝 (30매 / 29.5매) · 월" · 6번째 월 "📦 6묶음 끝 — 월요일 전체 177매" · 1~6단계 16.7%씩',
                mk['marks'][0]['txt'].startswith('📦 1묶음 끝 (30매 / 29.5매) · 월') and '월요일 전체 177매' in mk['marks'][5]['txt']
                and '6등분 1단계' in mk['marks'][0]['txt'] and '6등분 6단계' in mk['marks'][5]['txt'],
                (mk['marks'][0]['txt'], mk['marks'][5]['txt'] if len(mk['marks']) > 5 else None))
            shot(pg, 'local_admin-docs_r183_sel6.png')
    # 켜진 칩 다시 누르면 해제
    pg.click('#woSplitFloat [data-wosplitn="3"]')
    pg.wait_for_timeout(400)
    chk('켜진 칩(3등분) 다시 누르면 해제 — 경계 0행 · 플로팅 표 0행 · localStorage 삭제',
        pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '' and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0
        and pg.evaluate("document.querySelectorAll('#woSplitFloat tbody tr').length") == 0
        and pg.evaluate("localStorage.getItem('seosan.woSplitSel')") is None)
    pg.click('#woSplitFloat [data-wosplitn="5"]')
    pg.wait_for_timeout(400)
    pg.click('#woSplitFloat [data-wosplitn=""]')
    pg.wait_for_timeout(400)
    chk('해제 칩 — 경계 0행 · 플로팅 표 0행',
        pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '' and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0
        and pg.evaluate("document.querySelectorAll('#woSplitFloat tbody tr').length") == 0)

    # ---------- 6) 강조 색 — 2주 연속 파란 글씨 · 일부 미입고 빨간 글씨 ----------
    pg.click('#woSplitFloat [data-wosplitn="5"]')
    pg.wait_for_timeout(400)
    col = pg.evaluate("""() => {
      const trs = Array.from(document.querySelectorAll('#woTable tbody tr.wo-row-cont'));
      const first = trs[0];
      const cells = first ? Array.from(first.children).map(td => ({txt: td.innerText.replace(/\\s+/g, ' ').trim().slice(0, 26),
        color: getComputedStyle(td).color, co: td.querySelector('.co') ? getComputedStyle(td.querySelector('.co')).color : null,
        contT: td.querySelector('.wo-cont-t') ? getComputedStyle(td.querySelector('.wo-cont-t')).color : null,
        badge: td.querySelector('.wo-cont-badge') ? getComputedStyle(td.querySelector('.wo-cont-badge')).color : null})) : [];
      const allBlue = trs.every(tr => Array.from(tr.querySelectorAll('td')).every(td => getComputedStyle(td).color === 'rgb(29, 78, 216)'));
      const mtr = document.querySelector('#woTable tbody tr[data-wo-miss="1"]');
      const mcells = mtr ? Array.from(mtr.children).map(td => ({txt: td.innerText.replace(/\\s+/g, ' ').trim().slice(0, 40),
        color: getComputedStyle(td).color, co: td.querySelector('.co') ? getComputedStyle(td.querySelector('.co')).color : null,
        tag: td.querySelector('.wo-miss-tag') ? getComputedStyle(td.querySelector('.wo-miss-tag')).color : null})) : [];
      return {nCont: trs.length, cells: cells, allBlue: allBlue,
        title: trs.map(tr => tr.children[0].innerText.replace(/\\s+/g, ' ').trim()).slice(0, 12),
        missN: document.querySelectorAll('#woTable tbody tr[data-wo-miss="1"]').length, mcells: mcells,
        missTitle: mtr ? mtr.children[0].innerText.replace(/\\s+/g, ' ').trim() : ''};
    }""")
    chk('2주 연속(🔁 이어 게시) 9행 파란 글씨 #1d4ed8 (rgb(29, 78, 216)) — 줄 전체(회수 칸·게시 칸·업체·배지) · 배지 9개',
        col['nCont'] == 9 and col['allBlue'] and all(c['color'] == 'rgb(29, 78, 216)' for c in col['cells'])
        and col['cells'][1]['contT'] == 'rgb(29, 78, 216)' and col['cells'][2]['co'] == 'rgb(29, 78, 216)'
        and col['cells'][3]['color'] == 'rgb(29, 78, 216)' and col['cells'][4]['co'] == 'rgb(29, 78, 216)'
        and '🔁 이어 게시' in col['cells'][1]['txt'], col)
    chk('일부 미입고(부족) 현수막 — BM-261224-197 석림주공사거리2 게시 할 현수막 빨간 글씨 #dc2626 (rgb(220, 38, 38)) · ⚠️ 미입고 태그 · 업체도 빨강 · 회수 칸은 그대로',
        col['missN'] == 1 and '석림주공사거리2' in col['missTitle']
        and col['mcells'][3]['color'] == 'rgb(220, 38, 38)' and col['mcells'][3]['tag'] == 'rgb(220, 38, 38)'
        and '⚠️ 미입고' in col['mcells'][3]['txt'] and '박광규충서원예농협새해인사' in col['mcells'][3]['txt']
        and col['mcells'][4]['color'] == 'rgb(220, 38, 38)' and col['mcells'][4]['co'] == 'rgb(220, 38, 38)'
        and '명함천국' in col['mcells'][4]['txt']
        and col['mcells'][1]['color'] != 'rgb(220, 38, 38)' and col['mcells'][0]['color'] != 'rgb(220, 38, 38)',
        col['mcells'])

    # ---------- 7) 인쇄 ----------
    pg.emulate_media(media='print')
    pg.evaluate("document.body.classList.add('print-wo')")
    pg.wait_for_timeout(300)
    pr = pg.evaluate("""() => {
      const b = document.querySelector('#woSplitFloat');
      const mk = document.querySelector('#woTable tr.wo-bundle-mark td');
      const en = document.querySelector('#woTable tr.wo-bundle-end td');
      const tr = document.querySelector('#woTable tbody tr.wo-row-cont');
      const mc = document.querySelector('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell');
      const mco = document.querySelector('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell .co');
      const cs = e => e ? getComputedStyle(e) : null;
      return {float: cs(b).display, floatVis: cs(b).visibility,
        markBg: mk ? cs(mk).backgroundColor : null, markBorder: mk ? cs(mk).borderTopColor + ' ' + cs(mk).borderTopStyle : null,
        endBorder: en ? cs(en).borderBottomColor + ' ' + cs(en).borderBottomStyle : null,
        blue: tr ? cs(tr.children[0]).color : null, blueCo: tr && tr.querySelector('.co') ? cs(tr.querySelector('.co')).color : null,
        red: mc ? cs(mc).color : null, redCo: mco ? cs(mco).color : null,
        marks: document.querySelectorAll('#woTable tr.wo-bundle-mark').length,
        padTop: getComputedStyle(document.querySelector('main.main')).paddingTop,
        sheetVis: cs(document.querySelector('#woSheet')).visibility};
    }""")
    chk('인쇄(@media print + body.print-wo) — 플로팅 숨김 · 📦 묶음 경계 15행(#fff7e6 · 점선 #b45309) 유지 · 파란 글씨 rgb(29,78,216) · 빨간 글씨 rgb(220,38,38) 유지 · main padding-top 26px',
        pr['float'] == 'none' and pr['floatVis'] == 'hidden' and pr['marks'] == 15
        and pr['markBg'] == 'rgb(255, 247, 230)' and pr['markBorder'] == 'rgb(180, 83, 9) dashed'
        and pr['endBorder'] == 'rgb(180, 83, 9) solid' and pr['blue'] == 'rgb(29, 78, 216)' and pr['blueCo'] == 'rgb(29, 78, 216)'
        and pr['red'] == 'rgb(220, 38, 38)' and pr['redCo'] == 'rgb(220, 38, 38)'
        and pr['padTop'] == '26px' and pr['sheetVis'] == 'visible', pr)
    shot(pg, 'local_admin-docs_r183_print5.png')
    pg.evaluate("document.body.classList.remove('print-wo')")
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(200)

    # ---------- 8) 새로고침 유지 ----------
    pg.evaluate("window.scrollTo(0,0)")
    pg.reload(wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(400)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(600)
    f2 = pg.evaluate(FLOAT_JS)
    chk('새로고침 후 — 5등분 선택 유지 · 플로팅 표 5행 · 경계 15행 · 플로팅 바 맨 위에서도 표시 · 테크노밸리/오사/캐슬/세무서/양대 순서 유지',
        pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '5' and f2['shown'] and f2['rows'] == 5
        and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 15
        and block_codes(pg.evaluate(ROWS_JS), ['테크노밸리 주거지역', '테크노밸리 상업지역']) == TECHNO_ORDER
        and block_codes(pg.evaluate(ROWS_JS), ['오사삼거리']) == OSA_ORDER
        and block_codes(pg.evaluate(ROWS_JS), ['캐슬아파트 입구']) == CASTLE_ORDER
        and block_codes(pg.evaluate(ROWS_JS), ['세무서사거리 석남', '세무서사거리 수석']) == TAX_ORDER
        and block_codes(pg.evaluate(ROWS_JS), ['석지제사거리 양대']) == YANGDAE_ORDER,
        (pg.evaluate("SEOSAN_VERIFY.woSplitSel()"), f2['shown'], f2['rows']))
    pg.evaluate("SEOSAN_VERIFY.woSplitSelSet('')")
    pg.wait_for_timeout(300)

    chk('admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()

    # ---------- 9) 합성 — 공문 이어 게시 파란 글씨 ----------
    syn = copy.deepcopy(box)
    st = syn['row']['state']
    # 전주(12-21) 게시분 하나를 다이모스삼거리 1단(두 주 모두 빈 자리)으로 복제 + 이번 주 같은 문구 공문(official) 추가
    prev_app = None
    for a in st['apps']:
        if str(a.get('start', '')).startswith(WEEK_PREV) and a.get('status') in ('게시중', '입고완료', '게시종료'):
            prev_app = a
            break
    if prev_app is not None:
        na = copy.deepcopy(prev_app)
        na['id'] = 'BM-261221-991'
        na['company'] = '검증기관(합성)'
        na['advertiser'] = '검증기관(합성)'
        na['text'] = 'r183 공문 이어 게시 확인(합성)'
        na['status'] = '게시중'
        na['assignedPlaces'] = [{'pid': 'P58', 'qty': 1, 'slot': '1', 'stage': 1}]
        na['placements'] = ['P58']
        na['assignedTo'] = 'P58'
        na.pop('missingSlots', None)
        st['apps'].append(na)
        st.setdefault('official', []).append({
            'id': 'OFF-R183-SYN', 'round': '2026-W52', 'week': WEEK, 'org': '검증기관(합성)', 'docNo': '검증-합성-1',
            'maker': '검증기관(합성)', 'text': 'r183 공문 이어 게시 확인(합성)', 'pids': ['P58'],
            'slots': [{'pid': 'P58', 'slot': '1'}], 'at': '2026-12-27 09:00', 'status': 'active', 'days': 7,
            'fee': '공문(인지대 면제)', 'feeTotal': 7700, 'cityFee': 0, 'official': True})
        ctx3, pg3, errs3 = new_page(browser, syn)
        pg3.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
        wait_sync(pg3)
        pg3.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg3.wait_for_timeout(400)
        pg3.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg3.wait_for_timeout(600)
        sr = pg3.evaluate("""() => {
          const tr = Array.from(document.querySelectorAll('#woTable tbody tr')).find(t => t.textContent.indexOf('r183 공문 이어 게시 확인(합성)') >= 0 && t.dataset.cont === '1');
          if (!tr) return null;
          const tds = Array.from(tr.children);
          return {slot: tds[0].innerText.replace(/\\s+/g, ' ').trim(), rm: tds[1].innerText.replace(/\\s+/g, ' ').trim(),
            rmCo: tds[2].innerText.replace(/\\s+/g, ' ').trim(), ps: tds[3].innerText.replace(/\\s+/g, ' ').trim(),
            psCo: tds[4].innerText.replace(/\\s+/g, ' ').trim(),
            colors: tds.map(td => getComputedStyle(td).color)};
        }""")
        chk('합성(메모리 복사본만 — 공용 DB 무변경) — 공문 이어 게시: 다이모스삼거리1 🔁 이어 게시 줄 · 게시 칸 업체 "(공문)" · 줄 전체 파란 글씨 rgb(29,78,216)',
            bool(sr) and '다이모스삼거리1' in sr['slot'] and '🔁 이어 게시' in sr['rm'] and '(공문)' in sr['psCo']
            and all(c == 'rgb(29, 78, 216)' for c in sr['colors']), sr)
        chk('합성 공문 이어 게시 콘솔 오류 0', len(errs3) == 0, errs3[:3])
        ctx3.close()
    else:
        chk('합성 공문 이어 게시 준비 — 전주 게시분 템플릿', False, '전주 앱 없음')

    # ---------- 10) 게시위치(admin-loc) — 게시동 순서 + 이번 주 회귀 ----------
    syn2 = copy.deepcopy(box)
    st2 = syn2['row']['state']
    tpl = None
    for a in st2['apps']:
        if a['id'] == 'BM-261224-132':
            tpl = a
            break
    if tpl is not None:
        na = copy.deepcopy(tpl)
        na['id'] = 'BM-261224-991'
        na['company'] = '검증용(합성)'
        na['advertiser'] = '검증용(합성)'
        na['text'] = 'r183 순서 확인(합성)'
        na['qty'] = 13
        na['awardedQty'] = 13
        na['assignedTo'] = 'P61'
        na['placements'] = ['P61', 'P62', 'P57', 'P40', 'P41', 'P38']
        na['assignedPlaces'] = [{'pid': 'P61', 'qty': 1, 'slot': 'C1', 'stage': 1}, {'pid': 'P61', 'qty': 1, 'slot': 'A1', 'stage': 1},
                                {'pid': 'P62', 'qty': 1, 'slot': 'B1', 'stage': 1}, {'pid': 'P57', 'qty': 1, 'slot': 'C1', 'stage': 1},
                                {'pid': 'P57', 'qty': 1, 'slot': 'A1', 'stage': 1}, {'pid': 'P57', 'qty': 1, 'slot': 'B1', 'stage': 1},
                                {'pid': 'P40', 'qty': 1, 'slot': 'C1', 'stage': 1}, {'pid': 'P40', 'qty': 1, 'slot': 'D1', 'stage': 1},
                                {'pid': 'P41', 'qty': 1, 'slot': 'B1', 'stage': 1}, {'pid': 'P41', 'qty': 1, 'slot': 'A1', 'stage': 1},
                                {'pid': 'P38', 'qty': 1, 'slot': 'C1', 'stage': 1}, {'pid': 'P38', 'qty': 1, 'slot': 'A1', 'stage': 1},
                                {'pid': 'P38', 'qty': 1, 'slot': 'B1', 'stage': 1}]
        na['delivered'] = False
        na['locPrep'] = False
        na.pop('locPrepAt', None)
        na.pop('missingSlots', None)
        st2['apps'].append(na)
        ctx4, pg4, errs4 = new_page(browser, syn2)
        pg4.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
        wait_sync(pg4)
        pg4.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg4.wait_for_timeout(500)
        rr = pg4.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", 'BM-261224-991')
        places = []
        for x in rr:
            nm = x.get('locName') or x.get('name')
            places.append(nm + (x.get('slot') or ''))
        want = ['석지제사거리C1', '석지제사거리A1', '석지제사거리B1',
                '세무서사거리C1', '세무서사거리D1', '세무서사거리B1', '세무서사거리A1',
                '오사삼거리A1', '오사삼거리B1', '오사삼거리C1',
                '테크노밸리C1', '테크노밸리A1', '테크노밸리B1']
        pg4.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-991')
        pg4.wait_for_timeout(250)
        dom = pg4.evaluate("() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map(tr => tr.children[2].innerText.replace(/\\s+/g, ' ').trim())")
        chk('합성 게시위치 — 석지제사거리 양대 C1→A1→B1 → 세무서사거리 C1→D1→B1→A1 → 오사삼거리 A1→B1→C1 → 테크노밸리 C1→A1→B1 (locRows · 화면 DOM 같은 순서)',
            places == want and dom == want, (places, dom))
        shot(pg4, 'local_admin-loc_r183_syn.png')
        chk('합성 게시위치 콘솔 오류 0', len(errs4) == 0, errs4[:3])
        ctx4.close()
    else:
        chk('합성 게시위치 준비 — BM-261224-132 템플릿', False, '템플릿 없음')

    # 실제 이번 주 게시위치 — 행 순서 회귀 없음
    ctx2, pgl, errsl = new_page(browser, box)
    pgl.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
    wait_sync(pgl)
    pgl.evaluate("SEOSAN_VERIFY.setRole('super')")
    pgl.wait_for_timeout(500)
    ids = pgl.evaluate("SEOSAN_VERIFY.locBaseIds()")
    wq_pos = {n: i for i, n in enumerate(WQ_EXPECT)}
    grp = {'테크노밸리 주거지역': '테크노밸리', '테크노밸리 상업지역': '테크노밸리',
           '세무서사거리 석남': '세무서사거리', '세무서사거리 수석': '세무서사거리'}
    bad = []
    for aid in ids:
        rr = pgl.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", aid)
        idx = []
        for x in rr:
            nm = x['name']
            g = grp.get(nm, nm)
            idx.append(wq_pos.get(g, wq_pos.get(nm)))
        if not (all(v is not None for v in idx) and all(idx[i] <= idx[i + 1] for i in range(len(idx) - 1))):
            bad.append(aid)
    chk('게시위치 이번 주 대상 %d건 전부 — 각 건 설치코스 행 WORK_ORDER_SEQ 오름차순 (역전 %d건)' % (len(ids), len(bad)),
        len(ids) >= 60 and not bad, bad[:6])
    chk('게시위치 이번 주 — 테크노밸리·오사삼거리 배정 건 정상 표시 (테크노밸리 주거지역 C3/C2/C4 등)',
        any(any(x['name'] == '테크노밸리 주거지역' for x in pgl.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", aid)) for aid in ids))
    chk('admin-loc 콘솔 오류 0', len(errsl) == 0, errsl[:4])
    ctx2.close()


def main():
    static_checks()
    row = rest_state()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], row['version'] >= 290)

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
    print('\n=== r183 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
