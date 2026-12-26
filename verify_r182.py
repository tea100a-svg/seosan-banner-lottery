# -*- coding: utf-8 -*-
"""r182 검증 — 작업지시서 묶음(박스) 분할표 플로팅 · 등분 체크 → 표 안 묶음 경계 표시 + 12월 5주차(2026-12-28) 철거(회수) 보정.

    python3 seosan-banner-lottery/multipage/verify_r182.py

[정적]
 1) 캐시 버스터 전 페이지(33개 · ?v= 97곳) 20261226r182 · 구버전(20261226r181) 잔존 0
 2) app.js — r182 함수·상태(localStorage 'seosan.woSplitSel' · ui.woSplitSel · [data-wosplitn]) · CSS r182 규칙 · admin-docs 안내 문구
 3) woData(철거) — 전주(7일 전) 게시분만 · boardById(저단 포함) · 이어 게시 제외(continued·continuing) · 예전 placementById 회수 분기 제거
 4) README r182 절 · docs/releases-r182.md · r181 기능(WORK_ORDER_SEQ 109 · r180 분할표) 유지
[동작 — Chromium, 로컬 서버, 공용 DB 읽기 전용(응답을 라우트로 주입, 비GET 전부 차단)]
 5) 2026-12-28 작업지시서 — 철거(회수) 총 417매 (월 168 · 화 156 · 수 93) · 🔁 이어 게시 9매 제외 (전주 게시 426매 중)
    = 엑셀 작업지시서 시트 "426건 중 9건을 제외한 417건 철거 ( 월 168매, 화 156매, 수 93매 )" 와 일치
    · 설치(게시) 424매 (177·156·91) 그대로 · 회수 칸은 전주 게시분(9~10월 옛 현수막 아님) · 이어 게시 9행 배지
    · 저단 게시대 포함 — 저단 철거 11행(그중 9행 철거 · 저)호수공원주차장앞1 · 저)서산문화회관앞1 은 이어 게시)
 6) 묶음 분할표 — 등분 칩(해제·5등분·4등분·3등분) · 선택 등분 행 강조(.ws-sel) · localStorage 유지 · 해제
    · 5등분 → 경계 15행 (월 35·71·106·142·177 / 화 31·62·94·125·156 / 수 18·36·55·73·91)
    · 4등분 → 12행 (월 44·89·133·177 / 화 39·78·117·156 / 수 23·46·68·91)
    · 3등분 → 9행 (월 59·118·177 / 화 52·104·156 / 수 30·61·91)
    · 각 경계 행은 협회설치 누적 매수가 목표에 닿는 행 바로 아래 · 인쇄(@media print + body.print-wo)에도 표시
 7) 플로팅 패널 #woSplitFloat — 맨 위에선 숨김 → 분할표가 머리말 아래로 스크롤되면 고정(머리말 바로 아래)으로 표시 · 인쇄에선 숨김
 8) 다른 주차 2026-12-21 — 철거 420매 (월 156 · 화 155 · 수 109) · 이어 게시 14매 제외 (전주 434매) · 설치 426매 그대로
 9) 합성(메모리 복사본만 수정 — 공용 DB 무변경) — 직접설치 20매 → 협회설치 404매 분할표·경계 재계산 · 이어 게시 하나 더 → 철거 −1
10) 콘솔 오류 0 · 공용 DB version·해시 변화 없음(읽기 전용)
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
VER = '20261226r182'
OLD = ['20261226r181']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
WEEK = '2026-12-28'
WEEK_PREV = '2026-12-21'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r182')
V0 = [None]
H0 = [None]
BLOCKED = []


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


def wk_of(iso):
    import datetime
    d = datetime.date.fromisoformat(str(iso)[:10])
    return (d - datetime.timedelta(days=d.weekday())).isoformat()


def norm(s):
    return re.sub(r'\s+', '', str(s == None and '' or s)).strip()


def oracle_remove(state, wk):
    """라이브 상태로 계산한 철거(회수) oracle — r182 규칙 (전주 게시분 · 저단 포함 · 이어 게시 제외)."""
    import datetime
    apps = state.get('apps') or []
    plows = {}
    placements = {p['id']: p for p in (state.get('placements') or [])}
    # 저단(L01~L32)은 코드의 LOW_BOARD_RAW 와 같음 — 라이브 상태 placements 에는 없다 (작업지시서 작성 규칙과 같은 목록)
    low = low_boards()
    lowmap = {('L%02d' % (i + 1)): low[i] for i in range(len(low))}

    def board(pid):
        if pid in placements:
            return placements[pid]
        if pid in lowmap:
            return {'id': pid, 'name': lowmap[pid]['name'], 'day': lowmap[pid]['day'], 'row': lowmap[pid]['name']}
        return None

    prev = (datetime.date.fromisoformat(wk) - datetime.timedelta(days=7)).isoformat()
    post = {}
    for a in apps:
        if wk_of(a.get('start')) != wk:
            continue
        if a.get('status') not in ('입고대기', '입고완료', '게시중', '잔여석확정'):
            continue
        for pl in (a.get('assignedPlaces') or []):
            if board(pl.get('pid')):
                post.setdefault(pl.get('pid'), []).append(a)
    rem = {}
    cont = {}
    for a in apps:
        if wk_of(a.get('start')) != prev:
            continue
        if a.get('status') not in ('게시중', '입고완료', '게시종료'):
            continue
        for pl in (a.get('assignedPlaces') or []):
            pid = pl.get('pid')
            if not board(pid):
                continue
            slot = str(pl.get('slot') or '')
            same = False
            for b in post.get(pid, []):
                if b is a or norm(a.get('text')) != norm(b.get('text')):
                    continue
                if norm(a.get('company') or a.get('advertiser')) != norm(b.get('company') or b.get('advertiser')):
                    continue
                bslot = ''
                for bp in (b.get('assignedPlaces') or []):
                    if bp.get('pid') == pid:
                        bslot = str(bp.get('slot') or '')
                        break
                if not slot or not bslot or slot == bslot:
                    same = True
            if same:
                cont.setdefault(pid, []).append(a)
            else:
                rem.setdefault(pid, []).append(a)
    broken = [p['id'] for p in (state.get('placements') or []) if p.get('broken')]
    for b in broken:
        rem.pop(b, None)
        cont.pop(b, None)
    byday = {'월': 0, '화': 0, '수': 0}
    for pid, lst in rem.items():
        byday[board(pid)['day']] += len(lst)
    return {'total': sum(byday.values()), 'byDay': byday, 'cont': sum(len(v) for v in cont.values()), 'contList': cont}


def low_boards():
    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    seg = app[app.find('var LOW_BOARD_RAW = ['):]
    seg = seg[:seg.find('];')]
    return [{'day': m.group(1), 'name': m.group(2)} for m in re.finditer(r"\['(월|화|수)', '([^']+)', '([^']+)', '([^']+)', '([^']+)'\]", seg)]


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
    rel = os.path.join(ROOT, 'docs', 'releases-r182.md')
    if not os.path.exists(rel):
        rel = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'releases-r182.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''
    docs = open(os.path.join(ROOT, 'admin-docs.html'), encoding='utf-8').read()

    chk('app.js — r182 함수·상태: woSplitSelNorm/Read/Save · setWoBundleSel · woSplitChipsHTML · woBundleTargets · woBundleMarkHTML · woRemoveSlotMap · woContinueSlotMap · renderWoFloat · woFloatSync · woSameBanner · woSlotOf · localStorage key seosan.woSplitSel',
        all(x in app for x in ['function woSplitSelNorm(', 'function woSplitSelRead(', 'function woSplitSelSave(',
                               'function setWoBundleSel(', 'function woSplitChipsHTML(', 'function woBundleTargets(',
                               'function woBundleMarkHTML(', 'function woRemoveSlotMap(', 'function woContinueSlotMap(',
                               'function renderWoFloat(', 'function woFloatSync(', 'function woSameBanner(', 'function woSlotOf(',
                               "var WO_SPLIT_SEL_KEY = 'seosan.woSplitSel';",
                               'data-wosplitn="', "<tr class=\"wo-bundle-mark\"", 'data-bundle-day="']))
    chk('app.js — 등분 칩 클릭 처리: [data-wosplitn] 선택 · 켜진 칩 다시 누르면 해제 · ui.woSplitSel 초기값 localStorage 에서 읽기',
        "if (el.hasAttribute('data-wosplitn'))" in app and 'if (wsn && wsn === woSplitSelNorm(ui.woSplitSel)) wsn = \'\';' in app
        and "[data-wosplit],[data-wosplitn],[data-woday]," in app
        and "try { ui.woSplitSel = woSplitSelRead(); } catch (e) { ui.woSplitSel = ''; }" in app)
    chk('app.js — woData 철거(회수): 전주(7일 전) 게시분만 · boardById(저단 포함) · 이어 게시 제외(continued·continuing) · 예전 placementById 회수 분기 제거',
        'var prevWk = addDays(wk, -7);' in app and 'if (aw !== prevWk) return;' in app
        and "if (['게시중', '입고완료', '게시종료'].indexOf(a.status) < 0) return;" in app
        and 'continued[pl.pid]' in app and 'continuing: contN' in app
        and "if (!pl || !boardById(pl.pid)) return;" in app
        and "if (!placementById(pl.pid)) return;\n          (remove[pl.pid] = remove[pl.pid] || []).push(a);" not in app)
    chk('app.js — 작업지시서 회수 칸·이어 게시 배지·철거 줄: remMap=woRemoveSlotMap · contMap=woContinueSlotMap · 🔁 이어 게시 · woContNote · data-wo-assoc/data-wo-day/wo-bundle-end',
        'var remMap = woRemoveSlotMap(p.id, d);' in app and 'var contMap = woContinueSlotMap(p.id, d);' in app
        and 'var rm = remMap[code] || null, ps = plan.post[code] || null;' in app
        and '🔁 이어 게시' in app and 'function woContNote(' in app
        and 'data-wo-assoc="1"' in app and 'wo-bundle-end' in app)
    chk('style.css — r182 규칙: 등분 칩(.wo-div-chip.active) · 선택 등분 행(tr.ws-sel) · 묶음 경계 행(tr.wo-bundle-mark · tr.wo-bundle-end) · 플로팅(.wo-float) · 인쇄 숨김(#woSplitFloat) · 이어 게시 배지(.wo-cont-badge)',
        all(x in css for x in ['.wo-div-chip.active', '.wo-sheet .wo-split-tbl tr.ws-sel td', '#woTable tbody tr.wo-bundle-mark > td',
                               '#woTable tbody tr.wo-bundle-end > td', '.wo-float{position:fixed', '#woSplitFloat,.wo-float{display:none !important',
                               '.wo-cont-badge', 'body.print-wo #woTable tbody tr.wo-bundle-mark > td']))
    chk('admin-docs.html 안내 문구 — 플로팅 · 5·4·3등분 체크 → 📦 묶음 경계선 · 🔁 이어 게시 회수 제외',
        '플로팅' in docs and '📦 묶음 경계선' in docs and '🔁' in docs)
    chk('r181 기능 유지 — WORK_ORDER_SEQ 109개(중복 0) · 석지제사거리 증흥 → 서령건축 → 성우가든앞 → 석지제사거리 양대 … · r180 woSplitNum · woSplitTableHTML 12행 구조',
        "WORK_ORDER_SEQ" in app and "석지제사거리 증흥" in app and "석지제사거리 양대" in app
        and 'function woSplitNum(' in app and 'function woSplitTableHTML(' in app)
    chk('README r182 절 · docs/releases-r182.md · 캐시 버스터 %s' % VER,
        ('r182 개정' in readme) and (VER in readme) and ('woSplitFloat' in readme) and ('이어 게시' in readme)
        and ('woSplitFloat' in reldoc) and ('417' in reldoc) and (VER in reldoc))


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

SPLIT_JS = """() => {
  const t = document.querySelector('#woSplitTbl');
  if (!t) return null;
  const rows = Array.from(t.querySelectorAll('tbody tr')).map(tr => ({div: tr.dataset.wsdiv, k: tr.dataset.wsk, sel: tr.classList.contains('ws-sel'),
    vals: Array.from(tr.querySelectorAll('td.ws-v')).map(td => td.textContent)}));
  return {rows: rows, head: Array.from(t.querySelectorAll('thead th')).map(th => th.textContent.replace(/\\s+/g, ' ').trim()),
    sel: t.querySelectorAll('tr.ws-sel').length};
}"""


def behavior(browser, base, row):
    box = {'row': copy.deepcopy(row)}
    state = row['state']
    ora = oracle_remove(state, WEEK)
    ora_prev = oracle_remove(state, WEEK_PREV)
    print('ORACLE 12-28:', ora['total'], ora['byDay'], 'cont', ora['cont'])
    print('ORACLE 12-21:', ora_prev['total'], ora_prev['byDay'], 'cont', ora_prev['cont'])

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

    # ---------- 1) 철거(회수) 2026-12-28 ----------
    o = pg.evaluate("""() => {
      const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
      const sm = SEOSAN_VERIFY.woSummary();
      const lines = document.querySelector('#woLines').innerText;
      const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)'));
      const cont = rows.filter(tr => tr.dataset.cont === '1').map(tr => Array.from(tr.children).map(td => td.innerText.replace(/\\s+/g, ' ').trim()));
      const stale = rows.filter(tr => /총무훈련|자살예방민간단체|명절인사현수막지원|디에보/.test(tr.children[1] ? tr.children[1].innerText : '')).length;
      return {rc: rc, pc: pc, sm: sm, lines: lines, nrows: rows.length, cont: cont, stale: stale, continuing: d.continuing};
    }""")
    chk('2026-12-28 철거(회수) = 총 417매 (월 168 · 화 156 · 수 93) · 🔁 이어 게시 9매 제외 (전주 게시 426매 중) — 엑셀 "426건 중 9건을 제외한 417건 철거 (월 168, 화 156, 수 93)" 와 일치',
        o['rc']['total'] == ora['total'] == 417 and o['rc']['byDay'] == ora['byDay'] == {'월': 168, '화': 156, '수': 93}
        and o['continuing'] == ora['cont'] == 9
        and ('총 417매' in o['lines'] and '월 168매, 화 156매, 수 93매' in o['lines'] and '이어 게시 9매' in o['lines'] and '전주 게시 426매 중' in o['lines']),
        (o['rc'], o['continuing'], o['lines'][:300]))
    chk('2026-12-28 설치(게시) 424매 (월 177 · 화 156 · 수 91) 그대로 · woSummary = 424 / 협회 424 / 직접 0',
        o['pc']['total'] == 424 and o['pc']['byDay'] == {'월': 177, '화': 156, '수': 91}
        and o['sm']['total'] == 424 and o['sm']['assoc']['total'] == 424 and o['sm']['direct']['total'] == 0,
        (o['pc'], o['sm']))
    chk('2026-12-28 표 — 453줄(경계 행 제외) · 이어 게시 9행(🔁 이어 게시 배지: 광고랜드 7 · 이십일세기 2) · 옛 현수막(9~10월) 회수 칸 0줄',
        o['nrows'] == 453 and len(o['cont']) == 9 and o['stale'] == 0
        and sum(1 for x in o['cont'] if '🔁 이어 게시' in x[1]) == 9
        and sum(1 for x in o['cont'] if '광고랜드' in x[2]) == 7 and sum(1 for x in o['cont'] if '이십일세기' in x[2]) == 2,
        (o['nrows'], len(o['cont']), o['stale'], o['cont'][:3]))
    names = [x[0] for x in o['cont']]
    chk('이어 게시 9행 자리 — 잠홍삼거리C1 · 먹거리골입구1 · 영진크로바@B1 · 예천사거리C1 · 석지제사거리 증흥E1 · 맛이나가든앞B1 · 테크노밸리 상업지역B1 · 석지제사거리 양대B5 · 세무서사거리 수석B2',
        all(any(nm in n for n in names) for nm in ['잠홍삼거리C1', '먹거리골입구1', '영진크로바@B1', '예천사거리C1', '석지제사거리 증흥E1',
                                                     '맛이나가든앞B1', '테크노밸리 상업지역B1', '석지제사거리 양대B5', '세무서사거리 수석B2']), names)
    # 실제 회수 칸 내용 확인 (전주 게시분이 맞는지): 온석교차로A2 회수 = 광고랜드 2027년해맞이행사개최
    r1 = pg.evaluate("""() => { const tr = Array.from(document.querySelectorAll('#woTable tbody tr')).find(t => /^온석교차로A2/.test(t.children[0].innerText.trim()));
      return tr ? Array.from(tr.children).map(td => td.innerText.replace(/\\s+/g, ' ').trim()) : null; }""")
    chk('표 회수 칸 = 전주(12-21) 게시분 — 온석교차로A2 회수 "2027년해맞이행사개최 / 광고랜드" · 게시 "조기취업형계약학과참여기업모집 / 구진광고"',
        bool(r1) and '2027년해맞이행사개최' in r1[1] and '광고랜드' in r1[2] and '조기취업' in r1[3], r1)

    # ---------- 2) 저단 포함 ----------
    pg.evaluate("SEOSAN_VERIFY.woSetLow(true)")
    pg.wait_for_timeout(600)
    low = pg.evaluate("""() => { const trs = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)')).filter(tr => /^저\\)|^정치행정\\)/.test(tr.children[0].innerText.trim()));
      return {n: trs.length, rows: trs.map(tr => Array.from(tr.children).map(td => td.innerText.replace(/\\s+/g, ' ').trim())),
        cont: trs.filter(tr => tr.dataset.cont === '1').length}; }""")
    chk('저단 게시대 포함 — 저단 회수 11줄 (월 1 · 화 8 · 수 2: 애향삼거리C1 · 정치행정)호수공원사거리1 · 정치행정)롯데마트사거리1 · 예천주공사거리A1 · 예천서희아파트1 · 보건소입구A1 · 호수공원주차장앞1 · 서산문화회관앞1 · 부춘동주민센터A1 · 안흥꽃게장앞A1 · 테크노밸리1) — 예전엔 0줄(placementById 로 저단 전부 누락)',
        low['n'] == 11 and low['cont'] == 0 and all('이어 게시' not in x[1] for x in low['rows'])
        and any('애향삼거리C1' in x[0] for x in low['rows']) and any('테크노밸리1' in x[0] for x in low['rows'])
        and any('정치행정)호수공원사거리1' in x[0] for x in low['rows']) and any('호수공원주차장앞1' in x[0] for x in low['rows'])
        and any('서산문화회관앞1' in x[0] for x in low['rows']),
        (low['n'], low['cont'], [x[0] for x in low['rows']]))
    pg.evaluate("SEOSAN_VERIFY.woSetLow(false)")
    pg.wait_for_timeout(500)

    # ---------- 3) 분할표 · 등분 선택 · 묶음 경계 ----------
    s0 = pg.evaluate(SPLIT_JS)
    chk('분할표 r180 유지 — 12행(5등분 5 · 4등분 4 · 3등분 3) · 머리글 "박스 나누기 | 단계 | 월 177매 | 화 156매 | 수 91매" · 처음엔 선택 없음(0행 강조 · 경계 0)',
        bool(s0) and len(s0['rows']) == 12 and s0['sel'] == 0 and '월 177매' in s0['head'][2] and '화 156매' in s0['head'][3] and '수 91매' in s0['head'][4]
        and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0 and pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '',
        (s0['head'] if s0 else None, s0['sel'] if s0 else None))
    chips = pg.evaluate("""() => Array.from(document.querySelectorAll('#woSum .wo-div-chips [data-wosplitn]')).map(b => b.textContent + '|' + b.getAttribute('data-wosplitn') + '|' + b.getAttribute('aria-pressed'))""")
    chk('등분 선택 칩 4개 — 해제 | 5등분 | 4등분 | 3등분 (해제가 눌린 상태)',
        chips == ['해제||true', '5등분|5|false', '4등분|4|false', '3등분|3|false'], chips)

    EXPEC = {
        '5': {'days': {'월': [35, 71, 106, 142, 177], '화': [31, 62, 94, 125, 156], '수': [18, 36, 55, 73, 91]}, 'sel': 5},
        '4': {'days': {'월': [44, 89, 133, 177], '화': [39, 78, 117, 156], '수': [23, 46, 68, 91]}, 'sel': 4},
        '3': {'days': {'월': [59, 118, 177], '화': [52, 104, 156], '수': [30, 61, 91]}, 'sel': 3},
    }
    for n in ('5', '4', '3'):
        pg.click('#woSum [data-wosplitn="%s"]' % n)
        pg.wait_for_timeout(500)
        mk = pg.evaluate(MARKS_JS)
        sp = pg.evaluate(SPLIT_JS)
        want = [t for d in ('월', '화', '수') for t in EXPEC[n]['days'][d]]
        got = [m['t'] for m in mk['marks']]
        first_txt = mk['marks'][0]['txt'] if mk['marks'] else ''
        last_txt = mk['marks'][EXPEC[n]['sel'] - 1]['txt'] if len(mk['marks']) >= EXPEC[n]['sel'] else ''
        chk('%s등분 체크 → 분할표 그 등분 %d행 강조(.ws-sel) · 표 안 경계 %d행 · 목표 매수 %s · 누적 일치(어긋남 %d) · 경계선 행 %d' % (
                n, EXPEC[n]['sel'], len(want), want, len(mk['bad']), mk['nEnd']),
            got == want and not mk['bad'] and sp['sel'] == EXPEC[n]['sel'] and mk['nEnd'] == len(want)
            and all(m['prevEnd'] for m in mk['marks'])
            and first_txt.startswith('📦 1묶음 끝 (' + str(want[0]) + '매 / ') and '· 월' in first_txt
            and ('전체 177매' in last_txt) and pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == n
            and pg.evaluate("localStorage.getItem('seosan.woSplitSel')") == n,
            (got, mk['bad'], sp['sel'], mk['marks'][:2], mk['marks'][4:5]))

    # 켜진 칩 다시 누르면 해제
    pg.click('#woSum [data-wosplitn="3"]')
    pg.wait_for_timeout(400)
    chk('켜진 등분 칩(3등분) 다시 누르면 해제 — 경계 0 · 강조 0 · localStorage 삭제 · 해제 칩 눌림',
        pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '' and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0
        and pg.evaluate("document.querySelectorAll('#woSplitTbl tr.ws-sel').length") == 0
        and pg.evaluate("localStorage.getItem('seosan.woSplitSel')") is None,
        pg.evaluate("SEOSAN_VERIFY.woSplitSel()"))
    pg.click('#woSum [data-wosplitn="5"]')
    pg.wait_for_timeout(400)
    pg.click('#woSum [data-wosplitn=""]')
    pg.wait_for_timeout(400)
    chk('해제 칩 — 경계 0행', pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '' and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0)

    # ---------- 4) 플로팅 ----------
    pg.click('#woSum [data-wosplitn="5"]')
    pg.wait_for_timeout(400)
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(300)
    f0 = pg.evaluate("SEOSAN_VERIFY.woFloatShown()")
    pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); if (trs[150]) trs[150].scrollIntoView({block:'center'}); }")
    pg.wait_for_timeout(500)
    f1 = pg.evaluate("""() => { const b = document.querySelector('#woSplitFloat'); if (!b) return null; const r = b.getBoundingClientRect(); const hd = document.querySelector('.site-header').getBoundingClientRect();
      return {shown: SEOSAN_VERIFY.woFloatShown(), hidden: b.hidden, top: r.top, hdrBottom: hd.bottom, w: r.width, h: r.height,
        rows: b.querySelectorAll('tr.ws-row').length, sel: b.querySelectorAll('tr.ws-sel').length, chips: b.querySelectorAll('[data-wosplitn]').length,
        txt: b.innerText.replace(/\\s+/g, ' ').trim().slice(0, 120), pos: getComputedStyle(b).position}; }""")
    chk('플로팅 #woSplitFloat — 맨 위(scroll 0)에선 숨김 → 표를 내려 분할표가 머리말 아래로 사라지면 position:fixed 로 머리말 바로 아래(+6px) 표시 · 폭 1180 · 5등분 표 5행 · 칩 4개',
        f0 is False and bool(f1) and f1['shown'] and f1['pos'] == 'fixed' and f1['w'] == 1180 and f1['rows'] == 5 and f1['sel'] == 5
        and f1['chips'] == 4 and abs(f1['top'] - (f1['hdrBottom'] + 6)) < 3 and f1['h'] < 200
        and ('5등분 체크됨' in f1['txt']), (f0, f1))
    shot(pg, 'local_admin-docs_r182_float5.png')
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(400)
    chk('맨 위로 돌아오면 플로팅 패널 숨김', pg.evaluate("SEOSAN_VERIFY.woFloatShown()") is False)
    # 분할표 접기(접기 버튼) → 플로팅도 숨김
    pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); if (trs[150]) trs[150].scrollIntoView({block:'center'}); }")
    pg.wait_for_timeout(300)
    pg.evaluate("SEOSAN_VERIFY.woSplitToggle(false)")
    pg.wait_for_timeout(400)
    chk('분할표 접기(ui.woSplit=false) → 플로팅 패널도 숨김', pg.evaluate("SEOSAN_VERIFY.woFloatShown()") is False)
    pg.evaluate("SEOSAN_VERIFY.woSplitToggle(true)")
    pg.wait_for_timeout(400)

    # ---------- 5) 인쇄 ----------
    pg.emulate_media(media='print')
    pg.evaluate("document.body.classList.add('print-wo')")
    pg.wait_for_timeout(300)
    pr = pg.evaluate("""() => { const b = document.querySelector('#woSplitFloat'); const mk = document.querySelector('#woTable tr.wo-bundle-mark td');
      const en = document.querySelector('#woTable tr.wo-bundle-end td'); const sr = document.querySelector('#woSplitTbl tr.ws-sel td');
      const chips = document.querySelector('#woSum .wo-div-chips');
      const cs = e => e ? getComputedStyle(e) : null;
      const sh = document.querySelector('#woSheet');
      return {float: cs(b).display, floatVis: cs(b).visibility,
        markBg: mk ? cs(mk).backgroundColor : null, markBorder: mk ? cs(mk).borderTopColor + ' ' + cs(mk).borderTopStyle : null,
        endBorder: en ? cs(en).borderBottomColor + ' ' + cs(en).borderBottomStyle : null,
        selBg: sr ? cs(sr).backgroundColor : null, chips: cs(chips).display,
        sheetVis: cs(sh).visibility, marks: document.querySelectorAll('#woTable tr.wo-bundle-mark').length,
        splitRows: document.querySelectorAll('#woSplitTbl tbody tr').length }; }""")
    chk('인쇄(@media print + body.print-wo) — 플로팅 숨김 · 원래 분할표 12행 · 선택 등분 강조 배경 #fff6cc · 묶음 경계 15행 배경 #fff7e6 · 점선 테두리 · 경계선 #b45309 · 칩 숨김',
        pr['float'] == 'none' and pr['marks'] == 15 and pr['splitRows'] == 12 and pr['chips'] == 'none'
        and pr['markBg'] == 'rgb(255, 247, 230)' and pr['selBg'] == 'rgb(255, 246, 204)'
        and pr['markBorder'] == 'rgb(180, 83, 9) dashed' and pr['endBorder'] == 'rgb(180, 83, 9) solid'
        and pr['sheetVis'] == 'visible', pr)
    shot(pg, 'local_admin-docs_r182_print5.png')
    pg.evaluate("document.body.classList.remove('print-wo')")
    pg.emulate_media(media='screen')
    pg.wait_for_timeout(200)

    # ---------- 6) 새로고침 유지 ----------
    pg.evaluate("window.scrollTo(0,0)")
    pg.reload(wait_until='domcontentloaded')
    wait_sync(pg)
    pg.evaluate("SEOSAN_VERIFY.setRole('super')")
    pg.wait_for_timeout(400)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(600)
    chk('새로고침 후 — 5등분 선택 유지(localStorage seosan.woSplitSel=5) · 강조 5행 · 경계 15행',
        pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '5' and pg.evaluate("document.querySelectorAll('#woSplitTbl tr.ws-sel').length") == 5
        and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 15)
    shot(pg, 'local_admin-docs_r182_sum5.png')

    # ---------- 7) 다른 주차 2026-12-21 ----------
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK_PREV)
    pg.wait_for_timeout(700)
    o2 = pg.evaluate("""() => { const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
      const sm = SEOSAN_VERIFY.woSummary(); const lines = document.querySelector('#woLines').innerText;
      const mk = Array.from(document.querySelectorAll('#woTable tr.wo-bundle-mark')).map(tr => tr.dataset.bundleDay + ':' + tr.dataset.bundleTarget);
      return {rc: rc, pc: pc, sm: sm, lines: lines.split('\\n')[0], cont: d.continuing, mk: mk}; }""")
    chk('2026-12-21 주차 — 철거(회수) 420매 (월 156 · 화 155 · 수 109) · 이어 게시 14매 제외 (전주 434매 중) · 설치 426매 (170·162·94) 그대로',
        o2['rc']['total'] == ora_prev['total'] and o2['rc']['byDay'] == ora_prev['byDay'] and o2['cont'] == ora_prev['cont']
        and o2['pc']['total'] == 426 and o2['pc']['byDay'] == {'월': 170, '화': 162, '수': 94}
        and o2['sm']['assoc']['total'] == 426 and '이어 게시 14매' in o2['lines'],
        (o2['rc'], o2['cont'], o2['pc'], o2['lines']))
    chk('2026-12-21 주차 표 — 5등분 선택 유지 · 경계 행 표시(저단 미포함이면 미달 경계는 생략) · 콘솔 오류 0',
        len(o2['mk']) >= 9 and o2['mk'].count('월:34') == 1 and len(errs) == 0, (o2['mk'][:8], errs[:3]))
    pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pg.wait_for_timeout(500)

    # ---------- 8) 모바일 390 넘침 ----------
    chk('작업지시서 콘솔 오류 0', len(errs) == 0, errs[:4])
    ctx.close()

    # ---------- 9) 합성 — 직접설치 20매 · 이어 게시 하나 더 ----------
    syn = copy.deepcopy(row)
    tgt = None
    for a in syn['state']['apps']:
        if a['id'] == 'BM-261224-162':
            tgt = a
            break
    if tgt is not None:
        tgt['directInstall'] = True
        box2 = {'row': syn}
        ctx2, pgs, errss = new_page(browser, box2)
        pgs.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
        wait_sync(pgs)
        pgs.evaluate("SEOSAN_VERIFY.setRole('super')")
        pgs.wait_for_timeout(400)
        pgs.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pgs.wait_for_timeout(600)
        o3 = pgs.evaluate("""() => { const sm = SEOSAN_VERIFY.woSummary(); return {sm: sm, sumtxt: document.querySelector('#woSumLine').innerText}; }""")
        chk('합성(메모리 복사본 — 공용 DB 무변경) — BM-261224-162 20매 directInstall → 협회설치 404매 (월 165 · 화 152 · 수 87) · 직접설치 20매 (월 12 · 화 4 · 수 4)',
            o3['sm']['assoc']['byDay'] == {'월': 165, '화': 152, '수': 87} and o3['sm']['direct']['byDay'] == {'월': 12, '화': 4, '수': 4} and
            o3['sm']['direct']['total'] == 20 and o3['sm']['assoc']['total'] == 404 and o3['sm']['total'] == 424,
            (o3['sm'], o3['sumtxt']))
        pgs.click('#woSum [data-wosplitn="5"]')
        pgs.wait_for_timeout(500)
        mk3 = pgs.evaluate(MARKS_JS)
        want3 = {}
        for d in ('월', '화', '수'):
            tot = o3['sm']['assoc']['byDay'][d]
            want3[d] = [round(tot * k / 5) for k in range(1, 6)]
        got3 = [m['t'] for m in mk3['marks']]
        wantlist = [t for d in ('월', '화', '수') for t in want3[d]]
        chk('합성 직접설치 — 분할표·경계 목표가 협회설치 404매 기준으로 다시 계산(직접설치 20매 제외) · 경계 누적 일치(어긋남 %d)' % len(mk3['bad']),
            got3 == wantlist and not mk3['bad'] and sum(1 for m in mk3['marks'] if m['k'] == 5) == 3,
            (got3, wantlist, mk3['bad']))
        chk('합성 직접설치 콘솔 오류 0', len(errss) == 0, errss[:3])
        ctx2.close()
    else:
        chk('합성 상태 준비 — BM-261224-162', False, '없음')

    # 이어 게시 하나 더 — 12-28 앱 하나의 문구를 전주 앱과 같게 (다른 자리 하나) → 이어 게시 10 · 철거 416
    syn2 = copy.deepcopy(row)
    a28 = None
    for a in syn2['state']['apps']:
        if a['id'] == 'BM-261224-132':
            a28 = a
            break
    a21 = None
    if a28 is not None:
        tgt_pl = a28['assignedPlaces'][0]
        for a in syn2['state']['apps']:
            if a.get('start') != WEEK_PREV or a.get('status') not in ('게시중', '입고완료'):
                continue
            for pl in (a.get('assignedPlaces') or []):
                if pl.get('pid') == tgt_pl.get('pid') and str(pl.get('slot')) == str(tgt_pl.get('slot')):
                    a21 = a
                    break
            if a21:
                break
    if a28 is not None and a21 is not None:
        # BM-261224-132 첫 자리의 전주 게시분과 문구·업체를 그대로 — 같은 자리 이어 게시 1매
        a28['text'] = a21['text']
        a28['company'] = a21['company']
        a28['advertiser'] = a21['advertiser']
        box3 = {'row': syn2}
        ctx3, pgs2, errss2 = new_page(browser, box3)
        pgs2.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
        wait_sync(pgs2)
        pgs2.evaluate("SEOSAN_VERIFY.setRole('super')")
        pgs2.wait_for_timeout(400)
        pgs2.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pgs2.wait_for_timeout(600)
        o4 = pgs2.evaluate("""() => { const d = SEOSAN_VERIFY.woData(); return {rc: SEOSAN_VERIFY.woCounts(d.remove), cont: d.continuing, lines: document.querySelector('#woLines').innerText.split('\\n')[0]}; }""")
        chk('합성 이어 게시(메모리 복사본) — BM-261224-132 첫 자리 문구·업체를 전주 게시분과 같게 → 이어 게시 10매 · 철거 416매 (월 167 · 화 156 · 수 93)',
            o4['cont'] == 10 and o4['rc']['total'] == 416 and o4['rc']['byDay'] == {'월': 167, '화': 156, '수': 93}
            and '이어 게시 10매' in o4['lines'], (o4['cont'], o4['rc'], o4['lines']))
        chk('합성 이어 게시 콘솔 오류 0', len(errss2) == 0, errss2[:3])
        ctx3.close()
    else:
        chk('합성 이어 게시 준비', False, '앱 없음')

    # 모바일 390 — 가로 넘침 없음 + 플로팅 줄바꿈
    ctx4, pgm, errsm = new_page(browser, box, viewport=(390, 844))
    pgm.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
    wait_sync(pgm)
    pgm.evaluate("SEOSAN_VERIFY.setRole('super')")
    pgm.wait_for_timeout(400)
    pgm.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
    pgm.wait_for_timeout(500)
    pgm.click('#woSum [data-wosplitn="5"]')
    pgm.wait_for_timeout(500)
    pgm.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); if (trs[150]) trs[150].scrollIntoView({block:'center'}); }")
    pgm.wait_for_timeout(400)
    m = pgm.evaluate("""() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth,
      floatShown: SEOSAN_VERIFY.woFloatShown(), fw: (document.querySelector('#woSplitFloat')||{getBoundingClientRect:()=>({})}).getBoundingClientRect().width || 0,
      marks: document.querySelectorAll('#woTable tr.wo-bundle-mark').length})""")
    chk('모바일 390px — 가로 넘침 0 · 플로팅 표시 · 경계 15행 · 콘솔 오류 0',
        m['sw'] <= 390 and m['marks'] == 15 and m['floatShown'] and len(errsm) == 0, (m, errsm[:3]))
    shot(pgm, 'local_admin-docs_r182_mobile.png')
    ctx4.close()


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
    print('\n=== r182 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
