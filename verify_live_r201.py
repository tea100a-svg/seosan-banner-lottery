# -*- coding: utf-8 -*-
"""r201 라이브 검증 — GitHub Pages 배포 후 실제 admin-docs.html · admin-loc.html (공용 DB 읽기 전용).

  · HTTP 200 — admin-docs.html · admin-loc.html · assets/app.js?v=20261231r201 (라이브 app.js 에 r201 변경줄)
  · 라이브 admin-docs.html — 2027-01-04: 설치 346 (월140·화130·수76) / 이어 게시 19 제외 / 회수 405 / 🔁 이어 게시 19행 /
    📦 묶음 경계 최종 누적 == sm.assoc.byDay · 2026-12-28: 415 · 9 · 417 · 2026-12-21: 412 · 14 · 420 (저단 11 포함)
  · 라이브 admin-loc.html — 2027-01-04: 실제 설치 346매 (이어 게시 19매 제외) 병기 (#locInfo · #locProgress · #locFloatBar)
  · console/page 오류 0 · 공용 DB 비GET 전부 차단 · DB version/hash 그대로 · 스크린샷
"""
import hashlib
import json
import os
import re
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SBOS = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261231r201'
OLD = '20261231r200'
OUT = os.environ.get('R201_SHOTS') or '/workspace/evidence/r201'
RES = []
BLOCKED = []


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:800]))


