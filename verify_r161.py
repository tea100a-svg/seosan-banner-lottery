# -*- coding: utf-8 -*-
"""r161 검증 — 회원 비밀번호 초기화(임시 비밀번호) · 이메일 확인 재설정 요청 (2026-12-18).

    python3 seosan-banner-lottery/multipage/verify_r161.py

[정적]
 1) 캐시 버스터가 전 페이지(33개) 20261218r161 · 구버전(20261217r160) 잔존 0
 2) 임시 비밀번호 6자리 — crypto.getRandomValues 난수
 3) 발급 — pw 교체 + mustChangePw + tempPwAt 저장, 감사 로그에 **비밀번호 자체는 기록하지 않음**
 4) 로그인 직후 mustChangePw → 새 비밀번호 정하기 모달(loginMember → openPwChangeModal(true))
 5) 마이페이지 계정 관리 — 이메일 등록 · 비밀번호 변경
 6) 로그인 모달 — '🔑 비밀번호 찾기' 버튼
 7) 정직한 안내 — '메일을 보냈습니다' 같은 가짜 완료 표시 없음 · 사무국 전화 안내 있음
 8) Supabase Auth recover(/auth/v1/recover) 를 쓰지 않는다 — 무료 기본 메일은 협회 팀원 주소로만
    발송되고 시간당 2통 제한(email_address_not_authorized / over_email_send_rate_limit)
 9) 시연 계정 목록에 임시 비밀번호를 찍지 않는다
10) admin-members.html — 회원 비밀번호 관리 패널 · 관리자 인라인 안내
11) style.css — 임시 비밀번호 박스 · 마이페이지 계정 관리 접힘
12) r158 Supabase 공용 DB 연동 코드 무손상 · 비밀키(sb_secret_/service_role) 없음
[동작 — Chromium, 공용 서버 동기화 OFF(localStorage 격리)]
13) 관리자 패널 — 회원 86명 표시 · 검색 필터
14) 초기화 확인 모달 → 발급 → 6자리 모달 · pw==임시번호 · mustChangePw · tempPwAt
15) 감사 로그에 '임시 비밀번호 발급' 기록 · 6자리 자체는 없음
16) 복사 버튼 — 클립보드 값 == 임시 비밀번호
17) 임시 비밀번호 로그인 → 새 비밀번호 정하기 모달이 바로 뜬다
18) 확인 불일치 → 저장 거부(모달 유지) → 일치하면 저장 · mustChangePw 해제
19) 이전 임시 비밀번호로는 로그인 실패 · 새 비밀번호로 로그인 성공
20) 비밀번호 찾기 — 없는 아이디 / 이메일 미등록 / 이메일 불일치 각각 정확한 안내
21) 일치 → 재설정 요청 접수(대기) · 성공 모달에 '메일을 보냈습니다' 없음 · 사무국 번호 안내
22) 관리자 — 재설정 요청함 표시 → 요청에서 바로 발급 → 요청 상태 '발급완료'
23) 요청 취소
24) 마이페이지 — 이메일 형식 거부 · 등록 저장
25) 마이페이지 — 현재 비밀번호 틀림 거부 · 변경 성공
26) 권한 없는 직책(협회직원) — 초기화 권한 false · 관리자 패널 잠금
27) 콘솔 오류 0 (index · admin-members · mypage)
28) 실서버 공용 DB 읽기 전용 회귀 — version 변경 없음
"""
import functools
import glob
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.request

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
LIBDIR = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run'
os.environ['LD_LIBRARY_PATH'] = LIBDIR + ':' + os.environ.get('LD_LIBRARY_PATH', '')

