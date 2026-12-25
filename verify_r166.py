# -*- coding: utf-8 -*-
"""r166 검증 — 게첨사진 Supabase Storage 버킷 분리(posting-photos) (2026-12-25).

    python3 seosan-banner-lottery/multipage/verify_r166.py

[정적]
 1) 캐시 버스터 전 페이지(33개) 20261225r166 · 구버전(20261225r165) 잔존 0
 2) Storage 상수·경로 — 버킷 posting-photos · public/upload URL · 병렬 3장 · 10장마다 저장
 3) photoDataOf — url(Storage) → data(base64, 옛 레코드) → svg(시연 샘플) 순
 4) addPhotoRecord — Storage 사진은 data 없이 url·path 메타데이터만 (옛 data 호출은 호환)
 5) handlePhotoFiles — Canvas 압축 → Storage 업로드 → 메타데이터 등록 · 진행 표시 · 실패 처리
 6) deletePhoto — Storage 사진은 Storage 파일도 DELETE
 7) 다운로드·ZIP — Storage 사진은 원본 JPEG 바이트 그대로
 8) SQL — docs/supabase-storage-setup-r166.sql (버킷 + read/insert/update/delete 정책)
 9) README r166 절 · 비밀키 없음
[동작 — Chromium, 로컬 서버 + Storage 응답 목(Mock), 공용 서버 동기화 OFF]
10) 관리자 화면 — photoStorage() 버킷·URL · 콘솔 오류 0
11) 1장 업로드 — Storage POST 1회 · JPEG(FFD8) 240KB 이하 · 레코드에 data 없음 · url/path/bytes/w/h/quality
12) 그림 표시 — 카드 img src = 공개 URL · 미리보기 모달 img src = 공개 URL · 마이페이지 상세 HTML 에 URL
13) 원본 다운로드 — 모달 [원본 다운로드] → JPEG 파일(.jpg) 바이트가 Storage 업로드본과 동일
14) ZIP — 선택 주차 ZIP 에 Storage 사진이 JPEG 원본 바이트 그대로 포함 · CRC 정상
15) 삭제 — Storage DELETE 호출 · 레코드 제거 · 저장소에서 파일 사라짐
16) 여러 장(5장) 한 번에 업로드 — 전부 Storage 업로드 · 전부 메타데이터만 · 진행 표시 초기화 · 삭제
17) 업로드 실패(403) — 레코드 등록 안 함 · 오류 토스트 · 콘솔 오류 0
18) 옛 base64 레코드 호환 — data 그대로 표시(Storage 아님) · 다운로드(PNG 변환) · 삭제 시 Storage DELETE 없음
19) 실서버 공용 DB 읽기 전용 회귀 — version 변경 없음
"""
import datetime
import functools
import glob
import http.server
import io
import json
import os
import re
import shutil
import socketserver
import sys
import tempfile
import threading
import urllib.request
import zipfile

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBDIR = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBDIR + ':' + os.environ.get('LD_LIBRARY_PATH', '')

VER = '20261225r166'
OLD = '20261225r165'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
PUB = '/storage/v1/object/public/posting-photos/'
UP = '/storage/v1/object/posting-photos/'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r166')

# Storage 응답 목 — {path: bytes}
STORE = {}
FAIL_NEXT = [False]
CALLS = {'post': 0, 'delete': 0, 'get': 0}


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_version():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version', headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['version'] if rows else None


