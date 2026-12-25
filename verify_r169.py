# -*- coding: utf-8 -*-
"""r169 검증 — 홈페이지에서 가산점(추첨 가중치) 코드·UI 전부 제거.

    python3 seosan-banner-lottery/multipage/verify_r169.py

[정적]
 1) 캐시 버스터 전 페이지(33개) 20261225r169 · 구버전(20261225r168) 잔존 0
 2) app.js — 가산점·가중치 식별자/문구 0건 · weightedShuffle 없음 · drawEngine 은 같은 확률 shuffle
 3) 명단 확인 도장 v2(SBL-ROSTER-v2 · 가중치 칸 없음) · rosterVer 2 · 이전 도장 대조 안내
 4) APPROVAL_TEAMS 3개 팀(가산점관리팀 없음) · PERM_ROLES 4열 · PERM_PAGES 회원관리
 5) HTML 33개 — '가산'/'가중치' 0건 · 삭제된 패널 id 0건 · 회원관리 서브탭 · 3개 팀 안내 · style.css 정리
 6) README r169 절 · docs/releases-r169.md · r168 작업지시서 순서(WORK_ORDER_SEQ 108) 유지
[동작 — Chromium, 로컬 서버, 공용 DB 읽기 전용(응답 주입 · 비GET 차단)]
 7) 주요 9페이지 + 전체 33페이지 — '가산'/'가중치' 텍스트 0건 · 콘솔 오류 0건
 8) admin-members — 가산점 패널 없음(협회 등록 회원사·신규 회원·제재만) · admin-roles — 권한 매트릭스 4열
 9) 추첨 시뮬레이션 — executeDraw 정상 실행 · 새 추첨 기록 rosterVer 2 · grants 없음 · 로그에 가산점 없음
    · 같은 시드 재계산 '검증 일치' · 명단 도장 대조 '명단 그대로'
10) 가산점 없는 같은 확률 추첨 — 같은 조건 두 접수 60시드 승률 균등 · 옛 가산점 필드 있어도 결과 동일
11) 공용 DB version 변경 없음(읽기 전용)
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

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261225r169'
OLD = '20261225r168'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r169')
STATE_ROW = [None]
V0 = [None]

MAIN_PAGES = ['index', 'guide', 'apply', 'mypage', 'admin-draw', 'admin-members', 'admin-grades', 'admin-roles', 'admin-system']
BONUS_TOKENS = ['가산점', '가산 ', '보너스', 'bonusCaps', 'bonusCap', 'BONUS_CAP', 'GRANT_LIMIT', 'grantLimit', 'grantCap',
                'drawWeight', 'urgentStateOf', 'urgentDateInText', 'urgentGrants', 'urgentGrant', 'urgentWeightOf',
                'setUrgentGrant', 'renderUrgentGrantPanel', 'renderUrgentHint', 'urgentHint', 'urgentCandidateList',
                'assocFixed', 'assocGrants', 'assocGrant', 'assocRate', 'assocBonus', 'assocMemberList',
                'weightedShuffle', 'grantSumChipHTML', 'grantListOf', 'grantSumPct', 'grantSummary', 'grantEntryList',
                'canGrantBonus', 'canEditBonusCaps', 'isBonusManagerNow', 'renderBonusCapPanel', 'renderGrantPanel',
                'renderGrantLimitPanel', 'renderAssocFixedPanel', 'checkGrantPct', 'myGrantLimit', 'grantBadgeHTML',
                'grantChipsHTML', 'grantOptionsHTML', 'grantIndexOf', 'grantRecOf', 'grantWhoTxt', 'applyGrantPermLock',
                'saveBonusCaps', 'resetBonusCaps', 'setBonusCap', 'grantLimitMeta', 'grantLimitOf', 'urgentGrantOf',
                'urgentGrantPctOf', 'urgentGrantsOf', 'grantSummaryOf', 'grantSumHTML', 'lastUrgentCount']


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_version():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version', headers=h)
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['version'] if rows else None


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def ver_of(f):
    s = open(f, encoding='utf-8').read()
    return re.findall(r'\?v=([0-9a-z]+)', s)


def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad, old = [], []
    for f in pages:
        vs = ver_of(f)
        if vs and any(v != VER for v in vs):
            bad.append((os.path.basename(f), sorted(set(vs))))
        if OLD in open(f, encoding='utf-8').read():
            old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개) %s' % VER, len(pages) == 33 and not bad, (len(pages), bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % OLD, not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r169.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r169.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''

    hit = [(t, app.count(t)) for t in BONUS_TOKENS if app.count(t) > 0]
    chk('app.js — 가산점·가중치 코드/문구 0건 (%d개 토큰)' % len(BONUS_TOKENS), not hit, hit[:8])
    chk('app.js — 가중치 추첨(weightedShuffle) 없음 · drawEngine 이 같은 확률 shuffle 사용',
        'weightedShuffle' not in app and 'Math.pow(rnd()' not in app
        and "function drawEngine(pool, seedStr, weekOpt, engineName, opts) {" in app)
    d0 = app.find('function drawEngine(')
    d1 = app.find('\n  }', d0)
    seg = app[d0:d1]
    chk('drawEngine — shuffle() 로 1·2·3지망 배정(4곳) · stat 에 가산점 집계 필드 없음',
        seg.count('shuffle(') >= 5 and 'urgent' not in seg and 'assoc' not in seg and 'grant' not in seg
        and 'slotMiss: 0, makerBlock: 0 };' in seg, (seg.count('shuffle('), 'urgent' in seg, 'assoc' in seg))
    chk('추첨 로그 — 가산점 줄([01.75]·[01.78]) 없음 · 추첨 기록 grants 없음',
        "'[01.75]'" not in app and "'[01.78]'" not in app and 'grants = {' not in app and 'drawId + \' — 부여자별' not in app)

    chk('명단 확인 도장 v2 — SBL-ROSTER-v2 · 가중치 칸 없음 · rosterVer 2 · 이전 도장 대조 안내',
        "'SBL-ROSTER-v2\\n'" in app and 'function drawRosterText(pool) {' in app and 'w.toFixed(3)' not in app
        and 'rosterVer: 2' in app and 'draw.rosterVer !== 2' in app)

    at = app.find('var APPROVAL_TEAMS = [')
    atb = app[at:app.find('];', at)]
    teams = re.findall(r"k: '(\w+)'", atb)
    pr = app.find('var PERM_ROLES = [')
    prb = app[pr:app.find('];', pr)]
    proles = re.findall(r"k: '(\w+)'", prb)
    chk('APPROVAL_TEAMS — 승인팀 3개(event·official·political)만 · bonus 없음 / PERM_ROLES 4열',
        teams == ['event', 'official', 'political'] and 'bonus' not in atb,
        (teams, 'bonus' in atb))
    chk('PERM_ROLES 4열 · PERM_PAGES 회원관리 라벨 · bonus/bonusCap 항목 없음',
        proles == ['event', 'official', 'political', 'proxy_staff']
        and "{ k: 'members', page: 'admin-members', label: '회원관리' }" in app
        and 'bonusCap' not in prb, proles)

    chk('유지 규칙 — 공문·행사 우선·친환경·세부위치·인접 택1·외곽 후순위·위치지정 그대로',
        'isEventApproved' in app and 'outerPostPids' in app and 'function adjClash' in app
        and 'ecoLeft[p.id] = Math.ceil(avail.length * 0.3)' in app and 'slotFor(a, pid)' in app
        and 'designatedOnly' in app and 'makeBlock' not in app)

    html_hit = []
    ids = ['urgentHint', 'grantLimitPanel', 'urgentGrantPanel', 'assocFixedPanel', 'grantLimitTable', 'urgentGrantTable',
           'bonusCapTable', 'roleBonusChips', 'assocFixedBox', 'assocFixedInput']
    for f in pages:
        s = open(f, encoding='utf-8').read()
        if '가산' in s or '가중치' in s:
            html_hit.append((os.path.basename(f), '가산'))
        for i in ids:
            if ('id="' + i + '"') in s:
                html_hit.append((os.path.basename(f), i))
    chk('HTML 33개 — 가산/가중치 문구 0건 · 삭제된 패널 id 0건', not html_hit, html_hit[:6])

    am = open(os.path.join(ROOT, 'admin-members.html'), encoding='utf-8').read()
    ar = open(os.path.join(ROOT, 'admin-roles.html'), encoding='utf-8').read()
    ag = open(os.path.join(ROOT, 'admin-grades.html'), encoding='utf-8').read()
    chk('admin-members — 회원관리 서브탭 · 협회 등록 회원사/신규회원/비밀번호/제재 패널 유지 · 가산점 패널 없음',
        '👥 회원 관리</a>' in am and 'id="assocPanel"' in am and 'id="memberPendingPanel"' in am
        and 'id="pwAdminPanel"' in am and '제재(페널티) 현황' in am
        and 'id="grantLimitPanel"' not in am and 'id="urgentGrantPanel"' not in am)
    chk('admin-roles — 3개 팀 안내 · 권한 매트릭스 · 회원 추천 가산점 패널 없음',
        '3개 팀' in ar and 'id="permMatrixPanel"' in ar and 'id="roleQuotaPanel"' in ar
        and 'id="assocFixedPanel"' not in ar and '네 열입니다' in ar)
    chk('admin-grades — 회원 등급(일반광고주·광고대행사·협회직원) 유지 · 추천 가산점 문구 없음',
        'id="gradesTable"' in ag and '일반광고주' in ag and '광고대행사' in ag and '협회직원' in ag and '가산' not in ag)
    chk('style.css — grant-chip/urgent-badge/grant-chips 규칙 삭제 · b-purple 등 공용 스타일 유지',
        'grant-chip' not in css and 'urgent-badge' not in css and 'urgent-row' not in css and 'grant-chips' not in css
        and '.b-purple{' in css)

    wq = app.find('var WORK_ORDER_SEQ = [')
    wqb = app[wq:app.find('];', wq)]
    items = re.findall(r"'([^']+)'", wqb)
    chk('r168 작업지시서 순서 유지 — WORK_ORDER_SEQ 108개 · 의료원사거리 → 석림육교 → 의료원담장 → 애향삼거리',
        len(items) == 108 and items.index('석림육교') + 1 == items.index('의료원담장') == items.index('애향삼거리') - 1
        and 'var EXCEL_SEED_REV = 9;' in app, len(items))
    chk('README r169 절 · docs/releases-r169.md · 가산점 제거 안내',
        ('r169 개정' in readme) and (VER in readme) and ('r169' in reldoc) and ('가산점' in reldoc)
        and ('rosterVer' in reldoc or 'SBL-ROSTER-v2' in reldoc) and ('추첨 가산점 없음' in readme))


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


class Ctx:
    def __init__(self, browser):
        self.browser = browser
        self.blocked = []

    def open(self, route_state=None):
        ctx = self.browser.new_context(viewport={'width': 1440, 'height': 1000})
        state_row = route_state or STATE_ROW[0]
        blocked = self.blocked

        def route_st(route):
            rq = route.request
            if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
                route.fulfill(status=200, content_type='application/json',
                              body=json.dumps([state_row], ensure_ascii=False))
            elif rq.method != 'GET' and '/rest/v1/' in rq.url:
                blocked.append(rq.method + ' ' + rq.url.split('?')[0])
                route.fulfill(status=200, content_type='application/json', body='[]')
            else:
                route.continue_()
        ctx.route('**/rest/v1/**', route_st)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        return ctx, pg, errs


def behavior(browser, base):
    # ---------- 1) 주요 페이지 — 공용 DB 상태 주입(읽기 전용) ----------
    c1 = Ctx(browser)
    ctx, pg, errs = c1.open()
    pg.goto(base + 'admin-draw.html', wait_until='domcontentloaded')
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online; }", timeout=30000)
    except Exception:
        pass
    sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
    src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
    chk('admin-draw 로드 — app.js?v=%s · 공용 상태(읽기 전용 주입) 연결 · version %s' % (VER, V0[0]),
        (VER in (src or '')) and bool(sync.get('online')) and sync.get('version') == V0[0], (src, sync))

    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(600)
    for page in MAIN_PAGES:
        pg.goto(base + page + '.html', wait_until='domcontentloaded')
        try:
            pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online; }", timeout=30000)
        except Exception:
            pass
        pg.wait_for_timeout(500)
        info = pg.evaluate("""() => {
          const t = document.body.innerText;
          return { gas: t.includes('가산'), gajung: t.includes('가중치'), len: t.length,
            badIds: ['urgentHint','grantLimitPanel','urgentGrantPanel','assocFixedPanel','grantLimitTable','urgentGrantTable','bonusCapTable','roleBonusChips'].filter(id => document.getElementById(id)),
            src: (document.querySelector('script[src*="assets/app.js"]') || {}).src || '' };
        }""")
        chk('%s.html — 가산/가중치 텍스트 0건 · 삭제 패널 0개 · app.js r169 · 콘솔 오류 0' % page,
            (not info['gas']) and (not info['gajung']) and (not info['badIds']) and (VER in info['src']) and len(errs) == 0,
            (info['gas'], info['gajung'], info['badIds'], errs[:3]))
        errs.clear()
        if page in ('admin-members', 'admin-roles', 'admin-draw', 'apply', 'guide'):
            shot(pg, 'local_%s.png' % page)
        if page == 'admin-members':
            m = pg.evaluate("""() => ({ sub: Array.from(document.querySelectorAll('#adminSub a')).map(a => a.textContent.trim()),
              assoc: document.querySelectorAll('#assocTable tbody tr').length,
              penalty: !!document.getElementById('adminPenaltyTable'),
              hasGrantPanel: !!document.getElementById('grantLimitPanel') || !!document.getElementById('urgentGrantPanel') })""")
            chk('admin-members 화면 — 서브탭 "회원 관리" · 협회 등록 회원사 %d줄 · 제재 현황 · 가산점 패널 없음' % m['assoc'],
                '👥 회원 관리' in m['sub'] and m['assoc'] > 0 and m['penalty'] and not m['hasGrantPanel'], m)
        if page == 'admin-roles':
            m = pg.evaluate("""() => ({ head: Array.from(document.querySelectorAll('#permMatrix thead th')).map(x => x.textContent.trim()),
              rows: document.querySelectorAll('#permMatrix tbody tr').length,
              cnt: (document.querySelector('#permRoleCountLabel') || {}).textContent || '' })""")
            chk('admin-roles 화면 — 권한 매트릭스 열 4개(행사·2주공문·정치행정·협회직원) · 17행 · 팀 4개 팀·직책',
                len(m['head']) == 5 and m['head'][1:] == ['🎪 행사승인팀', '📋 2주공문승인팀', '⚖️ 정치행정승인팀', '🛠️ 협회직원']
                and m['rows'] == 17 and m['cnt'] == '4', m)

    # ---------- 3) 가중치 없는 같은 확률 추첨 probe ----------
    probe_js = r"""() => {
      var V = window.SEOSAN_VERIFY;
      var pool = V.drawPool();
      if (!pool.length) return { error: 'pool empty' };
      var base = JSON.parse(JSON.stringify(pool[0]));
      var pids = V.placements().map(function (p) { return p.id; });
      function mk(id, pid, withOldBonus) {
        var x = JSON.parse(JSON.stringify(base));
        x.id = id; x.waitId = id; x.qty = 1; x.awardedQty = null; x.assignedPlaces = [];
        x.priority1 = [pid]; x.priority2 = []; x.priority3 = [];
        x.placements = [pid]; x.priority1Slots = []; x.priority2Slots = []; x.priority3Slots = [];
        x.designatedOnly = false; x.eco = false; x.eventApp = false; x.eventStatus = 'none'; x.polApp = false;
        x.maker = '검증업체'; x.oade = ''; x.company = '검증업체'; x.advertiser = '검증광고주';
        x.designatedOnly = false; x.eventVotes = [];
        if (withOldBonus) {
          x.urgentGrants = [{ pct: 5, role: 'chief', label: '지부장', name: '옛데이터', at: '' }];
          x.assocGrants = [{ pct: 5, role: 'staff', label: '협회직원', name: '옛데이터', at: '' }];
          x.roleBonusType = 'chief'; x.assocMember = true; x.grantCap = 5;
        } else { delete x.urgentGrants; delete x.assocGrants; }
        return x;
      }
      var eng = V.engineName();
      function probe(pid, seed, withOld) {
        var A = mk('PROBE-A', pid, false), B = mk('PROBE-B', pid, withOld);
        var r = V.drawEngine([A, B], seed, eng);
        return { a: !!r.out['PROBE-A'], b: !!r.out['PROBE-B'], keys: Object.keys(r.stat) };
      }
      var chosen = null, limited = false;
      for (var i = 0; i < pids.length && !chosen; i++) {
        var t = probe(pids[i], 'R169-PROBE0', false);
        if (t.a !== t.b) { chosen = pids[i]; break; }
        // 정원을 한 칸만 남긴다(한 자리 경합) — 한 칸만 남기고 나머지 칸 고장 표시
        V.oneSlotLeft(pids[i]);
        var tl = probe(pids[i], 'R169-PROBE0', false);
        if (tl.a !== tl.b) { chosen = pids[i]; limited = true; }
      }
      if (!chosen) return { error: 'no free slot pid' };
      var wa = 0, wb = 0, n = 60;
      var stKeys = [];
      for (var s = 0; s < n; s++) {
        var t2 = probe(chosen, 'R169-FAIR-' + s, false);
        if (t2.a) wa++; if (t2.b) wb++;
        stKeys = t2.keys;
      }
      // 옛 가산점 필드가 붙어 있어도 결과가 똑같은지 (10개 시드)
      var same = 0;
      for (var k = 0; k < 10; k++) {
        var X = probe(chosen, 'R169-IGN-' + k, false), Y = probe(chosen, 'R169-IGN-' + k, true);
        if (X.a === Y.a && X.b === Y.b) same++;
      }
      // 같은 시드 두 번 → 같은 결과
      var d1 = probe(chosen, 'R169-DET', false), d2 = probe(chosen, 'R169-DET', false);
      // 로스터 글자
      var rt = V.drawRosterText(pool).split('\n');
      var cols = rt.length > 1 ? rt[1].split('\t').length : -1;
      return { pid: chosen, limited: limited, wa: wa, wb: wb, n: n, same: same, det: (d1.a === d2.a && d1.b === d2.b),
        statKeys: stKeys, rosterHead: rt[0], rosterCols: cols,
        hasBonusStat: stKeys.some(function (k) { return /urgent|assoc|grant/i.test(k); }) };
    }"""
    pr = pg.evaluate(probe_js)
    if pr.get('error'):
        chk('같은 확률 추첨 probe', False, pr)
    else:
        chk('같은 조건 두 접수 60시드 승률 균등 — A %d승 · B %d승 (기준 12~48승)' % (pr['wa'], pr['wb']),
            12 <= pr['wa'] <= 48 and 12 <= pr['wb'] <= 48 and pr['wa'] + pr['wb'] == pr['n'], pr)
        chk('옛 가산점 필드(urgentGrants·assocGrants 등)가 붙어 있어도 추첨 결과가 같음 — 10/10 시드 동일',
            pr['same'] == 10 and pr['det'], (pr['same'], pr['det']))
        chk('추첨 stat — 가산점 집계 필드 없음 · 명단 도장 v2(%s) · 한 줄 %d칸(가중치 칸 없음)' % (pr['rosterHead'], pr['rosterCols']),
            (not pr['hasBonusStat']) and pr['rosterHead'] == 'SBL-ROSTER-v2' and pr['rosterCols'] == 6, pr)
    # ---------- 2) 추첨 시뮬레이션 (페이지 메모리 안에서만 · 공용 DB 쓰기 차단) ----------
    # (probe 가 게시대 칸을 한 칸만 남기며 바꿨을 수 있어 상태를 다시 받아 초기화한다)
    pg.goto(base + 'admin-draw.html', wait_until='domcontentloaded')
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online; }", timeout=30000)
    except Exception:
        pass
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(500)
    rid = pg.evaluate("(SEOSAN_VERIFY.drawPool()[0] || {}).round || ''")
    nPool = pg.evaluate("SEOSAN_VERIFY.drawPool().length")
    chk('추첨 대상 풀 — 이번 회차 추첨 대기 %d건 (round %s)' % (nPool, rid), nPool > 0)
    pg.evaluate("() => { window.__r169draw = window.SEOSAN_VERIFY.executeDraw(window.SEOSAN_VERIFY.drawPool()); }")
    try:
        pg.wait_for_function("(rid) => !!window.SEOSAN_VERIFY.drawOfRoundId(rid)", arg=rid, timeout=45000)
        pg.wait_for_timeout(1200)
        drew = pg.evaluate("""(rid) => { const d = window.SEOSAN_VERIFY.drawOfRoundId(rid);
          const logDom = document.querySelector('#drawLog') ? document.querySelector('#drawLog').innerText : '';
          const lines = (window.SEOSAN_VERIFY.drawLines() || []).join(' | ');
          return { id: d.id, awarded: d.awarded, losers: d.losers, seats: d.seats, rosterVer: d.rosterVer,
            hasGrants: Object.prototype.hasOwnProperty.call(d, 'grants'), logHas: d.log.includes('가산') || logDom.includes('가산') || lines.includes('가산'),
            logLines: d.log.split(' | ').length, sealed: !!d.poolSeal, sealCount: d.poolSealCount, hasLog75: d.log.includes('[01.75]') || d.log.includes('[01.78]') }; }""", rid)
        chk('추첨 실행 — %s · 당첨 %s건 / 낙첨 %s건 (합 %s건 = 풀 %d건) · 배정 %s매' % (drew['id'], drew['awarded'], drew['losers'], drew['awarded'] + drew['losers'], nPool, drew['seats']),
            drew['awarded'] > 0 and drew['awarded'] + drew['losers'] == nPool and drew['logLines'] >= 12, drew)
        chk('새 추첨 기록 — rosterVer 2 · 가산점 기록(grants·로그·수치) 0건 · 명단 도장 %s건' % drew['sealCount'],
            drew['rosterVer'] == 2 and (not drew['hasGrants']) and (not drew['logHas']) and (not drew['hasLog75']) and drew['sealed'], drew)
        pg.click('#btnVerify')
        pg.wait_for_timeout(1500)
        vr = pg.evaluate("document.querySelector('#verifyRes') ? (document.querySelector('#verifyRes').className + ' :: ' + document.querySelector('#verifyRes').textContent) : ''")
        chk('같은 시드로 재계산·검증 — "검증 일치"', 'res show ok' in vr and '검증 일치' in vr, vr[:200])
        pg.click('#btnSealCheck')
        pg.wait_for_timeout(1500)
        sr = pg.evaluate("document.querySelector('#sealRes') ? (document.querySelector('#sealRes').className + ' :: ' + document.querySelector('#sealRes').textContent) : ''")
        chk('명단 확인 도장 대조(v2) — "명단 그대로"', 'res show ok' in sr and '명단 그대로' in sr, sr[:200])
        chk('추첨 실행 동안 콘솔 오류 0', len(errs) == 0, errs[:4])
        errs.clear()
        shot(pg, 'local_draw_done.png')
    except Exception as e:
        chk('추첨 시뮬레이션 — executeDraw 완료', False, str(e)[:300])

    ctx.close()

    # ---------- 4) 전체 33페이지 — 가산 텍스트 0 · 콘솔 오류 0 ----------
    c2 = Ctx(browser)
    ctx2, pg2, errs2 = c2.open()
    bad_pages = []
    allp = sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(ROOT, '*.html')))
    for p in allp:
        pg2.goto(base + p + '.html', wait_until='domcontentloaded')
        try:
            pg2.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online; }", timeout=20000)
        except Exception:
            pass
        pg2.wait_for_timeout(300)
        r = pg2.evaluate("() => { const t = document.body.innerText; return { gas: t.includes('가산'), gajung: t.includes('가중치') }; }")
        if r['gas'] or r['gajung'] or errs2:
            bad_pages.append((p, r, errs2[:2]))
        errs2.clear()
    chk('전체 33페이지 — 가산/가중치 텍스트 0건 · 콘솔 오류 0건', not bad_pages, bad_pages[:5])
    ctx2.close()
    nblock = len(c1.blocked) + len(c2.blocked)
    kinds = sorted(set(x.split(' ')[0] for x in c1.blocked + c2.blocked))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        nblock > 0 and kinds == ['PATCH', 'POST'], (nblock, kinds))


def main():
    static_checks()
    v0 = None
    try:
        v0 = rest_version()
        row = rest_state()
        STATE_ROW[0] = row
        V0[0] = row['version']
        chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % (v0,), v0 == row['version'] and v0 >= 190)
    except Exception as e:
        chk('REST /lottery_state 읽기', False, e)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior(browser, base)
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass
    if v0 is not None:
        try:
            chk('읽기 전용 회귀 — 검증 중 공용 DB version 변경 없음', rest_version() == v0)
        except Exception as e:
            chk('읽기 전용 회귀', False, e)
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r169 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
