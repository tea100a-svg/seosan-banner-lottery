# -*- coding: utf-8 -*-
"""r188 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r188.py

  · 배포 파일 — 전 페이지 ?v=20261228r188 · app.js r188 파생 헬퍼 · style.css .b-photo
  · 라이브 board-schedule.html 1주 2026-12-21 — 📷 게시완료 칸(청록) · 범례 · 12-14(게시종료)·12-28(사진 없음) 0칸
  · 라이브 status.html 2026-12-21 — 게시대 카드 📷 게시완료 태그 · P01 상세 격자
  · 라이브 admin-loc.html 2026-12-21 — 게시대·자리별 📷 게시완료 배지
  · 라이브 admin-photos.html 2026-12-21 P01 A동 — 접수 📷 게시완료 · 폴더 배지
  · 라이브 mypage.html·mypage-detail.html — 📷 게시완료 N/M 배지 · 자리별 상태
  · 라이브 admin-docs.html — 2026-12-21 📷 게시완료 행 · 2026-12-14 0행 · 기본 2026-12-28 r187 회귀(580줄·2320칸)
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
VER = '20261228r188'
OLD = '20261228r187'
WEEK = '2026-12-21'
OUT = '/workspace/seosan-banner-lottery/evidence/r188'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
V0 = [None]
H0 = [None]
BLOCKED = []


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


def main():
    html = fetch(BASE + 'admin-docs.html')
    html2 = fetch(BASE + 'board-schedule.html')
    app = fetch(BASE + 'assets/app.js?v=' + VER)
    css = fetch(BASE + 'assets/style.css?v=' + VER)
    chk('라이브 배포 파일 — ?v=%s (admin-docs.html · board-schedule.html) · 구버전(%s) 없음' % (VER, OLD),
        ('assets/app.js?v=' + VER) in html and ('assets/style.css?v=' + VER) in html and OLD not in html
        and ('assets/app.js?v=' + VER) in html2 and OLD not in html2)
    chk('라이브 app.js — r188 코드(PHOTO_DONE_STATUS · hasPhotoForSlot · effectiveSlotStatus · effectiveAppStatus · photoReconcileAppStatus · 화면 6곳)',
        "var PHOTO_DONE_STATUS = '게시완료';" in app
        and "function hasPhotoForSlot(week, pid, slot) {" in app
        and "function effectiveSlotStatus(app, place, week) {" in app
        and "function effectiveAppStatus(app, week) {" in app
        and "function photoReconcileAppStatus(week) {" in app
        and "return { cls: 'photo', tag: '📷 게시완료', photoDone: true," in app
        and "loc-photo-badge" in app and "wo-photo-tag" in app and "awardPhotoStatusHTML" in app)
    chk('라이브 style.css — r188 게시완료 색(.b-photo · .xl-slot.photo · .st-photo · .wo-photo-tag · .tag.photo-done)',
        '.b-photo{' in css and '.xl-tbl td.xl-slot.photo{' in css and '.xl-4w-tbl td.st-photo{' in css
        and '.wo-photo-tag{' in css and '.tag.photo-done{' in css)

    row = rest()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('공용 DB /lottery_state 읽기 — HTTP 200 · version %s (>= 313)' % row['version'], row['version'] >= 313)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route(re.compile(r'/rest/v1/'), guard_route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        # ── board-schedule
        pg.goto(BASE + 'board-schedule.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 board-schedule — app.js?v=%s · 공용 서버 연결(v%s) · ready(%s)' % (VER, sync.get('version'), sync.get('ready')),
            VER in (app_src(pg) or '') and sync.get('online') and sync.get('ready') and sync.get('version') == V0[0], (app_src(pg), sync))
        pg.evaluate("""() => { const el = document.querySelector('#bsDatePick'); el.value = '2026-12-21'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
        pg.wait_for_timeout(800)
        b21 = pg.evaluate("""() => ({photo: document.querySelectorAll('.xl-slot.photo').length, conf: document.querySelectorAll('.xl-slot.confirmed').length,
            legend: document.querySelector('.xl-legend') ? document.querySelector('.xl-legend').innerText : '',
            bg: (document.querySelector('.xl-slot.photo') ? getComputedStyle(document.querySelector('.xl-slot.photo')).backgroundColor : ''),
            sample: Array.from(document.querySelectorAll('.xl-slot.photo')).slice(0, 2).map(td => td.innerText.replace(/\\s+/g, ' ')),
            titleOk: Array.from(document.querySelectorAll('.xl-slot.photo')).every(td => (td.getAttribute('title') || '').indexOf('📷 게시완료') >= 0)})""")
        chk('라이브 board-schedule 2026-12-21 — 📷 게시완료 칸 %d개(>0 · 청록 %s) · 범례 · title · 사진 없는 자리 기존 상태 %d칸'
            % (b21['photo'], b21['bg'], b21['conf']),
            b21['photo'] > 0 and '📷 게시완료' in b21['legend'] and b21['titleOk'] and b21['conf'] > 0
            and b21['bg'] == 'rgb(204, 251, 241)' and any('📷 게시완료' in x for x in b21['sample']), b21)
        shot(pg, 'live_board-schedule_r188_20261221.png')
        pg.evaluate("document.querySelector('[data-bsmode=\"4w\"]').click()")
        pg.wait_for_timeout(900)
        b4 = pg.evaluate("document.querySelectorAll('.xl-4w-tbl td.st-photo').length")
        chk('라이브 board-schedule 4주 2026-12-21 — st-photo %d칸(>0)' % b4, b4 > 0, b4)
        pg.evaluate("document.querySelector('[data-bsmode=\"1w\"]').click()")
        pg.wait_for_timeout(500)
        pg.evaluate("""() => { const el = document.querySelector('#bsDatePick'); el.value = '2026-12-14'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
        pg.wait_for_timeout(700)
        b14 = pg.evaluate("({photo: document.querySelectorAll('.xl-slot.photo').length, conf: document.querySelectorAll('.xl-slot.confirmed').length})")
        pg.evaluate("""() => { const el = document.querySelector('#bsDatePick'); el.value = '2026-12-28'; el.dispatchEvent(new Event('change', { bubbles: true })); }""")
        pg.wait_for_timeout(700)
        b28 = pg.evaluate("document.querySelectorAll('.xl-slot.photo').length")
        chk('라이브 board-schedule 2026-12-14(게시종료) · 2026-12-28(사진 없음) — 📷 게시완료 0칸 · 12-14 게시종료 %d칸 유지' % b14['conf'],
            b14['photo'] == 0 and b28 == 0 and b14['conf'] > 0, (b14, b28))

        # ── status
        pg.goto(BASE + 'status.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.statusWeekSet('2026-12-21')")
        pg.wait_for_timeout(800)
        st = pg.evaluate("""() => {
            const stt = SEOSAN_VERIFY.state(), done = {};
            stt.apps.filter(a => a.start === '2026-12-21' && ['입고대기','입고완료','게시중','잔여석확정'].indexOf(a.status) >= 0).forEach(a => {
              (a.assignedPlaces || []).forEach(pl => { if (SEOSAN_VERIFY.photoSlotDone('2026-12-21', pl.pid, pl.slot || '')) done[pl.pid] = 1; });
            });
            return {tags: document.querySelectorAll('.tag.photo-done').length, expBoards: Object.keys(done).length,
              first: Array.from(document.querySelectorAll('.tag.photo-done')).slice(0, 2).map(x => x.innerText.replace(/\\s+/g, ' '))};
        }""")
        chk('라이브 status.html 2026-12-21 — 게시대 카드 📷 게시완료 태그 %d개 (기대 %d개)' % (st['tags'], st['expBoards']),
            st['tags'] == st['expBoards'] and st['expBoards'] > 0 and all('📷 게시완료' in x for x in st['first']), st)
        grid = pg.evaluate("SEOSAN_VERIFY.slotGrid('P01', '2026-12-21')")
        gp = len(re.findall(r'class="sm-c [^"]*photo', grid))
        expg = pg.evaluate("""() => { let n = 0; ['A','B','C','D'].forEach(L => { for (let t = 1; t <= 5; t++) if (SEOSAN_VERIFY.photoSlotDone('2026-12-21', 'P01', L + t)) n += 1; }); return n; }""")
        chk('라이브 status.html 게시대 상세 격자(P01 · 2026-12-21) — 📷 게시완료 %d칸 (기대 %d칸)' % (gp, expg), gp == expg and gp > 0, (gp, expg))
        shot(pg, 'live_status_r188_20261221.png')
        pg.evaluate("SEOSAN_VERIFY.statusWeekSet('2026-12-28')")
        pg.wait_for_timeout(600)
        t28 = pg.evaluate("document.querySelectorAll('.tag.photo-done').length")
        chk('라이브 status.html 2026-12-28(사진 없음) — 📷 게시완료 태그 0', t28 == 0, t28)

        # ── admin-loc
        pg.goto(BASE + 'admin-loc.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-21')")
        pg.wait_for_timeout(700)
        pick = pg.evaluate("""() => { const apps = SEOSAN_VERIFY.state().apps.filter(a => a.start === '2026-12-21' && a.status === '게시중' && (a.assignedPlaces || []).length);
            let all = null, some = null;
            apps.forEach(a => { const pr = SEOSAN_VERIFY.photoSlotProgress(a.id, '2026-12-21');
              if (pr.total && pr.done === pr.total && !all) all = {id: a.id, n: pr.total};
              if (pr.done > 0 && pr.done < pr.total && !some) some = {id: a.id, done: pr.done, total: pr.total}; });
            return {all, some}; }""")
        if pick.get('all'):
            pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", pick['all']['id'])
            pg.wait_for_timeout(500)
            l1 = pg.evaluate("({n: document.querySelectorAll('#locDetail .loc-photo-badge').length, rows: document.querySelectorAll('#locDetail .loc-table tbody tr').length, other: document.querySelectorAll('#locDetail [data-locdeliver]').length})")
            chk('라이브 admin-loc 2026-12-21 — 전 자리 사진 건 %s: %d행 모두 📷 게시완료 배지 · 입고확인 버튼 0' % (pick['all']['id'], l1['n']),
                l1['n'] == pick['all']['n'] and l1['rows'] == pick['all']['n'] and l1['other'] == 0, l1)
            shot(pg, 'live_admin-loc_r188_20261221_all.png')
        else:
            chk('라이브 admin-loc 2026-12-21 — 전 자리 사진 건', False, pick)
        if pick.get('some'):
            pg.evaluate("(id) => SEOSAN_VERIFY.locPick(id)", pick['some']['id'])
            pg.wait_for_timeout(500)
            l2 = pg.evaluate("({n: document.querySelectorAll('#locDetail .loc-photo-badge').length, rows: document.querySelectorAll('#locDetail .loc-table tbody tr').length, other: document.querySelectorAll('#locDetail [data-locdeliver]').length})")
            chk('라이브 admin-loc 2026-12-21 — 부분 건 %s: 사진 자리 %d개만 📷 게시완료 · 나머지 %d행 기존 상태' % (pick['some']['id'], l2['n'], l2['rows'] - l2['n']),
                l2['n'] == pick['some']['done'] and l2['rows'] == pick['some']['total'] and l2['other'] > 0, (l2, pick['some']))
            shot(pg, 'live_admin-loc_r188_20261221_partial.png')
        pg.evaluate("SEOSAN_VERIFY.locWeek('2026-12-14')")
        pg.wait_for_timeout(600)
        l14 = pg.evaluate("document.querySelectorAll('#locDetail .loc-photo-badge').length")
        chk('라이브 admin-loc 2026-12-14(게시종료) — 📷 게시완료 배지 0', l14 == 0, l14)

        # ── admin-photos
        pg.goto(BASE + 'admin-photos.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.evaluate("SEOSAN_VERIFY.photoWeekSet('2026-12-21')")
        pg.wait_for_timeout(500)
        pg.evaluate("SEOSAN_VERIFY.photoPick('P01', 'A')")
        pg.wait_for_timeout(700)
        ph = pg.evaluate("""() => ({rows: document.querySelectorAll('#photoAwardList tbody tr').length,
            done: Array.from(document.querySelectorAll('#photoAwardList .photo-award-status')).filter(td => td.innerText.indexOf('📷 게시완료') >= 0).length,
            folders: document.querySelectorAll('#photoFolderGrid [data-pfcstatus=\"done\"]').length,
            doneTxt: (document.querySelector('#photoFolderGrid [data-pfcstatus=\"done\"]') || {}).innerText || '',
            cells: SEOSAN_VERIFY.photosOf('2026-12-21', 'P01', 'A').length})""")
        chk('라이브 admin-photos 2026-12-21 · 의료원사거리 A동 — 사진 %d장 · 배정 접수 전부 📷 게시완료(%d/%d) · 폴더 배지 %d개("%s")'
            % (ph['cells'], ph['done'], ph['rows'], ph['folders'], ph['doneTxt']),
            ph['cells'] > 0 and ph['rows'] > 0 and ph['done'] == ph['rows'] and ph['folders'] > 0 and '📷 게시완료' in ph['doneTxt'], ph)
        shot(pg, 'live_admin-photos_r188_P01A.png')

        # ── mypage
        pg.goto(BASE + 'mypage.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        mid = pg.evaluate("""() => { const a = SEOSAN_VERIFY.state().apps.find(x => x.start === '2026-12-21' && x.status === '게시중' && x.memberId && (x.assignedPlaces || []).length); return a ? a.memberId : ''; }""")
        pg.evaluate("(id) => SEOSAN_VERIFY.setSession(id)", mid)
        pg.wait_for_timeout(600)
        pg.evaluate("() => { const b = document.querySelector('#modal [data-close]'); if (b) b.click(); }")
        pg.wait_for_timeout(200)
        pg.evaluate("() => { const t = document.querySelector('[data-mptoggle=\"past\"]'); if (t) t.click(); }")
        pg.wait_for_timeout(700)
        mp = pg.evaluate("""() => ({rows: document.querySelectorAll('#mpBody .mp-row').length,
            badges: Array.from(document.querySelectorAll('#mpBody .mp-row .badge.b-photo')).map(x => x.innerText.replace(/\\s+/g, ' '))})""")
        chk('라이브 mypage 12-21 지난 내역 목록 — 📷 게시완료 N/M 배지 %d개 · 행 %d개 (회원 %s)' % (len(mp['badges']), mp['rows'], mid),
            mid != '' and len(mp['badges']) > 0 and all(x.startswith('📷 게시완료') for x in mp['badges']), mp)
        shot(pg, 'live_mypage_r188_20261221_list.png')
        did = pg.evaluate("""() => { const apps = SEOSAN_VERIFY.state().apps.filter(a => a.memberId === SEOSAN_VERIFY.state().session && a.start === '2026-12-21' && (a.assignedPlaces || []).length);
            let hit = null; apps.forEach(a => { const pr = SEOSAN_VERIFY.photoSlotProgress(a.id, '2026-12-21'); if (pr.done > 0 && pr.done < pr.total && !hit) hit = a.id; });
            return hit || (apps[0] && apps[0].id) || ''; }""")
        pg.evaluate("(id) => { location.href = 'mypage-detail.html?id=' + encodeURIComponent(id); }", did)
        pg.wait_for_timeout(900)
        wait_sync(pg)
        pg.evaluate("(id) => SEOSAN_VERIFY.setSession(id)", mid)
        pg.wait_for_timeout(600)
        dt = pg.evaluate("""(id) => ({rows: Array.from(document.querySelectorAll('.award-status-row')).map(x => x.innerText.replace(/\\s+/g, ' ')),
            done: document.querySelectorAll('.award-status-row .badge.b-photo').length, exp: SEOSAN_VERIFY.photoSlotProgress(id, '2026-12-21')})""", did)
        chk('라이브 mypage 상세(%s) — 배정 자리별 상태 %d행 중 📷 게시완료 %d개 (기대 %d/%d)'
            % (did, len(dt['rows']), dt['done'], dt['exp']['done'], dt['exp']['total']),
            dt['done'] == dt['exp']['done'] and len(dt['rows']) == dt['exp']['total'] and dt['done'] > 0, dt)
        shot(pg, 'live_mypage-detail_r188_20261221.png')

        # ── admin-docs
        pg.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(400)
        pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-21')")
        pg.wait_for_timeout(800)
        d21 = pg.evaluate("""() => ({rows: document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)').length,
            photo: document.querySelectorAll('#woTable tbody tr[data-wo-photo=\"1\"]').length,
            tags: document.querySelectorAll('#woTable tbody .wo-photo-tag').length,
            cells: document.querySelectorAll('#woTable tbody td.wo-photo-cell').length,
            titleBad: Array.from(document.querySelectorAll('#woTable tbody td.wo-cell')).filter(td => td.innerText.trim() && td.hasAttribute('title') && td.getAttribute('title').replace(/\\s+/g, '') !== td.innerText.replace(/\\s+/g, '')).length})""")
        chk('라이브 admin-docs 2026-12-21 — 📷 게시완료 행 %d개(>0) · 태그 %d개 · 강조 칸 %d개 · title 불일치 %d'
            % (d21['photo'], d21['tags'], d21['cells'], d21['titleBad']),
            d21['photo'] > 0 and d21['tags'] == d21['photo'] and d21['cells'] == d21['photo'] * 2 and d21['titleBad'] == 0, d21)
        shot(pg, 'live_admin-docs_r188_20261221.png')
        pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-14')")
        pg.wait_for_timeout(700)
        d14 = pg.evaluate("({photo: document.querySelectorAll('#woTable tbody tr[data-wo-photo=\"1\"]').length, rows: document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)').length})")
        chk('라이브 admin-docs 2026-12-14(게시종료 주차) — 📷 게시완료 행 0 · %d줄' % d14['rows'], d14['photo'] == 0 and d14['rows'] > 0, d14)
        pg.evaluate("SEOSAN_VERIFY.woSetWeek('')")
        pg.wait_for_timeout(900)
        d28 = pg.evaluate("""() => ({week: SEOSAN_VERIFY.woWeek(), rows: document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark)').length,
            cells: document.querySelectorAll('#woTable tbody td.wo-cell').length, photo: document.querySelectorAll('#woTable tbody tr[data-wo-photo=\"1\"]').length,
            chk: document.querySelector('#woAllChk') ? document.querySelector('#woAllChk').checked : null,
            chips: Array.from(document.querySelectorAll('#woWeekChips [data-woweek]')).map(b => b.getAttribute('data-woweek')),
            titleBad: Array.from(document.querySelectorAll('#woTable tbody td.wo-cell')).filter(td => td.innerText.trim() && td.hasAttribute('title') && td.getAttribute('title').replace(/\\s+/g, '') !== td.innerText.replace(/\\s+/g, '')).length})""")
        chk('라이브 r187 회귀 — admin-docs 기본 2026-12-28(월) · 580줄 · 2320칸 · 빈 게시대 포함 체크 · 칩 4주 · 📷 게시완료 행 0 · title 불일치 0',
            d28['week'] == '2026-12-28' and d28['rows'] == 580 and d28['cells'] == 2320 and d28['chk'] is True
            and d28['chips'] == ['2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11'] and d28['photo'] == 0 and d28['titleBad'] == 0, d28)
        shot(pg, 'live_admin-docs_r188_20261228.png')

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
            chk('라이브 읽기 전용 회귀 — 검증 중 공용 DB v%d → v%d (다른 기기 저장으로 바뀜 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], nblock),
                row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    except Exception as e:
        chk('라이브 읽기 전용 회귀', False, e)

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r188 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
