# -*- coding: utf-8 -*-
"""r170 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

  · 라이브 admin-loc.html?v=20261225r170 — app.js r170 · 공용 DB v0 연결
  · 2026-12-21 주차 — 요일별 게시 시작일 (월 12/21~12/27 · 화 12/22~12/28 · 수 12/23~12/29)
  · 2026-12-28 주차 — 진행률(입고 23/67건 34.3% · 163/423매 38.5%) · 게첨 사전준비 0%
  · 역순 — 목록·상세 코스 역순 · 인쇄(@media print) 역순 · A4 세로 PDF
  · 콘솔 오류 0 · 공용 DB version·audit·state 해시 변화 없음 (비GET 요청 차단)

    python3 seosan-banner-lottery/_deploy/verify_live_r170.py
"""
import datetime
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
VER = '20261225r170'
WEEK = '2026-12-21'
WEEK2 = '2026-12-28'
OUT = '/workspace/seosan-banner-lottery/evidence/r170'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
EXCL = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']
DAY_MON = {'월': 0, '화': 1, '수': 2}

APP_JS = '/workspace/seosan-banner-lottery/multipage/assets/app.js'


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


def expected_week(state, rid, wk):
    app = open(APP_JS, encoding='utf-8').read()
    i = app.find('var LOW_BOARD_RAW = [')
    j = app.find('];', i)
    rows = re.findall(r"\[\s*'([^']*)'\s*,\s*'([^']*)'", app[i:j])
    low = {('L%02d' % (k + 1)): r[0] for k, r in enumerate(rows)}
    places = {p['id']: p for p in state['placements']}
    apps = [a for a in state['apps'] if (a.get('round') == rid or (a.get('postStart') or '')[:10] == wk) and a.get('status') not in EXCL]
    out = {'apps': len(apps), 'rows': 0, 'delivApps': 0, 'delivRows': 0, 'byDay': {'월': 0, '화': 0, '수': 0}}
    for a in apps:
        aps = a.get('assignedPlaces') or []
        rs = aps if aps else ([{'pid': a['assignedTo']}] if a.get('assignedTo') else [])
        out['rows'] += len(rs)
        if a.get('delivered'):
            out['delivApps'] += 1
            out['delivRows'] += len(rs)
        for x in rs:
            pid = x['pid']
            d = places[pid]['day'] if pid in places else low.get(pid, '?')
            if d in out['byDay']:
                out['byDay'][d] += 1
    return out


