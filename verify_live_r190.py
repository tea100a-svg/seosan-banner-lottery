# -*- coding: utf-8 -*-
"""r190 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r190.py

  · 배포 파일 — admin-docs.html · admin-loc.html ?v=20261229r190 · app.js r190 코드 · 구버전(20261229r189) 없음
  · 공용 DB — lottery_state 읽기 전용(version·해시 그대로 · 비GET 전부 차단)
  · 라이브 admin-docs.html — 기본 게첨 주(화요일 → 이번 주 2026-12-28) · 이어 게시 9행: 회수 두 칸 빈 칸,
    게시 두 칸 🔁 이어 게시 배지 + 파란 글씨 #1d4ed8 + title "🔁 이어 게시 …" · 요약 줄 그대로 · 인쇄 유지
  · 라이브 admin-loc.html — 기본 회차 2027-01-04: 목록 🔁 이어 게시 1매(G-2026-W52-04) · 상세 요약·표 배지·파란 글씨
    · 2026-12-28: BM-261224-247 7매 · BM-261224-216 2매(7행 중 2행) · 인쇄 유지
  · 콘솔 오류 0
"""
import datetime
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
VER = '20261229r190'
OLD = '20261229r189'
OUT = '/workspace/seosan-banner-lottery/evidence/r190'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
V0 = [None]
H0 = [None]
BLOCKED = []
PREV_STATUS = ['게시중', '입고완료', '게시종료']
HIDE_STATUS = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']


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


