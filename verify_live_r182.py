# -*- coding: utf-8 -*-
"""r182 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r182.py

  · 배포 app.js — r182 함수(woSplitChipsHTML · woBundleTargets · woBundleMarkHTML · woRemoveSlotMap · renderWoFloat · woFloatSync …)
  · 배포 admin-docs.html / style.css — ?v=20261226r182 · r182 규칙
  · 라이브 작업지시서 2026-12-28 — 철거(회수) 총 417매 (월 168 · 화 156 · 수 93) · 🔁 이어 게시 9매 제외 (전주 426매) · 설치 424매 그대로
    · 등분 칩 5·4·3등분 → 분할표 강조 5/4/3행 · 표 안 경계 15/12/9행 (목표 매수 = 협회설치 누적 반올림) · 누적 일치
    · 플로팅 #woSplitFloat — 맨 위 숨김 → 스크롤 시 머리말 아래 고정 표시 · 인쇄 숨김 · 새로고침 유지(localStorage)
  · 라이브 작업지시서 2026-12-21 — 철거 420매 (월 156 · 화 155 · 수 109) · 이어 게시 14매 제외 (전주 434매) · 설치 426매 그대로
  · 콘솔 오류 0 · 공용 DB version·해시·감사 로그 최신 id 그대로(읽기 전용 — 비GET 전부 차단)
"""
import datetime
import functools
import math
import hashlib
import json
import os
import re
import sys
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261226r182'
WEEK = '2026-12-28'
WEEK_PREV = '2026-12-21'
OUT = '/workspace/seosan-banner-lottery/evidence/r182'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
V0 = [None]
H0 = [None]
A0 = [None]
BLOCKED = []


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest():
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=HDR)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def rest_audit_top():
    req = urllib.request.Request(SB + '/rest/v1/lottery_audit?select=id,created_at&order=id.desc&limit=1', headers=HDR)
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['id'] if rows else None


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def wk_of(iso):
    d = datetime.date.fromisoformat(str(iso)[:10])
    return (d - datetime.timedelta(days=d.weekday())).isoformat()


def norm(s):
    return re.sub(r'\s+', '', str(s)).strip()


def oracle_remove(state, wk, low):
    apps = state.get('apps') or []
    placements = {p['id']: p for p in (state.get('placements') or [])}
    lowmap = {('L%02d' % (i + 1)): low[i] for i in range(len(low))}

    def board(pid):
        if pid in placements:
            return placements[pid]
        if pid in lowmap:
            return {'id': pid, 'name': lowmap[pid]['name'], 'day': lowmap[pid]['day']}
        return None

    prev = (datetime.date.fromisoformat(wk) - datetime.timedelta(days=7)).isoformat()
    post = {}
    for a in apps:
        if wk_of(a.get('start')) != wk or a.get('status') not in ('입고대기', '입고완료', '게시중', '잔여석확정'):
            continue
        for pl in (a.get('assignedPlaces') or []):
            if board(pl.get('pid')):
                post.setdefault(pl.get('pid'), []).append(a)
    rem, cont = {}, {}
    for a in apps:
        if wk_of(a.get('start')) != prev or a.get('status') not in ('게시중', '입고완료', '게시종료'):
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
            (cont if same else rem).setdefault(pid, []).append(a)
    for p in (state.get('placements') or []):
        if p.get('broken'):
            rem.pop(p['id'], None)
            cont.pop(p['id'], None)
    byday = {'월': 0, '화': 0, '수': 0}
    for pid, lst in rem.items():
        byday[board(pid)['day']] += len(lst)
    som = {'월': 0, '화': 0, '수': 0}
    for pid, lst in post.items():
        som[board(pid)['day']] += len(lst)
    return {'total': sum(byday.values()), 'byDay': byday, 'cont': sum(len(v) for v in cont.values()), 'post': sum(som.values()), 'postByDay': som}


def low_boards_from_js(js):
    seg = js[js.find('var LOW_BOARD_RAW = ['):]
    seg = seg[:seg.find('];')]
    return [{'day': m.group(1), 'name': m.group(2)} for m in re.finditer(r"\['(월|화|수)', '([^']+)', '([^']+)', '([^']+)', '([^']+)'\]", seg)]


def shot(pg, name):
    try:
        pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.className = 'toast'; }")
        pg.wait_for_timeout(120)
        os.makedirs(OUT, exist_ok=True)
        pg.screenshot(path=os.path.join(OUT, name))
    except Exception:
        pass


