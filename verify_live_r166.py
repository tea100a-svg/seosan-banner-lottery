# -*- coding: utf-8 -*-
"""r166 라이브 배포 검증 — 게첨사진 Supabase Storage 분리(posting-photos).

   · GitHub Pages 라이브 페이지를 실제 Chromium 으로 열어 확인
   · 실제 Storage 버킷 posting-photos 에 업로드/공개조회/목록/삭제를 직접 확인 (임시 객체는 즉시 삭제)
   · 라이브 admin-photos.html 에서 P03(석림주공사거리 · 전체 1면, 2026-12-21 주) 테스트 사진 1장을
     실제로 업로드 → 공용 DB에 메타데이터만 저장되는지 → 공개 URL 조회 → 삭제까지 확인하고
     원래 상태(db.photos 샘플 104장, 다른 데이터 그대로)로 되돌린다.

    python3 seosan-banner-lottery/verify_live_r166.py
"""
import base64
import datetime
import io
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBS = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBS + ':' + os.environ.get('LD_LIBRARY_PATH', '')
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261225r166'
SHOTS = '/workspace/seosan-banner-lottery/evidence/r166'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def http(method, url, data=None, ctype=None, timeout=120):
    h = dict(HDR)
    body = None
    if data is not None:
        body = data if isinstance(data, (bytes, bytearray)) else json.dumps(data).encode()
        h['Content-Type'] = ctype or ('application/json' if not isinstance(data, (bytes, bytearray)) else 'application/octet-stream')
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def rest_state():
    st, h, b = http('GET', SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', timeout=90)
    if st != 200:
        raise RuntimeError('lottery_state HTTP %s' % st)
    return json.loads(b.decode('utf-8'))[0]


def storage_upload_test():
    jpg = base64.b64decode('/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/wAALCAABAAEBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAACf/EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8AVN//2Q==')
    path = '_verify/live-%d.jpg' % int(time.time())
    st, h, b = http('POST', SB + '/storage/v1/object/posting-photos/' + path, jpg, 'image/jpeg')
    up_ok = (st == 200)
    st, h, b = http('GET', SB + '/storage/v1/object/public/posting-photos/' + path)
    get_ok = (st == 200 and b == jpg and 'image/jpeg' in (h.get('Content-Type') or ''))
    st, h, b = http('POST', SB + '/storage/v1/object/list/posting-photos', {'prefix': '_verify', 'limit': 100, 'offset': 0})
    listed = [x.get('name') for x in json.loads(b.decode('utf-8') or '[]')] if st == 200 else []
    st, h, b = http('DELETE', SB + '/storage/v1/object/posting-photos/' + path)
    del_ok = (st == 200)
    st, h, b = http('POST', SB + '/storage/v1/object/list/posting-photos', {'prefix': '_verify', 'limit': 100, 'offset': 0})
    after = [x.get('name') for x in json.loads(b.decode('utf-8') or '[]')] if st == 200 else ['?']
    gone = (os.path.basename(path) not in after)
    chk('Storage 직접 확인 — 임시 JPEG 업로드 200 · 공개 URL 200(image/jpeg, 바이트 동일) · 목록에 표시 · 삭제 200 · 목록에서 사라짐',
        up_ok and get_ok and (os.path.basename(path) in listed) and del_ok and gone,
        (st, up_ok, get_ok, listed[:3], del_ok, after[:3]))
    chk('Storage 직접 확인 — 임시 객체 정리 완료 (_verify 목록 비어 있음)', after == [], after[:5])


def make_test_photo(path):
    """현장 사진 흉내 — 1600×1067 그라데이션·도형·약한 노이즈 (P03 테스트 213KB 정도)."""
    w, h = 1600, 1067
    im = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 4):
        d.rectangle([0, y, w, y + 4], fill=(50 + int(150 * y / h), 90 + int(100 * y / h), 200 - int(120 * y / h)))
    for i in range(20):
        x0 = (i * 157) % (w - 260); y0 = (i * 211) % (h - 160)
        d.rectangle([x0, y0, x0 + 240, y0 + 140], fill=((i * 53 + 40) % 255, (i * 97 + 60) % 255, (i * 151 + 30) % 255))
        d.text((x0 + 10, y0 + 10), 'r166 Storage test %d' % i, fill=(10, 15, 25))
    noise = Image.effect_noise((w, h), 18).convert('RGB')
    im = Image.blend(im, noise, 0.05)
    im.save(path, 'PNG')


