# -*- coding: utf-8 -*-
"""r184 검증 — 작업지시서 묶음(박스) 분할표 플로팅을 화면 최상단 우측 고정 + 우측→좌측 펼침/접힘(localStorage seosan.woSplitOpen)
· 운산나들목 게시동 순서 A → B (작업지시서·게시위치 공통 WO_DONG_ORDER).

    python3 seosan-banner-lottery/multipage/verify_r184.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261227r184 · 구버전(20261227r183) 잔존 0
 2) app.js — WO_DONG_ORDER 에 '운산나들목': ['A', 'B'] 추가(r183 5개 그대로) · woDongOrderOf/woDongRank/woBoardRankOf
    · r184 플로팅: WO_SPLIT_OPEN_KEY 'seosan.woSplitOpen' · woSplitOpenRead/Save · woFloatToggleLabel ·
      renderWoFloat(.wof-toggle/.wof-panel/.wof-close · data-woftoggle) · woFloatApplyOpen · setWoFloatOpen(스크롤 보정) ·
      woFloatSync(--wof-space = 높이 + 14) · ui.woSplitOpen 초기화 · 클릭 위임 [data-woftoggle]
 3) style.css — .wo-float{position:fixed;left:auto;right:12px;top:8px} · transform-origin:right top ·
    .wo-float.collapsed .wof-panel{position:absolute;right:0;top:0;transform:scaleX(0);opacity:0;visibility:hidden} ·
    body[data-page="admin-docs"]{padding-top:var(--wof-space,0px)} · body[data-page="admin-docs"] .site-header{position:relative;top:auto} ·
    body[data-page="admin-docs"] .main{padding-top:26px} · 인쇄 padding-top 0 · #woSplitFloat 숨김 · 파란/빨간 글씨 유지
 4) admin-docs.html 안내 문구(화면 최상단 우측 · 우측에서 좌측으로 펼쳐지고 · ▶ 접기) · app.js?v=20261227r184
 5) 회귀 — WORK_ORDER_SEQ 109개(r181) 그대로 · PHOTO_FOLDERS 운산나들목B → 운산나들목A 그대로(사진 폴더 순서는 안 건드림) ·
    DONG_PRIORITY 그대로 · README r184 절 · docs/releases-r184.md
[동작 — Chromium, 로컬 서버, 공용 DB 읽기 전용(응답을 라우트로 주입, 비GET 전부 차단)]
 6) 2026-12-28 작업지시서 — 운산나들목 7줄 A1~A4 → B1~B3 (A→B) · 앞 음암교차로5 / 뒤 개나리@입구1
    · '빈 게시대 포함(전체)' 580줄 · 82곳 — 운산나들목 10줄 A1~A5 → B1~B5 · 테크노밸리 C→A→B · 오사삼거리 A→B→C ·
      캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B (r183 회귀) · 게시대 블록 WORK_ORDER_SEQ 오름차순
 7) r182 회귀 — 철거 417(월168·화156·수93) · 이어 게시 9매 · 설치 424(월177·화156·수91) · 표 453줄 · 옛 현수막 0줄 · 12-21 주차
 8) 본문 큰 분할표 제거 그대로 — #woSplit · .wo-split-bar · .wo-sum-help · #woSplitTbl 없음 · #woSumLine 요약 한 줄
 9) 플로팅 접힘(첫 방문 기본) — 화면 최상단 우측(top 8 · right 12 · box.right = vw-12 · 폭 140 이하 · 높이 ~30) ·
    토글 '◀ 📦 묶음 분할' 만 표시 · 패널 visibility:hidden · opacity 0 · transform scaleX(0) · 자리 차지 없음(position:absolute) ·
    머리말(.site-header)은 relative(비 sticky) · 머리말 top = box.bottom + 6 · body padding-top = --wof-space = box.h + 14 ·
    main padding-top 26px · elementFromPoint(토글 가운데) = 토글 · 머리말 오른쪽(로그인 버튼) 가리지 않음 · localStorage 비어 있음
10) 펼침 클릭 — 패널 표시(visibility:visible · opacity 1 · transform scaleX 1) · 폭 560 · top 8 · right 12 ·
    panel.right == 접힘 토글 right(우측 고정) · panel.left < 접힘 토글 left(좌측 방향으로 펼침) · transform-origin = 우측 상단 ·
    토글 숨김 · '▶ 접기' 표시 · 칩 5개(해제·6등분·5등분·4등분·3등분) · 안내문 · 협회설치 월 177·화 156·수 91 ·
    머리말 top ≥ 패널 bottom(겹침 0) · body padding-top = --wof-space = 패널 높이 + 14 · localStorage seosan.woSplitOpen = '1'
11) 등분 선택 — 6등분 18행 / 5등분 15행 / 4등분 12행 / 3등분 9행 경계 · 누적 일치 · 플로팅 표 6/5/4/3행 강조(.ws-sel) ·
    켜진 칩 active · localStorage seosan.woSplitSel · 접힘 토글 글자 '◀ 📦 N등분' · 해제(다시 누름 · 해제 칩) 경계 0행
12) 접힘 클릭('▶ 접기') — 다시 컴팩트 토글만 · 패널 scaleX(0)/hidden · localStorage seosan.woSplitOpen = '0' ·
    고른 등분(6등분)과 표 안 📦 경계 18행 그대로 유지 · 토글 글자 '◀ 📦 6등분' · 머리말 top = box.bottom + 6
13) 스크롤한 본문에서 펼침/접힘 — 보던 자리(운산나들목A1 행) 그대로 · scrollY 가 (펼침 높이 − 접힘 높이) 만큼 보정 ·
    패널은 화면 최상단(top 8) 고정 · 스크롤 후 머리말 화면 밖(겹침 0)
14) 새로고침 유지 — 펼침 상태 유지(패널·6등분 6행·경계 18행) · 접힘 상태 유지(토글 '◀ 📦 6등분'·경계 18행)
15) 인쇄(@media print + body.print-wo) — 플로팅 숨김 · body padding-top 0 · main padding-top 26px ·
    📦 묶음 경계 18행 유지 · 파란 글씨 rgb(29,78,216) · 빨간 글씨 rgb(220,38,38) 유지
16) 합성(메모리 복사본만 수정 — 공용 DB 무변경) — 게시위치(admin-loc) 운산나들목 B·A 뒤섞어 배정해도 설치코스는 A1·A2 → B1·B2
17) 게시위치 이번 주 67건 — 행 순서 WORK_ORDER_SEQ 오름차순 회귀 없음
18) 콘솔 오류 0 · 공용 DB version·해시 변화 없음(읽기 전용)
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
VER = '20261227r184'
OLD = ['20261227r183']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
WEEK = '2026-12-28'
WEEK_PREV = '2026-12-21'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r184')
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
UNSAN_ORDER = ['운산나들목A%d' % i for i in range(1, 6)] + ['운산나들목B%d' % i for i in range(1, 6)]
UNSAN_WEEK = ['운산나들목A1', '운산나들목A2', '운산나들목A3', '운산나들목A4', '운산나들목B1', '운산나들목B2', '운산나들목B3']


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
    rel = os.path.join(ROOT, 'docs', 'releases-r184.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r184.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    chk("app.js — WO_DONG_ORDER 에 '운산나들목': ['A', 'B'] 추가(작업지시서·게시위치 공통) · r183 5개(테크노밸리·오사삼거리·캐슬아파트 입구·세무서사거리·석지제사거리 양대) 그대로",
        "'운산나들목': ['A', 'B']" in app and "'테크노밸리': ['C', 'A', 'B']" in app and "'오사삼거리': ['A', 'B', 'C']" in app
        and "'캐슬아파트 입구': ['A', 'B']" in app and "'세무서사거리': ['C', 'D', 'B', 'A']" in app
        and "'석지제사거리 양대': ['C', 'A', 'B']" in app
        and 'function woDongOrderOf(name)' in app and 'function woDongRank(name, letter)' in app and 'function woBoardRankOf(p)' in app)
    chk("app.js — 작업지시서 줄 정렬에 woDongRank · 게시위치 locRowsOf 에 woDongRank (두 화면 공통 적용)",
        'var dx = woDongRank(x.name, x.letter), dy = woDongRank(y.name, y.letter);' in app
        and 'var dx = woDongRank(p.name, lx), dy = woDongRank(p.name, ly);' in app)
    chk("app.js — r184 플로팅 펼침/접힘: WO_SPLIT_OPEN_KEY 'seosan.woSplitOpen' · woSplitOpenRead/woSplitOpenSave · woFloatToggleLabel",
        "var WO_SPLIT_OPEN_KEY = 'seosan.woSplitOpen';" in app and 'function woSplitOpenRead()' in app and 'function woSplitOpenSave(on)' in app
        and "function woFloatToggleLabel(sel) { return '◀ 📦 ' + (sel ? sel + '등분' : '묶음 분할'); }" in app)
    chk('app.js — renderWoFloat: 접힘 토글(.wof-toggle · data-woftoggle) + 패널(.wof-panel · .wof-close ▶ 접기 · 칩 · 분할표) · 접힘 상태에서도 내용 유지',
        'class="wof-toggle" data-woftoggle="1"' in app and 'class="wof-panel" id="wofPanel"' in app
        and 'class="wof-close" data-woftoggle="1"' in app and '▶ 접기</button>' in app
        and "box.className = 'wo-float collapsed';" in app)
    chk('app.js — woFloatApplyOpen(클래스만 전환해 펼침/접힘 전환) · setWoFloatOpen(저장 + 본문을 보고 있으면 보던 자리유지 스크롤 보정) · woFloatSync(--wof-space = 높이 + 14)',
        'function woFloatApplyOpen()' in app and "box.classList.toggle('open', open);" in app and "box.classList.toggle('collapsed', !open);" in app
        and 'function setWoFloatOpen(on)' in app and 'window.scrollTo(0, Math.max(0, window.pageYOffset + dy));' in app
        and "document.documentElement.style.setProperty('--wof-space', h ? (h + 14) + 'px' : '0px');" in app
        and 'var h = show ? (box.offsetHeight || 0) : 0;' in app)
    j0 = app.find('function renderWoFloat(d)')
    j1 = app.find('function printWorkOrder()', j0)
    fbody = app[j0:j1]
    chk('app.js — 클릭 위임 [data-woftoggle] → setWoFloatOpen 토글 · ui.woSplitOpen 초기화(woSplitOpenRead) · API woFloatOpen/woSplitToggle',
        "[data-wosplitn],[data-woftoggle],[data-woday]" in app
        and "if (el.hasAttribute('data-woftoggle')) { e.preventDefault(); setWoFloatOpen(!(ui.woSplitOpen === true)); return; }" in app
        and 'try { ui.woSplitOpen = woSplitOpenRead(); } catch (e) { ui.woSplitOpen = false; }' in app
        and 'woFloatOpen: function () { return ui.woSplitOpen === true; },' in app
        and 'woSplitToggle: function (on) { return setWoFloatOpen((on === undefined) ? !(ui.woSplitOpen === true) : !!on); },' in app
        and 'hs = box.style.top' not in fbody and 'getBoundingClientRect' not in fbody)
    chk('style.css — .wo-float{position:fixed;left:auto;right:12px;top:8px;z-index:66} · 우측 고정 · 폰트/배경은 패널(.wof-panel)로 분리 · transform-origin:right top',
        '.wo-float{position:fixed;left:auto;right:12px;top:8px;transform:none;z-index:66;' in css
        and '.wo-float .wof-panel{width:min(560px,calc(100vw - 24px));box-sizing:border-box;transform-origin:right top;' in css
        and '.wo-float.open .wof-toggle{display:none}' in css)
    chk('style.css — 접힘 .wo-float.collapsed .wof-panel{position:absolute;right:0;top:0;transform:scaleX(0);opacity:0;visibility:hidden} · 우측으로 접혀 자리 차지 없음',
        '.wo-float.collapsed .wof-panel{position:absolute;right:0;top:0;transform:scaleX(0);opacity:0;visibility:hidden;pointer-events:none;' in css)
    chk('style.css — admin-docs 본문 위 여백 정리: body padding-top = --wof-space · .site-header relative(비 sticky) · .main padding-top 26px (r174 admin-loc 사례)',
        'body[data-page="admin-docs"]{padding-top:var(--wof-space,0px)}' in css
        and 'body[data-page="admin-docs"] .site-header{position:relative;top:auto}' in css
        and 'body[data-page="admin-docs"] .main{padding-top:26px}' in css
        and 'padding-top:calc(26px + var(--wof-space,0px))' not in css)
    chk('style.css — 인쇄: #woSplitFloat 숨김 · body padding-top 0 · .main 26px · 파란/빨간 글씨 · 묶음 경계선 유지 규칙 그대로',
        '#woSplitFloat,.wo-float{display:none !important;visibility:hidden !important}' in css
        and 'body[data-page="admin-docs"]{padding-top:0 !important}' in css
        and 'body[data-page="admin-docs"] .site-header{position:static !important}' in css
        and 'body[data-page="admin-docs"] .main{padding-top:26px !important}' in css
        and '#1d4ed8' in css and '#dc2626' in css and '.wo-miss-tag' in css
        and 'tr.wo-row-cont>td{color:#1d4ed8' in css.replace(' ', ''))
    chk('admin-docs.html — r184 안내 문구(화면 최상단 우측 · 우측에서 좌측으로 펼쳐지고 · ▶ 접기 · 6등분 · 5등분 · 4등분 · 3등분 · 파란 글씨 · 빨간 글씨) · app.js?v=%s' % VER,
        '화면 최상단 우측' in hd and '우측에서 좌측으로 펼쳐지고' in hd and '▶ 접기' in hd
        and '6등분 · 5등분 · 4등분 · 3등분' in hd and '파란 글씨' in hd and '빨간 글씨' in hd
        and ('assets/app.js?v=' + VER) in hd)

    a = app.find('var WORK_ORDER_SEQ = [')
    b = app.find('];', a)
    wq = re.findall(r"'([^']+)'", app[a:b])
    chk('회귀 — WORK_ORDER_SEQ 109개 r181 그대로 (석지담장=석지제사거리 증흥 → 서령건축 → 성우가든앞 → 석지양대=석지제사거리 양대) · 중복 0',
        len(wq) == 109 and wq == WQ_EXPECT and len(set(wq)) == 109, (len(wq), [x for i, x in enumerate(wq) if i >= len(WQ_EXPECT) or x != WQ_EXPECT[i]][:5]))
    chk("회귀 — 사진 폴더 순서 PHOTO_FOLDERS 그대로 ('운산나들목B','운산나들목A' — 사진 업로드 폴더 순서는 건드리지 않음)",
        "'운산나들목B','운산나들목A'" in app and "'테크노밸리C,A','테크노밸리B'" in app and "'오사삼거리B,C','오사삼거리A'" in app)
    chk('회귀 — 접수·배정 게시동 우선순위 DONG_PRIORITY 그대로 (오토밸리입구 B→A · 테크노밸리 주거지역 C→A)',
        "var DONG_PRIORITY = { '오토밸리입구': ['B', 'A'], '테크노밸리 주거지역': ['C', 'A'] };" in app)
    chk('README r184 절 · docs/releases-r184.md 존재',
        'r184' in readme and '20261227r184' in readme and len(reldoc) > 500 and 'r184' in reldoc, (os.path.exists(rel), len(reldoc)))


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
  const br = b.getBoundingClientRect();
  const pn = b.querySelector('.wof-panel');
  const pr = pn ? pn.getBoundingClientRect() : null;
  const tg = b.querySelector('.wof-toggle');
  const tr2 = tg ? tg.getBoundingClientRect() : null;
  const cl = b.querySelector('.wof-close');
  const cr = cl ? cl.getBoundingClientRect() : null;
  const hd = document.querySelector('.site-header');
  const hr = hd.getBoundingClientRect();
  const hcs = getComputedStyle(hd);
  const pcs = pn ? getComputedStyle(pn) : null;
  const bcs = getComputedStyle(b);
  const R = r => r ? {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height)} : null;
  return {
    cls: b.className, hidden: b.hidden,
    box: R(br), panel: R(pr), toggle: R(tr2), close: R(cr),
    panelVis: pcs ? pcs.visibility : null, panelOp: pcs ? pcs.opacity : null, panelTr: pcs ? pcs.transform : null,
    panelOrigin: pcs ? pcs.transformOrigin : null, panelPos: pcs ? pcs.position : null,
    toggleDisp: tg ? getComputedStyle(tg).display : null, toggleTxt: tg ? tg.textContent.trim() : null,
    toggleExp: tg ? tg.getAttribute('aria-expanded') : null,
    closeTxt: cl ? cl.textContent.trim() : null, closeDisp: cl ? getComputedStyle(cl).display : null,
    hdrPos: hcs.position, hdrTop: Math.round(hr.top), hdrBottom: Math.round(hr.bottom),
    pos: bcs.position, top: bcs.top, right: bcs.right, z: bcs.zIndex,
    wofSpace: getComputedStyle(document.documentElement).getPropertyValue('--wof-space').trim(),
    bodyPad: getComputedStyle(document.body).paddingTop, mainPad: getComputedStyle(document.querySelector('main.main')).paddingTop,
    scrollY: Math.round(window.pageYOffset), vw: window.innerWidth, vh: window.innerHeight,
    rows: b.querySelectorAll('tbody tr').length, sel: b.querySelectorAll('tbody tr.ws-sel').length,
    chips: Array.from(b.querySelectorAll('[data-wosplitn]')).map(x => x.textContent + '|' + x.getAttribute('data-wosplitn') + '|' + x.getAttribute('aria-pressed')),
    txt: b.innerText.replace(/\\s+/g, ' ').trim().slice(0, 240),
    lsOpen: localStorage.getItem('seosan.woSplitOpen'), lsSel: localStorage.getItem('seosan.woSplitSel')
  };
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


def anchor_js(pg):
    return pg.evaluate("""() => { const el = document.elementFromPoint(500, 520);
      const tr = el && el.closest ? el.closest('#woTable tbody tr') : null;
      return { y: Math.round(window.pageYOffset), row: tr ? tr.children[0].innerText.replace(/\\s+/g, ' ').trim() : (el ? el.innerText.slice(0, 30) : null) }; }""")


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

    # ---------- 1) 운산나들목 A → B ----------
    rows = pg.evaluate(ROWS_JS)
    data_rows = [r for r in rows if not r['bundle']]
    unsan = block_codes(data_rows, ['운산나들목'])
    chk('2026-12-28 작업지시서 — 운산나들목 7줄: A1~A4 → B1~B3 (A → B · 사진 폴더 순서 B→A 였던 것을 작업순서만 뒤집음)',
        unsan == UNSAN_WEEK, unsan)
    i_u = next((i for i, r in enumerate(data_rows) if r['txt'].startswith('운산나들목')), -1)
    chk('운산나들목 위치 — 앞은 음암교차로4·5, 뒤는 개나리@입구1 (동선 자리 그대로 · 게시대 블록 순서 안 바뀜)',
        i_u >= 2 and data_rows[i_u - 1]['txt'].startswith('음암교차로5') and data_rows[i_u - 2]['txt'].startswith('음암교차로4')
        and data_rows[i_u + len(unsan)]['txt'].startswith('개나리@입구1'),
        (i_u, data_rows[i_u - 1]['txt'][:20] if i_u >= 1 else None, data_rows[i_u + len(unsan)]['txt'][:20] if i_u >= 0 else None))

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
    unsan_all = block_codes(data_all, ['운산나들목'])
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
    chk("'빈 게시대 포함(전체)' — %d줄 · 게시대 %d곳 · 운산나들목 10줄 A1~A5 → B1~B5 (A→B) · 테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B" % (len(data_all), len(names_all)),
        len(data_all) == 580 and len(names_all) == 82 and unsan_all == UNSAN_ORDER and tech_all == TECHNO_ORDER and osa_all == OSA_ORDER
        and castle_all == CASTLE_ORDER and tax_all == TAX_ORDER and yang_all == YANGDAE_ORDER,
        (len(data_all), len(names_all), unsan_all[:3], unsan_all[5:8], tech_all[:2], osa_all[:2]))
    chk('전체 보기 — 게시대 블록 순서 WORK_ORDER_SEQ 오름차순 (역전 0 · … 음암교차로 → 운산나들목 → 용장리 …)',
        all(x is not None for x in eidx) and all(eidx[i] <= eidx[i + 1] for i in range(len(eidx) - 1))
        and names_all.index('음암교차로') + 1 == names_all.index('운산나들목')
        and names_all.index('운산나들목') + 1 == names_all.index('용장리')
        and names_all.index('테크노밸리 주거지역') + 1 == names_all.index('테크노밸리 상업지역')
        and names_all.index('평리교삼거리') + 1 == names_all.index('오사삼거리')
        and names_all.index('호수공원사거리') + 1 == names_all.index('캐슬아파트 입구')
        and names_all.index('세무서사거리 석남') + 1 == names_all.index('세무서사거리 수석'),
        [n for n, x in zip(names_all, eidx) if x is None][:5])
    shot(pg, 'local_admin-docs_r184_all.png')
    pg.evaluate("SEOSAN_VERIFY.woSetAll(false)")
    pg.wait_for_timeout(500)

    # ---------- 2) r182/r183 회귀 ----------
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
        and o['nrows'] == 453 and len(o['cont']) == 9 and o['stale'] == 0,
        (o['pc'], o['sm'], o['nrows'], len(o['cont']), o['stale']))
    pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-21')")
    pg.wait_for_timeout(600)
    prev = pg.evaluate("""() => { const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
      return {rc: rc, pc: pc, cont: d.continuing}; }""")
    chk('r182 회귀 — 2026-12-21 주차: 철거 420매 (월 156 · 화 155 · 수 109) · 이어 게시 14매 · 설치 426매 (월 170 · 화 162 · 수 94)',
        prev['rc']['total'] == 420 and prev['rc']['byDay'] == {'월': 156, '화': 155, '수': 109} and prev['cont'] == 14
        and prev['pc']['total'] == 426 and prev['pc']['byDay'] == {'월': 170, '화': 162, '수': 94}, prev)
    pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-28')")
    pg.wait_for_timeout(600)

    # ---------- 3) 본문 큰 분할표 제거 그대로 ----------
    slim = pg.evaluate("""() => {
      const sum = document.querySelector('#woSum');
      return {sum: !!sum, line: sum ? (sum.querySelector('#woSumLine') || {}).innerText || '' : '',
        h: sum ? Math.round(sum.getBoundingClientRect().height) : -1,
        split: !!document.querySelector('#woSplit'), bar: !!document.querySelector('.wo-split-bar'),
        help: !!document.querySelector('.wo-sum-help'), tbl: !!document.querySelector('#woSplitTbl'),
        sheetTbl: document.querySelectorAll('#woSheet table.wo-split-tbl').length,
        btn: !!document.querySelector('#woSum .wo-split-btn')};
    }""")
    chk('본문 상단 큰 분할표 박스 없음(r183 그대로) — #woSplit · .wo-split-bar · .wo-sum-help · #woSplitTbl · 접기 버튼 없음 · #woSum 높이 %dpx · 요약 한 줄 "총 424매 설치 / 협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 )"' % slim['h'],
        slim['sum'] and slim['h'] < 60 and not slim['split'] and not slim['bar'] and not slim['help'] and not slim['tbl']
        and slim['sheetTbl'] == 0 and not slim['btn']
        and '총 424매 설치' in slim['line'] and '협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 )' in slim['line'], slim)

    # ---------- 4) 플로팅 접힘(첫 방문 기본) ----------
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(300)
    f0 = pg.evaluate(FLOAT_JS)
    tp = pg.evaluate("""() => { const tg = document.querySelector('#woSplitFloat .wof-toggle'); const r = tg.getBoundingClientRect();
      const hit = document.elementFromPoint(Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2));
      const login = document.querySelector('#btnLogin'); const lr = login.getBoundingClientRect();
      const hit2 = document.elementFromPoint(Math.round(lr.left + lr.width / 2), Math.round(lr.top + lr.height / 2));
      const mayCover = (el) => !!(el && el.closest && el.closest('#woSplitFloat'));
      return {hitToggle: !!(hit && hit.closest && hit.closest('.wof-toggle')), loginCovered: mayCover(hit2), loginTop: Math.round(lr.top),
              tabHit: (() => { const nav = document.querySelector('nav.site-nav'); const nr = nav.getBoundingClientRect(); const h3 = document.elementFromPoint(Math.round(nr.left + nr.width / 2), Math.round(nr.top + nr.height / 2)); return mayCover(h3); })()};
    }""")
    ok0 = bool(f0)
    chk('플로팅 기본 = 접힘 — 화면 최상단 우측(fixed · top 8px · right 12px · z-index 66 · box.right = 화면폭−12 = %d) · 컴팩트 토글만(폭 %d · 높이 %d) · 글자 "%s"' % (f0['vw'] - 12, f0['box']['w'], f0['box']['h'], f0['toggleTxt']),
        ok0 and f0['cls'] == 'wo-float collapsed' and not f0['hidden'] and f0['pos'] == 'fixed' and f0['top'] == '8px' and f0['right'] == '12px' and f0['z'] == '66'
        and f0['box']['t'] == 8 and f0['box']['r'] == f0['vw'] - 12 and f0['box']['w'] <= 140 and f0['box']['h'] <= 44
        and f0['toggleTxt'] == '◀ 📦 묶음 분할' and f0['toggleDisp'] != 'none' and f0['toggleExp'] == 'false'
        and f0['rows'] == 0 and f0['lsOpen'] is None and f0['lsSel'] is None, f0)
    chk('접힘 — 패널은 우측으로 접혀 자리 차지 없음(visibility:hidden · opacity 0 · transform scaleX0 · position:absolute) · 칩 5개는 패널 안에만(해제·6등분·5등분·4등분·3등분 · 모두 aria-pressed=false)',
        f0['panelVis'] == 'hidden' and f0['panelOp'] == '0' and f0['panelTr'] == 'matrix(0, 0, 0, 1, 0, 0)' and f0['panelPos'] == 'absolute'
        and f0['chips'] == ['해제||true', '6등분|6|false', '5등분|5|false', '4등분|4|false', '3등분|3|false'], f0)
    chk('접힘 — admin-docs 머리말(.site-header)은 relative(비 sticky) · 머리말 top %d = 플로팅 bottom %d + 6 (겹침 0) · 본문(.main) padding-top %s(26px) · body padding-top %s = --wof-space %s (= 토글 높이 + 14)' % (
            f0['hdrTop'], f0['box']['b'], f0['mainPad'], f0['bodyPad'], f0['wofSpace']),
        f0['hdrPos'] == 'relative' and f0['hdrTop'] == f0['box']['b'] + 6 and f0['bodyPad'] == '%dpx' % (f0['box']['h'] + 14)
        and f0['wofSpace'] == '%dpx' % (f0['box']['h'] + 14) and f0['mainPad'] == '26px' and f0['hdrTop'] >= f0['box']['b'], f0)
    chk('접힘 — 토글 가운데 elementFromPoint = 토글 itself(누를 수 있음) · 로그인 버튼 · 상단 탭 가리지 않음',
        tp['hitToggle'] and not tp['loginCovered'] and not tp['tabHit'] and tp['loginTop'] >= f0['box']['b'] + 6, (tp, f0['box'], f0['hdrTop']))
    shot(pg, 'local_admin-docs_r184_collapsed_top.png')

    # ---------- 5) 펼침 클릭 ----------
    pg.click('#woSplitFloat .wof-toggle')
    pg.wait_for_timeout(500)
    f1 = pg.evaluate(FLOAT_JS)
    chk('펼침 클릭 — 패널 표시(visibility:visible · opacity 1 · transform matrix(1,0,0,1,0,0)) · 폭 %d · top %d · right %d · 우측 고정(right = vw−12) · 우측 기준 좌측으로 펼침(panel.left %d < 접힘 토글 left %d)' % (
            f1['panel']['w'], f1['panel']['t'], f1['panel']['r'], f1['panel']['l'], f0['toggle']['l']),
        f1['cls'] == 'wo-float open' and f1['panelVis'] == 'visible' and f1['panelOp'] == '1' and f1['panelTr'] == 'matrix(1, 0, 0, 1, 0, 0)'
        and f1['panelPos'] == 'static' and f1['panel']['w'] == 560 and f1['panel']['t'] == 8 and f1['panel']['r'] == f1['vw'] - 12
        and f1['panel']['r'] == f0['toggle']['r'] and f1['panel']['l'] == f1['panel']['r'] - 560 and f1['panel']['l'] < f0['toggle']['l']
        and f1['panelOrigin'] == '%dpx 0px' % f1['panel']['w'], f1)
    chk('펼침 — transform-origin = 우측 상단(%s) · 접힘 토글 숨김 · "▶ 접기" 버튼 표시 · 칩 5개(해제·6등분·5등분·4등분·3등분) · 협회설치 월 177·화 156·수 91 · 안내문 · localStorage seosan.woSplitOpen = "1"' % f1['panelOrigin'],
        f1['panelOrigin'] == '%dpx 0px' % f1['panel']['w'] and f1['toggleDisp'] == 'none' and f1['closeTxt'] == '▶ 접기' and f1['closeDisp'] == 'flex'
        and f1['chips'] == ['해제||true', '6등분|6|false', '5등분|5|false', '4등분|4|false', '3등분|3|false']
        and '협회설치 · 월 177매 · 화 156매 · 수 91매' in f1['txt'] and '6등분 · 5등분 · 4등분 · 3등분 중 하나를 체크하면' in f1['txt']
        and f1['lsOpen'] == '1' and f1['rows'] == 0 and f1['sel'] == 0, f1)
    chk('펼침 — 머리말 top %d ≥ 패널 bottom %d (겹침 0) · body padding-top %s = --wof-space %s = 패널 높이 %d + 14 · .main padding-top %s' % (
            f1['hdrTop'], f1['panel']['b'], f1['bodyPad'], f1['wofSpace'], f1['panel']['h'], f1['mainPad']),
        f1['hdrTop'] >= f1['panel']['b'] and f1['bodyPad'] == '%dpx' % (f1['panel']['h'] + 14)
        and f1['wofSpace'] == '%dpx' % (f1['panel']['h'] + 14) and f1['mainPad'] == '26px', f1)
    shot(pg, 'local_admin-docs_r184_expanded_top.png')

    # ---------- 6) 등분 선택 → 묶음 경계 (펼친 플로팅 바에서) ----------
    EXPEC = {
        '6': {'days': {'월': [30, 59, 89, 118, 148, 177], '화': [26, 52, 78, 104, 130, 156], '수': [15, 30, 46, 61, 76, 91]}, 'sel': 6},
        '5': {'days': {'월': [35, 71, 106, 142, 177], '화': [31, 62, 94, 125, 156], '수': [18, 36, 55, 73, 91]}, 'sel': 5},
        '4': {'days': {'월': [44, 89, 133, 177], '화': [39, 78, 117, 156], '수': [23, 46, 68, 91]}, 'sel': 4},
        '3': {'days': {'월': [59, 118, 177], '화': [52, 104, 156], '수': [30, 61, 91]}, 'sel': 3},
    }
    for n in ('6', '5', '4', '3'):
        pg.click('#woSplitFloat [data-wosplitn="%s"]' % n)
        pg.wait_for_timeout(500)
        mk = pg.evaluate(MARKS_JS)
        fl = pg.evaluate(FLOAT_JS)
        want = [t for d in ('월', '화', '수') for t in EXPEC[n]['days'][d]]
        got = [m['t'] for m in mk['marks']]
        chk('펼친 플로팅 바 %s등분 클릭 → 플로팅 표 %s행 강조(.ws-sel) · 표 안 📦 묶음 경계 %d행 · 목표 %s · 누적 일치(어긋남 %d) · 켜진 칩 active · localStorage=%s · 접힘 토글 글자 "◀ 📦 %s등분" · 펼침 유지 · 머리말 겹침 0' % (
                n, EXPEC[n]['sel'], len(want), want, len(mk['bad']), n, n),
            got == want and not mk['bad'] and fl['rows'] == EXPEC[n]['sel'] and fl['sel'] == EXPEC[n]['sel'] and mk['nEnd'] == len(want)
            and all(m['prevEnd'] for m in mk['marks'])
            and ('%s등분|%s|true' % (n, n)) in fl['chips'] and fl['lsSel'] == n and fl['lsOpen'] == '1'
            and fl['toggleTxt'] == '◀ 📦 %s등분' % n and fl['cls'] == 'wo-float open'
            and fl['hdrTop'] >= fl['panel']['b'] and fl['wofSpace'] == '%dpx' % (fl['panel']['h'] + 14),
            (got, mk['bad'], fl['rows'], fl['sel'], mk['nEnd'], fl['toggleTxt']))
        if n == '6':
            chk('6등분(6묶음) 경계 문구 — 첫 행 "📦 1묶음 끝 (30매 / 29.5매) · 월" · 6번째 월 "📦 6묶음 끝 — 월요일 전체 177매"',
                mk['marks'][0]['txt'].startswith('📦 1묶음 끝 (30매 / 29.5매) · 월') and '월요일 전체 177매' in mk['marks'][5]['txt'],
                (mk['marks'][0]['txt'], mk['marks'][5]['txt'] if len(mk['marks']) > 5 else None))
            shot(pg, 'local_admin-docs_r184_expanded_sel6.png')
    # 켜진 칩 다시 누르면 해제 · 해제 칩
    pg.click('#woSplitFloat [data-wosplitn="3"]')
    pg.wait_for_timeout(400)
    chk('켜진 칩(3등분) 다시 누르면 해제 — 경계 0행 · 플로팅 표 0행 · localStorage 삭제 · 접힘 토글 글자 "◀ 📦 묶음 분할"',
        pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0
        and pg.evaluate("document.querySelectorAll('#woSplitFloat tbody tr').length") == 0
        and pg.evaluate("localStorage.getItem('seosan.woSplitSel')") is None
        and pg.evaluate("document.querySelector('#woSplitFloat .wof-toggle').textContent.trim()") == '◀ 📦 묶음 분할')
    pg.click('#woSplitFloat [data-wosplitn="5"]')
    pg.wait_for_timeout(400)
    pg.click('#woSplitFloat [data-wosplitn=""]')
    pg.wait_for_timeout(400)
    chk('해제 칩 — 경계 0행 · 플로팅 표 0행 · 선택 없음',
        pg.evaluate("localStorage.getItem('seosan.woSplitSel')") is None
        and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0
        and pg.evaluate("document.querySelectorAll('#woSplitFloat tbody tr').length") == 0)

    # ---------- 7) 접힘 클릭 — 선택·경계 유지 ----------
    pg.click('#woSplitFloat [data-wosplitn="6"]')  # 6등분 선택 (플로팅 패널은 세로로 커짐)
    pg.wait_for_timeout(450)
    f_pre = pg.evaluate(FLOAT_JS)
    pg.click('#woSplitFloat .wof-close')
    pg.wait_for_timeout(500)
    f2 = pg.evaluate(FLOAT_JS)
    mk2 = pg.evaluate(MARKS_JS)
    chk('"▶ 접기" 클릭 → 다시 컴팩트 토글만(폭 %d · 높이 %d · top 8 · right 12) · 패널 scaleX0/hidden · localStorage seosan.woSplitOpen = "0" · 토글 글자 "◀ 📦 6등분"' % (f2['box']['w'], f2['box']['h']),
        f2['cls'] == 'wo-float collapsed' and f2['box']['r'] == f2['vw'] - 12 and f2['box']['t'] == 8 and f2['box']['h'] <= 44
        and f2['box']['w'] == f2['toggle']['w'] and f2['panelVis'] == 'hidden' and f2['panelTr'] == 'matrix(0, 0, 0, 1, 0, 0)'
        and f2['lsOpen'] == '0' and f2['toggleTxt'] == '◀ 📦 6등분' and f2['toggleDisp'] != 'none' and f2['closeDisp'] != 'none' and f2['panelPos'] == 'absolute', f2)
    chk('접힘 상태에서도 6등분 선택(localStorage seosan.woSplitSel="6") · 표 안 📦 묶음 경계 18행 유지 · 경계선 18행 · 머리말 top %d = 토글 bottom %d + 6 · body padding-top %s = 높이 + 14' % (f2['hdrTop'], f2['box']['b'], f2['bodyPad']),
        f2['lsSel'] == '6' and len(mk2['marks']) == 18 and mk2['nEnd'] == 18 and not mk2['bad']
        and f2['hdrTop'] == f2['box']['b'] + 6 and f2['bodyPad'] == '%dpx' % (f2['box']['h'] + 14) and f2['wofSpace'] == '%dpx' % (f2['box']['h'] + 14)
        and f2['mainPad'] == '26px', (f2['lsSel'], len(mk2['marks']), mk2['nEnd'], f2['hdrTop'], f2['bodyPad']))
    shot(pg, 'local_admin-docs_r184_collapsed_sel6.png')

    # ---------- 8) 스크롤한 본문에서 펼침/접힘 — 보던 자리 유지 ----------
    pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); for (const t of trs) { if (t.textContent.indexOf('운산나들목A1') >= 0) { t.scrollIntoView({block: 'center'}); break; } } }")
    pg.wait_for_timeout(400)
    a0 = anchor_js(pg)
    pg.click('#woSplitFloat .wof-toggle')
    pg.wait_for_timeout(500)
    a1 = anchor_js(pg)
    f3 = pg.evaluate(FLOAT_JS)
    dH = f_pre['panel']['h'] - f2['box']['h']
    chk('스크롤한 상태에서 펼침 — 보던 자리(%s) 그대로 · scrollY %d → %d (차이 %d = 펼침 높이 − 접힘 높이) · 패널은 화면 최상단(top %d · right %d) 고정 · 머리말 화면 밖(bottom %d)' % (
            a0['row'], a0['y'], a1['y'], a1['y'] - a0['y'], f3['panel']['t'], f3['panel']['r'], f3['hdrBottom']),
        a0['row'] == a1['row'] and a0['row'].startswith('운산나들목') and (a1['y'] - a0['y']) == dH
        and f3['panel']['t'] == 8 and f3['panel']['r'] == f3['vw'] - 12 and f3['hdrBottom'] < 0 and f3['cls'] == 'wo-float open', (a0, a1, dH, f3['panel']))
    shot(pg, 'local_admin-docs_r184_scrolled_expanded.png')
    pg.click('#woSplitFloat .wof-close')
    pg.wait_for_timeout(500)
    a2 = anchor_js(pg)
    chk('스크롤한 상태에서 접힘 — 보던 자리(%s) 그대로 · scrollY %d → %d (차이 %d)' % (a0['row'], a1['y'], a2['y'], a2['y'] - a1['y']),
        a2['row'] == a0['row'] and a2['y'] == a0['y'], (a0, a2))

    # ---------- 9) 새로고침 유지 ----------
    pg.evaluate("window.scrollTo(0,0)")
    pg.click('#woSplitFloat .wof-toggle')
    pg.wait_for_timeout(450)
    pg.reload(wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(400)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(700)
    f4 = pg.evaluate(FLOAT_JS)
    mk4 = pg.evaluate(MARKS_JS)
    chk('새로고침 후 — 펼침 상태 유지(open · 패널 표시 · 폭 560 · 6등분 표 6행 강조) · 6등분 선택 유지 · 경계 18행 · 머리말 겹침 0',
        f4['cls'] == 'wo-float open' and f4['panelVis'] == 'visible' and f4['panel']['w'] == 560 and f4['rows'] == 6 and f4['sel'] == 6
        and f4['lsOpen'] == '1' and f4['lsSel'] == '6' and len(mk4['marks']) == 18 and f4['hdrTop'] >= f4['panel']['b'] and f4['panel']['t'] == 8,
        (f4['cls'], f4['rows'], f4['lsOpen'], f4['lsSel'], len(mk4['marks'])))
    pg.click('#woSplitFloat .wof-close')
    pg.wait_for_timeout(450)
    pg.reload(wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(400)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(700)
    f5 = pg.evaluate(FLOAT_JS)
    chk('새로고침 후 — 접힘 상태 유지(컴팩트 토글 · 글자 "◀ 📦 6등분" · 패널 hidden) · 6등분 경계 18행 그대로',
        f5['cls'] == 'wo-float collapsed' and f5['lsOpen'] == '0' and f5['toggleTxt'] == '◀ 📦 6등분' and f5['panelVis'] == 'hidden'
        and f5['lsSel'] == '6' and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 18, f5)

    # ---------- 10) 인쇄 ----------
    pg.click('#woSplitFloat .wof-toggle')
    pg.wait_for_timeout(450)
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
        bodyPad: getComputedStyle(document.body).paddingTop, mainPad: getComputedStyle(document.querySelector('main.main')).paddingTop,
        hdrPos: getComputedStyle(document.querySelector('.site-header')).position, sheetVis: cs(document.querySelector('#woSheet')).visibility};
    }""")
    chk('인쇄(@media print + body.print-wo) — 플로팅 숨김(display:none · visibility:hidden) · body padding-top 0 · .main 26px · 머리말 static · 📦 묶음 경계 18행 유지(#fff7e6 · 점선 #b45309) · 파란 글씨 rgb(29,78,216) · 빨간 글씨 rgb(220,38,38) 유지',
        pr['float'] == 'none' and pr['floatVis'] == 'hidden' and pr['marks'] == 18
        and pr['markBg'] == 'rgb(255, 247, 230)' and pr['markBorder'] == 'rgb(180, 83, 9) dashed' and pr['endBorder'] == 'rgb(180, 83, 9) solid'
        and pr['blue'] == 'rgb(29, 78, 216)' and pr['blueCo'] == 'rgb(29, 78, 216)' and pr['red'] == 'rgb(220, 38, 38)' and pr['redCo'] == 'rgb(220, 38, 38)'
        and pr['bodyPad'] == '0px' and pr['mainPad'] == '26px' and pr['hdrPos'] == 'static' and pr['sheetVis'] == 'visible', pr)
    shot(pg, 'local_admin-docs_r184_print6.png')
    pg.evaluate("document.body.classList.remove('print-wo')")
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(200)

    chk('admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()

    # ---------- 11) 합성 — 게시위치(admin-loc) 운산나들목 A → B ----------
    syn = copy.deepcopy(box)
    st = syn['row']['state']
    tpl = None
    for a in st['apps']:
        if a['id'] == 'BM-261224-132':
            tpl = a
            break
    if tpl is not None:
        na = copy.deepcopy(tpl)
        na['id'] = 'BM-261224-992'
        na['company'] = '검증용(합성)'
        na['advertiser'] = '검증용(합성)'
        na['text'] = 'r184 운산나들목 순서 확인(합성)'
        # B 동을 A 동보다 먼저 배정해 둔다 — 설치코스는 A → B 로 나와야 한다
        na['assignedPlaces'] = [{'pid': 'P30', 'qty': 1, 'slot': 'B2', 'stage': 1}, {'pid': 'P30', 'qty': 1, 'slot': 'B1', 'stage': 1},
                                {'pid': 'P30', 'qty': 1, 'slot': 'A4', 'stage': 1}, {'pid': 'P30', 'qty': 1, 'slot': 'A1', 'stage': 1}]
        na['placements'] = ['P30']
        na['assignedTo'] = 'P30'
        na['qty'] = 4
        na['awardedQty'] = 4
        na['delivered'] = False
        na['locPrep'] = False
        na.pop('locPrepAt', None)
        na.pop('missingSlots', None)
        na.pop('missingSlotsKeys', None)
        st['apps'].append(na)
        ctx4, pg4, errs4 = new_page(browser, syn)
        pg4.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
        wait_sync(pg4)
        pg4.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg4.wait_for_timeout(500)
        rr = pg4.evaluate("(id) => SEOSAN_VERIFY.locRows(id)", 'BM-261224-992')
        places = [(x.get('name') or x.get('locName') or '') + (x.get('slot') or '') for x in rr]
        pg4.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", 'BM-261224-992')
        pg4.wait_for_timeout(250)
        dom = pg4.evaluate("() => Array.from(document.querySelectorAll('#locDetail table.loc-table tbody tr')).map(tr => tr.children[2].innerText.replace(/\\s+/g, ' ').trim())")
        want = ['운산나들목A1', '운산나들목A4', '운산나들목B1', '운산나들목B2']
        chk('합성 게시위치(메모리 복사본만 — 공용 DB 무변경) — 운산나들목 B2·B1·A4·A1 로 뒤섞어 배정해도 설치코스는 A1 → A4 → B1 → B2 (A → B · locRows · 화면 DOM 같은 순서)',
            places == want and dom == want, (places, dom))
        shot(pg4, 'local_admin-loc_r184_syn_unsan.png')
        chk('합성 게시위치 콘솔 오류 0', len(errs4) == 0, errs4[:3])
        ctx4.close()
    else:
        chk('합성 게시위치 준비 — BM-261224-132 템플릿', False, '템플릿 없음')

    # ---------- 12) 게시위치 이번 주 회귀 ----------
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
    print('\n=== r184 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
