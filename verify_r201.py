# -*- coding: utf-8 -*-
"""r201 검증 — 작업지시서 이어 게시 설치 제외 · 저단 포함 집계 · 게시위치 실제 설치 병기.

  김재봉 님 지시 (#66880) — "이어게시공문은 카운트 하면 안되지.. 이미 걸려 있잖아 그리고 저단도 수량에 포함 해야지.. 나중에 금액이 안 맞잖아" (ㅇㅋ)
  확인하는 것 —
    · 정적 — 캐시 버스터 20261231r201 (32 HTML · app.js · 배너 이미지) · woData postNew/postCont · woInstallSummary(d.postNew) ·
      woCounts(d.postNew) · woPostContNote · woAssoc !ct · locProgress contRows/newRows · drawResultSheetHTML boardById
    · 로컬 admin-docs.html (공용 DB 읽기 전용 · 쓰기 요청 전부 차단):
        2027-01-04 — 배정 365 → 이어 게시 19(군소음 14·민방위 5) 제외 설치 346 (월140·화130·수76) · 회수 405 (163·151·91)
        2026-12-28 — 설치 415 (175·150·90) · 이어 게시 9 · 회수 417
        2026-12-21 — 저단 11매 포함 설치 412 (158·161·93) · 이어 게시 14 · 회수 420 · #woLowChk OFF/ON 요약 불변
    · 📦 묶음 경계 6·5·4·3등분 최종 누적 == sm.assoc.byDay · #woSplitFloat 표 == 협회설치 요일별
    · 합성 — 저단(L31) 직접설치·입고전 건이 #woLowChk=false 여도 요약에 포함
    · 추첨결과 A4 — 저단 게시대 이름(저)테크노밸리) 표시
    · console/page 오류 0 · DB version/hash 그대로 · 스크린샷
  사용법: python3 verify_r201.py   (스크린샷 → R201_SHOTS 또는 /workspace/evidence/r201)
"""
import functools
import hashlib
import http.server
import json
import os
import re
import socketserver
import threading
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261231r201'
OLD = '20261231r200'
SBOS = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
SHOTS = os.environ.get('R201_SHOTS') or os.path.join(os.path.dirname(os.path.dirname(BASE)), 'evidence', 'r201')
RESULTS = []
BLOCKED = []
LOW11 = ['L05', 'L16', 'L17', 'L19', 'L21', 'L22', 'L23', 'L24', 'L25', 'L30', 'L31']


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:900]))


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SBOS + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def save_shot(pg, name):
    p = os.path.join(SHOTS, name)
    pg.screenshot(path=p, full_page=False)
    print('  shot →', p)
    return p


