# -*- coding: utf-8 -*-
"""r172 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

  · 배포 app.js — r172 renderLocProgress 매수(rows) 기준 막대·주 숫자 · 건수는 .lp-sub
  · 배포 admin-loc.html — ?v=20261226r172 · #locProgress
  · 라이브 2026-12-21 주차 — 0 / 426매 (0.0%) · 426 / 426매 (100.0%) · .lp-sub 0/76건 · 76/76건
  · 라이브 2026-12-28 주차 — 사전준비 90 / 423매 (21.3%) (건수 10/67건 14.9% 아님)
    · 입고 163 / 423매 (38.5%) (건수 23/67건 34.3% 아님) · 막대 21.3% · 38.5%
  · 요일 필터(월요일) 뒤에도 진행률은 그 주 전체 그대로 · locRowsOf 합계 = 423매 = awardedQty 합계
  · 콘솔 오류 0 · 공용 DB version·audit·state 해시 변화 없음 (비GET 요청 차단)

    python3 seosan-banner-lottery/_deploy/verify_live_r172.py
"""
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
VER = '20261226r172'
OUT = '/workspace/seosan-banner-lottery/evidence/r172'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
VOID = ['반려', '낙첨', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소']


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


def pct(n, d):
    return round(n / d * 1000) / 10 if d else 0


def parse_low_boards(app):
    i = app.find('var LOW_BOARD_RAW = [')
    j = app.find('];', i)
    rows = re.findall(r"\[\s*'([^']*)'\s*,\s*'([^']*)'", app[i:j])
    return {('L%02d' % (k + 1)): (r[0], r[1]) for k, r in enumerate(rows)}


def expected_progress(state, rid, wk, app):
    places = {p['id']: p for p in state['placements']}
    low = parse_low_boards(app)

    def dayof(pid):
        if pid in places:
            return places[pid].get('day') or '?'
        if pid in low:
            return low[pid][0]
        return '?'

    def rows_of(a):
        ap = a.get('assignedPlaces') or []
        if ap:
            return [x.get('pid') for x in ap]
        if a.get('assignedTo'):
            return [a['assignedTo']]
        out = []
        keys = ['priority1'] if a.get('designatedOnly') else ['priority1', 'priority2', 'priority3']
        for k in keys:
            arr = a.get(k)
            if not isinstance(arr, list):
                arr = [a.get('p1'), a.get('p2'), a.get('p3')] if k == 'priority1' else []
            for x in arr:
                if x and x not in out:
                    out.append(x)
        return out

    apps = [a for a in state['apps']
            if a.get('status') not in VOID and (a.get('round') == rid or (a.get('postStart') or '')[:10] == wk)]
    out = {'apps': len(apps), 'rows': 0, 'prepApps': 0, 'prepRows': 0, 'delivApps': 0, 'delivRows': 0, 'awQty': 0}
    for a in apps:
        rp = rows_of(a)
        aw = a.get('awardedQty')
        if aw is not None:
            out['awQty'] += int(aw or 0)
        elif a.get('assignedPlaces') or a.get('assignedTo'):
            out['awQty'] += len(rp)
        if not rp:
            continue
        out['rows'] += len(rp)
        prep = bool(a.get('locPrep'))
        deliv = bool(a.get('delivered'))
        if prep:
            out['prepApps'] += 1
            out['prepRows'] += len(rp)
        if deliv:
            out['delivApps'] += 1
            out['delivRows'] += len(rp)
    out['prepPct'] = pct(out['prepRows'], out['rows'])
    out['prepAppsPct'] = pct(out['prepApps'], out['apps'])
    out['delivPct'] = pct(out['delivRows'], out['rows'])
    out['delivAppsPct'] = pct(out['delivApps'], out['apps'])
    return out


def wstr(v):
    return '%s%%' % (int(v) if v == int(v) else v)


def wait_sync(pg, timeout=40000):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online && !s.saving; }", timeout=timeout)
    except Exception:
        pass


def dom_prog(pg):
    return pg.evaluate("""() => {
      const box = document.querySelector('#locProgress');
      if (!box) return null;
      return {
        nums: Array.from(box.querySelectorAll('.lp-num')).map(e => e.textContent.trim()),
        subs: Array.from(box.querySelectorAll('.lp-sub')).map(e => e.textContent.trim()),
        widths: Array.from(box.querySelectorAll('.lp-bar i')).map(e => e.style.width),
        head: box.querySelector('.lp-head') ? box.querySelector('.lp-head').innerText.replace(/\\s+/g, ' ').trim() : ''
      };
    }""")