def rest():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SBOS + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def fetch(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.read().decode('utf-8', errors='replace'), r.status
    except urllib.error.HTTPError as e:
        return '', e.code


def main():
    os.makedirs(OUT, exist_ok=True)
    docs, st1 = fetch(BASE + 'admin-docs.html')
    loc, st2 = fetch(BASE + 'admin-loc.html')
    appjs, st3 = fetch(BASE + 'assets/app.js?v=' + VER)
    chk('라이브 HTTP — admin-docs.html %d · admin-loc.html %d · assets/app.js?v=%s %d · html 에 ?v=%s' % (st1, st2, VER, st3, VER),
        st1 == 200 and st2 == 200 and st3 == 200 and ('assets/app.js?v=' + VER) in docs and ('assets/app.js?v=' + VER) in loc
        and OLD not in docs and OLD not in loc, (st1, st2, st3))
    chk('라이브 app.js — r201 변경줄(woCounts(d.postNew) · postContTotal · woPostContNote · woAssoc !ct · locProgress contRows · boardById(pl.pid))',
        'var rc = woCounts(d.remove), pc = woCounts(d.postNew);' in appjs and 'postNew: postNew, postCont: postCont, postContTotal: postContTotal' in appjs
        and 'function woPostContNote(d, pc)' in appjs and "var woAssoc = !!(pa && pm && pm.k !== 'direct' && !ct);" in appjs
        and 'out.newRows = out.rows - out.contRows;' in appjs and 'var p = boardById(pl.pid);' in appjs
        and 'var p = placementById(pl.pid);' not in appjs)
    chk('라이브 admin-docs.html · admin-loc.html 안내 문구 r201 반영',
        '🔁 이어 게시 제외 = 실제 설치 매수 · 저단 항상 포함' in docs and '(표시만 · 집계 항상 포함)' in docs
        and '실제 설치 N매 (이어 게시 K매 제외)' in loc)

    row = rest()
    V0, H0 = row['version'], state_hash(row['state'])
    print('  공용 DB version', V0, '· updated', row.get('updated_at'), row.get('updated_by'))

    def guard(route):
        rq = route.request
        if rq.method == 'GET' or '/rest/v1/' not in rq.url:
            route.continue_()
        else:
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
            route.fulfill(status=200, content_type='application/json', body='[]')

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 900})
        ctx.route(re.compile(r'/rest/v1/'), guard)
        errs = []
        reqs = []

        # ── admin-docs.html ─────────────────────────────────────────────
        pg = ctx.new_page()
        pg.on('console', lambda m: errs.append('docs ' + m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('docs pageerror: ' + str(e)))
        pg.on('request', lambda rq: reqs.append(rq.url))
        pg.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
        pg.wait_for_timeout(700)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(600)
        chk('라이브 — admin-docs.html 이 app.js?v=%s 로드 (구 버전 아님)' % VER,
            any(('assets/app.js?v=' + VER) in u for u in reqs) and not any(('app.js?v=' + OLD) in u for u in reqs),
            [u for u in reqs if 'app.js' in u][:3])

        d27 = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY, c = V.woCounts;
            V.woSetWeek('2027-01-04'); V.woSetShowPhotoDone(false); V.woSetLow(false); V.woSetAll(true); V.woSplitSelSet('');
            const d = V.woData('2027-01-04');
            return { post: c(d.post), postNew: c(d.postNew), postCont: c(d.postCont), remove: c(d.remove), continuing: d.continuing, postContTotal: d.postContTotal,
              sm: V.woSummary(), info: document.querySelector('#woInfo').textContent, lines: document.querySelector('#woLines').textContent,
              sum: document.querySelector('#woSumLine').textContent, floatCap: (document.querySelector('#woSplitFloat .wof-cap') || {}).textContent || '',
              contDom: document.querySelectorAll('#woTable tbody tr[data-cont="1"]').length,
              assocDom: document.querySelectorAll('#woTable tbody tr[data-wo-assoc="1"]').length };
        }""")
        chk('라이브 2027-01-04 — 배정 365 → 이어 게시 19 제외 설치 346 ( 월 140 · 화 130 · 수 76 ) · 회수 405 ( 163 · 151 · 91 ) · continuing == postContTotal == 19',
            d27['post'] == {'byDay': {'월': 154, '화': 135, '수': 76}, 'total': 365}
            and d27['postNew'] == {'byDay': {'월': 140, '화': 130, '수': 76}, 'total': 346}
            and d27['postCont'] == {'byDay': {'월': 14, '화': 5, '수': 0}, 'total': 19} and d27['continuing'] == 19 and d27['postContTotal'] == 19
            and d27['remove'] == {'byDay': {'월': 163, '화': 151, '수': 91}, 'total': 405}, (d27['post'], d27['postNew'], d27['postCont'], d27['remove']))
        chk('라이브 2027-01-04 — #woInfo 「이번 회차 배정 346매 · 회수 405매」 · #woLines 설치(게시) 346매 + 🔁 이어 게시 19매는 설치 제외 (전체 배정 365매 중) · #woSumLine 총 346매 설치 ( 월 140 · 화 130 · 수 76 )',
            d27['info'] == '이번 회차 배정 346매 · 회수 405매'
            and '설치(게시) : 총 346매 ( 월 140매, 화 130매, 수 76매 )' in d27['lines']
            and '🔁 이어 게시 19매는 설치 제외 (전체 배정 365매 중)' in d27['lines']
            and '🔁 이어 게시 19매는 회수 제외 (전주 게시 424매 중)' in d27['lines']
            and d27['sum'] == '총 346매 설치 / 협회설치 : 346매 ( 월 140매, 화 130매, 수 76매 ) / 직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )', (d27['info'], d27['lines'], d27['sum']))
        chk('라이브 2027-01-04 — #woSplitFloat 협회설치 · 월 140매 · 화 130매 · 수 76매 · 표 🔁 이어 게시 19행 · 협회 346행 · woSummary total 346 / cont 19 / allTotal 365',
            d27['floatCap'] == '협회설치 · 월 140매 · 화 130매 · 수 76매' and d27['contDom'] == 19 and d27['assocDom'] == 346
            and d27['sm']['total'] == 346 and d27['sm']['cont'] == 19 and d27['sm']['allTotal'] == 365, (d27['floatCap'], d27['contDom'], d27['assocDom']))
        sp = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY; V.woSplitSelSet('5'); V.woSplitToggle(true);
            const marks = Array.from(document.querySelectorAll('#woTable tbody tr.wo-bundle-mark')).map(m => ({ day: m.getAttribute('data-bundle-day'), k: +m.getAttribute('data-bundle-k'), target: +m.getAttribute('data-bundle-target'), cum: +m.getAttribute('data-bundle-cum') }));
            const byDay = {}; marks.forEach(m => { (byDay[m.day] = byDay[m.day] || []).push(m); });
            const last = {}; Object.keys(byDay).forEach(d => { const a = byDay[d]; last[d] = a[a.length - 1]; });
            const tbl = document.querySelector('#woSplitFloat #woSplitTblF');
            const full = tbl ? Array.from(tbl.querySelectorAll('tbody tr.ws-grp-end')).map(tr => Array.from(tr.querySelectorAll('td[data-wsday]')).map(td => td.textContent)) : [];
            return { last: last, counts: Object.keys(byDay).map(d => byDay[d].length), full: full };
        }""")
        chk('라이브 2027-01-04 — 📦 묶음 경계 5등분: 요일별 5개 · 최종 누적 == 목표 == sm.assoc.byDay (월 140 · 화 130 · 수 76) · #woSplitFloat 표 최종행 140/130/76',
            sp['counts'] == [5, 5, 5] and sp['last'].get('월', {}).get('cum') == 140 and sp['last'].get('화', {}).get('cum') == 130
            and sp['last'].get('수', {}).get('cum') == 76 and sp['full'] == [['140', '130', '76']]
            and sp['last'].get('월', {}).get('target') == 140 and sp['last'].get('화', {}).get('target') == 130 and sp['last'].get('수', {}).get('target') == 76, sp)
        pg.evaluate("(() => { const el = document.querySelector('#woSheet'); if (el) el.scrollIntoView({block: 'start'}); window.scrollBy(0, -60); })()")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, 'r201_live_docs_20270104.png'))
        print('  shot →', os.path.join(OUT, 'r201_live_docs_20270104.png'))
        pg.evaluate("SEOSAN_VERIFY.woSplitSelSet(''); SEOSAN_VERIFY.woSplitToggle(false);")
        pg.wait_for_timeout(200)

        d28 = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY, c = V.woCounts;
            V.woSetWeek('2026-12-28'); V.woSetShowPhotoDone(true); V.woSetLow(false); V.woSetAll(false); V.woSplitSelSet('');
            const d = V.woData('2026-12-28');
            return { post: c(d.post), postNew: c(d.postNew), postCont: c(d.postCont), remove: c(d.remove), continuing: d.continuing,
              info: document.querySelector('#woInfo').textContent, lines: document.querySelector('#woLines').textContent, sum: document.querySelector('#woSumLine').textContent,
              contDom: document.querySelectorAll('#woTable tbody tr[data-cont="1"]').length, assocDom: document.querySelectorAll('#woTable tbody tr[data-wo-assoc="1"]').length };
        }""")
        chk('라이브 2026-12-28 — 배정 424 → 이어 게시 9 제외 설치 415 ( 월 175 · 화 150 · 수 90 ) · 회수 417 ( 168 · 156 · 93 ) · 표 🔁 이어 게시 9행 · 협회 415행',
            d28['postNew'] == {'byDay': {'월': 175, '화': 150, '수': 90}, 'total': 415} and d28['postCont']['total'] == 9 and d28['continuing'] == 9
            and d28['remove'] == {'byDay': {'월': 168, '화': 156, '수': 93}, 'total': 417}
            and d28['info'] == '이번 회차 배정 415매 · 회수 417매'
            and '설치(게시) : 총 415매 ( 월 175매, 화 150매, 수 90매 )' in d28['lines'] and '🔁 이어 게시 9매는 설치 제외 (전체 배정 424매 중)' in d28['lines']
            and d28['sum'] == '총 415매 설치 / 협회설치 : 415매 ( 월 175매, 화 150매, 수 90매 ) / 직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )'
            and d28['contDom'] == 9 and d28['assocDom'] == 415, (d28['postNew'], d28['remove'], d28['info'], d28['contDom'], d28['assocDom']))

        d21 = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY, c = V.woCounts;
            V.woSetWeek('2026-12-21'); V.woSetShowPhotoDone(false); V.woSetLow(false); V.woSetAll(true); V.woSplitSelSet('');
            const d = V.woData('2026-12-21');
            const lowPostNew = Object.keys(d.postNew).filter(pid => pid.charAt(0) === 'L').sort();
            const off = { info: document.querySelector('#woInfo').textContent, lines: document.querySelector('#woLines').textContent, sum: document.querySelector('#woSumLine').textContent, sm: V.woSummary() };
            V.woSetLow(true);
            const on = { info: document.querySelector('#woInfo').textContent, lines: document.querySelector('#woLines').textContent, sum: document.querySelector('#woSumLine').textContent, sm: V.woSummary() };
            V.woSetLow(false);
            return { post: c(d.post), postNew: c(d.postNew), postCont: c(d.postCont), remove: c(d.remove), continuing: d.continuing, lowPostNew: lowPostNew, off: off, on: on };
        }""")
        chk('라이브 2026-12-21 — 저단 11매 포함 배정 426 → 이어 게시 14 제외 설치 412 ( 월 158 · 화 161 · 수 93 ) · 회수 420 · 저단 11매가 postNew 에 그대로 · #woLowChk OFF/ON 요약 불변',
            d21['post'] == {'byDay': {'월': 170, '화': 162, '수': 94}, 'total': 426}
            and d21['postNew'] == {'byDay': {'월': 158, '화': 161, '수': 93}, 'total': 412}
            and d21['lowPostNew'] == ['L05', 'L16', 'L17', 'L19', 'L21', 'L22', 'L23', 'L24', 'L25', 'L30', 'L31']
            and d21['remove'] == {'byDay': {'월': 156, '화': 155, '수': 109}, 'total': 420} and d21['continuing'] == 14
            and d21['off']['info'].startswith('이번 회차 배정 412매 · 회수 420매')
            and '설치(게시) : 총 412매 ( 월 158매, 화 161매, 수 93매 )' in d21['off']['lines']
            and '🔁 이어 게시 14매는 설치 제외 (전체 배정 426매 중)' in d21['off']['lines']
            and d21['off']['sum'] == '총 412매 설치 / 협회설치 : 412매 ( 월 158매, 화 161매, 수 93매 ) / 직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )'
            and d21['on']['sm'] == d21['off']['sm'] and d21['on']['sum'] == d21['off']['sum'] and d21['on']['lines'] == d21['off']['lines']
            and d21['on']['info'].split(' · 게시 완료')[0] == d21['off']['info'].split(' · 게시 완료')[0], (d21['postNew'], d21['lowPostNew'], d21['off']['lines']))
        pg.close()

        # ── admin-loc.html ──────────────────────────────────────────────
        pg2 = ctx.new_page()
        pg2.on('console', lambda m: errs.append('loc ' + m.type + ': ' + m.text) if m.type == 'error' else None)
        pg2.on('pageerror', lambda e: errs.append('loc pageerror: ' + str(e)))
        reqs2 = []
        pg2.on('request', lambda rq: reqs2.append(rq.url))
        pg2.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        pg2.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
        pg2.wait_for_timeout(700)
        pg2.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg2.wait_for_timeout(700)
        chk('라이브 — admin-loc.html 이 app.js?v=%s 로드 (구 버전 아님)' % VER,
            any(('assets/app.js?v=' + VER) in u for u in reqs2) and not any(('app.js?v=' + OLD) in u for u in reqs2),
            [u for u in reqs2 if 'app.js' in u][:3])
        l27 = pg2.evaluate("""() => {
            const V = SEOSAN_VERIFY; V.locWeek('2027-01-04');
            const pg = V.locProgress();
            const ids = Array.from(document.querySelectorAll('#locList [data-locpick]')).map(e => e.getAttribute('data-locpick'));
            return { rows: pg.rows, contRows: pg.contRows, newRows: pg.newRows, byDay: { '월': pg.byDay['월'].rows, '화': pg.byDay['화'].rows, '수': pg.byDay['수'].rows },
              contByDay: { '월': pg.byDay['월'].cont, '화': pg.byDay['화'].cont, '수': pg.byDay['수'].cont },
              info: document.querySelector('#locInfo').textContent, prog: document.querySelector('#locProgress').textContent,
              floatTxt: document.querySelector('#locFloatBar').textContent,
              listN: ids.length, listCont: ids.reduce((s, i) => s + (Number(document.querySelector('#locList [data-locpick="' + i + '"]').getAttribute('data-loccont')) || 0), 0) };
        }""")
        chk('라이브 admin-loc 2027-01-04 — 65건 · 365매 중 이어 게시 19매(월 14 · 화 5 · 수 0) 제외 실제 설치 346매 ( 월 140 · 화 130 · 수 76 )',
            l27['rows'] == 365 and l27['contRows'] == 19 and l27['newRows'] == 346 and l27['byDay'] == {'월': 154, '화': 135, '수': 76}
            and l27['contByDay'] == {'월': 14, '화': 5, '수': 0} and l27['listN'] == 65 and l27['listCont'] == 19, l27)
        chk('라이브 admin-loc 2027-01-04 — #locInfo · #locProgress · #locFloatBar 에 「실제 설치 346매 (이어 게시 19매 제외)」 병기 · 기존 퍼센트(0/365 · 입고 N/365) 유지',
            '실제 설치 346매 (이어 게시 19매 제외)' in l27['info'] and '실제 설치 346매 (이어 게시 19매 제외)' in l27['prog']
            and '실제 설치 346매 (이어 게시 19매 제외)' in l27['floatTxt']
            and '0 / 365매 (0.0%)' in l27['prog'] and '사전준비 0.0% (0/365매)' in l27['floatTxt'] and '/365매)' in l27['floatTxt'] and '입고' in l27['floatTxt'], (l27['info'], l27['prog'][:200], l27['floatTxt'][:200]))
        pg2.evaluate("window.scrollTo(0, 0)")
        pg2.wait_for_timeout(300)
        pg2.screenshot(path=os.path.join(OUT, 'r201_live_loc_20270104.png'))
        print('  shot →', os.path.join(OUT, 'r201_live_loc_20270104.png'))
        pg2.close()

        errs = [e for e in errs if 'Failed to load resource' not in e and 'ERR_FAILED' not in e]
        chk('라이브 — console/page 오류 0', not errs, errs[:4])
        chk('라이브 — 비-GET 요청 %d건(POST/PATCH) 전부 가로채 서버 미전달 · 허용 비-GET 0' % len(BLOCKED),
            all(b.split(' ')[0] in ('POST', 'PATCH', 'PUT', 'DELETE') for b in BLOCKED), BLOCKED[:4])
        ctx.close()
        br.close()

    row2 = rest()
    chk('공용 DB — 전후 version %s/%s · state hash %s… 그대로 (DB 무변경)' % (V0, row2['version'], state_hash(row2['state'])[:12]),
        V0 == row2['version'] and H0 == state_hash(row2['state']), (V0, row2['version'], row2.get('updated_by')))
    json.dump({'results': [{'name': n, 'ok': o, 'detail': str(d)[:300]} for n, o, d in RES], 'blocked': BLOCKED, 'db_version': V0},
              open(os.path.join(OUT, 'r201_live_verify.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    passed = sum(1 for r in RES if r[1])
    print('\n==== r201 라이브 검증 %d/%d PASS ====' % (passed, len(RES)))
    return 0 if passed == len(RES) else 1


if __name__ == '__main__':
    raise SystemExit(main())