def main():
    row0 = rest()
    v0 = row0['version']
    h0 = state_hash(row0['state'])
    a0 = rest_audit_top()
    print('server before: version %s · audit top id %s' % (v0, a0))

    # 배포된 정적 파일 내용 확인
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        chk('배포 app.js — r170 요일별 게시 시작일(boardPostStart(p, wkA)) · locPeriodTxt · locProgress · locRev(out.reverse)',
            'var pStart = exP ? exP.start : boardPostStart(p, wkA);' in js
            and "function locPeriodTxt(start, end) { return mmdd(start) + '~' + mmdd(end); }" in js
            and 'function locProgress() {' in js and 'function renderLocProgress(wkLabel, pg) {' in js
            and 'if (ui.locRev) out.reverse();' in js and 'function locExplicitPeriodOf(a) {' in js,
            len(js))
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            al = r.read().decode('utf-8', 'replace')
        chk('배포 admin-loc.html — #locProgress · #locRevChips · ?v=%s' % VER,
            'id="locProgress"' in al and 'id="locRevChips"' in al and VER in al)
        with urllib.request.urlopen(BASE + 'assets/style.css?v=' + VER, timeout=60) as r:
            cs = r.read().decode('utf-8', 'replace')
        chk('배포 style.css — .loc-progress/.lp-bar · 인쇄에서 .loc-progress 숨김',
            '.loc-progress{' in cs and '.lp-bar{' in cs and 'body.print-loc .loc-progress{display:none !important}' in cs)
    except Exception as e:
        chk('배포 파일 확인', False, e)

    e1 = expected_week(row0['state'], '2026-W50', WEEK)
    e2 = expected_week(row0['state'], '2026-W51', WEEK2)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        pg = ctx.new_page()
        blocked = []

        def guard(route):
            if route.request.method == 'GET':
                route.continue_()
            else:
                blocked.append(route.request.method + ' ' + route.request.url.split('?')[0])
                route.abort()
        ctx.route(re.compile(r'/rest/v1/'), guard)
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        pg.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        try:
            pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online && !s.saving; }", timeout=40000)
        except Exception:
            pass
        pg.wait_for_timeout(600)
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-loc — app.js?v=%s · 공용 서버 연결(v%s) · 저장 중 아님' % (VER, sync.get('version')),
            (VER in (src or '')) and sync.get('online') and not sync.get('saving') and sync.get('version') == v0, (src, sync.get('version')))

        # ① 기본 주차 (2026-12-21) — 요일별 게시 시작일
        pg.wait_for_timeout(400)
        info0 = pg.evaluate("document.querySelector('#locInfo') ? document.querySelector('#locInfo').textContent : ''")
        pr0 = pg.evaluate("window.SEOSAN_VERIFY.locProgress ? window.SEOSAN_VERIFY.locProgress() : null")
        chk('2026-12-21 주차(12월 4주차) — %d건 · %d매 · 입고 %d/%d건 (%.1f%%)' % (
            e1['apps'], e1['rows'], e1['delivApps'], e1['apps'], (e1['delivApps'] / e1['apps'] * 100) if e1['apps'] else 0),
            ('2026년 12월 4주차' in info0) and pr0 and pr0['apps'] == e1['apps'] and pr0['rows'] == e1['rows']
            and pr0['deliv']['apps'] == e1['delivApps'] and all(pr0['byDay'][d]['rows'] == e1['byDay'][d] for d in ('월', '화', '수')),
            (info0[:120], pr0 and pr0['apps'], pr0 and pr0['rows']))

        first_id = pg.evaluate("() => { const V = window.SEOSAN_VERIFY; const ids = V.locBaseIds(); return ids[0] || ''; }")
        rows1 = pg.evaluate("(id) => window.SEOSAN_VERIFY.locRows(id).map(r => ({ day: r.day, period: r.period, start: r.start, end: r.end, name: r.name }))", first_id)
        exp = {'월': '12/21~12/27', '화': '12/22~12/28', '수': '12/23~12/29'}
        chk('라이브 요일별 게시 시작일 — %s: 월 12/21~12/27 · 화 12/22~12/28 · 수 12/23~12/29 (모든 행 요일=시작요일)' % first_id,
            len(rows1) > 0 and all(r['period'] == exp.get(r['day']) for r in rows1)
            and len(set(r['period'] for r in rows1)) == 3
            and all(datetime.date.fromisoformat(r['start']).weekday() == DAY_MON[r['day']] for r in rows1),
            [(r['day'], r['period']) for r in rows1[:8]])
        pg.evaluate("(id) => window.SEOSAN_VERIFY.locPick(id)", first_id)
        pg.wait_for_timeout(300)
        dom_p = pg.evaluate("Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => tr.querySelectorAll('td')[1].innerText.trim() + ' ' + tr.querySelectorAll('td')[5].innerText.trim())")
        chk('라이브 게시위치 표 — 화면 게시기간이 월/화/수 요일별로 다르게 표시됨 (%d줄)' % len(dom_p),
            len(dom_p) == len(rows1) and any(x.startswith('월 ') for x in dom_p) and any(x.startswith('화 ') for x in dom_p)
            and any(x.startswith('수 ') for x in dom_p) and len(set(x.split(' ')[1] for x in dom_p)) == 3,
            dom_p[:6])
        os.makedirs(OUT, exist_ok=True)
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_w50.png'))

        # ② 2026-12-28 주차 — 진행률
        pg.evaluate("(w) => window.SEOSAN_VERIFY.locWeek(w)", WEEK2)
        pg.wait_for_timeout(600)
        pr2 = pg.evaluate("window.SEOSAN_VERIFY.locProgress()")
        ptxt = pg.evaluate("document.querySelector('#locProgress').innerText.replace(/\\n+/g, ' | ')")
        info2 = pg.evaluate("document.querySelector('#locInfo').textContent")
        dPct = round(e2['delivApps'] / e2['apps'] * 1000) / 10
        dRowPct = round(e2['delivRows'] / e2['rows'] * 1000) / 10
        chk('라이브 2026-12-28 주차 진행률 — %d건 · %d매 · 입고 %d/%d건 (%.1f%%) · %d/%d매 (%.1f%%)' % (
            e2['apps'], e2['rows'], e2['delivApps'], e2['apps'], dPct, e2['delivRows'], e2['rows'], dRowPct),
            pr2['apps'] == e2['apps'] and pr2['rows'] == e2['rows'] and pr2['deliv']['apps'] == e2['delivApps']
            and pr2['deliv']['rows'] == e2['delivRows'] and pr2['delivPct'] == dPct and pr2['delivRowPct'] == dRowPct
            and pr2['prep']['apps'] == 0
            and ('%d / %d건 (%.1f%%)' % (e2['delivApps'], e2['apps'], dPct)) in ptxt
            and ('%d / %d매 (%.1f%%)' % (e2['delivRows'], e2['rows'], dRowPct)) in ptxt
            and ('게첨 완료 0/%d건 (0.0%%)' % e2['apps']) in info2,
            (pr2, ptxt[:240], info2[:120]))
        chk('라이브 진행률 바 — 게첨 사전준비 0%% · 입고 %.1f%% · 요일별 매수 %d/%d/%d매' % (
            dPct, e2['byDay']['월'], e2['byDay']['화'], e2['byDay']['수']),
            pg.evaluate("Array.from(document.querySelectorAll('#locProgress .lp-bar i')).map(i => i.style.width)") == ['0%', '%.1f%%' % dPct]
            and all(pr2['byDay'][d]['rows'] == e2['byDay'][d] for d in ('월', '화', '수')),
            pg.evaluate("Array.from(document.querySelectorAll('#locProgress .lp-bar i')).map(i => i.style.width)"))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_w51.png'))

        # ③ 역순 — 목록·상세 코스
        ids_norm = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
        target = pg.evaluate("""() => { const V = window.SEOSAN_VERIFY, ids = V.locBaseIds();
          let best = '', bn = 0;
          ids.forEach(function (id) { const rows = V.locRows(id); const ds = new Set(rows.map(r => r.day));
            if (ds.size === 3 && rows.length > bn) { best = id; bn = rows.length; } });
          return best || ids[0]; }""")
        norm_rows = pg.evaluate("(id) => window.SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.place + '|' + r.period)", target)
        pg.evaluate("(id) => window.SEOSAN_VERIFY.locPick(id)", target)
        pg.wait_for_timeout(300)
        pg.evaluate("window.SEOSAN_VERIFY.locRev(true)")
        pg.wait_for_timeout(400)
        ids_rev = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'))")
        rev_rows = pg.evaluate("(id) => window.SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.place + '|' + r.period)", target)
        dom_days = pg.evaluate("Array.from(document.querySelectorAll('#locDetail tbody tr')).map(tr => tr.querySelectorAll('td')[1].innerText.trim())")
        head_txt = pg.evaluate("document.querySelector('.loc-detail-head').innerText")
        chk('라이브 역순 — 목록 %d건 정확한 역순 · 상세 코스 정확한 역순 (첫 행 수요일 · 마지막 행 월요일)' % len(ids_norm),
            len(ids_norm) == e2['apps'] and ids_rev == ids_norm[::-1] and rev_rows == norm_rows[::-1]
            and dom_days and dom_days[0] == '수' and dom_days[-1] == '월' and '역순 출력' in head_txt,
            (len(ids_norm), dom_days[:3], dom_days[-3:], head_txt[:80]))
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_rev.png'))

        # ④ 역순 인쇄 (인쇄 화면 · PDF)
        pg.evaluate("(id) => window.SEOSAN_VERIFY.locPrint(id)", target)
        pg.wait_for_timeout(120)
        pg.emulate_media(media='print')
        pg.wait_for_timeout(300)
        pr = pg.evaluate("""() => {
          const rows = Array.from(document.querySelectorAll('#locDetail tbody tr'));
          const prog = document.querySelector('#locProgress');
          const left = document.querySelector('.loc-left');
          const tbl = document.querySelector('#locDetail table');
          return { n: rows.length, first: rows.length ? rows[0].innerText.replace(/\\s+/g, ' ').trim() : '',
            last: rows.length ? rows[rows.length - 1].innerText.replace(/\\s+/g, ' ').trim() : '',
            prog: prog ? getComputedStyle(prog).display : 'none', left: left ? getComputedStyle(left).display : 'none',
            vis: document.querySelector('#locPanel') ? getComputedStyle(document.querySelector('#locPanel')).visibility : 'none',
            w: tbl ? Math.round(tbl.getBoundingClientRect().width) : 0, dw: document.documentElement.clientWidth };
        }""")
        chk('라이브 역순 인쇄 — 인쇄 표도 역순(첫 행 수요일 · 마지막 행 월요일) · 진행률·목록 숨김 · 표 폭 용지 안',
            pr['vis'] == 'visible' and pr['n'] == len(norm_rows) and pr['first'].split(' ')[1] == '수'
            and pr['last'].split(' ')[1] == '월' and pr['prog'] == 'none' and pr['left'] == 'none' and pr['w'] <= pr['dw'], pr)
        pdf = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
        pp = os.path.join(OUT, 'live_r170_loc_rev.pdf')
        open(pp, 'wb').write(pdf)
        try:
            import fitz
            d = fitz.open(pp)
            npg = d.page_count
            sz = (round(d[0].rect.width), round(d[0].rect.height))
            pgt = [x.get_text() for x in d]
            txt = ''.join(pgt)
            d[0].get_pixmap(dpi=100).save(os.path.join(OUT, 'live_print_rev_p1.png'))
            d.close()
        except Exception as e:
            npg, sz, txt, pgt = 0, (0, 0), str(e), []
        chk('라이브 역순 인쇄 PDF — A4 세로 %s · %d쪽 · 게시기간(MM/DD~MM/DD) 텍스트 있음' % (sz, npg),
            sz == (595, 842) and npg >= 1 and ('~' in txt and '/' in txt), (sz, npg, txt[:160]))
        chk('라이브 인쇄 PDF 레이아웃 — 첫 장에 머리글과 표가 함께 시작(빈 첫 장 없음) · 다음 장 머리글 반복',
            npg >= 1 and pgt and ('설치요일' in pgt[0]) and ('~' in pgt[0])
            and (npg < 2 or ('설치요일' in pgt[1] and '~' in pgt[1])),
            [len(x) for x in pgt] + [x[:80] for x in pgt[:2]])
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(700)
        chk('라이브 인쇄 뒤 정리 — body.print-loc 해제 · @page 규칙 비움',
            'print-loc' not in pg.evaluate("document.body.className")
            and pg.evaluate("document.getElementById('printPageRule').textContent") == '')
        pg.evaluate("window.SEOSAN_VERIFY.locRev(false)")
        pg.wait_for_timeout(300)
        chk('라이브 정순 복귀 — 상세 코스가 원래 순서로',
            pg.evaluate("(id) => window.SEOSAN_VERIFY.locRows(id).map(r => r.day + '|' + r.name + '|' + r.place + '|' + r.period)", target) == norm_rows)
        pg.evaluate("(w) => window.SEOSAN_VERIFY.locWeek(w)", WEEK)
        pg.wait_for_timeout(400)
        pg.evaluate("(id) => window.SEOSAN_VERIFY.locPick(id)", first_id)
        pg.wait_for_timeout(300)

        chk('라이브 게시위치 콘솔 오류 0', len(errs) == 0, errs[:4])
        nblock = len(blocked)
        chk('라이브 읽기 전용 — 비GET 요청 차단(%d건)' % nblock, nblock >= 0 and all(x.split(' ')[0] in ('POST', 'PATCH', 'DELETE') for x in blocked), blocked[:4])
        ctx.close()
        br.close()

    row1 = rest()
    a1 = rest_audit_top()
    chk('읽기 전용 — 공용 DB version 그대로 (%s) · 감사 로그 최신 id 그대로 (%s) · state 해시 그대로' % (v0, a0),
        row1['version'] == v0 and a1 == a0 and state_hash(row1['state']) == h0,
        (row1['version'], a1, state_hash(row1['state'])[:12], h0[:12]))
    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r170 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