def main():
    row0 = rest()
    v0 = row0['version']
    h0 = state_hash(row0['state'])
    a0 = rest_audit_top()
    print('server before: version %s · audit top id %s' % (v0, a0))

    # 배포 정적 파일
    try:
        with urllib.request.urlopen(BASE + 'assets/app.js?v=' + VER, timeout=60) as r:
            js = r.read().decode('utf-8', 'replace')
        chk('배포 app.js — r172 renderLocProgress: 막대 prepRowPct/delivRowPct · .lp-num 매수 · .lp-sub 건수 · 설명문 매수 기준',
            "'<div class=\"lp-bar lp-prep\"><i style=\"width:' + pg.prepRowPct + '%\"></i></div>'" in js
            and "'<div class=\"lp-bar lp-deliv\"><i style=\"width:' + pg.delivRowPct + '%\"></i></div>'" in js
            and "pg.prep.rows + ' / ' + pg.rows + '매 (' + pg.prepRowPct.toFixed(1) + '%)" in js
            and "pg.deliv.rows + ' / ' + pg.rows + '매 (' + pg.delivRowPct.toFixed(1) + '%)" in js
            and "'<span class=\"lp-sub\">' + pg.prep.apps + ' / ' + pg.apps + '건</span></div>'" in js
            and "'<span class=\"lp-sub\">' + pg.deliv.apps + ' / ' + pg.apps + '건</span></div>'" in js
            and "width:' + pg.prepPct" not in js and "width:' + pg.delivPct" not in js
            and '진행률은 설치현수막 수량(매수) 기준' in js, len(js))
        with urllib.request.urlopen(BASE + 'admin-loc.html?v=' + VER, timeout=60) as r:
            al = r.read().decode('utf-8', 'replace')
        chk('배포 admin-loc.html — #locProgress · app.js?v=%s' % VER,
            'id="locProgress"' in al and 'app.js?v=' + VER in al)
    except Exception as e:
        chk('배포 파일 확인', False, e)
        js = open('/workspace/seosan-banner-lottery/multipage/assets/app.js', encoding='utf-8').read()

    e50 = expected_progress(row0['state'], '2026-W50', '2026-12-21', js)
    e51 = expected_progress(row0['state'], '2026-W51', '2026-12-28', js)
    print('expected 12-21:', e50)
    print('expected 12-28:', e51)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        blocked = []

        def guard(route):
            if route.request.method == 'GET':
                route.continue_()
            else:
                blocked.append(route.request.method + ' ' + route.request.url.split('?')[0])
                route.fulfill(status=200, content_type='application/json', body='[]')
        ctx.route(re.compile(r'/rest/v1/'), guard)
        errs = []
        pg = ctx.new_page()
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        os.makedirs(OUT, exist_ok=True)

        pg.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(600)
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-loc — app.js?v=%s · 공용 서버 연결(v%s) · 저장 중 아님' % (VER, sync.get('version')),
            (VER in (src or '')) and sync.get('online') and not sync.get('saving') and sync.get('version') == v0, (src, sync.get('version')))
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(600)

        def check_week(wk, exp, tag):
            pg.evaluate("(wk) => SEOSAN_VERIFY.locWeek(wk)", wk)
            pg.wait_for_timeout(600)
            pr = pg.evaluate("SEOSAN_VERIFY.locProgress()")
            d = dom_prog(pg)
            chk('라이브 %s locProgress() — %d건 · %d매 · 사전준비 %d/%d매 (%.1f%%) · 입고 %d/%d매 (%.1f%%)' % (
                tag, exp['apps'], exp['rows'], exp['prepRows'], exp['rows'], exp['prepPct'], exp['delivRows'], exp['rows'], exp['delivPct']),
                pr['apps'] == exp['apps'] and pr['rows'] == exp['rows']
                and pr['prep']['apps'] == exp['prepApps'] and pr['prep']['rows'] == exp['prepRows']
                and pr['deliv']['apps'] == exp['delivApps'] and pr['deliv']['rows'] == exp['delivRows']
                and abs(pr['prepRowPct'] - exp['prepPct']) < 1e-9 and abs(pr['delivRowPct'] - exp['delivPct']) < 1e-9
                and abs(pr['prepPct'] - exp['prepAppsPct']) < 1e-9 and abs(pr['delivPct'] - exp['delivAppsPct']) < 1e-9,
                (pr, exp))
            exp_nums = ['%d / %d매 (%.1f%%)' % (exp['prepRows'], exp['rows'], exp['prepPct']),
                        '%d / %d매 (%.1f%%)' % (exp['delivRows'], exp['rows'], exp['delivPct'])]
            exp_subs = ['%d / %d건' % (exp['prepApps'], exp['apps']), '%d / %d건' % (exp['delivApps'], exp['apps'])]
            exp_w = [wstr(exp['prepPct']), wstr(exp['delivPct'])]
            chk('라이브 %s #locProgress — .lp-num %s · .lp-sub %s · 막대 %s · 설명문 "설치현수막 수량(매수) 기준"' % (tag, exp_nums, exp_subs, exp_w),
                d and d['nums'] == exp_nums and d['subs'] == exp_subs and d['widths'] == exp_w
                and ('대상 %d건 · %d매' % (exp['apps'], exp['rows'])) in d['head']
                and '설치현수막 수량(매수) 기준' in d['head'],
                (d, exp_nums, exp_subs, exp_w))
            return pr, d

        pr50, d50 = check_week('2026-12-21', e50, '2026-12-21(12월 4주차)')
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r172_w50.png'))
        pr51, d51 = check_week('2026-12-28', e51, '2026-12-28(12월 5주차)')
        pg.screenshot(path=os.path.join(OUT, 'live_admin-loc_r172_w51.png'))

        chk('라이브 건수 비율 ≠ 매수 비율 (2026-12-28) — 사전준비 건수 %.1f%% vs 매수 %.1f%% · 입고 건수 %.1f%% vs 매수 %.1f%% · 화면은 매수 %%' % (
            e51['prepAppsPct'], e51['prepPct'], e51['delivAppsPct'], e51['delivPct']),
            e51['prepPct'] != e51['prepAppsPct'] and e51['delivPct'] != e51['delivAppsPct']
            and ('%.1f%%' % e51['prepAppsPct']) not in d51['nums'][0] and ('%.1f%%' % e51['delivAppsPct']) not in d51['nums'][1]
            and ('%.1f%%' % e51['prepPct']) in d51['nums'][0] and ('%.1f%%' % e51['delivPct']) in d51['nums'][1],
            (d51['nums'], e51['prepAppsPct'], e51['prepPct'], e51['delivAppsPct'], e51['delivPct']))

        pg.click('#locProgDays [data-locday="월"]')
        pg.wait_for_timeout(500)
        pr_day = pg.evaluate("SEOSAN_VERIFY.locProgress()")
        d_day = dom_prog(pg)
        n_day = pg.evaluate("document.querySelectorAll('#locList [data-locpick]').length")
        chk('라이브 요일 필터(월요일) — 목록 %d건으로 줄어도 진행률 %d매·%d/%d매 그대로' % (n_day, pr51['rows'], pr51['prep']['rows'], pr51['deliv']['rows']),
            n_day < pr51['apps'] and pr_day == pr51 and d_day['nums'] == d51['nums'] and d_day['widths'] == d51['widths'],
            (n_day, pr_day == pr51))
        pg.evaluate("SEOSAN_VERIFY.locFilter('', '')")
        pg.wait_for_timeout(300)

        rows_check = pg.evaluate("""() => {
          const V = SEOSAN_VERIFY, st = V.state(), ids = V.locBaseIds();
          const byId = {}; st.apps.forEach(a => { byId[a.id] = a; });
          let sum = 0, aw = 0, bad = 0;
          ids.forEach(function (id) {
            const a = byId[id], n = V.locRows(id).length; sum += n;
            const w = (a && a.awardedQty != null) ? Number(a.awardedQty) : ((a && (a.assignedPlaces || []).length) || (a && a.assignedTo ? 1 : 0));
            aw += w;
            if (a && (a.assignedPlaces || []).length && n !== (a.assignedPlaces || []).length) bad++;
          });
          return { n: ids.length, sum: sum, aw: aw, bad: bad };
        }""")
        chk('라이브 locRowsOf(a) 합계 = 매수 %d · awardedQty 합계 %d와 일치 · 건별 rows = assignedPlaces 수' % (e51['rows'], e51['awQty']),
            rows_check['sum'] == e51['rows'] and rows_check['aw'] == e51['awQty'] == rows_check['sum'] and rows_check['bad'] == 0, rows_check)

        day_chips = pg.evaluate("() => Array.from(document.querySelectorAll('#locProgDays .lp-day')).map(b => b.innerText.replace(/\\s+/g, ' ').trim())")
        chk('라이브 요일별 게첨 칩 — 월/화/수 매수 기준 표시', len(day_chips) == 3
            and all(re.search(r'\d+/\d+매 \(\d+\.\d%\)', t) for t in day_chips), day_chips)

        chk('라이브 동작 중 콘솔 오류 0', len(errs) == 0, errs[:5])
        chk('라이브 읽기 전용 — 비GET 요청 차단(%d건)' % len(blocked),
            len(blocked) >= 1 and all(b.split(' ')[0] in ('POST', 'PATCH') for b in blocked), blocked[:5])
        ctx.close()
        br.close()

    try:
        row1 = rest()
        a1 = rest_audit_top()
        chk('라이브 읽기 전용 회귀 — 공용 DB version %s 그대로 · state 해시 그대로 · 감사 로그 최신 id %s 그대로' % (v0, a0),
            row1['version'] == v0 and state_hash(row1['state']) == h0 and a1 == a0,
            (row1['version'], v0, state_hash(row1['state'])[:12], h0[:12], a1, a0))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r172 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