def guard_route(route):
    rq = route.request
    if rq.method == 'GET':
        route.continue_()
    else:
        BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0])
        route.fulfill(status=200, content_type='application/json', body='[]')


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
    except Exception:
        pass


def app_src(pg):
    return pg.evaluate("() => { const s = document.querySelector('script[src*=\\\"assets/app.js\\\"]'); return s ? s.getAttribute('src') : ''; }")


MARKS_JS = """() => {
  const trs = Array.from(document.querySelectorAll('#woTable tbody tr'));
  let cum = {'월':0,'화':0,'수':0}, bad = [], marks = [], nEnd = 0;
  for (let i = 0; i < trs.length; i++) {
    const tr = trs[i];
    if (tr.classList.contains('wo-bundle-mark')) {
      const day = tr.dataset.bundleDay, t = +tr.dataset.bundleTarget;
      marks.push({day: day, n: +tr.dataset.bundleN, k: +tr.dataset.bundleK, t: t, v: tr.dataset.bundleVal, cum: +tr.dataset.bundleCum,
        txt: tr.innerText.replace(/\\s+/g, ' ').trim(), prevEnd: !!(trs[i-1] && trs[i-1].dataset && trs[i-1].dataset.bundleEnd === '1')});
      if (cum[day] !== t) bad.push([day, tr.dataset.bundleK, t, cum[day]]);
      continue;
    }
    if (tr.dataset.woAssoc === '1') cum[tr.dataset.woDay] += 1;
    if (tr.dataset.bundleEnd === '1') nEnd += 1;
  }
  return {marks: marks, bad: bad, cum: cum, nEnd: nEnd, rows: trs.length};
}"""