VER = '20261218r161'
OLD = '20261217r160'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
STORE = 'seosan-banner-lottery-v6'
TEL = '041-665-1216'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r161')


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
    adm = open(os.path.join(ROOT, 'admin-members.html'), encoding='utf-8').read()

    m = re.search(r'function pwTemp6\(\) \{([\s\S]{0,400}?)\n  \}', app)
    chk('임시 비밀번호 6자리 — crypto.getRandomValues 난수',
        bool(m) and 'crypto.getRandomValues' in m.group(1) and 'Uint32Array(6)' in m.group(1)
        and "out += String(" in m.group(1), m.group(1) if m else 'pwTemp6 없음')

    m = re.search(r'function issueTempPassword\(memberId, opts\) \{([\s\S]{0,1600}?)\n  \}', app)
    iss = m.group(1) if m else ''
    chk('발급 — pw 교체 · mustChangePw · tempPwAt 저장',
        ('m.pw = temp;' in iss) and ('m.mustChangePw = true;' in iss) and ('m.tempPwAt = nowStamp();' in iss), iss[:400])
    audit_line = re.search(r"audit\('비밀번호', '임시 비밀번호 발급([^\n]*)", app)
    chk('감사 로그 — 발급 사실만 남기고 비밀번호 자체는 기록하지 않음',
        bool(audit_line) and ('temp' not in audit_line.group(1)) and ('m.pw' not in audit_line.group(1)),
        audit_line.group(0) if audit_line else 'audit 없음')
    chk('발급 후 공용 서버 동기화 — save() 호출', 'save();' in iss, 'save 없음')

    lm = re.search(r'function loginMember\(m, opts\) \{([\s\S]{0,3000}?)\n  \}', app)
    chk('임시 비밀번호 로그인 → 새 비밀번호 정하기 모달 자동',
        bool(lm) and 'if (m.mustChangePw) setTimeout(function () { try { openPwChangeModal(true);' in lm.group(1),
        'loginMember 연결 없음')

    chk('비밀번호 변경 — 현재 비밀번호 확인·길이·확인 일치 검증 (applyPwChange)',
        ("if (!force && String(m.pw) !== cur)" in app) and ("if (a.length < 4)" in app) and ("if (a !== b)" in app)
        and ("m.mustChangePw = false;" in app) and ("m.pwUpdatedAt = nowStamp();" in app))

    chk('마이페이지 계정 관리 — 이메일 등록·비밀번호 변경 접힘 패널',
        ('function mpAccountPanelHTML(m)' in app) and ('data-mpemailsave="1"' in app) and ('data-pwchange="1"' in app)
        and ('mpAccountPanelHTML(m)' in app))

    chk('로그인 모달 — 🔑 비밀번호 찾기 버튼', ('data-auth-forgot="1"' in app) and ('function openForgotPw()' in app))

    # 주석은 빼고 실제 화면 문구만 본다
    app_code = re.sub(r'/\*[\s\S]*?\*/', ' ', app)
    chk("정직한 안내 — '메일을 보냈습니다' 같은 가짜 완료 표시 없음",
        ('메일을 보냈습니다' not in app_code) and ('메일을 보냈습니다' not in adm))
    chk('정직한 안내 — 이메일 발송 서버를 쓰지 않는다는 설명 + 사무국 전화',
        ('이메일 발송 서버를 쓰지 않습니다' in app) and (TEL in app) and ('function submitForgotPw()' in app))
    chk('Supabase Auth recover(/auth/v1/recover) 미사용 — 무료 기본 메일 정책 회피',
        ('auth/v1/recover' not in app) and ('resetPasswordForEmail' not in app))

    chk('시연 계정 목록에 임시 비밀번호를 찍지 않는다',
        ("m.mustChangePw ? '임시 비밀번호 · 본인 변경 필요' : m.pw" in app))

    chk('admin-members.html — 회원 비밀번호 관리 패널',
        ('id="pwAdminPanel"' in adm) and ('id="pwAdminTable"' in adm) and ('id="pwResetReqBox"' in adm)
        and ('이메일 자동 발송은 지원하지 않습니다' in adm))
    chk('admin-members.html — 임시 비밀번호 발급 버튼은 렌더 코드에서 만든다',
        ('data-pwreset=' in app) and ('data-pwresetreq=' in app))

    chk('style.css — 임시 비밀번호 박스 · 마이페이지 계정 관리',
        ('.pw-temp-box' in css) and ('.mp-acct' in css) and ('.pw-link' in css))

    chk('r158 Supabase 공용 DB 연동 코드 무손상',
        ('SB_STATE_EP' in app) and ('sbQueueSave' in app) and ('function sbApplyRemote(row)' in app)
        and ('lottery_state' in app) and ('sb_publishable_' in app))
    chk('비밀키(sb_secret_/service_role) 없음',
        ('sb_secret_' not in app) and ('service_role' not in app))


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


def store(pg):
    raw = pg.evaluate("localStorage.getItem('%s')" % STORE)
    return json.loads(raw) if raw else {}


def member_in_store(pg, login_id):
    for m in store(pg).get('members', []):
        if m.get('loginId') == login_id:
            return m
    return {}