def main():
    html = fetch(BASE + 'admin-docs.html?x=' + str(int(time.time())))
    html2 = fetch(BASE + 'admin-loc.html?x=' + str(int(time.time())))
    app = fetch(BASE + 'assets/app.js?v=' + VER + '&x=' + str(int(time.time())))
    chk('라이브 배포 파일 — ?v=%s (admin-docs.html · admin-loc.html) · 구버전(%s) 없음' % (VER, OLD),
        ('assets/app.js?v=' + VER) in html and ('assets/style.css?v=' + VER) in html and OLD not in html
        and ('assets/app.js?v=' + VER) in html2 and ('assets/style.css?v=' + VER) in html2 and OLD not in html2
        and '<td class="wo-cell blank wo-cont-blank"></td>' in app and 'function locContinueKeysOf(a, wk, prevList, rowsAt) {' in app)

    row = rest()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    st = row['state']
    chk('공용 DB /lottery_state — v%s (>=320) · 읽기 전용' % row['version'], int(row.get('version') or 0) >= 320)
    wo_or = oracle_wo_cont(st, '2026-12-28')
    loc_or_0104 = oracle_loc_cont(st, '2027-01-04')
    loc_or_1228 = oracle_loc_cont(st, '2026-12-28')
    print('  oracle — wo 2026-12-28: %d · loc 2027-01-04: %s · loc 2026-12-28: %s'
          % (len(wo_or), {k: len(v) for k, v in loc_or_0104.items()}, {k: len(v) for k, v in loc_or_1228.items()}))

    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date()
    off = [1, 0, -1, -2, 4, 3, 2][today.weekday()]
    d = today + datetime.timedelta(days=off)
    exp_wo_def = (d - datetime.timedelta(days=d.weekday())).isoformat()
    exp_loc_def = (today - datetime.timedelta(days=today.weekday()) + datetime.timedelta(days=7)).isoformat()

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route(re.compile(r'/rest/v1/'), guard_route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        # ── admin-docs
        pg.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-docs — 공용 서버 연결(v%s) · ready(%s)' % (sync.get('version'), sync.get('ready')),
            sync.get('online') and sync.get('ready') and sync.get('version') == V0[0], sync)
        got_def = pg.evaluate("SEOSAN_VERIFY.woWeek()")
        chk('라이브 admin-docs 기본 게첨 주(%s) — %s' % (today.isoformat(), exp_wo_def), got_def == exp_wo_def, got_def)
        pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-28')")
        pg.wait_for_timeout(700)
        d28 = pg.evaluate("""() => {
            const trs = Array.from(document.querySelectorAll('#woTable tbody tr'));
            const cont = trs.filter(tr => tr.hasAttribute('data-cont'));
            const rows = cont.map(tr => {
                const td = Array.from(tr.querySelectorAll('td'));
                const badge = td[3].querySelector('.wo-cont-badge');
                const ok = [
                    td.length === 5, tr.classList.contains('wo-row-cont'),
                    td[1].classList.contains('wo-cont-blank') && td[2].classList.contains('wo-cont-blank'),
                    td[1].innerText.trim() === '' && td[2].innerText.trim() === '',
                    !td[1].querySelector('.wo-cont-badge') && !td[2].querySelector('.wo-cont-badge'),
                    !!badge && badge.textContent === '🔁 이어 게시',
                    td[3].classList.contains('wo-cont-cell') && td[4].classList.contains('wo-cont-cell'),
                    getComputedStyle(td[3]).color === 'rgb(29, 78, 216)' && getComputedStyle(td[4]).color === 'rgb(29, 78, 216)',
                    getComputedStyle(td[3]).backgroundColor === 'rgb(244, 247, 253)',
                    (td[3].getAttribute('title') || '').indexOf('🔁 이어 게시 ') === 0,
                    (td[4].getAttribute('title') || '').indexOf('🔁 이어 게시 ') === 0
                ];
                return {slot: (tr.querySelector('.wo-slot') || {}).innerText || '', ok: ok, bad: ok.map((v, i) => v ? null : i).filter(x => x !== null)};
            });
            const nonCont = trs.filter(tr => !tr.hasAttribute('data-cont'));
            return {total: trs.length, cont: cont.length, rows: rows,
                nonContCell: nonCont.filter(tr => tr.querySelector('.wo-cont-badge, .wo-cont-cell')).length,
                lines: document.querySelector('#woLines').innerText.replace(/\\s+/g, ' ')};
        }""")
        chk('라이브 admin-docs 2026-12-28 — %d줄 · 이어 게시 %d행(oracle %d) — 회수 두 칸 빈 칸 · 게시 두 칸 🔁 이어 게시 배지+파란 글씨 #1d4ed8+title "🔁 이어 게시 …" (불량 %d · 일반 행 배지 %d)'
            % (d28['total'], d28['cont'], len(wo_or), sum(1 for r in d28['rows'] if r['bad']), d28['nonContCell']),
            d28['total'] == 580 and d28['cont'] == len(wo_or) and len(wo_or) == 9
            and all(len(r['bad']) == 0 for r in d28['rows']) and d28['nonContCell'] == 0,
            (d28['total'], d28['cont'], len(wo_or), [r for r in d28['rows'] if r['bad']][:2]))
        chk('라이브 admin-docs 요약 줄 — 철거 417매 · 🔁 이어 게시 9매는 회수 제외 (전주 게시 426매 중) · 설치 424매',
            '총 417매' in d28['lines'] and '🔁 이어 게시 9매는 회수 제외' in d28['lines'] and '전주 게시 426매 중' in d28['lines'] and '총 424매' in d28['lines'],
            d28['lines'][:240])
        shot(pg, 'live_admin-docs_r190_cont.png')

        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('print-wo')")
        pg.wait_for_timeout(200)
        pr = pg.evaluate("""() => {
            const tr = document.querySelector('#woTable tbody tr[data-cont="1"]');
            const td = Array.from(tr.querySelectorAll('td'));
            const b = td[3].querySelector('.wo-cont-badge');
            return {badgeColor: b ? getComputedStyle(b).color : '', badgeBg: b ? getComputedStyle(b).backgroundColor : '',
                cellColor: getComputedStyle(td[3]).color, cellBg: getComputedStyle(td[3]).backgroundColor,
                blankBg: getComputedStyle(td[1]).backgroundColor, blankTxt: td[1].innerText.trim() + '|' + td[2].innerText.trim()};
        }""")
        chk('라이브 인쇄(@media print · body.print-wo) — 🔁 이어 게시 배지 파랑 · 게시 칸 #f4f7fd · 회수 칸 흰 바탕·빈 칸',
            pr['badgeColor'] == 'rgb(29, 78, 216)' and pr['badgeBg'] == 'rgb(232, 239, 255)' and pr['cellColor'] == 'rgb(29, 78, 216)'
            and pr['cellBg'] == 'rgb(244, 247, 253)' and pr['blankBg'] == 'rgb(255, 255, 255)' and pr['blankTxt'] == '|', pr)
        shot(pg, 'live_admin-docs_r190_print.png')
        pg.emulate_media(media='screen')
        pg.evaluate("document.body.classList.remove('print-wo')")

        # ── admin-loc
        pg.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(600)
        got_loc = pg.evaluate("SEOSAN_VERIFY.locWeek()")
        chk('라이브 admin-loc 기본 회차(%s) — %s' % (today.isoformat(), exp_loc_def), got_loc == exp_loc_def, got_loc)

        def loc_list():
            return pg.evaluate("""() => Array.from(document.querySelectorAll('#locList .loc-item')).filter(b => Number(b.getAttribute('data-loccont') || 0) > 0)
                .map(b => ({id: b.getAttribute('data-locpick'), n: Number(b.getAttribute('data-loccont')),
                    txt: (b.querySelector('.li-cont') || {}).textContent || '',
                    color: b.querySelector('.li-cont') ? getComputedStyle(b.querySelector('.li-cont')).color : ''}))""")

        pg.evaluate("SEOSAN_VERIFY.locWeek('2027-01-04')")
        pg.wait_for_timeout(450)
        l01 = loc_list()
        w01 = {k: len(v) for k, v in loc_or_0104.items()}
        chk('라이브 admin-loc 2027-01-04 목록 — 이어 게시 %d건 %d매(oracle %s) · 🔁 이어 게시 N매 배지(#1d4ed8)'
            % (len(l01), sum(x['n'] for x in l01), w01),
            {x['id']: x['n'] for x in l01} == w01 and all(x['txt'] == '🔁 이어 게시 ' + str(x['n']) + '매' and x['color'] == 'rgb(29, 78, 216)' for x in l01), l01)
        aid01 = list(loc_or_0104.keys())[0] if loc_or_0104 else ''
        pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", aid01)
        pg.wait_for_timeout(350)
        d01 = pg.evaluate("""() => {
            const det = document.querySelector('#locDetail');
            const trs = Array.from(det.querySelectorAll('.loc-table tbody tr'));
            const ctr = trs.filter(tr => tr.hasAttribute('data-loccont'));
            const h = det.querySelector('.loc-cont-head');
            return {head: h ? h.textContent : '', headColor: h ? getComputedStyle(h).color : '',
                rows: trs.length, cont: ctr.length,
                marks: ctr.map(tr => (tr.querySelector('.loc-cont-mark') || {}).textContent || ''),
                placeColor: ctr.length ? getComputedStyle(ctr[0].querySelector('.loc-place b')).color : '',
                rowBg: ctr.length ? getComputedStyle(ctr[0].querySelector('.loc-place')).backgroundColor : '',
                nonContMark: trs.filter(tr => !tr.hasAttribute('data-loccont')).filter(tr => tr.querySelector('.loc-cont-mark')).length};
        }""")
        chk('라이브 admin-loc 2027-01-04 상세(%s) — 요약 "🔁 이어 게시 1매"(#1d4ed8) · 표 %d행 중 이어 게시 %d행 · 배지+파란 글씨 #1d4ed8+행 배경 #f4f7fd'
            % (aid01, d01['rows'], d01['cont']),
            aid01 == 'G-2026-W52-04' and d01['head'] == '🔁 이어 게시 1매' and d01['headColor'] == 'rgb(29, 78, 216)'
            and d01['rows'] == 1 and d01['cont'] == 1 and d01['marks'] == ['🔁 이어 게시']
            and d01['placeColor'] == 'rgb(29, 78, 216)' and d01['rowBg'] == 'rgb(244, 247, 253)' and d01['nonContMark'] == 0, d01)
        shot(pg, 'live_admin-loc_r190_20270104.png')

        pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-28')")
        pg.wait_for_timeout(450)
        l28 = loc_list()
        w28 = {k: len(v) for k, v in loc_or_1228.items()}
        chk('라이브 admin-loc 2026-12-28 목록 — 이어 게시 %d건 %d매(oracle %s) · 배지 🔁 이어 게시 N매'
            % (len(l28), sum(x['n'] for x in l28), w28),
            {x['id']: x['n'] for x in l28} == w28 and all(x['txt'] == '🔁 이어 게시 ' + str(x['n']) + '매' for x in l28), l28)
        res28 = {}
        for aid in ['BM-261224-247', 'BM-261224-216']:
            pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", aid)
            pg.wait_for_timeout(350)
            res28[aid] = pg.evaluate("""() => {
                const det = document.querySelector('#locDetail');
                const trs = Array.from(det.querySelectorAll('.loc-table tbody tr'));
                const h = det.querySelector('.loc-cont-head');
                const ctr = trs.filter(tr => tr.hasAttribute('data-loccont'));
                return {head: h ? h.textContent : '', rows: trs.length, cont: ctr.length,
                    places: ctr.map(tr => (tr.querySelector('.loc-place b') || {}).textContent || ''),
                    colors: ctr.map(tr => getComputedStyle(tr.querySelector('.loc-place b')).color),
                    nonContMark: trs.filter(tr => !tr.hasAttribute('data-loccont')).filter(tr => tr.querySelector('.loc-cont-mark')).length};
            }""")
        a = res28.get('BM-261224-247', {})
        b = res28.get('BM-261224-216', {})
        chk('라이브 admin-loc 2026-12-28 상세 BM-261224-247(광고랜드) — 7행 모두 이어 게시 7매 · 요약 "🔁 이어 게시 7매" · 파란 글씨',
            a.get('rows') == 7 and a.get('cont') == 7 and a.get('head') == '🔁 이어 게시 7매'
            and all(c == 'rgb(29, 78, 216)' for c in a.get('colors', [])) and a.get('nonContMark') == 0, a)
        chk('라이브 admin-loc 2026-12-28 상세 BM-261224-216(이십일세기) — 7행 중 이어 게시 2행(석지제사거리B5 · 세무서사거리B2) · 요약 "🔁 이어 게시 2매"',
            b.get('rows') == 7 and b.get('cont') == 2 and b.get('head') == '🔁 이어 게시 2매'
            and b.get('places') == ['석지제사거리B5', '세무서사거리B2'] and all(c == 'rgb(29, 78, 216)' for c in b.get('colors', []))
            and b.get('nonContMark') == 0, b)
        shot(pg, 'live_admin-loc_r190_20261228.png')

        pg.emulate_media(media='print')
        pg.evaluate("document.body.classList.add('print-loc')")
        pg.wait_for_timeout(200)
        pl = pg.evaluate("""() => {
            const tr = document.querySelector('#locDetail tr[data-loccont="1"]');
            if (!tr) return null;
            const b = tr.querySelector('.loc-cont-mark');
            const pb = tr.querySelector('.loc-place b');
            return {markColor: getComputedStyle(b).color, markBg: getComputedStyle(b).backgroundColor,
                placeColor: getComputedStyle(pb).color, rowBg: getComputedStyle(tr.querySelector('.loc-place')).backgroundColor,
                display: getComputedStyle(b).display};
        }""")
        chk('라이브 인쇄(@media print · body.print-loc) — 이어 게시 배지 파랑(#1d4ed8·#e8efff) · 게시장소 파란 글씨 · 행 배경 #f4f7fd · 숨김 아님',
            pl and pl['markColor'] == 'rgb(29, 78, 216)' and pl['markBg'] == 'rgb(232, 239, 255)'
            and pl['placeColor'] == 'rgb(29, 78, 216)' and pl['rowBg'] == 'rgb(244, 247, 253)' and pl['display'] != 'none', pl)
        shot(pg, 'live_admin-loc_r190_print.png')
        pg.emulate_media(media='screen')
        pg.evaluate("document.body.classList.remove('print-loc')")

        chk('라이브 콘솔 오류 0', len(errs) == 0, errs[:4])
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
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB v%s → v%s (다른 기기 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], nblock),
                row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r190 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