def diff_state(a, b):
    """구조 비교 — 다른 최상위 키 이름 목록."""
    keys = sorted(set(a.keys()) | set(b.keys()))
    out = []
    for k in keys:
        if json.dumps(a.get(k), ensure_ascii=False, sort_keys=True) != json.dumps(b.get(k), ensure_ascii=False, sort_keys=True):
            out.append(k)
    return out


def wait_rest(pred, timeout=150, step=2.0, desc=''):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        try:
            last = rest_state()
            if pred(last):
                return last
        except Exception as e:
            last = {'error': str(e)}
        time.sleep(step)
    return last if isinstance(last, dict) else {'error': 'timeout'}


def main():
    before = rest_state()
    v0 = before['version']
    st0 = before['state']
    photos0 = st0.get('photos') or []
    n0 = len(photos0)
    non_sample0 = sum(1 for p in photos0 if not p.get('sample'))
    size0 = len(json.dumps(st0, ensure_ascii=False).encode('utf-8'))
    print('server before: version %s · photos %d (비샘플 %d) · state %d bytes · updated %s by %s' %
          (v0, n0, non_sample0, size0, before.get('updated_at'), before.get('updated_by')))

    chk('라이브 공용 DB — db.photos %d장 전부 시연 샘플(P03 테스트 사진 없음) · version %s' % (n0, v0),
        n0 >= 100 and non_sample0 == 0, (n0, non_sample0))

    storage_upload_test()

    tmpdir = tempfile.mkdtemp(prefix='r166live_')
    img_path = os.path.join(tmpdir, 'p03_test.png')
    make_test_photo(img_path)

    uploaded = {'id': '', 'url': '', 'path': '', 'bytes': 0, 'raw': None}
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000}, accept_downloads=True)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        pg.goto(BASE + 'admin-photos.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_timeout(9000)
        try:
            pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online && !s.saving; }", timeout=30000)
        except Exception:
            pass
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
        si = pg.evaluate("window.SEOSAN_VERIFY.photoStorage()")
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-photos — app.js 캐시 버스터 %s · photoStorage 버킷 posting-photos · 공용 서버 연결(v%s)' % (VER, sync.get('version')),
            (VER in (src or '')) and si.get('bucket') == 'posting-photos' and si.get('publicBase', '').endswith('/storage/v1/object/public/posting-photos/')
            and sync.get('online') and not sync.get('saving') and sync.get('version') == v0, (src, si, sync))

        # 2026-12-21 주차 · P03 석림주공사거리 · 전체(1면)
        pg.evaluate("() => window.SEOSAN_VERIFY.photoWeekSet('2026-12-21')")
        pg.wait_for_timeout(500)
        pg.select_option('#photoPid', 'P03')
        pg.wait_for_timeout(500)
        pg.select_option('#photoDong', '')
        pg.wait_for_timeout(600)
        pnm = pg.evaluate("() => { const p = window.SEOSAN_VERIFY.state().placements.filter(x => x.id === 'P03')[0]; return p ? p.name : ''; }")
        cell = {'week': '2026-12-21', 'pid': 'P03', 'dong': ''}
        c0 = pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).length", cell)
        chk('P03 선택 — 게시대명 석림주공사거리 · 2026-12-21 주차 · 기존 사진 %d장' % c0,
            pnm == '석림주공사거리' and c0 == 0, (pnm, c0))

        # 실제 업로드
        t_up0 = time.time()
        pg.set_input_files('#photoFile', img_path)
        try:
            pg.wait_for_function("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).some(p => p.storage)", arg=cell, timeout=60000)
        except Exception as e:
            chk('라이브 P03 테스트 사진 업로드 — Storage 업로드 + 레코드 등록', False, str(e)[:200])
        pg.wait_for_timeout(800)
        ups = pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).filter(p => p.storage)", cell)
        if ups:
            uploaded = ups[-1]
        print('uploaded meta:', {k: uploaded.get(k) for k in ('id', 'path', 'url', 'bytes', 'w', 'h', 'quality', 'storage')})
        chk('라이브 P03 테스트 사진 — Storage 경로 2026-12-21/P03/*.jpg · 공개 URL · 메타데이터만(storage=true)',
            bool(uploaded.get('path')) and uploaded['path'].startswith('2026-12-21/P03/') and uploaded['path'].endswith('.jpg')
            and uploaded.get('url') == SB + '/storage/v1/object/public/posting-photos/' + uploaded.get('path', '')
            and uploaded.get('storage') is True and uploaded.get('w', 0) > 0 and uploaded.get('bytes', 0) > 1000, uploaded)

        # 공용 DB 반영 기다림
        after_up = wait_rest(lambda r: r.get('version', 0) > v0 and len((r.get('state') or {}).get('photos') or []) == n0 + 1, timeout=150, desc='upload')
        save_secs = time.time() - t_up0
        st1 = after_up.get('state') or {}
        ph1 = [x for x in (st1.get('photos') or []) if x.get('id') == uploaded.get('id')]
        rec = ph1[0] if ph1 else {}
        v1 = after_up.get('version')
        size1 = len(json.dumps(st1, ensure_ascii=False).encode('utf-8')) if st1 else 0
        chk('공용 DB 저장 — version %s→%s · photos %d→%d장 · 새 레코드에 data(base64) 없음 · url·path·bytes 메타데이터만' %
            (v0, v1, n0, len(st1.get('photos') or [])),
            bool(rec) and ('data' not in rec) and rec.get('url') == uploaded.get('url') and rec.get('path') == uploaded.get('path')
            and rec.get('bytes') == uploaded.get('bytes') and len(json.dumps(rec, ensure_ascii=False)) < 1200, (v1, rec))
        chk('lottery_state 용량 — 사진 1장 추가에 %+d bytes 만 증가(압축 35KB 사진이 base64 면 +47KB) · 업로드→공용 DB 저장 %.1f초 · PATCH 멈춤 없음' % (size1 - size0, save_secs),
            size1 > 0 and (size1 - size0) < 4096 and v1 == v0 + 1 and save_secs < 30, (size0, size1, v1, round(save_secs, 1)))

        # 공개 URL 조회
        if rec.get('url'):
            st, h, b = http('GET', rec['url'])
            chk('Storage 공개 URL 조회 — HTTP %s · image/jpeg · %d bytes(레코드 bytes 일치) · JPEG(FFD8)' % (st, len(b)),
                st == 200 and 'image/jpeg' in (h.get('Content-Type') or '') and len(b) == rec.get('bytes') and b[:2] == b'\xff\xd8',
                (st, h.get('Content-Type'), len(b), rec.get('bytes')))
        # 카드 이미지가 공개 URL 인지 + 화면 캡처
        try:
            pg.wait_for_timeout(500)
            card = pg.evaluate("() => { const i = document.querySelector('#photoList img[src*=\"posting-photos\"]'); return i ? i.getAttribute('src') : ''; }")
            chk('라이브 카드 표시 — #photoList 카드 img src 가 Storage 공개 URL', card == uploaded.get('url'), card[:120])
            os.makedirs(SHOTS, exist_ok=True)
            pg.screenshot(path=os.path.join(SHOTS, 'live_p03_storage_upload.png'))
        except Exception:
            pass

        # 삭제 — Storage 파일 + 레코드
        pg.evaluate("(id) => window.SEOSAN_VERIFY.photoDelete(id)", uploaded.get('id'))
        try:
            pg.wait_for_function("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).every(p => !p.storage)", arg=cell, timeout=30000)
        except Exception as e:
            chk('라이브 삭제 — 화면에서 Storage 사진 제거', False, str(e)[:200])
        after_del = wait_rest(lambda r: r.get('version', 0) > (v1 or v0) and len((r.get('state') or {}).get('photos') or []) == n0, timeout=150, desc='delete')
        st2 = after_del.get('state') or {}
        v2 = after_del.get('version')
        chk('공용 DB 정리 — version %s→%s · photos %d장 원복 · P03 Storage 레코드 제거' % (v1, v2, len(st2.get('photos') or [])),
            len(st2.get('photos') or []) == n0 and not any(x.get('id') == uploaded.get('id') for x in (st2.get('photos') or [])) and v2 == (v1 or 0) + 1,
            (v1, v2, len(st2.get('photos') or [])))

        # Storage 목록 — 2026-12-21/P03 비었는지
        st, h, b = http('POST', SB + '/storage/v1/object/list/posting-photos', {'prefix': '2026-12-21/P03', 'limit': 100, 'offset': 0})
        lst = json.loads(b.decode('utf-8') or '[]') if st == 200 else ['?']
        chk('Storage 목록 — 2026-12-21/P03 비어 있음(테스트 객체 삭제 완료)', st == 200 and lst == [], (st, lst[:3]))

        # 원래 상태와 구조 비교
        diffs = diff_state(st0, st2)
        chk('공용 DB 원상복구 — 테스트 전후 state 구조 완전 동일(접수·추첨·배치·회원·사진 104장 그대로) · 바뀐 키 %s' % (diffs or '없음'),
            diffs == [], diffs)

        # 동기화 배지·콘솔
        try:
            pg.wait_for_timeout(1500)
            sync2 = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
            badge = pg.text_content('#syncBadge') or ''
            chk('동기화 상태 — 연결됨 · saving 없음 · version %s · 배지 %s' % (sync2.get('version'), badge[:40]),
                sync2.get('online') and not sync2.get('saving') and sync2.get('version') == v2 and '연결됨' in badge, (sync2, badge))
        except Exception as e:
            chk('동기화 상태', False, str(e)[:200])
        chk('라이브 admin-photos 콘솔 오류 0', len(errs) == 0, errs[:4])
        try:
            pg.screenshot(path=os.path.join(SHOTS, 'live_after_cleanup.png'))
        except Exception:
            pass
        ctx.close()

        # 다른 페이지 읽기 회귀 (status·index)
        ctx2 = br.new_context(viewport={'width': 1280, 'height': 900})
        pg2 = ctx2.new_page()
        e2 = []
        pg2.on('console', lambda m: e2.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg2.on('pageerror', lambda e: e2.append('pageerror: ' + str(e)))
        pg2.goto(BASE + 'status.html?v=' + VER, wait_until='domcontentloaded')
        pg2.wait_for_timeout(7000)
        s2 = pg2.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 status.html — 콘솔 오류 0 · 공용 서버 연결 · reading only', len(e2) == 0 and s2.get('online'), (e2[:3], s2))
        ctx2.close()
        br.close()

    final = rest_state()
    chk('최종 공용 DB — version %s · photos %d장(전부 시연 샘플) · 테스트 잔여물 없음' % (final['version'], len((final.get('state') or {}).get('photos') or [])),
        final['version'] == v2 and len((final.get('state') or {}).get('photos') or []) == n0
        and not any(not x.get('sample') for x in (final.get('state') or {}).get('photos') or []), (final['version'], v2))

    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r166 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
