# -*- coding: utf-8 -*-
"""r200 라이브 검증 — GitHub Pages 배포 후 실제 admin-loc.html (공용 DB 읽기 전용).

  · HTTP 200 — admin-loc.html · assets/app.js?v=20261231r200 (라이브 app.js 에 r200 locPlaceTxt 줄)
  · 라이브 admin-loc.html 이 app.js?v=20261231r200 로드 · 39. 디자인신세계 · 서산농협감사한동묵
    게시장소 = 의료원사거리A4 · 애향삼거리A3 · 서산중앙고사거리5 · 석지제사거리E5 · 세창@입구A2 · 양길주차장1 · 오목내사거리3
  · 라이브 목록 전체 설치코스 행 게시장소 /\\d단/ 0건 · 다동 표기 그대로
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
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261231r200'
OLD = '20261231r199'
OUT = os.environ.get('R200_SHOTS') or '/workspace/evidence/r200'
TARGET_ID = 'BM-261231-314'
TARGET_NAME = '디자인신세계 · 서산농협감사한동묵'
TARGET_PLACES = ['의료원사거리A4', '애향삼거리A3', '서산중앙고사거리5', '석지제사거리E5', '세창@입구A2', '양길주차장1', '오목내사거리3']
RES = []
BLOCKED = []


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:800]))


def rest():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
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
    html, st = fetch(BASE + 'admin-loc.html')
    appjs, st2 = fetch(BASE + 'assets/app.js?v=' + VER)
    chk('라이브 HTTP — admin-loc.html %d · assets/app.js?v=%s %d · html 에 ?v=%s' % (st, VER, st2, VER),
        st == 200 and st2 == 200 and ('assets/app.js?v=' + VER) in html and OLD not in html, (st, st2))
    chk('라이브 app.js — r200 locPlaceTxt 줄 · 예전 + \'단\' 줄 없음 · locDongTxt 그대로',
        "if (!r.letter) return nm + (r.rowNo || '');" in appjs and "rowNo || '') + '단'" not in appjs
        and "return s + (r.rowNo ? ' · ' + r.rowNo + '단' : '');" in appjs)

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
        pg = ctx.new_page()
        errs = []
        reqs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.on('request', lambda rq: reqs.append(rq.url))
        pg.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
        pg.wait_for_timeout(700)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(600)
        chk('라이브 — admin-loc.html 이 app.js?v=%s 로드 (구 버전 아님)' % VER,
            any(('assets/app.js?v=' + VER) in u for u in reqs) and not any(('app.js?v=' + OLD) in u for u in reqs),
            [u for u in reqs if 'app.js' in u][:3])

        ids = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(e => e.getAttribute('data-locpick'))")
        items_txt = pg.evaluate("Array.from(document.querySelectorAll('#locList [data-locpick]')).map(e => e.innerText.replace(/\\s+/g, ' '))")
        tgt = TARGET_ID if TARGET_ID in ids else None
        if not tgt:
            for i, t in zip(ids, items_txt):
                if '서산농협감사한동묵' in t:
                    tgt = i
                    break
        chk('라이브 — 목록 %d건 · 대상 「%s」(%s) 찾음' % (len(ids), TARGET_NAME, tgt), tgt is not None and len(ids) >= 60, (len(ids), tgt))
        pg.click('#locList [data-locpick="%s"]' % tgt)
        pg.wait_for_timeout(500)
        head = pg.evaluate("(document.querySelector('#locDetail .loc-detail-head') || {innerText:''}).innerText")
        places = pg.evaluate("Array.from(document.querySelectorAll('#locDetail .loc-place b')).map(e => e.innerText.trim())")
        chk('라이브 — %s 게시장소 = %s' % (TARGET_NAME, ' · '.join(places)), TARGET_NAME in head and places == TARGET_PLACES, places)
        chk('라이브 — 1동 게시대 단 제거(서산중앙고사거리5 · 양길주차장1 · 오목내사거리3) · 다동 그대로(A4·A3·E5·A2) · /\\d단/ 0건',
            '서산중앙고사거리5' in places and '양길주차장1' in places and '오목내사거리3' in places
            and not any(re.search(r'\d단', x) for x in places)
            and places[:2] == ['의료원사거리A4', '애향삼거리A3'] and places[3:5] == ['석지제사거리E5', '세창@입구A2'], places)
        pg.evaluate("(() => { const el = document.querySelector('#locDetail'); if (el) el.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); })()")
        pg.wait_for_timeout(250)
        sp = os.path.join(OUT, 'r200_live_loc_detail.png')
        pg.screenshot(path=sp, full_page=False)
        print('  shot →', sp)
        pg.evaluate("window.scrollTo(0, 0)")

        allp = []
        for i in ids:
            r = pg.evaluate("(id) => { SEOSAN_VERIFY.locPick(id); return Array.from(document.querySelectorAll('#locDetail .loc-place b')).map(e => e.innerText.trim()); }", i)
            for t in r:
                allp.append((i, t))
        bad = [(i, t) for i, t in allp if re.search(r'\d단', t)]
        chk('라이브 — 전체 %d건 · 설치코스 %d행 게시장소 /\\d단/ 0건 · 다동 표기 존재' % (len(ids), len(allp)),
            len(allp) >= 300 and not bad and any(re.search(r'[A-Z]\d$', t) for _, t in allp), (len(allp), bad[:5]))
        errs = [e for e in errs if 'Failed to load resource' not in e and 'ERR_FAILED' not in e]
        chk('라이브 — console/page 오류 0', not errs, errs[:4])
        chk('라이브 — 비-GET 요청 %d건(POST/PATCH) 전부 가로채 서버 미전달 · 허용 비-GET 0' % len(BLOCKED),
            all(b.split(' ')[0] in ('POST', 'PATCH', 'PUT', 'DELETE') for b in BLOCKED), BLOCKED[:4])
        ctx.close()
        br.close()

    row2 = rest()
    chk('공용 DB — 전후 version %s/%s · state hash %s… 그대로 (DB 무변경)' % (V0, row2['version'], state_hash(row2['state'])[:12]),
        V0 == row2['version'] and H0 == state_hash(row2['state']), (V0, row2['version'], row2.get('updated_by')))
    json.dump({'results': [{'name': n, 'ok': o, 'detail': str(d)[:300]} for n, o, d in RES], 'rows': len(allp), 'blocked': BLOCKED, 'db_version': V0},
              open(os.path.join(OUT, 'r200_live_verify.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    passed = sum(1 for r in RES if r[1])
    print('\n==== r200 라이브 검증 %d/%d PASS ====' % (passed, len(RES)))
    return 0 if passed == len(RES) else 1


if __name__ == '__main__':
    raise SystemExit(main())