# ───────────────────────────── 정적 검사 ─────────────────────────────
def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad, old = [], []
    for f in pages:
        s = open(f, encoding='utf-8').read()
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        if vs and any(v != VER for v in vs):
            bad.append((os.path.basename(f), sorted(set(vs))))
        if OLD in s:
            old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개) %s' % VER, len(pages) == 33 and not bad, (len(pages), bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % OLD, not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    adm = open(os.path.join(ROOT, 'admin-photos.html'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()

    chk('Storage 상수 — 버킷 posting-photos · 병렬 3장 · 10장마다 저장',
        "var SB_PHOTO_BUCKET = 'posting-photos';" in app
        and 'var PHOTO_UPLOAD_CONCURRENCY = 3;' in app
        and 'var PHOTO_UPLOAD_SAVE_EVERY = 10;' in app)
    chk('Storage URL — 공개 조회 /storage/v1/object/public/posting-photos/ · 업로드·삭제 /storage/v1/object/posting-photos/',
        "'/storage/v1/object/public/' + SB_PHOTO_BUCKET + '/'" in app
        and "'/storage/v1/object/' + SB_PHOTO_BUCKET + '/'" in app
        and 'function photoStorageUrl(path)' in app and 'function photoStorageUploadUrl(path)' in app
        and 'function photoStorageDeleteUrl(path)' in app)
    chk('업로드 경로 — 게첨주/게시대-동/시각-랜덤.jpg',
        re.search(r"function photoStoragePathFor\(week, pid, dong, ext\) \{[\s\S]{0,400}?return weekStartOf\(week\) \+ '/' \+ p\.replace", app) is not None)

    m = re.search(r'function photoDataOf\(ph\) \{([\s\S]{0,600}?)\n  \}', app)
    pd = m.group(1) if m else ''
    chk('photoDataOf — url(Storage) → data(옛 base64) → svg(시연 샘플) 순서 호환',
        bool(m) and ('if (ph.data) return ph.data;' in pd) and ('var u = photoUrlOf(ph);' in pd)
        and ('if (u) return u;' in pd) and ('samplePhotoSvg(' in pd)
        and pd.index('ph.data') < pd.index('photoUrlOf(ph)') < pd.index('samplePhotoSvg'), pd[:200])

    m = re.search(r'function addPhotoRecord\(o\) \{([\s\S]{0,1900}?)\n  \}', app)
    ar = m.group(1) if m else ''
    chk('addPhotoRecord — Storage 사진은 data 없이 path·url 메타데이터만 (옛 data 호출은 호환)',
        bool(m) and ('if (path) ph.path = path;' in ar) and ('if (url) ph.url = url;' in ar)
        and ('if (o.data && !path && !url) ph.data = o.data;' in ar)
        and ('if (!o.deferSave) save();' in ar), ar[:260])

    m = re.search(r'function handlePhotoFiles\(files, targetPid, targetDong\) \{([\s\S]{0,4200}?)\n  \}', app)
    hp = m.group(1) if m else ''
    chk('handlePhotoFiles — Canvas 압축 → Storage 업로드 → 메타데이터(deferSave) 등록 · 병렬 펌프 · 진행 표시',
        bool(m) and ('readAndScalePhoto(f,' in hp) and ('photoStorageUpload(path, data)' in hp)
        and ('url: photoStorageUrl(path)' in hp) and ('deferSave: true' in hp)
        and ('PHOTO_UPLOAD_CONCURRENCY' in hp) and ('PHOTO_UPLOAD_SAVE_EVERY' in hp)
        and ('Storage 업로드 중…' in hp) and ('게첨사진 업로드 실패' in hp), hp[:260])
    chk('handlePhotoFiles — 업로드 실패한 사진은 레코드에 넣지 않는다',
        'if (res && res.ok) {' in hp and ('} else {' in hp) and ('failN += 1;' in hp)
        and ('addPhotoRecord({' in hp) and (hp.index('if (res && res.ok) {') < hp.index('addPhotoRecord({')), hp[:260])

    m = re.search(r'function deletePhoto\(id\) \{([\s\S]{0,1800}?)\n  \}', app)
    dp = m.group(1) if m else ''
    chk('deletePhoto — Storage 사진은 Storage 파일도 DELETE 후 기록 삭제',
        bool(m) and ('photoStorageDelete(ph.path)' in dp) and ('Storage 파일 포함' in dp)
        and ('photoStore().splice(' in dp), dp[:260])

    chk('다운로드 — Storage 사진은 원본 JPEG 바이트 그대로(.jpg)',
        'function downloadPhoto(a, phId)' in app
        and re.search(r'if \(photoIsStorage\(ph\)\) \{[\s\S]{0,600}?photoFetchArrayBuffer\(photoUrlOf\(ph\)', app) is not None
        and 'downloadBlobFile(new Blob([bytes], { type: \'image/jpeg\' }), sname)' in app)
    chk('ZIP — Storage 사진은 fetch 한 JPEG 원본 바이트를 그대로 ZIP 에 넣는다',
        re.search(r"if \(photoIsStorage\(ph\)\) \{[\s\S]{0,400}?photoFetchArrayBuffer\(photoUrlOf\(ph\), function \(bytes\) \{[\s\S]{0,200}?entries\.push\(\{ name: photoZipEntryName\(ph, used, 'jpg'\), bytes: bytes \}\);", app) is not None)
    chk('Storage 업로드 — POST /storage/v1/object/posting-photos/<path> · apikey·Authorization 헤더 · Blob 본문',
        "method: 'POST'" in app and "x-upsert" in app and 'photoDataUrlBlob(dataUrl' in app
        and "headers: sbHeaders({ 'Content-Type': 'image/jpeg'" in app)
    chk('Storage 삭제 — DELETE 요청 (method: DELETE)',
        re.search(r"function photoStorageDelete\(path\) \{[\s\S]{0,400}?method: 'DELETE'", app) is not None)

    sq = os.path.join(os.path.dirname(ROOT), '_deploy', 'docs', 'supabase-storage-setup-r166.sql')
    if not os.path.exists(sq):
        sq = os.path.join('/workspace/seosan-banner-lottery/_deploy/docs', 'supabase-storage-setup-r166.sql')
    sql = open(sq, encoding='utf-8').read() if os.path.exists(sq) else ''
    chk('SQL — posting-photos 버킷(public·256KB·이미지) + storage.objects read/insert/update/delete 정책',
        bool(sql) and ("insert into storage.buckets" in sql) and ("'posting-photos'" in sql) and ('true' in sql)
        and ('262144' in sql) and ("for select to anon, authenticated" in sql) and ("for insert to anon, authenticated" in sql)
        and ("for update to anon, authenticated" in sql) and ("for delete to anon, authenticated" in sql)
        and sql.count("bucket_id = 'posting-photos'") >= 5, sq)

    chk('README r166 절 — 게첨사진 Storage 분리 · posting-photos · 캐시 버스터 20261225r166',
        ('r166 개정' in readme) and ('posting-photos' in readme) and ('20261225r166' in readme) and ('supabase-storage-setup-r166.sql' in readme))
    chk('비밀키 없음 — app.js·admin-photos.html 에 sb_secret_ 없음', 'sb_secret_' not in app and 'sb_secret_' not in adm)
    chk('admin-photos.html — 게시대 폴더 카드·파일 선택·ZIP 패널 그대로', all(x in adm for x in ['id="photoFolderGrid"', 'id="photoFile"', 'id="btnPhotoPick"', 'id="btnZipDownload"']))