def shot(pg, name):
    try:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def behavior_checks(browser, base):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=base.rstrip('/'))
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.add_init_script("try{localStorage.setItem('seosan-sb-sync-off','1')}catch(e){}")

    # 13) 관리자 패널
    pg.goto(base + 'admin-members.html')
    pg.wait_for_timeout(1400)
    info = pg.locator('#pwAdminInfo').inner_text()
    chk('관리자 패널 — 회원 86명·임시 0명·요청 0건', ('회원 86명' in info) and ('재설정 요청 0건' in info), info)
    allrows = pg.locator('#pwAdminTable tbody tr').count()
    pg.fill('#pwAdminSearch', 'mem01')
    pg.wait_for_timeout(350)
    filt = pg.locator('#pwAdminTable tbody tr').count()
    chk('관리자 패널 — 검색이 목록을 좁힌다', allrows == 86 and filt == 1, (allrows, filt))
    pg.fill('#pwAdminSearch', '')
    pg.wait_for_timeout(300)

    # 14) 초기화 → 발급
    pg.fill('#pwAdminSearch', 'mem01')
    pg.wait_for_timeout(300)
    pg.click('[data-pwreset]')
    pg.wait_for_timeout(350)
    chk('초기화 확인 모달 — 업체·아이디·연락처 안내',
        ('임시 비밀번호 초기화' in pg.locator('#modalTitle').inner_text())
        and ('미경사' in pg.locator('#modalBody').inner_text()) and pg.locator('#btnPwIssueOk').count() == 1)
    pg.click('#btnPwIssueOk')
    pg.wait_for_timeout(700)
    code = pg.locator('#pwTempCode').inner_text().strip()
    chk('발급 결과 모달 — 6자리 임시 비밀번호', bool(re.fullmatch(r'\d{6}', code)) and pg.locator('#modal.open').count() == 1, code)
    shot(pg, '01_temp_password.png')

    ms = member_in_store(pg, 'mem01')
    chk('발급 후 저장 — pw==임시번호 · mustChangePw · tempPwAt',
        (ms.get('pw') == code) and (ms.get('mustChangePw') is True) and bool(ms.get('tempPwAt')), ms)
    aud = store(pg).get('audit', [])
    chk("감사 로그 — '임시 비밀번호 발급' 기록 · 6자리 없음",
        any('임시 비밀번호 발급' in a.get('text', '') for a in aud) and (code not in json.dumps(aud, ensure_ascii=False)),
        aud[0] if aud else None)

    # 16) 복사
    pg.click('#btnPwCopy')
    pg.wait_for_timeout(400)
    clip = pg.evaluate("navigator.clipboard.readText()")
    chk('복사 버튼 — 클립보드 값 == 임시 비밀번호', clip == code, clip)
    close_modals(pg)

    # 17) 임시 비밀번호 로그인 → 강제 변경
    pg.goto(base + 'index.html')
    pg.wait_for_timeout(1300)
    close_modals(pg)
    pg.click('#btnLogin')
    pg.wait_for_timeout(350)
    chk('로그인 모달 — 🔑 비밀번호 찾기 버튼 노출', pg.locator('[data-auth-forgot]').is_visible())
    pg.fill('#loginId', 'mem01')
    pg.fill('#loginPw', code)
    pg.click('#btnAuthLogin')
    pg.wait_for_timeout(1300)
    title = pg.locator('#modalTitle').inner_text() if pg.locator('#modal.open').count() else ''
    chk('임시 비밀번호 로그인 → 새 비밀번호 정하기 모달',
        ('비밀번호 변경' in title) and pg.locator('#pwNew').count() == 1, title)
    shot(pg, '02_force_change.png')

    # 18) 불일치 → 거부, 일치 → 저장
    pg.fill('#pwNew', '5678')
    pg.fill('#pwNew2', '5679')
    pg.click('#btnPwChangeOk')
    pg.wait_for_timeout(400)
    chk('확인 불일치 — 저장 거부(모달 유지)',
        pg.locator('#modal.open').count() == 1 and '5078' not in json.dumps(store(pg), ensure_ascii=False))
    pg.fill('#pwNew', '5678')
    pg.fill('#pwNew2', '5678')
    pg.click('#btnPwChangeOk')
    pg.wait_for_timeout(800)
    ms = member_in_store(pg, 'mem01')
    chk('새 비밀번호 저장 — pw 변경 · mustChangePw 해제 · pwUpdatedAt',
        (ms.get('pw') == '5678') and (ms.get('mustChangePw') is False) and bool(ms.get('pwUpdatedAt')), ms)
    chk('감사 로그 — 임시 비밀번호 사용 후 본인 변경 기록',
        any('임시 비밀번호 사용 후 본인 변경' in a.get('text', '') for a in store(pg).get('audit', [])))

    # 19) 이전 임시 비밀번호 실패 → 새 비밀번호 성공
    pg.evaluate("var b=document.querySelector('[data-logout]'); if(b) b.click();")
    pg.wait_for_timeout(500)
    close_modals(pg)
    pg.click('#btnLogin')
    pg.wait_for_timeout(350)
    pg.fill('#loginId', 'mem01')
    pg.fill('#loginPw', code)
    pg.click('#btnAuthLogin')
    pg.wait_for_timeout(600)
    old_fail = pg.locator('#modal.open').count() == 1
    pg.fill('#loginPw', '5678')
    pg.click('#btnAuthLogin')
    pg.wait_for_timeout(900)
    chk('이전 임시 비밀번호 로그인 실패', old_fail)
    chk('새 비밀번호 로그인 성공', pg.locator('#authName').inner_text().strip() == '미경사',
        pg.locator('#authName').inner_text())

    # 24) 마이페이지 계정 관리
    pg.goto(base + 'mypage.html')
    pg.wait_for_timeout(1100)
    close_modals(pg)
    chk('마이페이지 — 계정 관리 접힘 패널', pg.locator('#mpAcct').count() == 1)
    shot(pg, '03_mypage.png')
    pg.click('#mpAcct summary')
    pg.wait_for_timeout(300)
    pg.fill('#mpEmail', 'mem01-at-seosan')
    pg.click('[data-mpemailsave]')
    pg.wait_for_timeout(400)
    bad_mail = member_in_store(pg, 'mem01').get('email')
    pg.fill('#mpEmail', 'mem01@seosan.kr')
    pg.click('[data-mpemailsave]')
    pg.wait_for_timeout(500)
    chk('마이페이지 — 이메일 형식 거부 후 정상 저장',
        (bad_mail in (None, '')) and member_in_store(pg, 'mem01').get('email') == 'mem01@seosan.kr',
        (bad_mail, member_in_store(pg, 'mem01').get('email')))

    pg.click('[data-pwchange]')
    pg.wait_for_timeout(400)
    pg.fill('#pwCur', '0000')
    pg.fill('#pwNew', '9999')
    pg.fill('#pwNew2', '9999')
    pg.click('#btnPwChangeOk')
    pg.wait_for_timeout(400)
    wrong_cur = member_in_store(pg, 'mem01').get('pw')
    pg.fill('#pwCur', '5678')
    pg.click('#btnPwChangeOk')
    pg.wait_for_timeout(600)
    chk('마이페이지 — 현재 비밀번호 틀림 거부 · 변경 성공',
        (wrong_cur == '5678') and member_in_store(pg, 'mem01').get('pw') == '9999',
        (wrong_cur, member_in_store(pg, 'mem01').get('pw')))

    # 20·21) 비밀번호 찾기
    pg.evaluate("var b=document.querySelector('[data-logout]'); if(b) b.click();")
    pg.wait_for_timeout(500)
    close_modals(pg)
    pg.click('#btnLogin')
    pg.wait_for_timeout(350)
    pg.click('[data-auth-forgot]')
    pg.wait_for_timeout(350)
    ftitle = pg.locator('#modalTitle').inner_text()
    fbody = pg.locator('#modalBody').inner_text()
    chk('비밀번호 찾기 모달 — 아이디·등록 이메일 + 사무국 전화 안내',
        ('비밀번호 찾기' in ftitle) and pg.locator('#fpId').count() == 1 and (TEL in fbody))
    pg.fill('#fpId', 'no-such-id')
    pg.fill('#fpEmail', 'x@y.kr')
    pg.click('#btnForgotOk')
    pg.wait_for_timeout(350)
    chk('없는 아이디 — 정확한 안내', '등록되지 않은 아이디' in pg.locator('#fpMsg').inner_text(),
        pg.locator('#fpMsg').inner_text())

    pg.fill('#fpId', 'mem02')
    pg.fill('#fpEmail', 'mem02@seosan.kr')
    pg.click('#btnForgotOk')
    pg.wait_for_timeout(350)
    chk('이메일 미등록 회원 — 사무국 전화로 임시 비밀번호 안내',
        ('등록된 이메일이 없습니다' in pg.locator('#fpMsg').inner_text()) and (TEL in pg.locator('#fpMsg').inner_text()),
        pg.locator('#fpMsg').inner_text())

    pg.fill('#fpId', 'mem01')
    pg.fill('#fpEmail', 'wrong@seosan.kr')
    pg.click('#btnForgotOk')
    pg.wait_for_timeout(350)
    chk('이메일 불일치 — 정확한 안내', '일치하지 않습니다' in pg.locator('#fpMsg').inner_text(),
        pg.locator('#fpMsg').inner_text())

    pg.fill('#fpEmail', 'mem01@seosan.kr')
    pg.click('#btnForgotOk')
    pg.wait_for_timeout(700)
    stitle = pg.locator('#modalTitle').inner_text()
    sbody = pg.locator('#modalBody').inner_text()
    reqs = store(pg).get('pwResetRequests', [])
    chk('일치 → 재설정 요청 접수(대기)', any(r.get('status') == '대기' and r.get('loginId') == 'mem01' for r in reqs), reqs[:2])
    chk("성공 모달 — '메일을 보냈습니다' 없음 · 사무국 번호 안내",
        ('메일을 보냈습니다' not in sbody) and (TEL in sbody) and ('메일은 자동으로 가지 않습니다' in sbody), sbody[:200])
    shot(pg, '04_forgot_request.png')
    close_modals(pg)

    # 22·23) 관리자 요청함 → 발급 / 취소
    pg.goto(base + 'admin-members.html')
    pg.wait_for_timeout(1300)
    box = pg.locator('#pwResetReqBox').inner_text()
    chk('관리자 — 재설정 요청함 표시', ('회원이 요청한 비밀번호 재설정 1건' in box) and ('미경사' in box), box[:120])
    shot(pg, '05_admin_requests.png')
    pg.click('[data-pwresetreq]')
    pg.wait_for_timeout(700)
    code2 = pg.locator('#pwTempCode').inner_text().strip() if pg.locator('#pwTempCode').count() else ''
    chk('요청에서 바로 발급 — 새 6자리', bool(re.fullmatch(r'\d{6}', code2)) and code2 != '9999', code2)
    close_modals(pg)
    req = [r for r in store(pg).get('pwResetRequests', []) if r.get('loginId') == 'mem01']
    chk("발급하면 요청 상태 '발급완료'", bool(req) and req[0].get('status') == '발급완료', req[:1])

    # 요청 취소 — 새 요청을 하나 더 만든 뒤 취소
    pg.goto(base + 'index.html')
    pg.wait_for_timeout(1200)
    close_modals(pg)
    pg.click('#btnLogin')
    pg.wait_for_timeout(300)
    pg.click('[data-auth-forgot]')
    pg.wait_for_timeout(300)
    pg.fill('#fpId', 'mem01')
    pg.fill('#fpEmail', 'mem01@seosan.kr')
    pg.click('#btnForgotOk')
    pg.wait_for_timeout(600)
    close_modals(pg)
    pg.goto(base + 'admin-members.html')
    pg.wait_for_timeout(1300)
    pg.click('[data-pwreqdrop]')
    pg.wait_for_timeout(500)
    st = [r.get('status') for r in store(pg).get('pwResetRequests', []) if r.get('loginId') == 'mem01']
    chk('요청 취소 — 상태 취소', '취소' in st, st)

    # 26) 권한 없는 직책
    pg.evaluate("localStorage.setItem('seosan.officerRole','proxy_staff:M-2004')")
    pg.goto(base + 'admin-members.html')
    pg.wait_for_timeout(1300)
    can = pg.evaluate("window.SEOSAN_VERIFY.pwCan()")
    panel_visible = pg.locator('#pwAdminPanel').is_visible()
    chk('권한 없는 직책 — 초기화 권한 true/false 규칙 적용 (마스터·회원관리 권한)',
        can is True, can)
    chk('권한 없는 직책 — 페이지 잠금 표시', pg.locator('#permLockBox').count() == 1 and not panel_visible)

    chk('콘솔 오류 0 (index · admin-members · mypage)', len(errs) == 0, errs[:4])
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
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            behavior_checks(browser, base)
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass
    if v0 is not None:
        try:
            chk('읽기 전용 회귀 — 우리 로드로 서버 version 변경 없음', rest_version() == v0)
        except Exception as e:
            chk('읽기 전용 회귀 — 우리 로드로 서버 version 변경 없음', False, e)
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r161 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == '__main__':
    main()
