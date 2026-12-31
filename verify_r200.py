# -*- coding: utf-8 -*-
"""r200 검증 — 게시위치(admin-loc) 게시장소에서 '단' 글자 제거 (5단→5, 3단→3).

   김재봉 님 지시 2026-12-31 — "5단,3단 에서 단 글씨는 빼주고 5,3 까지만" (ㅇㅋ)
   locPlaceTxt(r) 한 줄: if (!r.letter) return nm + (r.rowNo || '');   (r199: nm + (r.rowNo || '') + '단')
   확인하는 것 —
     · static — 캐시 버스터 20261231r200 (32 HTML · app.js) · 구 20261231r199 없음 · locPlaceTxt 새 줄 · locDongTxt 그대로
     · 단위 — locPlaceTxt 경계값(1동 게시대 N · A동 A4 · 동 전체 · 위치 무관 · 빈 값)
     · 로컬 admin-loc.html (공용 DB 읽기 전용 · 쓰기 요청 전부 차단) — 39. 디자인신세계 · 서산농협감사한동묵 7매
       서산중앙고사거리5 · 양길주차장1 · 오목내사거리3 · 다동 게시대 그대로 · 전체 행 중 /\\d단/ 0건
     · A4 인쇄(body.print-loc) 미리보기 — 같은 글씨
     · console/page 오류 0 · DB version/hash 그대로

   사용법: python3 verify_r200.py   (스크린샷 → R200_SHOTS 또는 /workspace/evidence/r200)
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
VER = '20261231r200'
OLD = '20261231r199'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
SHOTS = os.environ.get('R200_SHOTS') or os.path.join(os.path.dirname(os.path.dirname(BASE)), 'evidence', 'r200')
TARGET_ID = 'BM-261231-314'
TARGET_NAME = '디자인신세계 · 서산농협감사한동묵'
TARGET_PLACES = ['의료원사거리A4', '애향삼거리A3', '서산중앙고사거리5', '석지제사거리E5', '세창@입구A2', '양길주차장1', '오목내사거리3']
RESULTS = []
BLOCKED = []


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:900]))


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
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
    chk('정적 app.js — locPlaceTxt: if (!r.letter) return nm + (r.rowNo || \'\'); (단 없음) · 예전 + \'단\' 줄 없음',
        "if (!r.letter) return nm + (r.rowNo || '');" in app and "rowNo || '') + '단'" not in app)
    chk('정적 app.js — locDongTxt(주소·위치설명 괄호 부연)는 그대로 · 게시장소에 +단 붙이는 다른 곳 없음',
        "return s + (r.rowNo ? ' · ' + r.rowNo + '단' : '');" in app and "r.slot + (r.rowNo ? ' ' + r.rowNo + '단' : '')" in app
        and "국립농산물품질관리원5 (r200: '단' 글자 제거)" in app)
    chk('정적 app.js — 캐시 버스터 %s (EXCEL_SEED_SRC · 동일 이미지 URL 없음 유지)' % VER,
        "assets/data-excel-seed.js?v=" + VER in app and '20261231r199' not in app)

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

        pg.goto(base + 'admin-loc.html', wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=45000)
        pg.wait_for_timeout(400)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        chk('로컬 — admin-loc.html 이 app.js?v=%s 로드' % VER,
            any(('assets/app.js?v=' + VER) in u for u in reqs), [u for u in reqs if 'app.js' in u][:3])

        # 단위 — locPlaceTxt 경계값 (app.js 원문 함수를 그대로 떼어 평가)
        m = re.search(r'function locPlaceTxt\(r\) \{.*?\n  \}', app, re.S)
        fn_src = m.group(0) if m else ''
        unit = pg.evaluate("""(src) => {
            let f; try { f = new Function('return (' + src + ')')(); } catch (e) { return { err: String(e) }; }
            const c = [
              [f({ locName: '국립농산물품질관리원', rowNo: 5, slot: 'r5' }), '국립농산물품질관리원5'],
              [f({ locName: '서산중앙고사거리', rowNo: 5, slot: 'r5' }), '서산중앙고사거리5'],
              [f({ locName: '의료원사거리', letter: 'A', rowNo: 4, slot: 'A4' }), '의료원사거리A4'],
              [f({ locName: '석지제사거리', letter: 'E', rowNo: 5, slot: 'E5' }), '석지제사거리E5'],
              [f({ locName: '테스트', letter: 'B', allDong: true }), '테스트B동 전체'],
              [f({ locName: '테스트', allDong: true }), '테스트 전체'],
              [f({ locName: '테스트', slot: '' }), '테스트'],
              [f({ locName: '테스트', rowNo: 1, slot: 'r1' }), '테스트1'],
              [f(null), ''],
            ];
            return { bad: c.filter(x => x[0] !== x[1]), n: c.length };
        }""", fn_src)
        chk('단위 — locPlaceTxt 경계값 %s개 모두 일치 (1동 N · A동 A4 · 동 전체 · 위치 무관 · 빈 값)' % unit.get('n'),
            not unit.get('err') and not unit.get('bad') and unit.get('n') == 9, unit)

        # 39. 디자인신세계 · 서산농협감사한동묵
        pg.click('#locList [data-locpick="%s"]' % TARGET_ID)
        pg.wait_for_timeout(500)
        head = pg.evaluate("(document.querySelector('#locDetail .loc-detail-head') || {innerText:''}).innerText")
        places = pg.evaluate("Array.from(document.querySelectorAll('#locDetail .loc-place b')).map(e => e.innerText.trim())")
        chk('로컬 — %s (%s) 7매 게시장소 = %s' % (TARGET_NAME, TARGET_ID, ' · '.join(places)),
            TARGET_NAME in head and places == TARGET_PLACES, places)
        chk('로컬 — 1동 게시대 3곳 단 제거 (서산중앙고사거리5 · 양길주차장1 · 오목내사거리3) · 다동 4곳 그대로',
            '서산중앙고사거리5' in places and '양길주차장1' in places and '오목내사거리3' in places
            and not any(re.search(r'\d단', x) for x in places)
            and places[:2] == ['의료원사거리A4', '애향삼거리A3'] and places[3:5] == ['석지제사거리E5', '세창@입구A2'], places)
        pg.evaluate("(() => { const el = document.querySelector('#locDetail'); if (el) el.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); })()")
        pg.wait_for_timeout(200)
        save_shot(pg, 'r200_local_loc_detail.png')
        pg.evaluate("window.scrollTo(0, 0)")

        # 전체 목록 65건의 설치코스 행 전부
        ids = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(e => e.getAttribute('data-locpick'))")
        allp = []
        for i in ids:
            r = pg.evaluate("(id) => { SEOSAN_VERIFY.locPick(id); return Array.from(document.querySelectorAll('#locDetail .loc-place b')).map(e => e.innerText.trim()); }", i)
            for t in r:
                allp.append((i, t))
        bad = [(i, t) for i, t in allp if re.search(r'\d단', t)]
        chk('로컬 — 목록 %d건 · 설치코스 %d행 전부 게시장소 /\\d단/ 0건' % (len(ids), len(allp)),
            len(ids) >= 60 and len(allp) >= 300 and not bad, (len(ids), len(allp), bad[:5]))
        chk('로컬 — 다동 표기 그대로(끝이 동 글자+숫자) · 1동 표기는 끝이 숫자',
            any(re.search(r'[A-Z]\d$', t) for _, t in allp) and any(re.match(r'^[^A-Z]+?\d$', t) for _, t in allp),
            allp[:5])

        # A4 인쇄(body.print-loc) 미리보기
        pg.evaluate("SEOSAN_VERIFY.locPick('%s'); window.__p = window.print; window.print = function(){};" % TARGET_ID)
        pg.evaluate("SEOSAN_VERIFY.locPrint('%s')" % TARGET_ID)
        pg.emulate_media(media='print')
        pg.wait_for_timeout(200)
        pr = pg.evaluate("({cls: document.body.className, places: Array.from(document.querySelectorAll('#locDetail .loc-place b')).map(e => e.innerText.trim()), w: document.body.scrollWidth})")
        chk('로컬 A4 인쇄(body.print-loc) — 같은 게시장소 7곳 · /\\d단/ 0건',
            'print-loc' in pr['cls'] and pr['places'] == TARGET_PLACES, pr)
        pg.set_viewport_size({'width': 794, 'height': 1123})
        save_shot(pg, 'r200_local_loc_print_a4.png')
        pg.emulate_media(media='screen')
        pg.wait_for_timeout(700)

        errs = [e for e in errs if 'Failed to load resource' not in e and 'ERR_FAILED' not in e]
        chk('로컬 — console/page 오류 0', not errs, errs[:4])
        chk('로컬 — 페이지가 보낸 비-GET 요청 %d건(POST/PATCH)은 전부 가로채 서버 미전달 · 허용된 비-GET 0' % len(BLOCKED),
            all(b.split(' ')[0] in ('POST', 'PATCH', 'PUT', 'DELETE') for b in BLOCKED), BLOCKED[:4])
        ctx.close()
        browser.close()

    row2 = rest_state()
    chk('공용 DB — 테스트 전후 version %s/%s · state hash %s… 그대로' % (V0, row2['version'], state_hash(row2['state'])[:12]),
        V0 == row2['version'] and H0 == state_hash(row2['state']), (V0, row2['version'], row2.get('updated_by')))
    chk('요약 — %d/%d PASS' % (sum(1 for r in RESULTS if r[1]), len(RESULTS)), all(r[1] for r in RESULTS))
    json.dump({'results': [{'name': n, 'ok': o, 'detail': str(d)[:300]} for n, o, d in RESULTS], 'rows': len(allp), 'blocked': BLOCKED, 'db_version': V0},
              open(os.path.join(SHOTS, 'r200_local_verify.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('SUMMARY %d/%d PASS' % (sum(1 for r in RESULTS if r[1]), len(RESULTS)))


if __name__ == '__main__':
    main()
