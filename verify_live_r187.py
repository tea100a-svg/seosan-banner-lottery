# -*- coding: utf-8 -*-
"""r187 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r187.py

  · 배포 파일 — admin-docs.html/assets/app.js/style.css ?v=20261228r187 · r187 요일별 기본 주차 코드
  · 라이브 작업지시서(오늘 2026-12-28 월) https://tea100a-svg.github.io/seosan-banner-lottery/admin-docs.html
    — 선택 없이 기본 2026-12-28 주차 · #woDatePick 2026-12-28 · 제목 12월 28/29/30일 · 칩 이번 주 12-28 active
  · 「빈 게시대 포함(전체)」 #woAllChk 기본 체크(ui.woAll: true) — 580줄 · 2320칸 · 체크 해제 시 453줄 · 1812칸 · 다시 체크 580줄
  · 수동 선택 — 칩 2027-01-04 · 날짜 선택기 2026-12-21 · woSetWeek('') 해제 → 2026-12-28 복귀
  · woDefaultWeek 유닛 8일치 · r186 회귀(453줄 · 회수 요청 6행 12칸 보라 · 이어 게시 9 파랑 · 미입고 빨강) · 인쇄 유지
  · 공용 DB — version·해시 그대로(비GET 전부 차단)
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261228r187'
OLD = '20261228r186'
WEEK = '2026-12-28'
OUT = '/workspace/seosan-banner-lottery/evidence/r187'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
V0 = [None]
H0 = [None]
BLOCKED = []
PURPLE = 'rgb(91, 33, 182)'
PURPLE_BG = 'rgb(243, 232, 255)'


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest():
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=HDR)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def fetch(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', errors='replace')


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


STATE_JS = """() => ({
  week: SEOSAN_VERIFY.woWeek(),
  ref: SEOSAN_VERIFY.woWeekRef(),
  head: SEOSAN_VERIFY.woHead(),
  chips: SEOSAN_VERIFY.woChips(),
  roundPost: SEOSAN_VERIFY.round().ROUND.postStart,
  allChk: !!(document.querySelector('#woAllChk') && document.querySelector('#woAllChk').checked),
  lines: String((document.querySelector('#woLines') || {}).textContent || '')
})"""

TABLE_JS = """() => {
  const table = document.querySelector('#woTable table');
  if (!table) return null;
  const trs = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)'));
  const cells = Array.from(document.querySelectorAll('#woTable tbody td.wo-cell'));
  const nonEmpty = cells.filter(td => td.innerText.trim());
  const norm = s => String(s == null ? '' : s).replace(/\\s+/g, '');
  const wrapped = [];
  cells.forEach(td => {
    const cs = getComputedStyle(td);
    const lh = parseFloat(cs.lineHeight) || 16;
    const inner = td.getBoundingClientRect().height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    if (inner > lh * 1.5 + 0.5) wrapped.push(td.innerText.trim().slice(0, 30));
  });
  const styleBad = cells.filter(td => { const cs = getComputedStyle(td);
    return !(cs.whiteSpace === 'nowrap' && cs.overflow === 'hidden' && cs.textOverflow === 'ellipsis'); }).length;
  const titleMissing = nonEmpty.filter(td => !td.hasAttribute('title')).length;
  const titleBad = nonEmpty.filter(td => norm(td.getAttribute('title')) !== norm(td.innerText)).length;
  const tr0 = trs[0];
  const colsW = tr0 ? Array.from(tr0.children).map(td => Math.round(td.getBoundingClientRect().width)) : [];
  const cont = Array.from(document.querySelectorAll('#woTable tbody tr[data-cont="1"]')).map(tr => getComputedStyle(tr.children[1]).color);
  const miss = Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-miss="1"] td.wo-miss-cell')).map(td => getComputedStyle(td).color);
  const retCells = Array.from(document.querySelectorAll('#woTable tbody td.wo-ret-cell'));
  const ret0 = retCells[0] ? getComputedStyle(retCells[0]) : null;
  return { layout: getComputedStyle(table).tableLayout, colsW: colsW, rows: trs.length, cells: cells.length,
    nonEmpty: nonEmpty.length, nWrapped: wrapped.length, styleBad: styleBad, titleMissing: titleMissing, titleBad: titleBad,
    ret: document.querySelectorAll('#woTable tbody tr[data-wo-ret="1"]').length, retCells: retCells.length,
    retTags: document.querySelectorAll('#woTable tbody .wo-ret-tag').length,
    retColor: ret0 ? ret0.color : null, retFw: ret0 ? ret0.fontWeight : null, retBg: ret0 ? ret0.backgroundColor : null,
    cont: cont, miss: miss };
}"""


def main():
    html = fetch(BASE + 'admin-docs.html')
    app = fetch(BASE + 'assets/app.js?v=' + VER)
    chk('라이브 배포 파일 — admin-docs.html ?v=%s (app.js · style.css) · 구버전(%s) 없음' % (VER, OLD),
        ('assets/app.js?v=' + VER) in html and ('assets/style.css?v=' + VER) in html and OLD not in html)
    chk('라이브 admin-docs.html — r187 안내 문구(일·월·화·수는 이번 주 · 목·금·토는 다음 주)',
        '일·월·화·수는 이번 주' in html and '목·금·토는 다음 주' in html)
    chk('라이브 app.js — r187 코드(WO_DEFAULT_OFF · woDefaultWeek · woWeekRef · woWeekVal) · r186 회수 요청 코드',
        "var WO_DEFAULT_OFF = [1, 0, -1, -2, 4, 3, 2];" in app
        and "function woDefaultWeek(baseIso) {" in app
        and "function woWeekRef() {" in app
        and "function woWeekVal() { return weekStartOf(ui.woWeek || woDefaultWeek()); }" in app
        and "woDay: '', woAll: true, offDay:" in app
        and "var rmReq = !!(ra && ra.returnRequested === true);" in app)

    row = rest()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('공용 DB /lottery_state 읽기 — HTTP 200 · version %s (>= 312)' % row['version'], row['version'] >= 312)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route(re.compile(r'/rest/v1/'), guard_route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-docs — app.js?v=%s · 공용 서버 연결(v%s) · ready(%s)' % (VER, sync.get('version'), sync.get('ready')),
            VER in (app_src(pg) or '') and sync.get('online') and sync.get('ready') and sync.get('version') == V0[0], (app_src(pg), sync))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(900)

        s = pg.evaluate(STATE_JS)
        chk('라이브 오늘(2026-12-28 월) 선택 없이 기본 — woWeek 2026-12-28 · woWeekRef 2026-12-28 · #woDatePick 2026-12-28 · 제목 "12월 28일 / 12월 29일 / 12월 30일 작업지시서"',
            s['week'] == '2026-12-28' and s['ref'] == '2026-12-28' and s['head']['pick'] == '2026-12-28'
            and s['head']['title'] == '12월 28일 / 12월 29일 / 12월 30일  작업지시서'
            and '2026-12-28' in s['head']['week'] and '12월 5주차' in s['head']['week'], s)
        chips = s['chips']
        chk('라이브 주차 칩 4개 — 지난 주 12-21 · 이번 주 12-28(active) · 다음 주 01-04 · 01-11 · ROUND.postStart(%s)와 무관' % s['roundPost'],
            len(chips) == 4 and [c['v'] for c in chips] == ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11']
            and chips[0]['t'].startswith('지난 주 · ') and chips[1]['t'].startswith('이번 주 · ') and chips[2]['t'].startswith('다음 주 · ')
            and [c['v'] for c in chips if c['active']] == ['2026-12-28'], chips)
        shot(pg, 'live_admin-docs_r187_default_20261228.png')

        chk('라이브 「빈 게시대 포함(전체)」 #woAllChk 기본 체크 — true · 안내 줄에 "자동 제외" 없음',
            s['allChk'] is True and '자동 제외' not in s['lines'], (s['allChk'], s['lines'][-80:]))

        t = pg.evaluate(TABLE_JS)
        chk('라이브 r185·r186 회귀(2026-12-28 표 · 빈 게시대 포함 기본) — fixed · 칸 폭 [%s] · 580줄 · 2320칸(비어있지 않은 칸 1676) · 두 줄 0 · title 불일치 0 · ellipsis 0 · 회수 요청 6행(12칸·태그 6) 보라 rgb(91,33,182)·800·배경 rgb(243,232,255) · 이어 게시 9 파랑 · 미입고 빨강'
            % (', '.join(map(str, t['colsW'])) if t else '-'),
            t and t['layout'] == 'fixed' and t['colsW'] == [156, 377, 120, 377, 120] and t['rows'] == 580 and t['cells'] == 2320
            and t['nonEmpty'] == 1676
            and t['nWrapped'] == 0 and t['styleBad'] == 0 and t['titleMissing'] == 0 and t['titleBad'] == 0
            and t['ret'] == 6 and t['retCells'] == 12 and t['retTags'] == 6
            and t['retColor'] == PURPLE and t['retFw'] == '800' and t['retBg'] == PURPLE_BG
            and len(t['cont']) == 9 and all(c == 'rgb(29, 78, 216)' for c in t['cont'])
            and len(t['miss']) >= 1 and all(c == 'rgb(220, 38, 38)' for c in t['miss']), t)
        shot(pg, 'live_admin-docs_r187_default_allchk.png')

        # 「빈 게시대 포함(전체)」 토글 — 체크 해제 → 빈 자리 제외(453줄) · 다시 체크 → 580줄
        pg.click('#woAllChk')
        pg.wait_for_timeout(500)
        so = pg.evaluate(STATE_JS)
        to = pg.evaluate(TABLE_JS)
        chk('라이브 빈 게시대 토글(체크 해제 클릭) — #woAllChk false · 453줄 · 1812칸 · "빈 자리(철거·설치 모두 없음) 77면 자동 제외" · 회수 요청 6행 12칸',
            so['allChk'] is False and to['rows'] == 453 and to['cells'] == 1812 and to['nWrapped'] == 0 and to['titleBad'] == 0
            and '빈 자리(철거·설치 모두 없음) 77면 자동 제외' in so['lines'] and to['retCells'] == 12,
            (so['allChk'], to['rows'], to['cells'], so['lines'][-90:]))
        shot(pg, 'live_admin-docs_r187_allchk_off.png')
        pg.click('#woAllChk')
        pg.wait_for_timeout(500)
        sc = pg.evaluate(STATE_JS)
        tc = pg.evaluate(TABLE_JS)
        chk('라이브 빈 게시대 토글(다시 체크 클릭) — #woAllChk true · 580줄 · 2320칸 복귀 · "자동 제외" 안내 사라짐',
            sc['allChk'] is True and tc['rows'] == 580 and tc['cells'] == 2320 and '자동 제외' not in sc['lines'],
            (sc['allChk'], tc['rows'], tc['cells']))

        # 수동 선택 — 칩 2027-01-04
        pg.click('#woWeekChips [data-woweek="2027-01-04"]')
        pg.wait_for_timeout(600)
        s2 = pg.evaluate(STATE_JS)
        chk('라이브 수동 선택 — 칩 다음 주(01-04) 클릭: woWeek 2027-01-04 · #woDatePick 2027-01-04 · 제목 "1월 4일 / 1월 5일 / 1월 6일" · active 칩 01-04',
            s2['week'] == '2027-01-04' and s2['head']['pick'] == '2027-01-04'
            and s2['head']['title'] == '1월 4일 / 1월 5일 / 1월 6일  작업지시서'
            and [c['v'] for c in s2['chips'] if c['active']] == ['2027-01-04'], s2)

        # 수동 선택 — 날짜 선택기 2026-12-21
        pg.evaluate("""() => { const el = document.querySelector('#woDatePick'); el.value = '2026-12-21'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
        pg.wait_for_timeout(600)
        s3 = pg.evaluate(STATE_JS)
        chk('라이브 수동 선택 — #woDatePick 2026-12-21: woWeek 2026-12-21 · 제목 "12월 21일 / 12월 22일 / 12월 23일" · active 칩 12-21',
            s3['week'] == '2026-12-21' and s3['head']['pick'] == '2026-12-21'
            and s3['head']['title'] == '12월 21일 / 12월 22일 / 12월 23일  작업지시서'
            and [c['v'] for c in s3['chips'] if c['active']] == ['2026-12-21'], s3)

        back = pg.evaluate("SEOSAN_VERIFY.woSetWeek('')")
        pg.wait_for_timeout(600)
        s4 = pg.evaluate(STATE_JS)
        chk('라이브 수동 선택 해제(woSetWeek(\'\')) → 기본 2026-12-28 복귀 · #woDatePick 2026-12-28 · active 칩 이번 주 12-28 · 580줄 복귀',
            back == '2026-12-28' and s4['week'] == '2026-12-28' and s4['head']['pick'] == '2026-12-28'
            and [c['v'] for c in s4['chips'] if c['active']] == ['2026-12-28']
            and pg.evaluate("document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)').length") == 580, (back, s4))

        seven = ['2026-12-27', '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-01', '2027-01-02', '2027-01-03']
        want7 = ['2026-12-28', '2026-12-28', '2026-12-28', '2026-12-28', '2027-01-04', '2027-01-04', '2027-01-04', '2027-01-04']
        got7 = pg.evaluate("(list) => list.map(d => SEOSAN_VERIFY.woDefaultWeek(d))", seven)
        chk('라이브 유닛 woDefaultWeek — 일·월·화·수 12/27~12/30 → 2026-12-28 · 목·금·토·일 12/31~01/03 → 2027-01-04',
            got7 == want7, dict(zip(seven, got7)))

        # ---- 인쇄 (A4 가로 1062px) ----
        pg.set_viewport_size({'width': 1062, 'height': 1000})
        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('print-wo')")
        pg.wait_for_timeout(400)
        tp = pg.evaluate(TABLE_JS)
        chk('라이브 인쇄(@media print + body.print-wo · A4 가로 1062px) — 고정 레이아웃 [%s] · 두 줄 0 · title 일치 · 회수 요청 12칸 보라 강조 유지 · 플로팅 숨김'
            % (', '.join(map(str, tp['colsW'])) if tp else '-'),
            tp and tp['layout'] == 'fixed' and tp['colsW'] == [156, 333, 120, 333, 120] and tp['rows'] == 580 and tp['nWrapped'] == 0
            and tp['titleBad'] == 0 and tp['styleBad'] == 0 and tp['retCells'] == 12
            and tp['retColor'] == PURPLE and tp['retFw'] == '800'
            and pg.evaluate("getComputedStyle(document.querySelector('#woSplitFloat')).display") == 'none', tp)
        shot(pg, 'live_admin-docs_r187_print.png')
        pg.evaluate("document.body.classList.remove('print-wo')")
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(200)

        chk('라이브 admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()
        br.close()

    nblock = len(BLOCKED)
    kinds = sorted(set(x.split(' ')[0] for x in BLOCKED))
    chk('라이브 읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (nblock, kinds))
    try:
        row2 = rest()
        if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0]:
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0], True)
        else:
            time.sleep(4)
            row3 = rest()
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (다른 기기 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], nblock),
                row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r187 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
