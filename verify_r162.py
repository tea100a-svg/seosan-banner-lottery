# -*- coding: utf-8 -*-
"""r162 검증 — 게첨사진 3개월 회원 노출 · 협회 보관함 · ZIP 일괄 다운로드 (2026-12-22).

    python3 seosan-banner-lottery/multipage/verify_r162.py

[정적]
 1) 캐시 버스터가 전 페이지(33개) 20261222r162 · 구버전(20261218r161) 잔존 0
 2) 업로드 자동 경량화 — 장변 1280px · JPEG 품질 0.82 · 240KB 넘으면 품질 단계 하향(0.82→0.50)
 3) 3개월(90일) 경과 = 보관함 행(삭제 아님) — photoArchived/photoArchiveList · photoPurgeExpired 는 삭제하지 않음
 4) 회원사 노출 3개월 제한 — photosForApp · photosOfCell 기본값이 보관함 사진을 제외
 5) 보관함 전용 안내 — 3개월 경과 사진만 있을 때 '보관기간(3개월) 경과' 안내 · 사무국 번호
 6) admin-photos.html — 최근/보관함 탭 · 보관함 패널(검색·기간) · ZIP 패널
 7) ZIP — 외부 CDN 없이 순수 JS 무압축(store) ZIP 빌더(CRC32 · UTF-8 파일명) · 파일명 규칙
 8) 기존 Supabase 공용 DB 동기화 무손상 · 비밀키 없음 · Storage/테이블 추가 없음
 9) 안내문구 개정 — '자동 삭제' 문구 제거(앱·admin-photos·guide-rules)
10) style.css — 보관함 탭 · ZIP 바 스타일
[동작 — Chromium, 공용 서버 동기화 OFF(localStorage 격리)]
11) 관리자 화면 — 탭 2개 · ZIP 패널 노출 · 보관함 패널 기본 숨김 · 압축 상수
12) 업로드 자동 압축 — 큰 PNG → 장변 1280px JPEG(품질 0.82 이하, 240KB 이하) 저장 · bytes 기록
13) 100일 지난 사진 — 보관함 행(archived=true) · 회원 노출 목록(photosOf)에서 제외 · 새 사진은 노출
14) 보관함 사진은 삭제되지 않고 reload 뒤에도 남는다(photoCount 유지)
15) 보관함 탭 — 패널 전환 · 보관함 개수/용량/비노출 안내 · 검색·기간 필터·조건 초기화
16) ZIP — 보관함(3개월 경과) 다운로드: zipfile 검증 · 한글 파일명 · JPG(FFD8) · CRC —
17) ZIP — 선택 주차 다운로드: plan 개수와 항목 수 일치 · 파일명 규칙 · 전 항목 JPG · CRC —
18) ZIP — 기간별(등록일 오늘) 다운로드: 오늘 올린 사진 포함 · plan 개수 일치 · JPG
19) 접수번호(회원) 노출 — photosFor 에서 3개월 경과 사진 제외 · 보관함 사진만 남으면 안내문 표시
20) 사진 권한 없는 직책 — 보관함·ZIP 포함 관리자 영역 잠금
21) 콘솔 오류 0
22) 실서버 공용 DB 읽기 전용 회귀 — version 변경 없음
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

VER = '20261222r162'
OLD = '20261218r161'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
STORE = 'seosan-banner-lottery-v6'
TEL = '041-665-1216'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r162')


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
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    adm = open(os.path.join(ROOT, 'admin-photos.html'), encoding='utf-8').read()
    guide = open(os.path.join(ROOT, 'guide-rules.html'), encoding='utf-8').read()

    chk('업로드 경량화 상수 — 장변 1280px · JPEG 0.82 · 240KB · 단계 하향',
        ('var PHOTO_MAX_SIDE = 1280, PHOTO_QUALITY = 0.82, PHOTO_MAX_BYTES = 240 * 1024;' in app)
        and ('var PHOTO_QUALITY_STEPS = [0.82, 0.74, 0.66, 0.58, 0.50];' in app))
    m = re.search(r'function readAndScalePhoto\(file, cb\) \{([\s\S]{0,2200}?)\n  \}', app)
    rs = m.group(1) if m else ''
    chk('Canvas 리사이징·JPEG 압축 — 장변 1280 제한 · 품질 단계 반복 · 240KB 넘으면 장변 80% 추가 축소 · bytes/qUsed 반환',
        ('Math.min(1, PHOTO_MAX_SIDE / Math.max(w, h))' in rs) and ("c.toDataURL('image/jpeg', qUsed)" in rs)
        and ('PHOTO_QUALITY_STEPS.length' in rs) and ('bytes <= PHOTO_MAX_BYTES' in rs)
        and ('pass < 4' in rs) and ('cw * 0.8' in rs) and ('cb(url, cw, ch, bytes, qUsed);' in rs), rs[:300])

    m = re.search(r'function photoArchived\(ph\) \{[^\n]*\}', app)
    chk('3개월(90일) 경과 = 보관함 행 — photoArchived(photoDaysLeft <= 0)',
        bool(m) and 'photoDaysLeft(ph)' in m.group(0) and '<= 0' in m.group(0), m.group(0) if m else '')
    m = re.search(r'function photoArchiveList\(\) \{([\s\S]{0,500}?)\n  \}', app)
    chk('보관함 목록 — 90일 경과 사진을 최신 등록순으로 (삭제 없음)',
        bool(m) and 'photoStore().filter(photoArchived)' in m.group(1))
    m = re.search(r'function photoPurgeExpired\(\) \{([^\n]*)\}', app)
    chk('옛 자동삭제 함수 — 삭제하지 않고 보관함 목록만 반환 (splice 없는 순수 조회)',
        bool(m) and 'photoArchiveList()' in m.group(1) and 'splice' not in (m.group(1) or '')
        and bool(re.search(r'function photoPurgeExpired\(\) \{ return photoArchiveList\(\); \}', app)),
        m.group(0) if m else '')

    m = re.search(r'function photosForApp\(a, opts\) \{([\s\S]{0,700}?)\n  \}', app)
    chk('회원사 노출 제한 — photosForApp 기본값이 보관함(90일 경과) 사진을 제외',
        bool(m) and 'if (!withArchive && photoArchived(ph)) return;' in m.group(1), m.group(1)[:200] if m else '')
    m = re.search(r'function photosOfCell\(week, pid, letter, opts\) \{([\s\S]{0,700}?)\n  \}', app)
    chk('관리자 최근 목록 — photosOfCell 기본값이 보관함 사진을 제외(includeArchived 옵션)',
        bool(m) and 'if (!withArchive && photoArchived(ph)) return false;' in m.group(1), m.group(1)[:200] if m else '')

    chk('회원 화면 — 3개월 경과 사진만 있을 때 별도 안내(등록 대기중 오인 방지) + 사무국 번호',
        ('게첨사진 보관기간(3개월) 경과' in app) and ('회원사 화면에는 표시되지 않습니다' in app) and (TEL in app)
        and ('photosForApp(a, { includeArchived: true })' in app))

    chk('admin-photos.html — 최근/보관함 탭 · 보관함 패널(검색·기간) · ZIP 패널',
        all(x in adm for x in ['id="photoModeTabs"', 'data-photomode="active"', 'data-photomode="archive"',
                               'id="photoAdminWrap"', 'id="photoZipPanel"', 'id="zipScope"', 'id="zipFrom"',
                               'id="zipTo"', 'id="btnZipDownload"', 'id="photoArchivePanel"', 'id="arcList"',
                               'id="arcQuery"', 'id="arcFrom"', 'id="arcTo"', 'id="arcInfo"', 'id="btnArcClear"']))
    chk('admin-photos.html — 보관함 안내문구(회원 비노출 · 삭제 없이 보관 · 3개월 90일)',
        ('회원사 화면에는 최근 3개월(90일) 이내 사진만 표시' in adm) and ('삭제하지 않고 이 보관함에 계속 보관' in adm)
        and ('3개월이 지난 사진은' in adm))

    chk('ZIP 빌더 — 순수 JS 무압축(store) · CRC32 · UTF-8 파일명 · EOCD',
        all(x in app for x in ['function zipStoreBlob(entries)', '0xEDB88320', '0x04034b50', '0x02014b50',
                               '0x06054b50', '0x0800', 'function zipCrc32(u8)', 'function zipDosDateTime(d)']))
    chk('ZIP 미리보기/다운로드 — CDN(JSZip) 없이 브라우저에서 직접 생성',
        ('jszip' not in app.lower()) and ('jszip' not in adm.lower())
        and ('function runPhotoZipDownload()' in app) and ('downloadBlobFile(blob, zname)' in app))
    chk('ZIP 파일명 규칙 — 게첨사진_{주차}_{게시대명}_{동}_{날짜}.jpg · ZIP 이름',
        ("var base = '게첨사진_' + wkTag + '_' + nm + (dong ? '_' + dong : '') + '_' + date;" in app)
        and ("return '게첨사진_' + photoIsoWeekTag" in app) and ("return '게첨사진_보관함_' + today + '.zip'" in app))
    chk('ZIP 범위 — 주차·기간(등록일)·최근 3개월·보관함·전체',
        all(x in adm for x in ['value="week"', 'value="range"', 'value="recent"', 'value="archive"', 'value="all"'])
        and ('function photoZipPlan(scope, from, to)' in app))

    chk('안내문구 개정 — 자동 삭제 문구 제거(앱·admin-photos·guide-rules)',
        ('자동 삭제' not in app) and ('자동 삭제' not in adm) and ('자동 삭제' not in guide)
        and ('회원사 화면(마이페이지·게첨 확인서)에 표시' in guide) and ('협회직원 전용 보관함' in guide))
    chk('style.css — 보관함 탭 · ZIP 바 · 보관함 카드 스타일',
        ('.photo-mode-tab' in css) and ('.zip-bar' in css) and ('.photo-card.archived' in css))

    chk('r158 Supabase 공용 DB 연동 코드 무손상', ('SB_STATE_EP' in app) and ('sbQueueSave' in app)
        and ('function sbApplyRemote(row)' in app) and ('lottery_state' in app) and ('sb_publishable_' in app))
    chk('비밀키(sb_secret_/service_role) · Storage 새 버킷/새 테이블 없음',
        ('sb_secret_' not in app) and ('service_role' not in app) and ('/storage/v1' not in app)
        and ('create table' not in app.lower()))
    chk('db.photos 스키마 호환 — 기존 photos 배열에 bytes·quality 선택 필드만 추가',
        ('photoStore().push(ph)' in app) and ('bytes: o.bytes || photoDataUrlByteLength(o.data || \'\')' in app)
        and ('quality: Number(o.quality) || 0' in app))


# ───────────────────────────── 동작 검사 ─────────────────────────────
def close_modals(pg, tries=4):
    for _ in range(tries):
        if pg.locator('#modal.open').count() == 0:
            return
        try:
            pg.click('#modal.open .modal-x', timeout=2500)
        except Exception:
            return
        pg.wait_for_timeout(180)


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def make_test_photo(path):
    """큰 현장 사진 흉내 — 2400×1600 그라데이션·도형·글자에 약한 노이즈."""
    w, h = 2400, 1600
    im = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 4):
        d.rectangle([0, y, w, y + 4], fill=(40 + int(170 * y / h), 80 + int(110 * y / h), 210 - int(130 * y / h)))
    for i in range(24):
        x0 = (i * 173) % (w - 320); y0 = (i * 227) % (h - 190)
        d.rectangle([x0, y0, x0 + 300, y0 + 170], fill=((i * 53 + 30) % 255, (i * 97 + 50) % 255, (i * 151 + 20) % 255))
        d.text((x0 + 12, y0 + 12), '현수막 게첨 현장 사진 %d' % i, fill=(10, 15, 25))
    # 약한 노이즈(사진 질감) — 품질 0.82에서도 240KB 안쪽이 되도록 연하게 섞는다
    noise = Image.effect_noise((w, h), 20).convert('RGB')
    im = Image.blend(im, noise, 0.06)
    im.save(path, 'PNG')


def behavior_checks(browser, base, tmpdir):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000}, accept_downloads=True)
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.add_init_script("try{localStorage.setItem('seosan-sb-sync-off','1')}catch(e){}")

    # 11) 관리자 화면 기본 상태
    pg.goto(base + 'admin-photos.html')
    pg.wait_for_timeout(1400)
    q = pg.evaluate("window.SEOSAN_VERIFY.photoQuality()")
    chk('관리자 화면 — 탭 2개 · ZIP 패널 노출 · 보관함 패널 기본 숨김',
        pg.locator('#photoModeTabs [data-photomode]').count() == 2 and pg.locator('#photoZipPanel').is_visible()
        and pg.locator('#photoPanel').is_visible() and not pg.locator('#photoArchivePanel').is_visible())
    chk('압축 상수 — maxSide 1280 · quality 0.82 · maxBytes 240KB · steps 5단계',
        q.get('maxSide') == 1280 and q.get('quality') == 0.82 and q.get('maxBytes') == 240 * 1024
        and q.get('steps') == [0.82, 0.74, 0.66, 0.58, 0.50], q)
    chk('보관기간 상수 — 3개월(90일)', pg.evaluate("window.SEOSAN_VERIFY.photoRetainDays()") == 90)

    # 주차·게시대·동 — 사진이 있는 첫 칸을 고른다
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
    n0 = pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).length", {'week': week, 'pid': pid, 'dong': dong})

    # 12) 업로드 자동 압축
    img_path = os.path.join(tmpdir, 'big_field_photo.png')
    make_test_photo(img_path)
    src_bytes = os.path.getsize(img_path)
    pg.set_input_files('#photoFile', img_path)
    pg.wait_for_function("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong).length > %d" % n0,
                         arg={'week': week, 'pid': pid, 'dong': dong}, timeout=15000)
    pg.wait_for_timeout(400)
    up = pg.evaluate("(c) => { const l = window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong); return l[l.length - 1]; }",
                     {'week': week, 'pid': pid, 'dong': dong})
    chk('업로드 자동 압축 — 큰 PNG(%dKB) → 장변 1280px JPEG 저장' % round(src_bytes / 1024),
        up['head'].startswith('data:image/jpeg') and up['w'] == 1280 and up['h'] == 853 and up['sample'] is False,
        (up['head'][:30], up['w'], up['h'], up['bytes']))
    chk('업로드 압축 — 240KB 이하 · 품질 0.82 단계 이내 · bytes/quality 기록',
        up['bytes'] <= 240 * 1024 and up['bytes'] >= 4000 and up['quality'] in [0.82, 0.74, 0.66, 0.58, 0.50]
        and (up['quality'] == 0.82 or up['bytes'] <= 240 * 1024),
        (up['bytes'], up['quality']))
    chk('업로드 압축 — 원본 PNG 대비 크게 줄어듦', up['bytes'] < src_bytes / 2, (src_bytes, up['bytes']))
    upload_id = up['id']

    # 13) 100일 지난 사진(보관함 행) + 오늘 사진
    today = datetime.date.today()
    old_at = (today - datetime.timedelta(days=100)).isoformat() + ' 09:00'
    fresh_at = today.isoformat() + ' 09:30'
    cell = {'week': week, 'pid': pid, 'dong': dong}
    old = pg.evaluate("(c) => window.SEOSAN_VERIFY.photoAddRaw(Object.assign({}, c, {at: c.old_at, name: 'old_100.svg', svg: {place: '의료원', dong: 'A동', text: '옛 게첨사진', at: c.old_at, seed: 7}}))",
                      dict(cell, old_at=old_at))
    fresh = pg.evaluate("(c) => window.SEOSAN_VERIFY.photoAddRaw(Object.assign({}, c, {at: c.fresh_at, name: 'fresh_today.svg', svg: {place: '의료원', dong: 'A동', text: '오늘 게첨사진', at: c.fresh_at, seed: 8}}))",
                        dict(cell, fresh_at=fresh_at))
    expected_old_exp = (today - datetime.timedelta(days=100) + datetime.timedelta(days=90)).isoformat()
    chk('100일 지난 사진 — 보관함 행(archived=true · daysLeft<0 · 등록일+90일 만료)',
        old['archived'] is True and old['daysLeft'] < 0 and old['expiresAt'] == expected_old_exp, old)
    chk('오늘 등록 사진 — 회원 노출 가능(archived=false · daysLeft=90)',
        fresh['archived'] is False and fresh['daysLeft'] == 90, fresh)
    active_ids = [p['id'] for p in pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOf(c.week, c.pid, c.dong)", cell)]
    all_ids = [p['id'] for p in pg.evaluate("(c) => window.SEOSAN_VERIFY.photosOfAll(c.week, c.pid, c.dong)", cell)]
    chk('회원 노출 목록(photosOf) — 100일 지난 사진 제외 · 업로드/오늘 사진 포함',
        (old['id'] not in active_ids) and (fresh['id'] in active_ids) and (upload_id in active_ids)
        and (old['id'] in all_ids), (len(active_ids), len(all_ids)))
    n_before = pg.evaluate("window.SEOSAN_VERIFY.photoCount()")
    purged = pg.evaluate("window.SEOSAN_VERIFY.photoPurge()")
    chk('자동 삭제 없음 — photoPurge 는 보관함 목록만 반환하고 사진 수 그대로',
        any(x['id'] == old['id'] for x in purged) and pg.evaluate("window.SEOSAN_VERIFY.photoCount()") == n_before,
        (len(purged), n_before))
    chk('보관함 카운트 — 100일 지난 사진 1장 포함',
        pg.evaluate("window.SEOSAN_VERIFY.photoArchiveCount()") >= 1
        and pg.evaluate("(id) => window.SEOSAN_VERIFY.photoArchiveList().some(p => p.id === id)", old['id']))

    # 14) reload 뒤에도 보관함 사진 유지 (초기화 시 삭제 없음)
    pg.reload()
    pg.wait_for_timeout(1400)
    chk('reload 뒤에도 보관함 사진 유지 — 초기화 시 삭제하지 않음',
        pg.evaluate("(id) => window.SEOSAN_VERIFY.photoArchiveList().some(p => p.id === id)", old['id'])
        and pg.evaluate("window.SEOSAN_VERIFY.photoCount()") == n_before,
        pg.evaluate("window.SEOSAN_VERIFY.photoCount()"))
    pg.evaluate("(w) => window.SEOSAN_VERIFY.photoWeekSet(w)", week)
    pg.wait_for_timeout(300)

    # 15) 보관함 탭 UI
    pg.click('[data-photomode="archive"]')
    pg.wait_for_timeout(500)
    arch_vis = pg.locator('#photoArchivePanel').is_visible()
    act_hid = not pg.locator('#photoPanel').is_visible()
    arc_info = pg.text_content('#arcInfo') or ''
    arc_cards = pg.locator('#arcList .photo-card').count()
    arc_badge = pg.locator('#arcList .photo-card .badge').first.inner_text() if arc_cards else ''
    shot(pg, '01_archive_tab.png')
    chk('보관함 탭 — 패널 전환 · 보관함 개수/용량/회원 비노출 안내',
        arch_vis and act_hid and ('보관함 사진' in arc_info) and ('회원사 화면 비노출' in arc_info)
        and ('협회직원 전용 보관' in arc_info), arc_info)
    chk('보관함 목록 — 3개월 경과 사진 카드 표시 · 보관함/회원 비노출 배지',
        arc_cards >= 1 and ('보관함' in arc_badge) and ('회원 비노출' in arc_badge)
        and pg.locator('#arcList .photo-card.archived').count() == arc_cards, (arc_cards, arc_badge))

    # 검색·기간 필터
    pg.fill('#arcQuery', board_name[:3] if board_name else '의료원')
    pg.wait_for_timeout(350)
    q_n = pg.locator('#arcList .photo-card').count()
    pg.fill('#arcQuery', '없는게시대이름zz')
    pg.wait_for_timeout(350)
    q_zero = pg.locator('#arcList .photo-card').count()
    pg.fill('#arcQuery', '')
    pg.wait_for_timeout(250)
    old_date = (today - datetime.timedelta(days=100)).isoformat()
    pg.fill('#arcFrom', (today - datetime.timedelta(days=120)).isoformat())
    pg.fill('#arcTo', (today - datetime.timedelta(days=95)).isoformat())
    pg.dispatch_event('#arcFrom', 'change')
    pg.dispatch_event('#arcTo', 'change')
    pg.wait_for_timeout(350)
    f_in = pg.locator('#arcList .photo-card').count()
    pg.fill('#arcFrom', (today - datetime.timedelta(days=10)).isoformat())
    pg.dispatch_event('#arcFrom', 'change')
    pg.wait_for_timeout(350)
    f_out = pg.locator('#arcList .photo-card').count()
    pg.click('#btnArcClear')
    pg.wait_for_timeout(350)
    chk('보관함 검색·기간 필터 — 게시대명 검색 좁힘 · 없는 이름 0건 · 등록일 기간 안/밖 · 조건 초기화',
        q_n >= 1 and q_zero == 0 and f_in >= 1 and f_out == 0 and pg.locator('#arcList .photo-card').count() == arc_cards,
        (q_n, q_zero, f_in, f_out, old_date))

    # 16) ZIP — 보관함(3개월 경과)
    pg.select_option('#zipScope', 'archive')
    pg.wait_for_timeout(350)
    sum_arc = pg.text_content('#zipSummary') or ''
    plan_arc = pg.evaluate("window.SEOSAN_VERIFY.photoZipPlan('archive', '', '').length")
    with pg.expect_download(timeout=30000) as dl_a:
        pg.click('#btnZipDownload')
    d_a = dl_a.value
    zpath_a = os.path.join(tmpdir, 'archive.zip')
    d_a.save_as(zpath_a)
    za = zipfile.ZipFile(zpath_a)
    na = za.namelist()
    bad_a = za.testzip()
    b_a = za.read(na[0]) if na else b''
    shot(pg, '02_zip_archive_summary.png')
    chk('ZIP 보관함 — plan 개수와 항목 수 일치 · ZIP 파일명 규칙',
        len(na) == plan_arc and plan_arc >= 1 and re.match(r'^게첨사진_보관함_\d{8}\.zip$', d_a.suggested_filename or ''),
        (len(na), plan_arc, d_a.suggested_filename))
    chk('ZIP 보관함 — 한글 파일명 규칙(게첨사진_주차_게시대_동_날짜.jpg) · JPG(FFD8) · CRC 정상',
        len(na) >= 1 and all(re.match(r'^게첨사진_\d{4}-W\d{2}_.+_\d{8}(_\d+)?\.jpg$', n) for n in na)
        and all(za.read(n)[:2] == b'\xff\xd8' for n in na)
        and (board_name[:2] in ' '.join(na)) and (bad_a is None), (na[:2], b_a[:4], bad_a))

    # 17) ZIP — 선택 주차
    pg.click('[data-photomode="active"]')
    pg.wait_for_timeout(450)
    pg.select_option('#zipScope', 'week')
    pg.wait_for_timeout(350)
    plan_week = pg.evaluate("window.SEOSAN_VERIFY.photoZipPlan('week', '', '').length")
    sum_week = pg.text_content('#zipSummary') or ''
    with pg.expect_download(timeout=90000) as dl_w:
        pg.click('#btnZipDownload')
    d_w = dl_w.value
    zpath_w = os.path.join(tmpdir, 'week.zip')
    d_w.save_as(zpath_w)
    zw = zipfile.ZipFile(zpath_w)
    nw = zw.namelist()
    chk('ZIP 선택 주차 — 주차별 ZIP · plan(사진 %d장)와 항목 수 일치 · 이름 중복 없음' % plan_week,
        len(nw) == plan_week and len(set(nw)) == len(nw) and plan_week >= 10
        and re.match(r'^게첨사진_\d{4}-W\d{2}_\d{8}\.zip$', d_w.suggested_filename or '')
        and ('사진 %d장' % plan_week) in sum_week, (len(nw), plan_week, d_w.suggested_filename, sum_week))
    chk('ZIP 선택 주차 — 전 항목 JPG(FFD8) · 파일명 규칙 · CRC 정상',
        all(zw.read(n)[:2] == b'\xff\xd8' for n in nw)
        and all(re.match(r'^게첨사진_\d{4}-W\d{2}_.+_\d{8}(_\d+)?\.jpg$', n) for n in nw)
        and zw.testzip() is None and (board_name[:2] in ' '.join(nw)), nw[:2])

    # 18) ZIP — 기간별(등록일 오늘)
    pg.select_option('#zipScope', 'range')
    pg.wait_for_timeout(350)
    range_vis = pg.locator('#zipRangeBox').is_visible()
    pg.fill('#zipFrom', today.isoformat())
    pg.fill('#zipTo', today.isoformat())
    pg.dispatch_event('#zipFrom', 'change')
    pg.dispatch_event('#zipTo', 'change')
    pg.wait_for_timeout(400)
    plan_range = pg.evaluate("(d) => window.SEOSAN_VERIFY.photoZipPlan('range', d, d).length", today.isoformat())
    sum_range = pg.text_content('#zipSummary') or ''
    with pg.expect_download(timeout=30000) as dl_r:
        pg.click('#btnZipDownload')
    d_r = dl_r.value
    zpath_r = os.path.join(tmpdir, 'range.zip')
    d_r.save_as(zpath_r)
    zr = zipfile.ZipFile(zpath_r)
    nr = zr.namelist()
    chk('ZIP 기간별 — 등록일 시작/끝 입력 노출 · 오늘 등록 사진 포함 plan 개수 일치',
        range_vis and len(nr) == plan_range and plan_range >= 2 and any(today.strftime('%Y%m%d') in n for n in nr)
        and re.match(r'^게첨사진_기간_\d{8}-\d{8}\.zip$', d_r.suggested_filename or ''),
        (len(nr), plan_range, d_r.suggested_filename, nr[:2]))
    chk('ZIP 기간별 — 전 항목 JPG(FFD8) · CRC 정상',
        len(nr) >= 1 and all(zr.read(n)[:2] == b'\xff\xd8' for n in nr) and zr.testzip() is None, nr[:2])
    pg.select_option('#zipScope', 'week')
    pg.wait_for_timeout(250)

    # 19) 회원 접수번호 노출 — photosFor 제외 · 보관함 사진만 남았을 때 안내
    aid = pg.evaluate("(c) => { const l = window.SEOSAN_VERIFY.photoCell(c.week, c.pid, c.dong); return l.length ? l[0].id : ''; }",
                      {'week': week, 'pid': pid, 'dong': dong})
    for_a = pg.evaluate("(id) => window.SEOSAN_VERIFY.photosFor(id)", aid) if aid else []
    for_all = pg.evaluate("(id) => window.SEOSAN_VERIFY.photosForAll(id)", aid) if aid else []
    chk('회원 접수번호 photosFor — 100일 지난 사진 제외 · photosForAll 에는 포함',
        bool(aid) and (old['id'] not in [p['id'] for p in for_a]) and (old['id'] in [p['id'] for p in for_all])
        and (upload_id in [p['id'] for p in for_a]), (aid, len(for_a), len(for_all)))
    # 그 접수번호의 최근(노출) 사진을 모두 지워 보관함 사진만 남긴다
    act_ids = pg.evaluate("(id) => window.SEOSAN_VERIFY.photosFor(id).map(p => p.id)", aid) if aid else []
    for x in act_ids:
        pg.evaluate("(id) => window.SEOSAN_VERIFY.photoDelete(id)", x)
    pg.wait_for_timeout(300)
    detail = pg.evaluate("(id) => window.SEOSAN_VERIFY.appDetailHTML(id)", aid) if aid else ''
    chk('회원 상세 — 보관함 사진만 남으면 3개월 경과 안내(등록 대기중 오인 방지) · 사무국 번호',
        ('게첨사진 보관기간(3개월) 경과' in detail) and ('등록 대기중' not in detail) and (TEL in detail)
        and pg.evaluate("(id) => window.SEOSAN_VERIFY.photosFor(id).length", aid) == 0, aid)

    # 20) 사진 권한 없는 직책 — 보관함·ZIP 포함 관리자 영역 잠금
    pg.evaluate("() => { window.SEOSAN_VERIFY.setPerm('event', 'photos', false); window.SEOSAN_VERIFY.setRole('event'); window.SEOSAN_VERIFY.photoModeSet('archive'); }")
    pg.wait_for_timeout(450)
    chk('사진 권한 없는 직책 — 보관함·ZIP 포함 관리자 영역 잠금 · 잠금 안내 표시',
        not pg.locator('#photoAdminWrap').is_visible() and pg.locator('#photoLocked').is_visible()
        and not pg.locator('#photoArchivePanel').is_visible()
        and not pg.locator('#photoZipPanel').is_visible(), pg.text_content('#photoLocked'))
    pg.evaluate("() => { window.SEOSAN_VERIFY.setRole('super'); window.SEOSAN_VERIFY.setPerm('event', 'photos', true); }")
    pg.wait_for_timeout(300)

    chk('콘솔 오류 0 (admin-photos 전 과정)', len(errs) == 0, errs[:4])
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
    tmpdir = tempfile.mkdtemp(prefix='r162_')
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
    print('\n=== r162 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