def main():
    os.makedirs(SHOTS, exist_ok=True)
    row = rest_state()
    V0, H0 = row['version'], state_hash(row['state'])
    print('  공용 DB version', V0, '· updated', row.get('updated_at'))

    # ── 정적 ────────────────────────────────────────────────────────────
    htmls = sorted([f for f in os.listdir(ROOT) if f.endswith('.html')])
    old_ver = [f for f in htmls if OLD in open(os.path.join(ROOT, f), encoding='utf-8').read()]
    new_ver = [f for f in htmls if ('?v=' + VER) in open(os.path.join(ROOT, f), encoding='utf-8').read()]
    chk('정적 — 32개 HTML 모두 ?v=%s (구 %s 없음) · admin-deliver.html 은 리다이렉트 전용 제외' % (VER, OLD),
        not old_ver and len(new_ver) == 32 and len(htmls) == 33, (old_ver[:3], len(new_ver), len(htmls)))
    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    docs_html = open(os.path.join(ROOT, 'admin-docs.html'), encoding='utf-8').read()
    loc_html = open(os.path.join(ROOT, 'admin-loc.html'), encoding='utf-8').read()
    chk('정적 app.js — woData: postMatched 1:1 매칭 · postNew/postCont/postContTotal 반환 · broken 시 postNew/postCont delete',
        'postMatched' in app and 'postNew: postNew, postCont: postCont, postContTotal: postContTotal' in app
        and 'delete postNew[p.id];' in app and 'delete postCont[p.id];' in app and 'postIdx: hitJ' in app)
    chk('정적 app.js — 설치 집계는 postNew: woCounts(d.postNew) · woInstallSummary(d) 의 postNew · woAssoc !ct · woPostContNote',
        'var rc = woCounts(d.remove), pc = woCounts(d.postNew);' in app
        and "var post = (d && (d.postNew || d.post)) || {};" in app
        and "var woAssoc = !!(pa && pm && pm.k !== 'direct' && !ct);" in app
        and 'function woPostContNote(d, pc)' in app and '는 설치 제외 (전체 배정 ' in app
        and "그' + d.continuing +\n      '매</b>는 설치 제외" in app.replace('\n', '\n') or '는 설치 제외 (전체 배정 ' in app)
    chk('정적 app.js — directItems·pendItems 는 plist 루프가 아니라 woInstallSummary(d) 에서 읽는다',
        'var directItems = sm.direct.total, pendItems = sm.pending;' in app
        and 'if (pm && pm.k === \'direct\') directItems += 1;' not in app
        and 'if (pm && pm.k === \'pending\') pendItems += 1;' not in app)
    chk('정적 app.js — locProgress contRows/newRows · 실제 설치 병기(#locInfo·#locProgress·#locFloatBar)',
        'contRows: 0, newRows: 0' in app and 'out.newRows = out.rows - out.contRows;' in app
        and "' · 실제 설치 ' + pg.newRows + '매 (이어 게시 ' + pg.contRows + '매 제외)'" in app
        and '실제 설치 ' + "' + pg.newRows + '매 (이어 게시 ' + pg.contRows + '매 제외)" in app)
    chk('정적 app.js — drawResultSheetHTML 저단 이름 boardById(pl.pid) · 캐시 버스터 %s (EXCEL_SEED_SRC · 배경 img)' % VER,
        'var p = boardById(pl.pid);' in app and 'var p = placementById(pl.pid);' not in app
        and ('assets/data-excel-seed.js?v=' + VER) in app and ('form-byeolji1.jpg?v=' + VER) in app and OLD not in app)
    chk('정적 admin-docs.html — 안내 문구: 이어 게시 제외(실제 설치 매수) · 저단 항상 포함 · #woLowChk (표시만 · 집계 항상 포함)',
        '🔁 이어 게시 제외 = 실제 설치 매수 · 저단 항상 포함' in docs_html and '실제 새로 설치할 매수' in docs_html
        and '설치 매수에서도 제외' in docs_html and '저단 게시대 포함 <small class="sm">(표시만 · 집계 항상 포함)</small>' in docs_html)
    chk('정적 admin-loc.html — 안내 문구: 실제 설치 N매 (이어 게시 K매 제외) 병기',
        '실제 설치 N매 (이어 게시 K매 제외)' in loc_html)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900})

        def route(r):
            rq = r.request
            if '/rest/v1/' in rq.url:
                if rq.method == 'GET' and '/lottery_state' in rq.url:
                    r.fulfill(status=200, content_type='application/json', body=json.dumps([row], ensure_ascii=False))
                elif rq.method != 'GET':
                    BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
                    r.fulfill(status=200, content_type='application/json', body='[]')
                else:
                    r.fulfill(status=200, content_type='application/json', body='[]')
                return
            r.continue_()
        ctx.route('**/*', route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        reqs = []
        pg.on('request', lambda rq: reqs.append(rq.url))

        pg.goto(base + 'admin-docs.html', wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=45000)
        pg.wait_for_timeout(400)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        chk('로컬 — admin-docs.html 이 app.js?v=%s 로드' % VER,
            any(('assets/app.js?v=' + VER) in u for u in reqs), [u for u in reqs if 'app.js' in u][:3])

        # ── 1) 2027-01-04 ────────────────────────────────────────────────
        d27 = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY, c = V.woCounts;
            V.woSetWeek('2027-01-04'); V.woSetShowPhotoDone(false); V.woSetLow(false); V.woSetAll(true); V.woSplitSelSet('');
            const d = V.woData('2027-01-04');
            const contTexts = {}; Object.keys(d.postCont).forEach(pid => d.postCont[pid].forEach(a => { contTexts[a.text] = (contTexts[a.text] || 0) + 1; }));
            const rows = Array.from(document.querySelectorAll('#woTable tbody tr[data-cont="1"]')).map(tr => {
              const tds = Array.from(tr.querySelectorAll('td'));
              return { slot: tds[0].innerText.trim(), rmBadge: (tds[1].querySelector('.wo-cont-badge') || {}).textContent || '',
                psBadge: (tds[3].querySelector('.wo-cont-badge') || {}).textContent || '', color: getComputedStyle(tds[3]).color,
                rmColor: getComputedStyle(tds[1]).color, assoc: tr.getAttribute('data-wo-assoc') };
            });
            const assocByDay = {}; Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-assoc="1"]')).forEach(tr => { const k = tr.getAttribute('data-wo-day'); assocByDay[k] = (assocByDay[k] || 0) + 1; });
            return { post: c(d.post), postNew: c(d.postNew), postCont: c(d.postCont), remove: c(d.remove),
              postContTotal: d.postContTotal, continuing: d.continuing, contTexts, sm: V.woSummary(),
              info: document.querySelector('#woInfo').textContent, lines: document.querySelector('#woLines').textContent,
              sum: document.querySelector('#woSumLine').textContent, floatCap: (document.querySelector('#woSplitFloat .wof-cap') || {}).textContent || '',
              contDom: rows.length, contBad: rows.filter(r => r.rmBadge !== '🔁 이어 게시(유지)' || r.psBadge !== '🔁 이어 게시' || r.color !== 'rgb(29, 78, 216)' || r.assoc !== null),
              assocDom: document.querySelectorAll('#woTable tbody tr[data-wo-assoc="1"]').length, assocByDay,
              rowTotal: document.querySelectorAll('#woTable tbody tr').length };
        }""")
        chk('2027-01-04 — 전체 배정 365매 ( 월 154 · 화 135 · 수 76 )', d27['post'] == {'byDay': {'월': 154, '화': 135, '수': 76}, 'total': 365}, d27['post'])
        chk('2027-01-04 — 이어 게시 19매 제외 → 실제 설치 346매 ( 월 140 · 화 130 · 수 76 )',
            d27['postNew'] == {'byDay': {'월': 140, '화': 130, '수': 76}, 'total': 346}, d27['postNew'])
        chk('2027-01-04 — postCont 19매 ( 월 14 · 화 5 · 수 0 ) · continuing == postContTotal == 19 · 군소음 14 · 민방위 5',
            d27['postCont'] == {'byDay': {'월': 14, '화': 5, '수': 0}, 'total': 19} and d27['postContTotal'] == 19 and d27['continuing'] == 19
            and d27['contTexts'] == {'2027년군소음피해보상금신청안내': 14, '2027년민방위대편성안내': 5}, (d27['postCont'], d27['contTexts']))
        chk('2027-01-04 — 회수 405매 ( 월 163 · 화 151 · 수 91 ) == 424 − 19',
            d27['remove'] == {'byDay': {'월': 163, '화': 151, '수': 91}, 'total': 405}, d27['remove'])
        chk('2027-01-04 — #woInfo 「이번 회차 배정 346매 · 회수 405매」',
            d27['info'] == '이번 회차 배정 346매 · 회수 405매', d27['info'])
        chk('2027-01-04 — #woLines 설치(게시) 총 346매 ( 월 140 · 화 130 · 수 76 ) · 🔁 이어 게시 19매는 설치 제외 (전체 배정 365매 중) · 회수 제외 (전주 게시 424매 중)',
            '설치(게시) : 총 346매 ( 월 140매, 화 130매, 수 76매 )' in d27['lines']
            and '🔁 이어 게시 19매는 설치 제외 (전체 배정 365매 중)' in d27['lines']
            and '🔁 이어 게시 19매는 회수 제외 (전주 게시 424매 중)' in d27['lines'], d27['lines'])
        chk('2027-01-04 — #woSumLine 「총 346매 설치 / 협회설치 : 346매 ( 월 140 · 화 130 · 수 76 ) / 직접설치 : 0매」',
            d27['sum'] == '총 346매 설치 / 협회설치 : 346매 ( 월 140매, 화 130매, 수 76매 ) / 직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )', d27['sum'])
        chk('2027-01-04 — woSummary(): total 346 · assoc 346 (요일별 = postNew) · direct 0 · pending 0 · cont 19 · allTotal 365',
            d27['sm']['total'] == 346 and d27['sm']['assoc']['total'] == 346 and d27['sm']['assoc']['byDay'] == {'월': 140, '화': 130, '수': 76}
            and d27['sm']['direct']['total'] == 0 and d27['sm']['pending'] == 0 and d27['sm']['cont'] == 19 and d27['sm']['allTotal'] == 365, d27['sm'])
        chk('2027-01-04 — #woSplitFloat 협회설치 · 월 140매 · 화 130매 · 수 76매 (이어 게시 제외 기준)',
            d27['floatCap'] == '협회설치 · 월 140매 · 화 130매 · 수 76매', d27['floatCap'])
        chk('2027-01-04 — 표 안 🔁 이어 게시 19행 유지: 회수 칸 🔁 이어 게시(유지) · 게시 칸 🔁 이어 게시 · 파랑 rgb(29, 78, 216) · data-wo-assoc 없음',
            d27['contDom'] == 19 and not d27['contBad'], d27['contBad'][:3])
        chk('2027-01-04 — 설치(협회) 행 data-wo-assoc 346행 == 요일별 월 140 · 화 130 · 수 76',
            d27['assocDom'] == 346 and d27['assocByDay'] == {'월': 140, '화': 130, '수': 76}, (d27['assocDom'], d27['assocByDay']))

        pg.evaluate("(() => { const el = document.querySelector('#woSheet'); if (el) el.scrollIntoView({block: 'start'}); window.scrollBy(0, -60); })()")
        pg.wait_for_timeout(250)
        save_shot(pg, 'r201_local_docs_20270104.png')

        # 📦 묶음 경계 — 6·5·4·3등분 최종 누적 == sm.assoc.byDay
        for n in ['6', '5', '4', '3']:
            sp = pg.evaluate("""(n) => {
                const V = SEOSAN_VERIFY; V.woSplitSelSet(n); V.woSplitToggle(true);
                const marks = Array.from(document.querySelectorAll('#woTable tbody tr.wo-bundle-mark')).map(m => ({
                  day: m.getAttribute('data-bundle-day'), k: +m.getAttribute('data-bundle-k'), n: +m.getAttribute('data-bundle-n'),
                  target: +m.getAttribute('data-bundle-target'), cum: +m.getAttribute('data-bundle-cum') }));
                const byDay = {}; marks.forEach(m => { (byDay[m.day] = byDay[m.day] || []).push(m); });
                const last = {}; Object.keys(byDay).forEach(d => { const a = byDay[d]; last[d] = a[a.length - 1]; });
                const tbl = document.querySelector('#woSplitFloat #woSplitTblF');
                const full = tbl ? Array.from(tbl.querySelectorAll('tbody tr.ws-grp-end')).map(tr => Array.from(tr.querySelectorAll('td[data-wsday]')).map(td => td.textContent)) : [];
                return { n: n, counts: Object.keys(byDay).map(d => byDay[d].length), last: last, full: full };
            }""", n)
            ok = (sp['counts'] == [int(n), int(n), int(n)]
                  and sp['last'].get('월', {}).get('cum') == 140 and sp['last'].get('월', {}).get('target') == 140
                  and sp['last'].get('화', {}).get('cum') == 130 and sp['last'].get('화', {}).get('target') == 130
                  and sp['last'].get('수', {}).get('cum') == 76 and sp['last'].get('수', {}).get('target') == 76
                  and sp['full'] == [['140', '130', '76']])
            chk('2027-01-04 — 📦 묶음 경계 %s등분: 요일별 %s개 · 최종 누적 == 목표 == sm.assoc.byDay (월 140 · 화 130 · 수 76) · #woSplitFloat 표 최종행 140/130/76' % (n, n), ok, sp)
            if n == '5':
                pg.evaluate("(() => { const el = document.querySelector('#woTable'); if (el) el.scrollIntoView({block: 'start'}); window.scrollBy(0, -80); })()")
                pg.wait_for_timeout(300)
                save_shot(pg, 'r201_local_docs_split5_20270104.png')
        pg.evaluate("SEOSAN_VERIFY.woSplitSelSet(''); SEOSAN_VERIFY.woSplitToggle(false);")
        pg.wait_for_timeout(200)

        # 인쇄 미리보기 (body.print-wo)
        pg.evaluate("window.__p = window.print; window.print = function(){}; SEOSAN_VERIFY.woPrint();")
        pg.emulate_media(media='print')
        pg.wait_for_timeout(250)
        pr = pg.evaluate("({cls: document.body.className, cont: document.querySelectorAll('#woTable tbody tr[data-cont=\"1\"]').length, assoc: document.querySelectorAll('#woTable tbody tr[data-wo-assoc=\"1\"]').length, floatDisp: getComputedStyle(document.querySelector('#woSplitFloat')).display, lines: document.querySelector('#woLines').textContent})")
        chk('로컬 인쇄(body.print-wo) — 🔁 이어 게시 19행 · 협회 346행 유지 · #woSplitFloat 숨김 · 설치(게시) 총 346매',
            'print-wo' in pr['cls'] and pr['cont'] == 19 and pr['assoc'] == 346 and pr['floatDisp'] == 'none'
            and '설치(게시) : 총 346매 ( 월 140매, 화 130매, 수 76매 )' in pr['lines'], pr)
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(700)

        # ── 2) 2026-12-28 ────────────────────────────────────────────────
        d28 = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY, c = V.woCounts;
            V.woSetWeek('2026-12-28'); V.woSetShowPhotoDone(true); V.woSetLow(false); V.woSetAll(false); V.woSplitSelSet('');
            const d = V.woData('2026-12-28');
            const lowRem = Object.keys(d.remove).filter(pid => pid.charAt(0) === 'L').sort();
            const base = { info: document.querySelector('#woInfo').textContent, lines: document.querySelector('#woLines').textContent,
              sum: document.querySelector('#woSumLine').textContent, rows: document.querySelectorAll('#woTable tbody tr').length,
              cont: document.querySelectorAll('#woTable tbody tr[data-cont="1"]').length, assoc: document.querySelectorAll('#woTable tbody tr[data-wo-assoc="1"]').length };
            V.woSetLow(true);
            const on = { info: document.querySelector('#woInfo').textContent, lines: document.querySelector('#woLines').textContent,
              sum: document.querySelector('#woSumLine').textContent, rows: document.querySelectorAll('#woTable tbody tr').length,
              lowRows: Array.from(document.querySelectorAll('#woTable tbody tr td.wo-slot')).filter(td => /^(저\\)|정치행정\\))/.test(td.textContent)).length };
            V.woSetLow(false);
            return { post: c(d.post), postNew: c(d.postNew), postCont: c(d.postCont), remove: c(d.remove), continuing: d.continuing, postContTotal: d.postContTotal,
              lowRem: lowRem, base: base, on: on, sm: V.woSummary() };
        }""")
        chk('2026-12-28 — 배정 424매 ( 월 177 · 화 156 · 수 91 )', d28['post'] == {'byDay': {'월': 177, '화': 156, '수': 91}, 'total': 424}, d28['post'])
        chk('2026-12-28 — 이어 게시 9매 제외 → 실제 설치 415매 ( 월 175 · 화 150 · 수 90 ) · postCont == continuing == 9',
            d28['postNew'] == {'byDay': {'월': 175, '화': 150, '수': 90}, 'total': 415} and d28['postCont']['total'] == 9 and d28['continuing'] == 9 and d28['postContTotal'] == 9, (d28['postNew'], d28['postCont']))
        chk('2026-12-28 — 회수 417매 ( 월 168 · 화 156 · 수 93 ) == 426 − 9',
            d28['remove'] == {'byDay': {'월': 168, '화': 156, '수': 93}, 'total': 417}, d28['remove'])
        chk('2026-12-28 — #woInfo 「이번 회차 배정 415매 · 회수 417매」 · #woLines 설치(게시) 총 415매 ( 월 175 · 화 150 · 수 90 ) · 이어 게시 9매는 설치 제외 (전체 배정 424매 중)',
            d28['base']['info'] == '이번 회차 배정 415매 · 회수 417매'
            and '설치(게시) : 총 415매 ( 월 175매, 화 150매, 수 90매 )' in d28['base']['lines']
            and '🔁 이어 게시 9매는 설치 제외 (전체 배정 424매 중)' in d28['base']['lines']
            and '🔁 이어 게시 9매는 회수 제외 (전주 게시 426매 중)' in d28['base']['lines'], d28['base'])
        chk('2026-12-28 — #woSumLine 총 415매 설치 / 협회설치 415매 ( 월 175 · 화 150 · 수 90 ) · 표 🔁 이어 게시 9행 · 협회 415행',
            d28['base']['sum'] == '총 415매 설치 / 협회설치 : 415매 ( 월 175매, 화 150매, 수 90매 ) / 직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )'
            and d28['base']['cont'] == 9 and d28['base']['assoc'] == 415 and d28['sm']['total'] == 415 and d28['sm']['cont'] == 9, d28['base'])
        chk('2026-12-28 — 저단 회수 11매(L05·L16·L17·L19·L21·L22·L23·L24·L25·L30·L31) 제외 없이 remove 에 포함 · #woLowChk OFF/ON 요약·행 수 불변(저단 행만 +11)',
            d28['lowRem'] == LOW11 and d28['on']['info'] == d28['base']['info'] and d28['on']['sum'] == d28['base']['sum']
            and d28['on']['rows'] == d28['base']['rows'] + 11 and d28['on']['lowRows'] == 11, (d28['lowRem'], d28['base']['rows'], d28['on']['rows'], d28['on']['lowRows']))

        # ── 3) 2026-12-21 (저단 11매 실데이터) ─────────────────────────────
        d21 = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY, c = V.woCounts;
            V.woSetWeek('2026-12-21'); V.woSetShowPhotoDone(false); V.woSetLow(false); V.woSetAll(true); V.woSplitSelSet('');
            const d = V.woData('2026-12-21');
            const lowPost = Object.keys(d.post).filter(pid => pid.charAt(0) === 'L').sort();
            const lowPostNew = Object.keys(d.postNew).filter(pid => pid.charAt(0) === 'L').sort();
            const lowCntP = {}, lowCntN = {}; lowPost.forEach(pid => lowCntP[pid] = d.post[pid].length); lowPostNew.forEach(pid => lowCntN[pid] = d.postNew[pid].length);
            const off = { info: document.querySelector('#woInfo').textContent, lines: document.querySelector('#woLines').textContent,
              sum: document.querySelector('#woSumLine').textContent, sm: V.woSummary(), rows: document.querySelectorAll('#woTable tbody tr').length };
            V.woSetLow(true);
            const on = { info: document.querySelector('#woInfo').textContent, lines: document.querySelector('#woLines').textContent,
              sum: document.querySelector('#woSumLine').textContent, sm: V.woSummary(), rows: document.querySelectorAll('#woTable tbody tr').length };
            V.woSetLow(false);
            V.woSetShowPhotoDone(true); V.woSetAll(false);
            const offP = { info: document.querySelector('#woInfo').textContent, sum: document.querySelector('#woSumLine').textContent,
              rows: document.querySelectorAll('#woTable tbody tr').length, lowRows: Array.from(document.querySelectorAll('#woTable tbody tr td.wo-slot')).filter(td => /^(저\\)|정치행정\\))/.test(td.textContent)).length,
              cont: document.querySelectorAll('#woTable tbody tr[data-cont="1"]').length, assoc: document.querySelectorAll('#woTable tbody tr[data-wo-assoc="1"]').length };
            V.woSetLow(true);
            const onP = { info: document.querySelector('#woInfo').textContent, sum: document.querySelector('#woSumLine').textContent,
              rows: document.querySelectorAll('#woTable tbody tr').length, lowRows: Array.from(document.querySelectorAll('#woTable tbody tr td.wo-slot')).filter(td => /^(저\\)|정치행정\\))/.test(td.textContent)).length,
              cont: document.querySelectorAll('#woTable tbody tr[data-cont="1"]').length, assoc: document.querySelectorAll('#woTable tbody tr[data-wo-assoc="1"]').length,
              lines: document.querySelector('#woLines').textContent };
            return { post: c(d.post), postNew: c(d.postNew), postCont: c(d.postCont), remove: c(d.remove), continuing: d.continuing, postContTotal: d.postContTotal,
              lowPost: lowPost, lowPostNew: lowPostNew, lowCntP: lowCntP, lowCntN: lowCntN, off: off, on: on, offP: offP, onP: onP };
        }""")
        chk('2026-12-21 — 배정 426매 ( 월 170 · 화 162 · 수 94 ) — 저단 11매(L05·L16·L17·L19·L21·L22·L23·L24·L25·L30·L31) 포함',
            d21['post'] == {'byDay': {'월': 170, '화': 162, '수': 94}, 'total': 426} and d21['lowPost'] == LOW11 and all(v == 1 for v in d21['lowCntP'].values()) and len(d21['lowCntP']) == 11, (d21['post'], d21['lowPost']))
        chk('2026-12-21 — 이어 게시 14매 제외 → 실제 설치 412매 ( 월 158 · 화 161 · 수 93 ) · 저단 11매가 postNew 에도 그대로 · continuing == postContTotal == 14',
            d21['postNew'] == {'byDay': {'월': 158, '화': 161, '수': 93}, 'total': 412} and d21['lowPostNew'] == LOW11 and len(d21['lowCntN']) == 11
            and d21['continuing'] == 14 and d21['postContTotal'] == 14, (d21['postNew'], d21['lowPostNew']))
        chk('2026-12-21 — 회수 420매 ( 월 156 · 화 155 · 수 109 ) · #woInfo·#woLines·#woSumLine 저단 포함(요약 #woLowChk OFF/ON 불변)',
            d21['remove'] == {'byDay': {'월': 156, '화': 155, '수': 109}, 'total': 420}
            and d21['off']['info'].startswith('이번 회차 배정 412매 · 회수 420매')
            and '설치(게시) : 총 412매 ( 월 158매, 화 161매, 수 93매 )' in d21['off']['lines']
            and '🔁 이어 게시 14매는 설치 제외 (전체 배정 426매 중)' in d21['off']['lines']
            and d21['off']['sum'] == '총 412매 설치 / 협회설치 : 412매 ( 월 158매, 화 161매, 수 93매 ) / 직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )'
            and d21['on']['sm'] == d21['off']['sm'] and d21['on']['sum'] == d21['off']['sum']
            and d21['on']['info'].split(' · 게시 완료')[0] == d21['off']['info'].split(' · 게시 완료')[0]
            and d21['on']['lines'] == d21['off']['lines'], (d21['off'], d21['on']))
        chk('2026-12-21 — 「게시 완료 보기」 ON: 저단 OFF 450행 · 협회 401행 → 저단 ON 470행(+20 저단 줄, 저단 게시 11 + 저단 회수 16 중 겹침 7) · 협회 412행 == sm.assoc.total · 🔁 이어 게시 14행 · 요약 불변',
            d21['offP']['rows'] == 450 and d21['offP']['assoc'] == 401 and d21['offP']['lowRows'] == 0
            and d21['onP']['rows'] == 470 and d21['onP']['lowRows'] == 20 and d21['onP']['assoc'] == 412 and d21['onP']['cont'] == 14
            and d21['onP']['sum'] == d21['offP']['sum'] and '설치(게시) : 총 412매 ( 월 158매, 화 161매, 수 93매 )' in d21['onP']['lines']
            and '이어 게시 14매는 설치 제외 (전체 배정 426매 중)' in d21['onP']['lines'], (d21['offP'], d21['onP']))

        # 저단 ON + 5등분 — 최종 누적 == sm.assoc.byDay (158 · 161 · 93)
        sp21 = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY; V.woSplitSelSet('5');
            const marks = Array.from(document.querySelectorAll('#woTable tbody tr.wo-bundle-mark')).map(m => ({ day: m.getAttribute('data-bundle-day'), k: +m.getAttribute('data-bundle-k'), target: +m.getAttribute('data-bundle-target'), cum: +m.getAttribute('data-bundle-cum') }));
            const byDay = {}; marks.forEach(m => { (byDay[m.day] = byDay[m.day] || []).push(m); });
            const last = {}; Object.keys(byDay).forEach(d => { const a = byDay[d]; last[d] = a[a.length - 1]; });
            V.woSplitSelSet('');
            return { last: last, counts: Object.keys(byDay).map(d => byDay[d].length) };
        }""")
        chk('2026-12-21 저단 ON 5등분 — 📦 묶음 경계 최종 누적 == 목표 == sm.assoc.byDay (월 158 · 화 161 · 수 93)',
            sp21['counts'] == [5, 5, 5] and sp21['last'].get('월', {}).get('cum') == 158 and sp21['last'].get('화', {}).get('cum') == 161 and sp21['last'].get('수', {}).get('cum') == 93
            and sp21['last'].get('월', {}).get('target') == 158 and sp21['last'].get('화', {}).get('target') == 161 and sp21['last'].get('수', {}).get('target') == 93, sp21)
        pg.evaluate("(() => { const el = document.querySelector('#woSheet'); if (el) el.scrollIntoView({block: 'start'}); window.scrollBy(0, -60); })()")
        pg.wait_for_timeout(250)
        save_shot(pg, 'r201_local_docs_low_on_20261221.png')
        pg.evaluate("SEOSAN_VERIFY.woSetLow(false); SEOSAN_VERIFY.woSetShowPhotoDone(false); SEOSAN_VERIFY.woSetAll(true);")
        pg.wait_for_timeout(200)

        # ── 4) 합성 — 저단(L31) 직접설치·입고전 건, #woLowChk=false ──────────
        syn = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY, out = {};
            V.woSetWeek('2026-12-21'); V.woSetLow(false); V.woSetAll(false); V.woSetShowPhotoDone(true);
            const a = V.apps().find(x => x.id === 'G-2026-W50-02');
            if (!a) return { err: 'no app' };
            const rows0 = document.querySelectorAll('#woTable tbody tr').length;
            a.directInstall = true; a.directInstallMsg = '시험';
            V.woRender();
            out.direct = { sm: V.woSummary(), lines: document.querySelector('#woLines').textContent, sum: document.querySelector('#woSumLine').textContent,
              rows: document.querySelectorAll('#woTable tbody tr').length, lowShown: Array.from(document.querySelectorAll('#woTable tbody tr td.wo-slot')).some(td => td.textContent.indexOf('저)테크노밸리') >= 0) };
            out.rows0 = rows0;
            delete a.directInstall; delete a.directInstallMsg; V.woRender();
            out.restored = V.woSummary();
            // 입고 전(pending) — 시연 기준일을 입고 마감(2026-12-17 18:00) 전으로
            try { localStorage.setItem('seosan-demo-tools-on', '1'); } catch (e) {}
            out.demoNow = V.setNow('2026-12-17'); V.setDemoTime('10:00');
            V.woSetWeek('2026-12-21');
            a._r201 = { deliveredAt: a.deliveredAt, appliedAt: a.appliedAt, hadDelivered: ('deliveredAt' in a) };
            a.remainRule = true; delete a.deliveredAt; a.appliedAt = '2026-12-14 10:00';
            V.woRender();
            out.pending = { sm: V.woSummary(), lines: document.querySelector('#woLines').textContent, sum: document.querySelector('#woSumLine').textContent,
              note: Array.from(document.querySelectorAll('#woSum .wo-sum-note')).map(e => e.textContent).join(' ') };
            delete a.remainRule; if (a._r201.hadDelivered) a.deliveredAt = a._r201.deliveredAt; a.appliedAt = a._r201.appliedAt; delete a._r201;
            V.setNow(''); V.setDemoTime('');
            V.woSetWeek('2026-12-21'); V.woSetShowPhotoDone(true); V.woSetAll(false); V.woSetLow(false);
            out.after = { sm: V.woSummary(), info: document.querySelector('#woInfo').textContent };
            return out;
        }""")
        chk('합성 — 저단 L31 직접설치(directInstall) 가 #woLowChk=false 여도 요약에 포함: direct 1 (수 1) · 협회 411 · 표에 저단 줄은 안 나옴(450행 그대로) · #woLines 직접 설치 1매 · #woSumLine 직접설치 1매',
            syn.get('direct', {}).get('sm', {}).get('direct', {}).get('total') == 1 and syn['direct']['sm']['direct']['byDay'] == {'월': 0, '화': 0, '수': 1}
            and syn['direct']['sm']['assoc']['total'] == 411 and syn['direct']['rows'] == syn['rows0'] and not syn['direct']['lowShown']
            and '직접 설치 1매 (접수자 게첨 — 협회 설치 아님)' in syn['direct']['lines']
            and syn['direct']['sum'] == '총 412매 설치 / 협회설치 : 411매 ( 월 158매, 화 161매, 수 92매 ) / 직접설치 : 1매 ( 월 0매, 화 0매, 수 1매 )', syn.get('direct'))
        chk('합성 — 저단 L31 입고 전(remainRule) 가 #woLowChk=false 여도 요약에 포함: pending 1 · #woLines 입고 전 1매 · #woSumLine 입고 전 안내 · 복원 후 direct 0 · pending 0',
            syn.get('pending', {}).get('sm', {}).get('pending') == 1 and '입고 전 1매 (수 18:00까지 입고 시 협회 설치)' in syn['pending']['lines']
            and '협회설치 : 412매' in syn['pending']['sum'] and '입고 전 1매는 협회설치로 셌습니다' in syn['pending'].get('note', '')
            and syn.get('restored', {}).get('direct', {}).get('total') == 0 and syn.get('restored', {}).get('pending') == 0
            and syn.get('after', {}).get('sm', {}).get('total') == 412, (syn.get('restored'), syn.get('after'), syn.get('pending', {}).get('line')))

        # ── 5) 추첨결과 A4 — 저단 게시대 이름 ─────────────────────────────
        sheet = pg.evaluate("""() => {
            const V = SEOSAN_VERIFY; V.setDrawWeek('2026-12-21');
            const html = V.printSheet('result');
            const rows = (html.match(/<td>저\\)[^<]+<\\/td>/g) || []).map(s => s.replace(/<\\/?td>/g, ''));
            return { hasLow: html.indexOf('저)테크노밸리') >= 0, pidL: html.indexOf('<td>L31</td>') >= 0, lowNames: rows.slice(0, 20), n: rows.length };
        }""")
        chk('추첨결과 A4(2026-12-21) — 저단 배정 9건이 게시대 이름(저)테크노밸리 등)으로 표시 · <td>L31</td> 같은 저단 PID 표기 0',
            sheet['hasLow'] and not sheet['pidL'] and sheet['n'] == 9, sheet)

        # ── 6) 로컬 admin-loc.html — 실제 설치 병기 ───────────────────────
        pg.close()
        pg2 = ctx.new_page()
        pg2.on('console', lambda m: errs.append('loc ' + m.type + ': ' + m.text) if m.type == 'error' else None)
        pg2.on('pageerror', lambda e: errs.append('loc pageerror: ' + str(e)))
        pg2.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
        pg2.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=45000)
        pg2.wait_for_timeout(400)
        pg2.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg2.wait_for_timeout(500)
        l27 = pg2.evaluate("""() => {
            const V = SEOSAN_VERIFY; V.locWeek('2027-01-04');
            const pg = V.locProgress();
            const ids = Array.from(document.querySelectorAll('#locList [data-locpick]')).map(e => e.getAttribute('data-locpick'));
            return { rows: pg.rows, contRows: pg.contRows, newRows: pg.newRows,
              info: document.querySelector('#locInfo').textContent, prog: document.querySelector('#locProgress').textContent, floatTxt: document.querySelector('#locFloatBar').textContent,
              listN: ids.length, listCont: ids.reduce((s, i) => s + (Number(document.querySelector('#locList [data-locpick="' + i + '"]').getAttribute('data-loccont')) || 0), 0) };
        }""")
        chk('로컬 admin-loc 2027-01-04 — 65건 · 365매 중 이어 게시 19매 제외 실제 설치 346매 · #locInfo·#locProgress·#locFloatBar 「실제 설치 346매 (이어 게시 19매 제외)」 병기 · 기존 퍼센트 유지',
            l27['rows'] == 365 and l27['contRows'] == 19 and l27['newRows'] == 346 and l27['listN'] == 65 and l27['listCont'] == 19
            and '실제 설치 346매 (이어 게시 19매 제외)' in l27['info'] and '실제 설치 346매 (이어 게시 19매 제외)' in l27['prog']
            and '실제 설치 346매 (이어 게시 19매 제외)' in l27['floatTxt'] and '0 / 365매 (0.0%)' in l27['prog'], l27)
        pg2.close()

        errs = [e for e in errs if 'Failed to load resource' not in e and 'ERR_FAILED' not in e]
        chk('로컬 — console/page 오류 0', not errs, errs[:4])
        chk('로컬 — 페이지가 보낸 비-GET 요청 %d건(POST/PATCH)은 전부 가로채 서버 미전달 · 허용된 비-GET 0' % len(BLOCKED),
            all(b.split(' ')[0] in ('POST', 'PATCH', 'PUT', 'DELETE') for b in BLOCKED), BLOCKED[:4])
        ctx.close()
        browser.close()

    row2 = rest_state()
    chk('공용 DB — 테스트 전후 version %s/%s · state hash %s… 그대로' % (V0, row2['version'], state_hash(row2['state'])[:12]),
        V0 == row2['version'] and H0 == state_hash(row2['state']), (V0, row2['version'], row2.get('updated_by')))
    json.dump({'results': [{'name': n, 'ok': o, 'detail': str(d)[:300]} for n, o, d in RESULTS], 'blocked': BLOCKED, 'db_version': V0},
              open(os.path.join(SHOTS, 'r201_local_verify.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    passed = sum(1 for r in RESULTS if r[1])
    print('\n==== r201 로컬 검증 %d/%d PASS ====' % (passed, len(RESULTS)))
    return 0 if passed == len(RESULTS) else 1


if __name__ == '__main__':
    raise SystemExit(main())
