# -*- coding: utf-8 -*-
"""r165 라이브 배포 검증 — GitHub Pages 라이브 페이지를 실제 Chromium 으로 열어 확인한다.
   (공용 서버는 읽기 전용: version 변경 없음 — 2026-12-25 결과 version 71 유지)
"""
import json
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBS = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBS + ':' + os.environ.get('LD_LIBRARY_PATH', '')
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261225r165'
SHOTS = '/workspace/seosan-banner-lottery/evidence/r165'
RES = []


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:600]))


def rest_meta():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state->excelSeedRev,state->roundStart,state->drawBackfillRev', headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())[0]


def main():
    m0 = rest_meta()
    print('server before:', m0)
    chk('라이브 공용 DB — version %s · excelSeedRev %s · drawBackfillRev 3 · roundStart 2027-01-04' % (m0['version'], m0.get('excelSeedRev')),
        m0.get('excelSeedRev') == 9 and m0.get('drawBackfillRev') == 3 and m0.get('roundStart') == '2027-01-04', m0)

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 1000})
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'status.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_timeout(7000)
        st = pg.evaluate("""() => { const s = window.SEOSAN_VERIFY.state(); const ps = s.placements || []; const g = ps.find(x => x.id === 'P82');
          const sync = window.SEOSAN_VERIFY.syncState();
          return { n: ps.length, ver: sync.version, online: sync.online, saving: sync.saving,
            g: g ? { name: g.name, dong: g.dong, day: g.day, cap: g.cap, code: g.code, addr: g.addr, desc: g.desc, inUse: g.inUse } : null,
            p52: (ps.find(x => x.id === 'P52') || {}).name, p53: (ps.find(x => x.id === 'P53') || {}).name }; }""")
        chk('라이브 게시대 82장 · P82 고잠교차로(부석면·화·5면·서산-123·마룡리 277-13·시연점유 0) · P52 부석정류소앞 · P53 부석중학교 그대로',
            st['n'] == 82 and (st['g'] or {}).get('name') == '고잠교차로' and st['g'].get('dong') == '부석면' and st['g'].get('day') == '화'
            and st['g'].get('cap') == 5 and st['g'].get('code') == '서산-123' and st['g'].get('addr') == '서산시 부석면 마룡리 277-13'
            and st['g'].get('desc') == '마룡리입구 고잠교차로' and st['g'].get('inUse') == 0
            and st['p52'] == '부석정류소앞' and st['p53'] == '부석중학교', st)
        chk('Supabase 동기화 — 연결됨 · version %s · 동기화 진행 없음' % m0['version'],
            st['online'] and st['ver'] == m0['version'] and not st['saving'], st)
        txt = pg.evaluate("() => document.body.innerText")
        chk('status.html — 110개소 · 일반 78개소 표기', '110개소' in txt and '일반 78' in txt)
        pg.evaluate("() => window.scrollTo(0, 1100)")
        pg.wait_for_timeout(400)
        try:
            pg.get_by_text('일반게시대 현황 펼쳐보기').first.click()
            pg.wait_for_timeout(900)
        except Exception:
            pass
        txt2 = pg.evaluate("() => document.body.innerText")
        chk('status.html — 펼침 목록에 고잠교차로 표시 · 부석면 (6)', '고잠교차로' in txt2 and '부석면 (6)' in txt2)
        chk('라이브 status.html 콘솔 오류 0', len(errs) == 0, errs[:4])
        try:
            os.makedirs(SHOTS, exist_ok=True)
            pg.screenshot(path=os.path.join(SHOTS, 'status_live_r165.png'))
        except Exception:
            pass
        ctx.close()

        ctx = b.new_context(viewport={'width': 1280, 'height': 900})
        pg = ctx.new_page()
        errs2 = []
        pg.on('console', lambda m: errs2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs2.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'index.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_timeout(5000)
        t2 = pg.evaluate("() => document.body.innerText")
        chk('라이브 index.html — 110개소 표기 · 콘솔 오류 0', '110개소' in t2 and len(errs2) == 0, errs2[:3])
        ctx.close()
        b.close()

    m1 = rest_meta()
    print('server after:', m1)
    chk('읽기 전용 회귀 — 라이브 로드로 공용 DB version 변경 없음 (%s)' % m0['version'], m1['version'] == m0['version'], (m0['version'], m1['version']))

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r165 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
