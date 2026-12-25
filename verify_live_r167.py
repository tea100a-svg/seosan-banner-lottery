# -*- coding: utf-8 -*-
"""r167 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인.

  · 라이브 mypage.html?v=20261225r167 — 공용 DB v189 · 2026-12-21 주차 76건 426매
  · 마이페이지 사진 출력 2컷→1컷 (photos < allPhotos · domPages = photos)
  · 4장·6장 모아출력 표 안 잘림 (인쇄 폭 실측) · A4 PDF 쪽수 · 가로/세로 전환(@page landscape · .pp-land)
  · 게시현황 1주 12.21~12.27 — 새 엑셀 문구(드림학원) 표시 · 옛 문구(제8차미세먼지) 없음
  · index·status·board-schedule 콘솔 오류 0 · 공용 DB version 변경 없음(읽기 전용)

    python3 seosan-banner-lottery/_deploy/verify_live_r167.py
"""
import json
import os
import sys
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261225r167'
WEEK = '2026-12-21'
OUT = '/workspace/seosan-banner-lottery/evidence/r167'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest():
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=HDR)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def main():
    row0 = rest()
    v0 = row0['version']
    st0 = row0['state']
    w0 = [a for a in st0['apps'] if a.get('week') == WEEK]
    print('server before: version %s · week 12-21 %d건 %d매 · photos %d' % (
        v0, len(w0), sum(len(a.get('assignedPlaces') or []) for a in w0), len(st0.get('photos') or [])))
    chk('공용 DB 상태 — version %s · 2026-12-21 주차 %d건 %d매 · 공문 %d건' % (
        v0, len(w0), sum(len(a.get('assignedPlaces') or []) for a in w0), sum(1 for a in w0 if a.get('official'))),
        len(w0) == 76 and sum(len(a.get('assignedPlaces') or []) for a in w0) == 426 and sum(1 for a in w0 if a.get('official')) == 14)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'mypage.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_timeout(8000)
        try:
            pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online && !s.saving; }", timeout=40000)
        except Exception:
            pass
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 mypage — app.js 캐시 버스터 %s · 공용 서버 연결(v%s)' % (VER, sync.get('version')),
            VER in (src or '') and sync.get('online') and not sync.get('saving') and sync.get('version') == v0, (src, sync))

        st = pg.evaluate("window.SEOSAN_VERIFY.state()")
        wapps = [a for a in st['apps'] if a.get('week') == WEEK]
        chk('라이브 2026-12-21 주차 — 76건 426매 · 공문 14건 · 3190 드림학원 · 3244 공감디자인(공문) 5면',
            len(wapps) == 76 and sum(len(a.get('assignedPlaces') or []) for a in wapps) == 426
            and any(a['excelNo'] == '3190' and a['company'] == '동인기획' for a in wapps)
            and any(a['excelNo'] == '3244' and len(a['assignedPlaces']) == 5 for a in wapps),
            (len(wapps), sum(len(a.get('assignedPlaces') or []) for a in wapps)))

        dup = None
        for a in wapps:
            n1 = pg.evaluate("(id) => window.SEOSAN_VERIFY.photosForAll(id).length", a['id'])
            if not n1:
                continue
            n2 = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProof(id).n", a['id'])
            if n2 < n1:
                dup = (a['id'], n1, n2)
                break
        chk('2컷 게시대 앱 — 전체 사진 > 인쇄 목록(대표 1컷)', bool(dup), dup)
        if dup:
            aid, n_all, n_pr = dup
            r = pg.evaluate("(a) => window.SEOSAN_VERIFY.openProof(a.id, 4, 'portrait')", {'id': aid})
            pg.wait_for_timeout(400)
            pst = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProofState(id)", aid)
            chk('마이페이지 사진 출력 2컷→1컷 — photos %d < allPhotos %d · domPages %d · orient %s' % (
                pst['photos'], pst['allPhotos'], pst['domPages'], pst['orient']),
                pst['photos'] < pst['allPhotos'] and pst['domPages'] == pst['photos'] and pst['orient'] == 'portrait', pst)
            os.makedirs(OUT, exist_ok=True)
            pg.screenshot(path=os.path.join(OUT, 'live_mypage_proof_4_portrait.png'))

            # 4장 — 표가 칸 안에
            pg.emulate_media(media='print')
            pg.set_viewport_size({'width': 734, 'height': 1000})
            pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(true, 'portrait')")
            pg.wait_for_timeout(300)
            geo = pg.evaluate("""() => {
              const mm = 96 / 25.4, R = e => e.getBoundingClientRect();
              const sheet = document.querySelector('#photoProof .pp-sheet');
              const pages = [...sheet.querySelectorAll('.pp-page')];
              return { pageW: R(pages[0]).width / mm, tableW: Math.max(...pages.map(p => R(p.querySelector('table.pp-info')).width / mm)),
                       maxRight: Math.max(...pages.map(p => R(p.querySelector('table.pp-info')).right)), sheetRight: R(sheet).right };
            }""")
            chk('4장 모아출력 표 안 잘림 — 표 폭 %.1fmm ≤ 칸 폭 %.1fmm · 오른쪽 %.1f ≤ %.1f' % (
                geo['tableW'], geo['pageW'], geo['maxRight'], geo['sheetRight']),
                geo['tableW'] <= geo['pageW'] + 0.5 and geo['maxRight'] <= geo['sheetRight'] + 1, geo)
            pdf1 = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
            p1 = os.path.join(OUT, 'live_per4_portrait.pdf')
            open(p1, 'wb').write(pdf1)
            try:
                import fitz
                d1 = fitz.open(p1)
                np1, sz1 = d1.page_count, (round(d1[0].rect.width), round(d1[0].rect.height))
                x1 = max(dr['rect'].x1 for dr in d1[0].get_drawings())
                d1.close()
            except Exception:
                np1, sz1, x1 = 0, (0, 0), 9999
            chk('세로 4장 PDF — 쪽수 %d = 묶음 %d · %s · x1 %.1f ≤ 573' % (np1, pst['sheets'], sz1, x1),
                np1 == pst['sheets'] and sz1 == (595, 842) and x1 <= 574, (np1, pst['sheets'], sz1, x1))

            pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(false)")
            pg.emulate_media(media='screen')
            pg.set_viewport_size({'width': 1440, 'height': 1000})
            pg.wait_for_timeout(200)
            pg.click('#ppOrientChips [data-pporient="landscape"]')
            pg.wait_for_timeout(350)
            pstl = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProofState(id)", aid)
            rule = pg.evaluate("() => { window.SEOSAN_VERIFY.photoPrintMode(true, 'landscape'); return document.getElementById('printPageRule').textContent; }")
            bcls = pg.evaluate("() => document.body.className")
            chk('가로 전환 — 칩 클릭 후 orient landscape · #photoProof.pp-land · @page landscape · print-photo-land',
                pstl['orient'] == 'landscape' and pstl['land'] and ('landscape' in rule) and ('print-photo-land' in bcls),
                (pstl, rule, bcls))
            pg.screenshot(path=os.path.join(OUT, 'live_mypage_proof_4_landscape.png'))
            pg.emulate_media(media='print')
            pg.wait_for_timeout(250)
            pdf2 = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
            p2 = os.path.join(OUT, 'live_per4_landscape.pdf')
            open(p2, 'wb').write(pdf2)
            try:
                import fitz
                d2 = fitz.open(p2)
                np2, sz2 = d2.page_count, (round(d2[0].rect.width), round(d2[0].rect.height))
                x2 = max(dr['rect'].x1 for dr in d2[0].get_drawings())
                y2 = max(dr['rect'].y1 for dr in d2[0].get_drawings())
                d2.close()
            except Exception:
                np2, sz2, x2, y2 = 0, (0, 0), 9999, 9999
            chk('가로 4장 PDF — %s(A4 가로) · 쪽수 %d = 묶음 %d · x1 %.1f ≤ 820 · y1 %.1f ≤ 573' % (sz2, np2, pst['sheets'], x2, y2),
                sz2 == (842, 595) and np2 == pst['sheets'] and x2 <= 821 and y2 <= 574, (sz2, np2, x2, y2))
            pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(false)")
            pg.emulate_media(media='screen')
            pg.click('#ppOrientChips [data-pporient="portrait"]')
            pg.wait_for_timeout(250)
            pstp = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProofState(id)", aid)
            chk('세로 되돌림 — orient portrait · pp-land 해제', pstp['orient'] == 'portrait' and not pstp['land'], pstp)
            # 6장도 확인
            pg.evaluate("(a) => window.SEOSAN_VERIFY.openProof(a.id, 6, 'portrait')", {'id': aid})
            pg.wait_for_timeout(250)
            pst6 = pg.evaluate("(id) => window.SEOSAN_VERIFY.photoProofState(id)", aid)
            pg.emulate_media(media='print')
            pg.set_viewport_size({'width': 734, 'height': 1000})
            pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(true, 'portrait')")
            pg.wait_for_timeout(250)
            g6 = pg.evaluate("""() => { const mm = 96 / 25.4, R = e => e.getBoundingClientRect();
              const sheet = document.querySelector('#photoProof .pp-sheet'); const pages = [...sheet.querySelectorAll('.pp-page')];
              return { pageW: R(pages[0]).width / mm, tableW: Math.max(...pages.map(p => R(p.querySelector('table.pp-info')).width / mm)),
                       maxRight: Math.max(...pages.map(p => R(p.querySelector('table.pp-info')).right)), sheetRight: R(sheet).right }; }""")
            chk('6장(2×3) 모아출력 표 안 잘림 — 표 %.1fmm ≤ 칸 %.1fmm' % (g6['tableW'], g6['pageW']),
                pst6['per'] == 6 and g6['tableW'] <= g6['pageW'] + 0.5 and g6['maxRight'] <= g6['sheetRight'] + 1, (pst6, g6))
            pg.evaluate("window.SEOSAN_VERIFY.photoPrintMode(false)")
            pg.emulate_media(media='screen')
            pg.set_viewport_size({'width': 1440, 'height': 1000})
            pg.click('#modalCard .modal-x')
            pg.wait_for_timeout(200)
        chk('마이페이지 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()

        # 게시현황 1주 — 12.21~12.27
        ctx2 = br.new_context(viewport={'width': 1440, 'height': 1000})
        p2g = ctx2.new_page()
        e2 = []
        p2g.on('console', lambda m: e2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        p2g.on('pageerror', lambda e: e2.append('pageerror: ' + str(e)))
        p2g.goto(BASE + 'board-schedule.html?v=' + VER, wait_until='domcontentloaded')
        p2g.wait_for_timeout(8000)
        try:
            p2g.fill('#bsDatePick', '2026-12-21')
        except Exception:
            pass
        p2g.evaluate("() => { const el = document.querySelector('#bsDatePick'); if (el) { el.value = '2026-12-21'; el.dispatchEvent(new Event('change', {bubbles:true})); } }")
        p2g.wait_for_timeout(2500)
        # 접힘 폴더(일반·공문전용 저단·정치행정) 펼치기
        p2g.evaluate("() => { document.querySelectorAll('[data-bsfoldtoggle]').forEach(b => { if (b.getAttribute('aria-expanded') !== 'true') b.click(); }); }")
        p2g.wait_for_timeout(600)
        txt = p2g.evaluate("() => (document.body.innerText || '')")
        head = p2g.evaluate("() => { const e = document.querySelector('.bs-date-nav, .xl-date, .view-head'); return (document.body.innerText || '').slice(0, 400); }")
        has_new = ('드림학원' in txt)
        has_old = ('제8차미세먼지' in txt) or ('2026-2027겨울테마파크홍보' in txt and '3168' in txt)
        chk('게시현황 1주 12.21~12.27 — 새 엑셀 문구(드림학원) 표시 · 옛 문구(제8차미세먼지) 없음',
            has_new and not has_old and ('12.21' in txt or '2026-12-21' in txt), (has_new, has_old))
        chk('게시현황 콘솔 오류 0 · 공용 서버 연결', len(e2) == 0 and p2g.evaluate("window.SEOSAN_VERIFY.syncState().online"), e2[:3])
        os.makedirs(OUT, exist_ok=True)
        p2g.screenshot(path=os.path.join(OUT, 'live_board_schedule_1w.png'))
        ctx2.close()

        # index · status 콘솔 오류 0
        for name in ('index.html', 'status.html'):
            c3 = br.new_context(viewport={'width': 1440, 'height': 1000})
            p3 = c3.new_page()
            e3 = []
            p3.on('console', lambda m: e3.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            p3.on('pageerror', lambda e: e3.append('pageerror: ' + str(e)))
            p3.goto(BASE + name + '?v=' + VER, wait_until='domcontentloaded')
            p3.wait_for_timeout(7000)
            s3 = p3.evaluate("window.SEOSAN_VERIFY ? window.SEOSAN_VERIFY.syncState() : {online:false}")
            chk('라이브 %s — 콘솔 오류 0 · 공용 서버 연결' % name, len(e3) == 0 and s3.get('online'), (e3[:3], s3))
            p3.screenshot(path=os.path.join(OUT, 'live_' + name.replace('.html', '') + '.png'))
            c3.close()
        br.close()

    row1 = rest()
    chk('읽기 전용 — 라이브 검증 중 공용 DB version 변경 없음 (%s)' % v0, row1['version'] == v0, row1['version'])
    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r167 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
