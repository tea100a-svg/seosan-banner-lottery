# -*- coding: utf-8 -*-
"""r189 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인 (읽기 전용).

    python3 seosan-banner-lottery/_deploy/verify_live_r189.py

  · 배포 파일 — 전 페이지 ?v=20261229r189 · app.js r189 코드(PHOTO_BY_FIELD · photoByDisplay) · 구버전 없음
  · 공용 DB — photos 등록자 '현장실무자 김재봉' 147 · '마스터'/'AI 쪼코파이' 0 (v >= 320)
  · 라이브 admin-photos.html(super) — 2026-12-28 · 2026-12-21 사진 카드 등록자 '현장실무자 김재봉' · '마스터' 0
  · 라이브 확대 보기 모달 · 게첨 확인서(photoProof) — '현장실무자 김재봉' · '마스터' 0
  · 라이브 mypage-detail.html(회원) — 게첨사진 카드 '현장실무자 김재봉'
  · 콘솔 오류 0 · 공용 DB version·해시 그대로(비GET 전부 차단)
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
VER = '20261229r189'
OLD = '20261228r188'
FIELD = '현장실무자 김재봉'
OUT = '/workspace/seosan-banner-lottery/evidence/r189'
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


def main():
    html = fetch(BASE + 'admin-photos.html')
    html2 = fetch(BASE + 'mypage-detail.html')
    app = fetch(BASE + 'assets/app.js?v=' + VER)
    chk('라이브 배포 파일 — ?v=%s (admin-photos.html · mypage-detail.html) · 구버전(%s) 없음' % (VER, OLD),
        ('assets/app.js?v=' + VER) in html and ('assets/style.css?v=' + VER) in html and OLD not in html
        and ('assets/app.js?v=' + VER) in html2 and OLD not in html2)
    chk('라이브 app.js — r189 코드(PHOTO_BY_FIELD · PHOTO_BY_LEGACY · photoByLabel · photoByDisplay · 표시 5곳)',
        "var PHOTO_BY_FIELD = '현장실무자 김재봉';" in app
        and "var PHOTO_BY_LEGACY = ['마스터', 'AI 쪼코파이'];" in app
        and "function photoByLabel() { return currentAccessRole() === 'super' ? PHOTO_BY_FIELD :" in app
        and "function photoByDisplay(ph) { var b = String((ph && ph.by) || ''); return PHOTO_BY_LEGACY.indexOf(b) >= 0 ? PHOTO_BY_FIELD : b; }" in app
        and "by: photoByDisplay({ by: o.by }) || photoByLabel()," in app
        and "esc(photoByDisplay(ph))" in app and "currentAccessRole() === 'super' ? '마스터' :" not in app)

    row = rest()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    photos = row['state'].get('photos') or []
    cnt = {}
    for p in photos:
        b = p.get('by') or ''
        cnt[b] = cnt.get(b, 0) + 1
    chk('공용 DB /lottery_state — v%s (>=320) · photos %d장 · \'현장실무자 김재봉\' %d · \'마스터\' %d · \'AI 쪼코파이\' %d'
        % (row['version'], len(photos), cnt.get(FIELD, 0), cnt.get('마스터', 0), cnt.get('AI 쪼코파이', 0)),
        row['version'] >= 320 and cnt.get('마스터', 0) == 0 and cnt.get('AI 쪼코파이', 0) == 0
        and cnt.get(FIELD, 0) >= 147 and cnt.get('이현장 (협회직원)', 0) == 78 and cnt.get('김현장 (협회직원)', 0) == 26, cnt)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route(re.compile(r'/rest/v1/'), guard_route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        # ── admin-photos
        pg.goto(BASE + 'admin-photos.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-photos — 공용 서버 연결(v%s) · ready(%s)' % (sync.get('version'), sync.get('ready')),
            sync.get('online') and sync.get('ready') and sync.get('version') == V0[0], sync)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(300)

        # 2026-12-28 — 예전 'AI 쪼코파이' 사진들
        pg.evaluate("SEOSAN_VERIFY.photoWeekSet('2026-12-28')")
        pg.wait_for_timeout(400)
        d28 = pg.evaluate("""() => { const m = {}; SEOSAN_VERIFY.state().photos.filter(p => p.week === '2026-12-28').forEach(p => { const k = p.pid + '|' + (p.dong || ''); m[k] = (m[k] || 0) + 1; });
            const best = Object.keys(m).sort((a, b) => m[b] - m[a])[0] || 'P03|'; const kv = best.split('|'); return {pid: kv[0], dong: kv[1] || '', n: m[best] || 0}; }""")
        pg.evaluate("(x) => SEOSAN_VERIFY.photoPick(x.pid, x.dong)", {'pid': d28['pid'], 'dong': d28['dong']})
        pg.wait_for_timeout(700)
        a28 = pg.evaluate("""(x) => { const cards = Array.from(document.querySelectorAll('#photoList .photo-card'));
            const metas = cards.map(c => (c.querySelector('.pc-meta span') || {}).innerText || '');
            const t = document.querySelector('#photoList').innerText;
            const meta = SEOSAN_VERIFY.photosOf('2026-12-28', x.pid, x.dong);
            return {n: cards.length, fieldN: metas.filter(s => s.indexOf('현장실무자 김재봉') >= 0).length,
                master: (t.match(/마스터/g) || []).length, ai: (t.match(/AI 쪼코파이/g) || []).length,
                bys: Array.from(new Set(meta.map(m => m.by))), sample: metas.slice(0, 2)}; }""", d28)
        chk('라이브 admin-photos 2026-12-28 (%s %s동) — 사진 카드 %d장 모두 \'현장실무자 김재봉\' · \'마스터\' 0 · \'AI 쪼코파이\' 0'
            % (d28['pid'], d28['dong'] or '전체', a28['n']),
            a28['n'] == d28['n'] and a28['n'] > 0 and a28['fieldN'] == a28['n'] and a28['master'] == 0 and a28['ai'] == 0
            and a28['bys'] == [FIELD], (a28, d28))
        shot(pg, 'live_admin-photos_r189_20261228.png')

        # 확대 보기 모달
        pg.evaluate("() => { const b = document.querySelector('#photoList .pc-img[data-photoview]'); if (b) b.click(); }")
        pg.wait_for_timeout(500)
        md = pg.evaluate("""() => { const m = document.querySelector('#modal') || document.querySelector('.modal'); const t = m ? m.innerText : '';
            return {open: !!m, hasField: t.indexOf('등록일') >= 0 && t.indexOf('현장실무자 김재봉') >= 0, master: (t.match(/마스터/g) || []).length, txt: t.replace(/\\s+/g, ' ').slice(0, 260)}; }""")
        chk('라이브 확대 보기 모달 — \'등록일 · 현장실무자 김재봉\' 표시 · \'마스터\' 0', md['open'] and md['hasField'] and md['master'] == 0, md)
        shot(pg, 'live_photo-modal_r189.png')
        pg.evaluate("() => { const b = document.querySelector('#modal [data-close], .modal [data-close]'); if (b) b.click(); }")
        pg.wait_for_timeout(250)

        # 2026-12-21 — 예전 '마스터' 사진들
        pg.evaluate("SEOSAN_VERIFY.photoWeekSet('2026-12-21')")
        pg.wait_for_timeout(400)
        d21 = pg.evaluate("""() => { const m = {}; SEOSAN_VERIFY.state().photos.filter(p => p.week === '2026-12-21').forEach(p => { const k = p.pid + '|' + (p.dong || ''); m[k] = (m[k] || 0) + 1; });
            const best = Object.keys(m).sort((a, b) => m[b] - m[a])[0] || 'P01|A'; const kv = best.split('|'); return {pid: kv[0], dong: kv[1] || '', n: m[best] || 0}; }""")
        pg.evaluate("(x) => SEOSAN_VERIFY.photoPick(x.pid, x.dong)", {'pid': d21['pid'], 'dong': d21['dong']})
        pg.wait_for_timeout(700)
        a21 = pg.evaluate("""(x) => { const cards = Array.from(document.querySelectorAll('#photoList .photo-card'));
            const metas = cards.map(c => (c.querySelector('.pc-meta span') || {}).innerText || '');
            const t = document.querySelector('#photoList').innerText;
            return {n: cards.length, fieldN: metas.filter(s => s.indexOf('현장실무자 김재봉') >= 0).length,
                master: (t.match(/마스터/g) || []).length, sample: metas.slice(0, 2)}; }""", d21)
        chk('라이브 admin-photos 2026-12-21 (%s %s동) — 사진 카드 %d장 모두 \'현장실무자 김재봉\' · \'마스터\' 0'
            % (d21['pid'], d21['dong'] or '전체', a21['n']),
            a21['n'] == d21['n'] and a21['n'] > 0 and a21['fieldN'] == a21['n'] and a21['master'] == 0, (a21, d21))
        shot(pg, 'live_admin-photos_r189_20261221.png')

        # 게첨 확인서
        pf = pg.evaluate("""() => { const ids = SEOSAN_VERIFY.photoAppIds(); const x = ids.find(a => a.week === '2026-12-28') || ids[0];
            const r = SEOSAN_VERIFY.photoProof(x.id); return {id: x.id, n: r.n, ok: r.html.indexOf('사진 등록') >= 0 && r.html.indexOf('· ' + '현장실무자 김재봉') >= 0,
                master: (r.html.match(/마스터/g) || []).length, ai: (r.html.match(/AI 쪼코파이/g) || []).length, html: r.html.slice(0, 200)}; }""")
        chk('라이브 게첨 확인서(photoProof · %s) — 사진 %d장 · \'사진 등록 · 현장실무자 김재봉\' · \'마스터\'/\'AI 쪼코파이\' 0' % (pf['id'], pf['n']),
            pf['n'] > 0 and pf['ok'] and pf['master'] == 0 and pf['ai'] == 0, pf)

        # ── mypage-detail (회원 세션)
        pg.goto(BASE + 'mypage.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        mm = pg.evaluate("""() => { const ids = SEOSAN_VERIFY.photoAppIds(); const apps = SEOSAN_VERIFY.state().apps;
            for (const x of ids) { const a = apps.find(z => z.id === x.id); if (!a || !a.memberId) continue;
              const ps = SEOSAN_VERIFY.photosFor(a.id); const nf = ps.filter(p => p.by === '현장실무자 김재봉').length;
              if (nf > 0) return {id: a.id, mid: a.memberId, nf: nf}; } return null; }""")
        if mm:
            pg.evaluate("(id) => SEOSAN_VERIFY.setSession(id)", mm['mid'])
            pg.wait_for_timeout(400)
            pg.evaluate("() => { const b = document.querySelector('#modal [data-close]'); if (b) b.click(); }")
            pg.wait_for_timeout(200)
            pg.evaluate("(id) => { location.href = 'mypage-detail.html?id=' + encodeURIComponent(id); }", mm['id'])
            pg.wait_for_timeout(1200)
            wait_sync(pg)
            pg.evaluate("(id) => SEOSAN_VERIFY.setSession(id)", mm['mid'])
            pg.wait_for_timeout(700)
            mp = pg.evaluate("""() => { const box = document.querySelector('#mpPhotoBox'); const t = box ? box.innerText : '';
                const cards = box ? Array.from(box.querySelectorAll('.photo-card')).map(c => c.innerText.replace(/\\s+/g, ' ').slice(0, 200)) : [];
                return {open: !!box, cards: cards.length, fieldN: cards.filter(c => c.indexOf('현장실무자 김재봉') >= 0).length,
                    master: (t.match(/마스터/g) || []).length, ai: (t.match(/AI 쪼코파이/g) || []).length}; }""")
            chk('라이브 mypage-detail(회원 · %s) — 게첨사진 카드 %d장 중 \'현장실무자 김재봉\' %d장(>0) · \'마스터\'/\'AI 쪼코파이\' 0' % (mm['id'], mp['cards'], mp['fieldN']),
                mp['open'] and mp['cards'] > 0 and mp['fieldN'] >= 1 and mp['fieldN'] >= mm['nf'] and mp['master'] == 0 and mp['ai'] == 0, (mp, mm))
            shot(pg, 'live_mypage-detail_r189_photo.png')
        else:
            chk('라이브 mypage-detail(회원) — 사진 연결 접수 건', False, '사진 있는 회원 접수 없음')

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
    print('\n=== r189 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