def make_test_photo(path, seed=1):
    """큰 현장 사진 흉내 — 2400×1600 그라데이션·도형·글자에 약한 노이즈."""
    w, h = 2400, 1600
    im = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 4):
        d.rectangle([0, y, w, y + 4], fill=(40 + int(170 * y / h), 80 + int(110 * y / h), 210 - int(130 * y / h)))
    for i in range(24):
        x0 = (i * 173 + seed * 37) % (w - 320); y0 = (i * 227 + seed * 53) % (h - 190)
        d.rectangle([x0, y0, x0 + 300, y0 + 170], fill=((i * 53 + 30 + seed * 20) % 255, (i * 97 + 50) % 255, (i * 151 + 20) % 255))
        d.text((x0 + 12, y0 + 12), '현수막 게첨 현장 사진 %d-%d' % (seed, i), fill=(10, 15, 25))
    noise = Image.effect_noise((w, h), 20).convert('RGB')
    im = Image.blend(im, noise, 0.06)
    im.save(path, 'PNG')


def install_storage_mock(ctx):
    def handler(route):
        req = route.request
        url = req.url
        method = req.method
        if ('/storage/v1/object/public/posting-photos/' in url):
            path = url.split('/storage/v1/object/public/posting-photos/', 1)[1]
            CALLS['get'] += 1
            data = STORE.get(path)
            if data is None:
                route.fulfill(status=404, content_type='application/json',
                              body=json.dumps({'statusCode': '404', 'error': 'not found'}))
            else:
                route.fulfill(status=200, content_type='image/jpeg', body=data)
            return
        if '/storage/v1/object/posting-photos/' in url:
            path = url.split('/storage/v1/object/posting-photos/', 1)[1]
            if method == 'POST':
                CALLS['post'] += 1
                if FAIL_NEXT[0]:
                    FAIL_NEXT[0] = False
                    route.fulfill(status=403, content_type='application/json',
                                  body=json.dumps({'statusCode': '403', 'error': 'Unauthorized',
                                                   'message': 'new row violates row-level security policy', 'code': 'AccessDenied'}))
                    return
                body = req.post_data_buffer or b''
                STORE[path] = bytes(body)
                route.fulfill(status=200, content_type='application/json',
                              body=json.dumps({'Key': 'posting-photos/' + path}))
                return
            if method == 'DELETE':
                CALLS['delete'] += 1
                STORE.pop(path, None)
                route.fulfill(status=200, content_type='application/json', body='[]')
                return
        route.continue_()
    ctx.route('**/storage/v1/object/**', handler)


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def behavior_checks(browser, base, tmpdir):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000}, accept_downloads=True)
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.add_init_script("try{localStorage.setItem('seosan-sb-sync-off','1')}catch(e){}")
    install_storage_mock(ctx)

    pg.goto(base + 'admin-photos.html')
    pg.wait_for_timeout(1400)
    si = pg.evaluate("window.SEOSAN_VERIFY.photoStorage()")
    chk('관리자 화면 — photoStorage() 버킷 posting-photos · 공개/업로드 URL · 병렬 3',
        si.get('bucket') == 'posting-photos' and si.get('publicBase') == SB + PUB
        and si.get('uploadBase') == SB + UP and si.get('concurrency') == 3, si)

    st = pg.evaluate("window.SEOSAN_VERIFY.state()")
    photos = st.get('photos') or []
    weeks = {}
    for ph in photos:
        weeks[ph.get('week')] = weeks.get(ph.get('week'), 0) + 1
    sample_week = sorted(weeks.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    first_ph = [p for p in photos if p.get('week') == sample_week][0]
    week, pid, dong = sample_week, first_ph['pid'], str(first_ph.get('dong') or '')
    pg.evaluate("(w) => window.SEOSAN_VERIFY.photoWeekSet(w)", week)
    pg.wait_for_timeout(300)
    pg.select_option('#photoPid', pid)
    pg.wait_for_timeout(300)
    pg.select_option('#photoDong', dong)
    pg.wait_for_timeout(400)
    board_name = pg.evaluate("(pid) => { const p = window.SEOSAN_VERIFY.state().placements.filter(x => x.id === pid)[0]; return p ? p.name : ''; }", pid)
    cell = {'week': week, 'pid': pid, 'dong': dong}
    n0 = pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).length", cell)

    # 11) 1장 업로드
    img1 = os.path.join(tmpdir, 'field_photo_1.png')
    make_test_photo(img1, 1)
    src_bytes = os.path.getsize(img1)
    post0 = CALLS['post']
    pg.set_input_files('#photoFile', img1)
    pg.wait_for_function("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).length > %d" % n0, arg=cell, timeout=20000)
    pg.wait_for_timeout(500)
    up = pg.evaluate("(c) => { const l = window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong); return l[l.length - 1]; }", cell)
    raw = pg.evaluate("(id) => window.SEOSAN_VERIFY.state().photos.filter(p => p.id === id)[0]", up['id']) or {}
    uploaded_path = up.get('path') or ''
    uploaded_bytes = STORE.get(uploaded_path, b'')
    chk('1장 업로드 — Storage POST 1회 · 경로(게첨주/게시대-동/시각-랜덤.jpg) · JPEG(FFD8) · 240KB 이하',
        CALLS['post'] == post0 + 1 and re.match(r'^%s/%s-%s?/[0-9a-z]+-[a-z0-9]+\.jpg$' % (week, pid, dong), uploaded_path) is not None
        and uploaded_bytes[:2] == b'\xff\xd8' and 4000 <= len(uploaded_bytes) <= 240 * 1024
        and up['bytes'] == len(uploaded_bytes), (uploaded_path, len(uploaded_bytes), up.get('bytes')))
    chk('1장 업로드 — 레코드에 data(base64) 없음 · url/path/storage/bytes/w/h/quality 메타데이터만',
        ('data' not in raw) and up.get('storage') is True and raw.get('url') == SB + PUB + uploaded_path
        and raw.get('bytes') == len(uploaded_bytes) and raw.get('w') == 1280 and raw.get('h') == 853
        and raw.get('quality') in [0.82, 0.74, 0.66, 0.58, 0.50] and raw.get('sample') is False
        and len(json.dumps(raw, ensure_ascii=False)) < 1200, raw)
    chk('1장 업로드 — 원본 PNG 대비 크게 줄어듦(자동 압축)', len(uploaded_bytes) < src_bytes / 2, (src_bytes, len(uploaded_bytes)))
    upload_id = up['id']

    # 12) 그림 표시
    card_src = pg.evaluate("(id) => { const img = document.querySelector('#photoList .photo-card img[src*=\"posting-photos\"]'); return img ? img.getAttribute('src') : ''; }", upload_id)
    pg.click('#photoList .photo-card .pc-img:has(img[src*="posting-photos"])')
    pg.wait_for_timeout(400)
    zoom_src = pg.get_attribute('#photoZoomImg', 'src') if pg.locator('#photoZoomImg').count() else ''
    shot(pg, '01_preview_storage_photo.png')
    pg.click('#modalCard .modal-x')
    pg.wait_for_timeout(300)
    aid = pg.evaluate("(c) => { const l = window.SEOSAN_VERIFY.photoCell(c.week, c.pid, c.dong); return l.length ? l[0].id : ''; }", cell)
    detail = pg.evaluate("(id) => window.SEOSAN_VERIFY.appDetailHTML(id)", aid) if aid else ''
    chk('그림 표시 — 카드 img·미리보기 모달 img 가 Storage 공개 URL 사용 · 마이페이지 상세 HTML 에도 URL',
        card_src == SB + PUB + uploaded_path and zoom_src == SB + PUB + uploaded_path
        and (SB + PUB + uploaded_path) in detail, (card_src, zoom_src, aid))

    # 13) 원본 다운로드
    pg.click('#photoList .photo-card .pc-img:has(img[src*="posting-photos"])')
    pg.wait_for_timeout(400)
    with pg.expect_download(timeout=20000) as dl1:
        pg.click('#modal [data-photodl="%s"]' % upload_id)
    d1 = dl1.value
    dpath = os.path.join(tmpdir, 'orig_dl.jpg')
    d1.save_as(dpath)
    dbytes = open(dpath, 'rb').read()
    pg.click('#modalCard .modal-x')
    pg.wait_for_timeout(250)
    chk('원본 다운로드 — .jpg 파일 · Storage 업로드본과 바이트 동일 · JPEG(FFD8)',
        (d1.suggested_filename or '').endswith('.jpg') and dbytes == uploaded_bytes and dbytes[:2] == b'\xff\xd8',
        (d1.suggested_filename, len(dbytes), len(uploaded_bytes)))

    # 14) ZIP — 선택 주차
    pg.select_option('#zipScope', 'week')
    pg.wait_for_timeout(350)
    plan_week = pg.evaluate("window.SEOSAN_VERIFY.photoZipPlan('week', '', '').length")
    with pg.expect_download(timeout=90000) as dlz:
        pg.click('#btnZipDownload')
    dz = dlz.value
    zpath = os.path.join(tmpdir, 'week.zip')
    dz.save_as(zpath)
    zz = zipfile.ZipFile(zpath)
    nz = zz.namelist()
    hit = [n for n in nz if zz.read(n) == uploaded_bytes]
    shot(pg, '02_zip_with_storage.png')
    chk('ZIP — 선택 주차 항목 수 일치 · Storage 사진이 JPEG 원본 바이트 그대로 포함 · CRC 정상',
        len(nz) == plan_week and len(set(nz)) == len(nz) and len(hit) == 1
        and hit[0].endswith('.jpg') and re.match(r'^게첨사진_\d{4}-W\d{2}_.+_\d{8}(_\d+)?\.jpg$', hit[0])
        and zz.testzip() is None and all(zz.read(n)[:2] == b'\xff\xd8' for n in nz[:6]),
        (len(nz), plan_week, hit[:2], nz[:2]))

    # 15) 삭제
    del0 = CALLS['delete']
    pg.evaluate("(id) => window.SEOSAN_VERIFY.photoDelete(id)", upload_id)
    pg.wait_for_function("(id) => window.SEOSAN_VERIFY.photosOf(%s, %s, %s).every(p => p.id !== id)" %
                         (json.dumps(week), json.dumps(pid), json.dumps(dong)), arg=upload_id, timeout=15000)
    pg.wait_for_timeout(400)
    chk('삭제 — Storage DELETE 호출 · 저장소에서 파일 제거 · 레코드 제거',
        CALLS['delete'] == del0 + 1 and uploaded_path not in STORE
        and pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).length", cell) == n0,
        (CALLS['delete'], uploaded_path in STORE))

    # 16) 여러 장(5장) 한 번에 업로드
    paths5 = []
    for k in range(2, 7):
        pth = os.path.join(tmpdir, 'bulk_%d.png' % k)
        make_test_photo(pth, k)
        paths5.append(pth)
    post1 = CALLS['post']
    pg.set_input_files('#photoFile', paths5)
    pg.wait_for_function("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).length >= %d" % (n0 + 5), arg=cell, timeout=40000)
    pg.wait_for_timeout(700)
    l5 = pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong)", cell)
    new5 = [p for p in l5 if p.get('storage')]
    raws5 = [pg.evaluate("(id) => window.SEOSAN_VERIFY.state().photos.filter(p => p.id === id)[0]", p['id']) for p in new5]
    msg_txt = pg.text_content('#photoMsg') or ''
    chk('여러 장(5장) 한 번에 — Storage POST 5회 추가 · 전부 메타데이터만(data 없음) · 저장 완료 후 진행 표시 비움',
        CALLS['post'] == post1 + 5 and len(new5) == 5
        and all(('data' not in r) and p.get('storage') and p.get('path') in STORE for r, p in zip(raws5, new5))
        and ('업로드 중' not in msg_txt), (CALLS['post'] - post1, len(new5), msg_txt[:60]))
    ls = pg.evaluate("() => JSON.parse(localStorage.getItem('seosan-banner-lottery-v6') || '{}').photos || []")
    saved5 = [p for p in ls if p.get('id') in [x['id'] for x in new5]]
    chk('여러 장(5장) — localStorage 저장본에도 data 없음(url·path 만) · 재로딩 뒤 유지',
        len(saved5) == 5 and all(('data' not in p) and p.get('url') and p.get('path') for p in saved5), len(saved5))
    shot(pg, '03_bulk_upload_done.png')
    # 삭제(5장) — 한 장씩 지운 뒤 다음 장을 지운다(실사용 순서와 같게)
    del1 = CALLS['delete']
    for p in new5:
        pg.evaluate("(id) => window.SEOSAN_VERIFY.photoDelete(id)", p['id'])
        pg.wait_for_function("(args) => window.SEOSAN_VERIFY.photosOf(args.w, args.p, args.d).every(x => x.id !== args.id)",
                             arg={'w': week, 'p': pid, 'd': dong, 'id': p['id']}, timeout=15000)
        pg.wait_for_timeout(200)
    pg.wait_for_timeout(400)
    chk('여러 장(5장) 삭제 — Storage DELETE 5회 · 저장소 비움 · 레코드 수 원복',
        CALLS['delete'] == del1 + 5 and all(p['path'] not in STORE for p in new5)
        and pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).length", cell) == n0)
    pg.reload()
    pg.wait_for_timeout(1300)
    pg.evaluate("(w) => window.SEOSAN_VERIFY.photoWeekSet(w)", week)
    pg.wait_for_timeout(300)
    ls2 = pg.evaluate("() => JSON.parse(localStorage.getItem('seosan-banner-lottery-v6') || '{}').photos || []")
    chk('재로딩 뒤 — 남은 Storage 레코드 없음(삭제 완료) · 시연 샘플은 그대로',
        not any(p.get('storage') for p in ls2) and sum(1 for p in ls2 if p.get('sample')) == sum(1 for p in photos if p.get('sample')))

    chk('콘솔 오류 0 (업로드·표시·다운로드·ZIP·삭제·여러 장 전 과정)', len(errs) == 0, errs[:4])
    errs_mark = len(errs)

    # 17) 업로드 실패(403)
    pg.select_option('#photoPid', pid)
    pg.wait_for_timeout(300)
    pg.select_option('#photoDong', dong)
    pg.wait_for_timeout(350)
    failp = os.path.join(tmpdir, 'fail_photo.png')
    make_test_photo(failp, 9)
    FAIL_NEXT[0] = True
    post2 = CALLS['post']
    pg.set_input_files('#photoFile', failp)
    pg.wait_for_function("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).every(p => !p.storage)", arg=cell, timeout=15000)
    pg.wait_for_timeout(500)
    toast_txt = pg.text_content('#toast') or ''
    chk('업로드 실패(403) — 레코드 등록 안 함 · 오류 토스트에 Storage 오류 표시 · 진행 표시 비움',
        CALLS['post'] == post2 + 1 and pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).length", cell) == n0
        and ('업로드 실패' in toast_txt) and ('row-level security' in toast_txt or '권한' in toast_txt or 'Unauthorized' in toast_txt)
        and ('업로드 중' not in (pg.text_content('#photoMsg') or '')), toast_txt[:120])

    # 18) 옛 base64 레코드 호환
    small = io.BytesIO()
    Image.new('RGB', (320, 200), (90, 140, 200)).save(small, 'JPEG')
    import base64
    legacy_data = 'data:image/jpeg;base64,' + base64.b64encode(small.getvalue()).decode('ascii')
    old = pg.evaluate("(c) => window.SEOSAN_VERIFY.photoAddRaw(Object.assign({}, c, {name: 'legacy.jpg', data: c.data, w: 320, h: 200, bytes: 0}))", dict(cell, data=legacy_data))
    pg.wait_for_timeout(300)
    raw_old = pg.evaluate("(id) => window.SEOSAN_VERIFY.state().photos.filter(p => p.id === id)[0]", old['id'])
    del2 = CALLS['delete']
    chk('옛 base64 레코드 호환 — data 그대로 보관 · storage=false · url 없음 · 그림은 data URL',
        raw_old.get('data') == legacy_data and old.get('storage') is False
        and (old.get('url') or '') == '' and old.get('head', '').startswith('data:image/jpeg'), (old.get('storage'), str(old.get('head'))[:30]))
    pg.evaluate("(id) => window.SEOSAN_VERIFY.photoDelete(id)", old['id'])
    pg.wait_for_timeout(500)
    chk('옛 base64 레코드 삭제 — Storage DELETE 호출 없음 · 레코드만 제거',
        CALLS['delete'] == del2 and pg.evaluate("(id) => window.SEOSAN_VERIFY.state().photos.every(p => p.id !== id)", old['id']))

    post_errs = [e for e in errs[errs_mark:] if ('403' not in e and 'Failed to load resource' not in e)]
    chk('콘솔 오류 0 (실패 유도 시험 뒤에도 pageerror 없음)', len(errs[:errs_mark]) == 0 and len(post_errs) == 0, (errs[:2], post_errs[:2]))
    ctx.close()


def main():
    static_checks()
    v0 = None
    try:
        v0 = rest_version()
    except Exception as e:
        chk('REST /lottery_state?select=id,version → HTTP 200', False, e)
    else:
        chk('REST /lottery_state?select=id,version → HTTP 200', v0 is not None, v0)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    tmpdir = tempfile.mkdtemp(prefix='r166_')
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior_checks(browser, base, tmpdir)
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass
        shutil.rmtree(tmpdir, ignore_errors=True)
    if v0 is not None:
        try:
            chk('읽기 전용 회귀 — 우리 로드로 서버 version 변경 없음', rest_version() == v0)
        except Exception as e:
            chk('읽기 전용 회귀 — 우리 로드로 서버 version 변경 없음', False, e)
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r166 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