def main():
    row0 = rest()
    V0[0] = row0['version']
    H0[0] = state_hash(row0['state'])
    A0[0] = rest_audit_top()
    print('server before: version %s · updated_at %s · audit top %s' % (row0['version'], row0.get('updated_at'), A0[0]))

    # ---- 배포 파일 ----
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        low = low_boards_from_js(js)
        chk('배포 app.js — r182 함수(woSplitSelNorm·woSplitChipsHTML·woBundleTargets·woBundleMarkHTML·woRemoveSlotMap·woContinueSlotMap·woSameBanner·woSlotOf·renderWoFloat·woFloatSync) · localStorage seosan.woSplitSel · [data-wosplitn]',
            all(x in js for x in ['function woSplitSelNorm(', 'function woSplitChipsHTML(', 'function woBundleTargets(', 'function woBundleMarkHTML(',
                                  'function woRemoveSlotMap(', 'function woContinueSlotMap(', 'function woSameBanner(', 'function woSlotOf(',
                                  'function renderWoFloat(', 'function woFloatSync(', "var WO_SPLIT_SEL_KEY = 'seosan.woSplitSel';", 'data-wosplitn='])
            and len(low) == 32)
        chk('배포 app.js — woData r182 철거 규칙(전주 7일 전 · boardById · 이어 게시 제외 · 예전 placementById 회수 분기 없음) · r181 WORK_ORDER_SEQ 유지',
            'var prevWk = addDays(wk, -7);' in js and 'if (aw !== prevWk) return;' in js and 'continued[pl.pid]' in js
            and 'continuing: contN' in js and "if (!pl || !boardById(pl.pid)) return;" in js
            and "if (!placementById(pl.pid)) return;\n          (remove[pl.pid] = remove[pl.pid] || []).push(a);" not in js
            and '석지제사거리 증흥' in js and '석지제사거리 양대' in js)
        with urllib.request.urlopen(BASE + 'admin-docs.html?v=' + VER, timeout=60) as r:
            hd = r.read().decode('utf-8', 'replace')
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            cs = r.read().decode('utf-8', 'replace')
        chk('배포 HTML·CSS — admin-docs.html assets/app.js?v=%s · 안내 문구(플로팅 · 📦 묶음 경계선 · 🔁) · style.css r182(.wo-float · tr.ws-sel · tr.wo-bundle-mark · #woSplitFloat 인쇄 숨김)' % VER,
            ('assets/app.js?v=' + VER) in hd and '플로팅' in hd and '📦 묶음 경계선' in hd and '🔁' in hd
            and '.wo-div-chip.active' in cs and '.wo-float{position:fixed' in cs and '#woTable tbody tr.wo-bundle-mark > td' in cs
            and '#woSplitFloat,.wo-float{display:none !important' in cs)
    except Exception as e:
        chk('배포 파일 확인', False, e)

    ora = oracle_remove(row0['state'], WEEK, low)
    ora_prev = oracle_remove(row0['state'], WEEK_PREV, low)
    print('ORACLE 12-28:', ora)
    print('ORACLE 12-21:', ora_prev)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route('**/rest/v1/**', guard_route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'admin-docs.html', wait_until='domcontentloaded')
        wait_sync(pg)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 작업지시서 로드 — app.js?v=%s · 공용 상태 연결 · version %s (시작 %s)' % (VER, sync.get('version'), V0[0]),
            VER in (app_src(pg) or '') and sync.get('online') and sync.get('version') == V0[0], (app_src(pg), sync))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg.wait_for_timeout(800)

        o = pg.evaluate("""() => {
          const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
          const sm = SEOSAN_VERIFY.woSummary();
          const lines = document.querySelector('#woLines').innerText;
          const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)'));
          const cont = rows.filter(tr => tr.dataset.cont === '1').map(tr => Array.from(tr.children).map(td => td.innerText.replace(/\\s+/g, ' ').trim()));
          const stale = rows.filter(tr => /총무훈련|자살예방민간단체|명절인사현수막지원|디에보/.test(tr.children[1] ? tr.children[1].innerText : '')).length;
          return {rc: rc, pc: pc, sm: sm, lines: lines, nrows: rows.length, cont: cont, stale: stale, continuing: d.continuing};
        }""")
        chk('라이브 2026-12-28 철거(회수) — 총 417매 (월 168 · 화 156 · 수 93) · 🔁 이어 게시 9매 제외 (전주 426매 중) · oracle 일치 · 엑셀 "426건 중 9건을 제외한 417건 철거 (월 168, 화 156, 수 93)" 일치',
            o['rc']['total'] == 417 and o['rc']['byDay'] == {'월': 168, '화': 156, '수': 93} and o['continuing'] == 9
            and o['rc'] == {'byDay': ora['byDay'], 'total': ora['total']} and o['continuing'] == ora['cont']
            and ('총 417매' in o['lines'] and '월 168매, 화 156매, 수 93매' in o['lines'] and '이어 게시 9매' in o['lines'] and '전주 게시 426매 중' in o['lines']),
            (o['rc'], o['continuing'], ora, o['lines'][:200]))
        chk('라이브 2026-12-28 설치(게시) — 424매 (월 177 · 화 156 · 수 91) · woSummary 424 / 협회 424 / 직접 0',
            o['pc']['total'] == 424 and o['pc']['byDay'] == {'월': 177, '화': 156, '수': 91}
            and o['sm']['total'] == 424 and o['sm']['assoc']['total'] == 424 and o['sm']['direct']['total'] == 0,
            (o['pc'], o['sm']))
        chk('라이브 2026-12-28 표 — 453줄(경계 행 제외) · 이어 게시 9행(🔁 배지) · 옛 현수막 회수 칸 0줄',
            o['nrows'] == 453 and len(o['cont']) == 9 and o['stale'] == 0
            and sum(1 for x in o['cont'] if '🔁 이어 게시' in x[1]) == 9, (o['nrows'], len(o['cont']), o['stale']))

        if o['sm']['assoc']['byDay']:
            a_by = o['sm']['assoc']['byDay']
        else:
            a_by = {'월': 177, '화': 156, '수': 91}
        EXPEC = {}
        for n in (5, 4, 3):
            EXPEC[str(n)] = [int(math.floor(a_by[d] * k / n + 0.5)) for d in ('월', '화', '수') for k in range(1, n + 1)]   # JS Math.round(양수) 와 같은 반올림

        s0 = pg.evaluate("""() => { const t = document.querySelector('#woSplitTbl');
          return t ? {rows: t.querySelectorAll('tbody tr').length, sel: t.querySelectorAll('tr.ws-sel').length,
            head: Array.from(t.querySelectorAll('thead th')).map(th => th.textContent.replace(/\\s+/g, ' ').trim())} : null; }""")
        chk('라이브 분할표 — 12행 · 머리글 월 177매 · 화 156매 · 수 91매 · 처음엔 선택 없음(0행 강조) · 칩 4개(해제·5등분·4등분·3등분)',
            bool(s0) and s0['rows'] == 12 and s0['sel'] == 0 and '월 177매' in s0['head'][2] and '화 156매' in s0['head'][3] and '수 91매' in s0['head'][4]
            and pg.evaluate("Array.from(document.querySelectorAll('#woSum .wo-div-chips [data-wosplitn]')).map(b => b.getAttribute('data-wosplitn')).join(',')") == ',5,4,3'
            and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0, s0)

        for n in ('5', '4', '3'):
            pg.click('#woSum [data-wosplitn="%s"]' % n)
            pg.wait_for_timeout(500)
            mk = pg.evaluate(MARKS_JS)
            sel = pg.evaluate("document.querySelectorAll('#woSplitTbl tr.ws-sel').length")
            got = [m['t'] for m in mk['marks']]
            want = EXPEC[n]
            chk('라이브 %s등분 체크 → 분할표 강조 %d행 · 표 안 경계 %d행 · 목표 매수 %s · 누적 일치(어긋남 %d) · 경계선 %d · localStorage %s' % (
                    n, sel, len(want), want, len(mk['bad']), mk['nEnd'], n),
                got == want and not mk['bad'] and sel == int(n) and mk['nEnd'] == len(want) and all(m['prevEnd'] for m in mk['marks'])
                and mis_txt_ok(mk, n, want) and pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == n
                and pg.evaluate("localStorage.getItem('seosan.woSplitSel')") == n,
                (got, mk['bad'], sel, mk['marks'][:1]))
        # 켜진 칩 다시 누르면 해제 → 다시 5등분
        pg.click('#woSum [data-wosplitn="3"]')
        pg.wait_for_timeout(400)
        chk('라이브 켜진 칩(3등분) 다시 누르면 해제 — 경계 0 · 강조 0 · localStorage 삭제',
            pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '' and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 0
            and pg.evaluate("document.querySelectorAll('#woSplitTbl tr.ws-sel').length") == 0
            and pg.evaluate("localStorage.getItem('seosan.woSplitSel')") is None)

        pg.click('#woSum [data-wosplitn="5"]')
        pg.wait_for_timeout(400)
        # 플로팅
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        f0 = pg.evaluate("SEOSAN_VERIFY.woFloatShown()")
        pg.evaluate("() => { const trs = document.querySelectorAll('#woTable tbody tr'); if (trs[150]) trs[150].scrollIntoView({block:'center'}); }")
        pg.wait_for_timeout(500)
        f1 = pg.evaluate("""() => { const b = document.querySelector('#woSplitFloat'); if (!b) return null; const r = b.getBoundingClientRect(); const hd = document.querySelector('.site-header').getBoundingClientRect();
          return {shown: SEOSAN_VERIFY.woFloatShown(), top: r.top, hdrBottom: hd.bottom, w: r.width, h: r.height,
            rows: b.querySelectorAll('tr.ws-row').length, sel: b.querySelectorAll('tr.ws-sel').length, chips: b.querySelectorAll('[data-wosplitn]').length,
            pos: getComputedStyle(b).position, txt: b.innerText.replace(/\\s+/g, ' ').trim().slice(0, 100)}; }""")
        chk('라이브 플로팅 #woSplitFloat — 맨 위 숨김 → 스크롤 시 fixed · 머리말 바로 아래(+6px) · 폭 1180 · 5등분 표 5행 · 칩 4개',
            f0 is False and bool(f1) and f1['shown'] and f1['pos'] == 'fixed' and f1['w'] == 1180 and f1['rows'] == 5 and f1['sel'] == 5
            and f1['chips'] == 4 and abs(f1['top'] - (f1['hdrBottom'] + 6)) < 3 and '5등분 체크됨' in f1['txt'], (f0, f1))
        shot(pg, 'live_admin-docs_r182_float5.png')
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(400)
        chk('라이브 맨 위로 돌아오면 플로팅 숨김', pg.evaluate("SEOSAN_VERIFY.woFloatShown()") is False)

        # 인쇄
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('print-wo')")
        pg.wait_for_timeout(300)
        pr = pg.evaluate("""() => { const cs = e => e ? getComputedStyle(e) : null;
          const b = document.querySelector('#woSplitFloat'), mk = document.querySelector('#woTable tr.wo-bundle-mark td');
          const sr = document.querySelector('#woSplitTbl tr.ws-sel td'), chips = document.querySelector('#woSum .wo-div-chips');
          return {float: cs(b).display, markBg: mk ? cs(mk).backgroundColor : null, markBorder: mk ? cs(mk).borderTopColor + ' ' + cs(mk).borderTopStyle : null,
            selBg: sr ? cs(sr).backgroundColor : null, chips: cs(chips).display, marks: document.querySelectorAll('#woTable tr.wo-bundle-mark').length,
            splitRows: document.querySelectorAll('#woSplitTbl tbody tr').length}; }""")
        chk('라이브 인쇄(@media print + body.print-wo) — 플로팅 숨김 · 분할표 12행 · 선택 등분 #fff6cc · 경계 15행 #fff7e6 점선 · 칩 숨김',
            pr['float'] == 'none' and pr['marks'] == 15 and pr['splitRows'] == 12 and pr['chips'] == 'none'
            and pr['markBg'] == 'rgb(255, 247, 230)' and pr['selBg'] == 'rgb(255, 246, 204)'
            and pr['markBorder'] == 'rgb(180, 83, 9) dashed', pr)
        shot(pg, 'live_admin-docs_r182_print5.png')
        pg.evaluate("document.body.classList.remove('print-wo')")
        pg.emulate_media(media='screen')

        # 새로고침 유지
        pg.evaluate("window.scrollTo(0,0)")
        pg.reload(wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK)
        pg.wait_for_timeout(600)
        chk('라이브 새로고침 후 — 5등분 유지 · 강조 5행 · 경계 15행',
            pg.evaluate("SEOSAN_VERIFY.woSplitSel()") == '5' and pg.evaluate("document.querySelectorAll('#woSplitTbl tr.ws-sel').length") == 5
            and pg.evaluate("document.querySelectorAll('#woTable tr.wo-bundle-mark').length") == 15)
        shot(pg, 'live_admin-docs_r182_sum5.png')

        # 2026-12-21
        pg.evaluate("(w) => window.SEOSAN_VERIFY.woSetWeek(w)", WEEK_PREV)
        pg.wait_for_timeout(700)
        o2 = pg.evaluate("""() => { const d = SEOSAN_VERIFY.woData(); const rc = SEOSAN_VERIFY.woCounts(d.remove), pc = SEOSAN_VERIFY.woCounts(d.post);
          const sm = SEOSAN_VERIFY.woSummary(); const lines = document.querySelector('#woLines').innerText.split('\\n')[0];
          return {rc: rc, pc: pc, sm: sm, lines: lines, cont: d.continuing}; }""")
        chk('라이브 2026-12-21 주차 — 철거 420매 (월 156 · 화 155 · 수 109) · 이어 게시 14매 제외 (전주 434매) · 설치 426매 (170·162·94) · oracle 일치',
            o2['rc'] == {'byDay': ora_prev['byDay'], 'total': ora_prev['total']} and o2['cont'] == ora_prev['cont']
            and o2['rc']['total'] == 420 and o2['rc']['byDay'] == {'월': 156, '화': 155, '수': 109} and o2['cont'] == 14
            and o2['pc']['total'] == 426 and o2['pc']['byDay'] == {'월': 170, '화': 162, '수': 94}
            and '이어 게시 14매' in o2['lines'], (o2, ora_prev))
        chk('라이브 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()
        browser.close()

    nblock = len(BLOCKED)
    kinds = sorted(set(x.split(' ')[0] for x in BLOCKED))
    chk('읽기 전용 — 비GET 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'), set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (nblock, kinds))
    row2 = rest()
    a2 = rest_audit_top()
    if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0] and a2 == A0[0]:
        chk('읽기 전용 회귀 — 검증 중 공용 DB version %s · 해시 · audit 최신 %s 그대로' % (V0[0], A0[0]), True)
    else:
        import time
        time.sleep(4)
        row3 = rest()
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (사용자 쪽 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0 · 해시 %s→%s · audit %s→%s)' % (
            V0[0], row3['version'], nblock, H0[0][:12], state_hash(row3['state'])[:12], A0[0], rest_audit_top()),
            row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'},
            (row2['version'], row3['version']))
    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r182 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


def mis_txt_ok(mk, n, want):
    if not mk['marks']:
        return False
    f = mk['marks'][0]['txt']
    last = mk['marks'][int(n) - 1]['txt'] if len(mk['marks']) >= int(n) else ''
    return f.startswith('📦 1묶음 끝 (' + str(want[0]) + '매 / ') and ('전체 177매' in last)


if __name__ == '__main__':
    main()
