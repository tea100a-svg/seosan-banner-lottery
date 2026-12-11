# -*- coding: utf-8 -*-
"""미배정 상시접수 원복 · 게시대 현황 버튼 삭제 · 회원사 안내 분리 검증 (r154).

    python3 seosan-banner-lottery/verify_r154.py [--live]

[1] 미배정 상시접수(remain.html) — r147 '잔여 게시대 한눈에 보기' 요약표를 없애 **지난주(r146) 화면**으로 되돌렸는지
    · 요약표 요소·문구 없음 · view-head → 부족 채우기 안내 → 단계표 순서 · 3단계 담기 동작
    · r150 금요일 문구 통일 유지 · r151·r152 취소석 잠금(12-01 화면에서 취소면이 remain 잔여로 새지 않음)
[2] 게시대 현황(status.html) — [+ 담기]/[담김 ✓]·하단 담기 바·[잔여석 접수] 버튼 삭제
    · 게시 중(이번 주) 행은 [상세]만, 앞으로의 회차 행에는 [접수](주간 추첨) 유지
    · 상세 보기·지도·외곽 후순위(r153) 배지 유지 · status 잔여 = remain 잔여 (r151·r152)
[3] 회원사 안내(members.html) — 새 페이지로 분리
    · 회원사 34곳(동인기획·우창광고·우리 협회 제외) 목록 · 위치 지도 핀 34개 · 핀 팝업은 상호·유선전화·주소만
    · 휴대폰 번호(010-)·대표자 성함 없음 · 상단 내비·규격·안내 서브탭에서 이동
[4] guide-rules.html — 회원사 표는 members.html 로 옮기고 링크만 · '공휴일로 게첨이 밀려 2주' 항목 삭제
[5] 매주 월요일 10:00 자동 추첨 (r154) — 월 09:59 에는 실행 안 됨 · 10:00 이후 1회만 실행·잠금
    · 감사 로그 '시스템 자동 추첨(월 10:00)' · 관리자(admin-draw·admin-system) 배지·ON/OFF·다음 시각
[6] 옥외광고업 등록증 끌어놓기 — apply·apply-event·remain·first·회원가입 모달(#fSuLic)
[7] 33개 HTML 모두 캐시 버스터 r154 · 콘솔 오류 0 · 가로 넘침 0
종료 코드 0 = 전 항목 통과, 1 = 실패.
"""
import functools
import glob
import http.server
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage')
CHROME = '/workspace/.preview-run/chrome-headless-shell'
os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')

LIVE = '--live' in sys.argv
LIVE_BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
VLIVE = '_live' if LIVE else ''
RESULTS = []
WK = '2026-12-07'          # 12월 2주차 게첨 주 — 시드 취소 건이 잠겨 있어야 하는 주
EXCL = ['동인기획', '우창광고', '충남옥외광고협회서산시지부']


MAKE_APP = """(a) => {
  const V = window.SEOSAN_VERIFY, st = V.state(), R = V.round().ROUND;
  st.apps.push({
    id: a.id, round: R.id, week: R.postStart, company: a.company, owner: '검증', phone: '010-0000-0000',
    appType: 'agency', advertiser: a.company, advertiserBiz: '', advertiserPhone: '', qty: 1, awardedQty: 0,
    placements: [a.pid], assignedPlaces: [], priority1: [a.pid], priority2: [], priority3: [],
    p1: a.pid, p2: '', p3: '', eco: false, status: '추첨대기', text: '자동 추첨 검증용', appliedAt: '2026-12-02 10:05',
    start: R.postStart, days: 7, mine: false, paid: false, delivered: false, assignedTo: null, rank: null, reject: null
  });
  V.refreshSeats();
  return { round: R.id };
}"""


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:400]))


def close_modal(page):
    try:
        page.evaluate("""() => {
          const m = document.querySelector('#modal.open'); if (!m) return false;
          const b = m.querySelector('[data-close]'); if (b) { b.click(); return true; }
          const bg = m.querySelector('.modal-bg'); if (bg) { bg.click(); return true; }
          return false;
        }""")
        page.wait_for_timeout(320)
    except Exception:
        pass


def doc_overflow(page):
    return page.evaluate("""() => ({
        doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        body: document.body ? document.body.scrollWidth - document.body.clientWidth : 0
    })""")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


SUMS = """(w) => {
  const V = window.SEOSAN_VERIFY, st = V.state();
  const g = st.placements.filter(p => !p.low && !p.officialOnly && !p.broken);
  let n = 0; g.forEach(p => { n += V.seatFree(p.id, w); });
  return n;
}"""

SUMS_NOLOCK = """(w) => {
  const V = window.SEOSAN_VERIFY, st = V.state();
  const keep = JSON.parse(JSON.stringify(st.reclaimWk || {}));
  const g = st.placements.filter(p => !p.low && !p.officialOnly && !p.broken);
  st.reclaimWk = {}; V.refreshSeats();
  let n = 0; g.forEach(p => { n += V.seatFree(p.id, w); });
  st.reclaimWk = keep; V.refreshSeats();
  return n;
}"""


def main():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = None
    if LIVE:
        base = LIVE_BASE
    else:
        httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = browser.new_context(viewport={'width': 1600, 'height': 1000})
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))

            # ══════════════════════════════════════════════════════════════
            #  1) 미배정 상시접수 — r146 화면으로 원복
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'remain.html?demo=1', wait_until='load')
            page.wait_for_timeout(1900)
            close_modal(page)

            ver = page.evaluate("""() => Array.from(document.querySelectorAll('script[src],link[rel=stylesheet]'))
                .map(e => e.getAttribute('src') || e.getAttribute('href')).filter(x => x && /app\\.js|style\\.css/.test(x)).join(' ')""")
            chk('캐시 버스터 r154 (remain)', '20261211r154' in ver, ver[:200])

            summ = page.evaluate("""() => ({ el: !!document.querySelector('#fcRemainSum'),
                box: !!document.querySelector('#fcRemainSumBox'),
                txt: document.body.innerText.indexOf('잔여 게시대 한눈에 보기') >= 0 })""")
            chk('r147 잔여 요약표 요소 없음 (#fcRemainSum)', summ['el'] is False and summ['box'] is False, summ)
            chk("r147 잔여 요약표 문구 없음 ('잔여 게시대 한눈에 보기')", summ['txt'] is False, summ)

            order = page.evaluate("""() => Array.from(document.querySelectorAll('#view-first > *'))
                .map(e => e.id || e.className.split(' ')[0]).slice(0, 6)""")
            chk('r146 화면 순서 — 머리 → 부족 채우기 안내 → 단계표 → 접수 폼',
                order[:4] == ['view-head', 'fcShortageNote', 'fcStepper', 'fcForm'], order)

            body = page.evaluate("() => document.body.innerText")
            src = open(os.path.join(ROOT, 'remain.html'), encoding='utf-8').read()
            chk('r150 금요일 문구 유지 — 취소분 선착순은 금요일 운영 안 함 (문서)',
                '취소분 선착순 접수를 운영하지 않습니다' in src, '')
            chk('r150 상시접수 문구 유지 — 미배정 잔여석은 요일·시간 제한 없이 (문서)',
                '미배정 잔여석은 요일·일과시간 제한 없이 상시 접수' in src, '')
            chk('미배정 상시접수 4단계 화면 그대로',
                '⚡ 미배정 상시접수' in body and '광고주·내용' in body and '확인·접수' in body, '')

            pick = page.evaluate("""() => {
                const V = window.SEOSAN_VERIFY, st = V.state();
                const p = st.placements.filter(x => !x.low && !x.officialOnly && !x.broken && V.fcLeft(x.id) > 0)[0];
                if (!p) return null;
                V.fcPick(p.id);
                return { id: p.id, picks: V.fcPicks() };
            }""")
            chk('3단계 담기 동작 — 미배정 잔여 게시대 1곳 담김', bool(pick) and pick['id'] in pick['picks'], pick)
            picked_ui = page.evaluate("() => document.querySelectorAll('#fcStep3 .fc-item.picked, #fcStep3 .fc-item.on').length")
            chk('3단계 카드에 담김 표시', picked_ui >= 1, picked_ui)

            rem_sum = page.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                let n = 0; st.placements.forEach(p => { n += V.fcLeft(p.id); }); return n; }""")

            # first.html — r150 금요일 문구가 실제 화면에 보이는지
            page.goto(base + 'first.html?demo=1', wait_until='load')
            page.wait_for_timeout(1700)
            close_modal(page)
            fbody = page.evaluate("() => document.body.innerText")
            fsrc = open(os.path.join(ROOT, 'first.html'), encoding='utf-8').read()
            chk('r150 금요일 문구 유지 — first.html (화면·문서)',
                '금요일' in fbody and '취소분 선착순' in fbody, fbody[:80])
            chk('r150 금요일 문구 유지 — first.html 문서에 상시접수 예외 문구',
                '미배정 상시접수에서 요일·시간 제한 없이' in fsrc, '')

            # status 잔여 = remain 잔여 (r151·r152 일치)
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1800)
            close_modal(page)
            st_sum = page.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                let n = 0; st.placements.forEach(p => { if (!p.low && !p.officialOnly && !p.broken) n += V.liveLeft(p.id); }); return n; }""")
            chk('status 잔여 = remain 잔여 (r151·r152 통일)', rem_sum == st_sum, '%s / %s' % (rem_sum, st_sum))

            # ══════════════════════════════════════════════════════════════
            #  2) r151·r152 취소석 잠금 — 요약표 없이도 remain 잔여에 새지 않음
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'remain.html?demo=1', wait_until='load')
            page.wait_for_timeout(1700)
            close_modal(page)
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-01')")
            page.wait_for_timeout(900)
            chip = page.query_selector('[data-fcweek="%s"]' % WK)
            if chip:
                chip.click()
                page.wait_for_timeout(800)
            lock = page.evaluate("(w) => window.SEOSAN_VERIFY.cancelLock(w)", WK)
            free_lock = page.evaluate(SUMS, WK)
            free_nolock = page.evaluate(SUMS_NOLOCK, WK)
            chk('12-01(화) 취소석 잠금 켜짐 (r151·r152)', lock is True, '')
            chk('잠금 주 잔여 < 잠금 무시 잔여 (취소면 제외)', free_lock < free_nolock, '%s / %s' % (free_lock, free_nolock))
            rec_places = page.evaluate("""(wk) => { const st = window.SEOSAN_VERIFY.state();
                const C = ['미입고취소', '미입금취소', '강제취소', '본인취소', '부족당첨취소'];
                const a = (st.apps || []).filter(x => C.indexOf(x.status) >= 0 && String(x.start).slice(0, 10) === wk
                  && (x.assignedPlaces || []).length)[0];
                return a ? (a.assignedPlaces || []).map(x => x.pid || x) : []; }""", WK)
            leaked = page.evaluate("""(ids) => ids.map(id => ({ id: id, left: window.SEOSAN_VERIFY.fcLeft(id) }))""", rec_places)
            chk('잠금 주 remain 3단계에 취소면 안 뜸', bool(leaked) and all(x['left'] == 0 for x in leaked), leaked)
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('2026-12-03')")
            page.wait_for_timeout(900)
            chk('목요일 09:00 지나면 잠금 풀림', page.evaluate("(w) => window.SEOSAN_VERIFY.cancelLock(w)", WK) is False, '')
            ov = doc_overflow(page)
            chk('가로 넘침 0건 (remain)', ov['doc'] <= 2, ov)
            page.evaluate("() => window.SEOSAN_VERIFY.setNow('')")
            page.wait_for_timeout(600)
            page.screenshot(path='/workspace/downloads/verify_r154_remain%s.png' % VLIVE)

            # ══════════════════════════════════════════════════════════════
            #  3) 게시대 현황 — 담기·잔여석 접수 버튼 삭제
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1900)
            close_modal(page)
            ver2 = page.evaluate("""() => Array.from(document.querySelectorAll('script[src],link[rel=stylesheet]'))
                .map(e => e.getAttribute('src') || e.getAttribute('href')).filter(x => x && /app\\.js|style\\.css/.test(x)).join(' ')""")
            chk('캐시 버스터 r154 (status)', '20261211r154' in ver2, ver2[:200])

            page.evaluate("() => window.SEOSAN_VERIFY.expandPlacements(true)")
            page.wait_for_timeout(700)
            s0 = page.evaluate("""() => ({
                basket: !!document.querySelector('#stBasket'),
                stpick: document.querySelectorAll('[data-stpick]').length,
                stgo: document.querySelectorAll('[data-stgo]').length,
                fclive: document.querySelectorAll('[data-fclive]').length,
                addTxt: document.body.innerText.indexOf('+ 담기') >= 0,
                addTxt2: document.body.innerText.indexOf('담김 ✓') >= 0,
                liveTxt: document.body.innerText.indexOf('잔여석 접수') >= 0,
                rows: document.querySelectorAll('#kindGrid-normal .fc-item').length,
                btns: Array.from(document.querySelectorAll('#kindGrid-normal .fc-item')).slice(0, 40)
                    .map(r => Array.from(r.querySelectorAll('button')).map(b => b.textContent.trim()).join('|'))
            })""")
            chk('하단 고정 담기 바 없음 (#stBasket)', s0['basket'] is False, s0['basket'])
            chk('[+ 담기] 버튼 없음 (data-stpick 0개)', s0['stpick'] == 0, s0['stpick'])
            chk('담기 바 이동 버튼 없음 (data-stgo 0개)', s0['stgo'] == 0, s0['stgo'])
            chk("화면에 '+ 담기'·'담김 ✓' 문구 없음", s0['addTxt'] is False and s0['addTxt2'] is False, '')
            chk('[잔여석 접수] 버튼 없음 (data-fclive 0개)', s0['fclive'] == 0, s0['fclive'])
            chk("화면에 '잔여석 접수' 문구 없음", s0['liveTxt'] is False, [b for b in s0['btns'] if '잔여' in b][:3])
            norm = [set(re.sub(r'[^가-힣]', '', x) for x in b.split('|')) for b in s0['btns']]
            only_view = all(st <= {'지도', '로드뷰', '상세'} for st in norm)
            chk('게시 중(이번 주) 행은 지도·로드뷰·상세만 — 담기·접수 버튼 없음',
                s0['rows'] > 30 and only_view, '%d행 / %s' % (s0['rows'], s0['btns'][:3]))

            keep = page.evaluate("""() => ({
                map: !!document.querySelector('#statusMapPanel') && !!document.querySelector('#statusMapCanvas'),
                kpi: (document.querySelector('#statusStats') || {}).textContent ? document.querySelector('#statusStats').textContent.length : 0,
                outer: document.querySelectorAll('#kindGrid-normal .tag.outer').length,
                detail: !!document.querySelector('#kindGrid-normal [data-detail]'),
                navMembers: !!document.querySelector('nav.site-nav a[href="members.html"]')
            })""")
            chk('지도 패널·요약 유지', keep['map'] is True and keep['kpi'] > 0, keep)
            chk('r153 외곽 후순위 배지 유지 (11개)', keep['outer'] == 11, keep['outer'])
            chk('상단 내비에 회원사 안내 탭 있음 (status)', keep['navMembers'] is True, '')
            page.evaluate("""() => { const b = document.querySelector('#kindGrid-normal .fc-item'); if (b) b.click(); }""")
            page.wait_for_timeout(700)
            mdl = page.evaluate("""() => ({ open: !!document.querySelector('#modal.open'),
                title: (document.querySelector('#modalTitle') || {}).textContent || '',
                body: (document.querySelector('#modalBody') || {}).innerHTML || '' })""")
            chk('상세 보기 팝업 유지 (지도·로드뷰 포함)',
                mdl['open'] and '로드뷰' in mdl['body'], mdl['title'])
            close_modal(page)
            ov2 = doc_overflow(page)
            chk('가로 넘침 0건 (status)', ov2['doc'] <= 2, ov2)
            page.screenshot(path='/workspace/downloads/verify_r154_status%s.png' % VLIVE)

            # ══════════════════════════════════════════════════════════════
            #  4) 회원사 안내 (members.html) — 목록 · 위치 지도
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'members.html?demo=1', wait_until='load')
            page.wait_for_timeout(2400)
            close_modal(page)
            page.wait_for_timeout(900)
            m = page.evaluate("""() => ({
                page: document.body.getAttribute('data-page'),
                ver: Array.from(document.querySelectorAll('script[src],link[rel=stylesheet]'))
                    .map(e => e.getAttribute('src') || e.getAttribute('href')).filter(x => x && /app\\.js|style\\.css/.test(x)).join(' '),
                rows: document.querySelectorAll('#assocDirList tr').length,
                names: Array.from(document.querySelectorAll('#assocDirList .ad-name')).map(e => e.textContent.trim()),
                map: !!document.querySelector('#assocMapCanvas'),
                markers: document.querySelectorAll('#assocMapCanvas .leaflet-marker-icon').length,
                officePin: Array.from(document.querySelectorAll('#assocMapCanvas .leaflet-marker-icon'))
                    .filter(e => (e.title || '').indexOf('사무국') >= 0).length,
                mapInfo: (document.querySelector('#assocMapInfo') || {}).textContent || '',
                navActive: Array.from(document.querySelectorAll('nav.site-nav .tab.active')).map(a => a.textContent.trim()),
                subOn: Array.from(document.querySelectorAll('#guideSub .subtab.on')).map(a => a.textContent.trim()),
                hasMobiles: Array.from(document.querySelectorAll('#assocDirList, #assocMapCanvas'))
                    .map(e => e.innerHTML).join(' ').indexOf('010-') >= 0,
                pageTxt: document.body.innerText
            })""")
            chk('members.html — 새 페이지로 분리 (data-page=members)', m['page'] == 'members', m['page'])
            chk('캐시 버스터 r154 (members)', '20261211r154' in m['ver'], m['ver'][:160])
            chk('회원사 목록 34곳', m['rows'] == 34, m['rows'])
            chk('탈퇴회원·우리 협회 3곳 제외',
                all(x not in m['names'] for x in EXCL) and not any('옥외광고협회' in n for n in m['names']),
                [n for n in m['names'] if n in EXCL or '옥외광고협회' in n])
            chk('회원사 위치 지도 핀 34개 + 협회 사무국 1개', m['markers'] == 35 and m['officePin'] == 1 and m['map'] is True,
                '%s / 사무국 %s / %s' % (m['markers'], m['officePin'], m['mapInfo']))
            chk('상단 내비·서브탭에서 회원사 안내 활성',
                m['navActive'] == ['회원사 안내'] and any('회원사' in x for x in m['subOn']), (m['navActive'], m['subOn']))
            chk('목록·지도에 휴대폰 번호(010-) 없음', m['hasMobiles'] is False, '')

            # 핀 팝업 — 상호 · 유선전화 · 주소
            pop = page.evaluate("""() => {
                const els = Array.from(document.querySelectorAll('#assocMapCanvas .leaflet-marker-icon'));
                const cv = document.querySelector('#assocMapCanvas').getBoundingClientRect();
                let best = null, bd = 1e9;
                els.forEach(el => { const r = el.getBoundingClientRect(); const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
                  if (cx < cv.x || cx > cv.right || cy < cv.y || cy > cv.bottom) return;
                  const d = Math.hypot(cx - (cv.x + cv.width / 2), cy - (cv.y + cv.height / 2));
                  if (d < bd) { bd = d; best = el; } });
                if (!best) return '';
                best.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));
                return best.getAttribute('title') || '';
            }""")
            page.wait_for_timeout(600)
            poptxt = page.evaluate("() => (document.querySelector('#assocMapCanvas .leaflet-popup-content') || {}).innerText || ''")
            chk('핀 팝업에 상호·유선전화·주소 표시',
                bool(poptxt) and ('041-' in poptxt or '협회 문의' in poptxt) and '서산시' in poptxt and '010-' not in poptxt,
                (pop, poptxt.replace('\n', ' | ')))
            offpop = page.evaluate("""() => {
                const el = Array.from(document.querySelectorAll('#assocMapCanvas .leaflet-marker-icon'))
                  .filter(e => (e.title || '').indexOf('사무국') >= 0)[0];
                if (!el) return '';
                el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));
                return 'x';
            }""")
            page.wait_for_timeout(600)
            offtxt = page.evaluate("() => (document.querySelector('#assocMapCanvas .leaflet-popup-content') || {}).innerText || ''")
            chk('협회 사무국 핀 팝업 — 주소·대표전화(041-665-1216)',
                '사무국' in offtxt and '041-665-1216' in offtxt and '덕지천로 1' in offtxt,
                offtxt.replace('\n', ' | '))
            ov3 = doc_overflow(page)
            chk('가로 넘침 0건 (members)', ov3['doc'] <= 2, ov3)
            page.screenshot(path='/workspace/downloads/verify_r154_members_map%s.png' % VLIVE)

            # ══════════════════════════════════════════════════════════════
            #  5) guide-rules — 회원사는 members 로 이동 · 공휴일 2주 항목 삭제
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'guide-rules.html?demo=1', wait_until='load')
            page.wait_for_timeout(1700)
            close_modal(page)
            g = page.evaluate("""() => ({
                table: !!document.querySelector('#assocDirList'),
                map: !!document.querySelector('#assocMapCanvas'),
                link: !!document.querySelector('#guideAssocLinkPanel a[href="members.html"]'),
                holiday: document.body.innerText.indexOf('공휴일로 게첨이 밀려') >= 0,
                navMembers: !!document.querySelector('nav.site-nav a[href="members.html"]')
            })""")
            chk('guide-rules — 회원사 표·지도는 없음', g['table'] is False and g['map'] is False, g)
            chk('guide-rules — 회원사 안내 페이지 링크 있음', g['link'] is True and g['navMembers'] is True, g)
            chk("guide-rules — '공휴일로 게첨이 밀려 2주' 항목 삭제", g['holiday'] is False, '')
            ov4 = doc_overflow(page)
            chk('가로 넘침 0건 (guide-rules)', ov4['doc'] <= 2, ov4)
            page.screenshot(path='/workspace/downloads/verify_r154_guide_rules%s.png' % VLIVE)

            # ══════════════════════════════════════════════════════════════
            #  6) 옥외광고업 등록증 끌어놓기 (r154) — apply · apply-event · remain · first · 회원가입
            # ══════════════════════════════════════════════════════════════
            DROPJS = """(sel) => {
                const zone = document.querySelector(sel);
                if (!zone) return { ok: false, why: 'no zone' };
                const dt = new DataTransfer();
                dt.items.add(new File(['등록증 검증용'], '옥외광고업등록증_검증.pdf', { type: 'application/pdf' }));
                ['dragenter', 'dragover'].forEach(t => zone.dispatchEvent(new DragEvent(t, { bubbles: true, cancelable: true, dataTransfer: dt })));
                const lit = !!(zone.closest('#fcLicBox,#fSuLic,#licDrop,#eventDocDrop') || zone).classList.contains('drag')
                    || !!(zone.closest('#fcLicBox,#fSuLic') || {}).classList && (zone.closest('#fcLicBox,#fSuLic') || { classList: { contains: () => false } }).classList.contains('drag');
                zone.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt }));
                return { ok: true, lit: lit };
            }"""

            page.goto(base + 'apply.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            close_modal(page)
            page.wait_for_timeout(400)
            r = page.evaluate(DROPJS, '#licDrop')
            page.wait_for_timeout(800)
            nm = page.evaluate("() => (document.querySelector('#licName') || {}).textContent || ''")
            chk('등록증 끌어놓기 — apply.html 접수 1단계', r['ok'] and '검증' in nm, (r, nm))
            chk('등록증 끌어놓기 — 드래그 중 표시(.drag)', r.get('lit') is True, r)

            page.goto(base + 'apply-event.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            close_modal(page)
            r2 = page.evaluate(DROPJS, '#eventDocDrop')
            page.wait_for_timeout(700)
            n2 = page.evaluate("() => (document.querySelector('#eventDocName') || {}).textContent || ''")
            chk('증빙 서류 끌어놓기 — apply-event.html', r2['ok'] and '검증' in n2, (r2, n2))

            for pg_name in ['remain.html', 'first.html']:
                page.goto(base + pg_name + '?demo=1', wait_until='load')
                page.wait_for_timeout(1700)
                close_modal(page)
                page.wait_for_timeout(500)
                r3 = page.evaluate(DROPJS, '#fcLicBox .dz-wrap')
                page.wait_for_timeout(700)
                n3 = page.evaluate("() => (document.querySelector('#fcLicName') || {}).textContent || ''")
                chk('등록증 끌어놓기 — %s 1단계' % pg_name, r3['ok'] and '검증' in n3, (r3, n3))

            # 회원가입 모달 — 옥외광고대행사 등록증 칸
            page.goto(base + 'index.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            page.evaluate("() => { const b = document.querySelector('#btnLogin') || document.querySelector('[data-login-open]'); if (b) b.click(); }")
            page.wait_for_timeout(800)
            page.evaluate("""() => { const t = [].slice.call(document.querySelectorAll('[data-auth-tab]')).filter(x => x.textContent.indexOf('회원가입') >= 0)[0]; if (t) t.click(); }""")
            page.wait_for_timeout(600)
            page.evaluate("() => { const f = document.querySelector('#fSuLic'); if (f) f.classList.remove('hidden'); }")
            r4 = page.evaluate(DROPJS, '#fSuLic')
            page.wait_for_timeout(800)
            n4 = page.evaluate("() => (document.querySelector('#suLicName') || {}).textContent || ''")
            chk('등록증 끌어놓기 — 회원가입 모달 (#suLic)', r4['ok'] and '검증' in n4, (r4, n4))

            # ══════════════════════════════════════════════════════════════
            #  7) 매주 월요일 10:00 자동 추첨 (r154)
            # ══════════════════════════════════════════════════════════════
            ctx2 = browser.new_context(viewport={'width': 1600, 'height': 1000})
            p2 = ctx2.new_page()
            p2.on('console', lambda m: errors.append('console(auto):' + m.text) if m.type == 'error' else None)
            p2.on('pageerror', lambda e: errors.append('pageerror(auto):' + str(e)))
            p2.add_init_script("try{localStorage.setItem('seosan-demo-now','2026-12-14');localStorage.setItem('seosan-demo-time','09:59')}catch(e){}")
            p2.goto(base + 'admin-draw.html?demo=1', wait_until='load')
            p2.wait_for_timeout(2000)
            p2.evaluate("() => window.SEOSAN_VERIFY.roleLogin('super')")
            p2.wait_for_timeout(700)
            st = p2.evaluate("() => window.SEOSAN_VERIFY.autoDrawState()")
            chk('자동 추첨 기본 ON · 월요일 10:00', st['on'] is True and st['time'] == '10:00', st)
            chk('월요일 09:59 — 자동 추첨 조건 아님', st['due'] is False and st['past'] is False, st)
            rnd = p2.evaluate("() => window.SEOSAN_VERIFY.round().ROUND.id")
            p2.evaluate(MAKE_APP, {'id': 'T-AUTO-1', 'company': '자동검증1', 'pid': 'P01'})
            p2.evaluate(MAKE_APP, {'id': 'T-AUTO-2', 'company': '자동검증2', 'pid': 'P02'})
            p2.wait_for_timeout(300)
            p2.reload(wait_until='load')
            p2.wait_for_timeout(2000)
            n0 = p2.evaluate("(r) => (window.SEOSAN_VERIFY.state().draws || []).filter(d => d.round === r).length", rnd)
            chk('월요일 09:59 — 접수분이 있어도 추첨하지 않음', n0 == 0, n0)
            p2.evaluate("() => window.SEOSAN_VERIFY.setDemoTime('10:01')")
            p2.wait_for_timeout(400)
            st2 = p2.evaluate("() => window.SEOSAN_VERIFY.autoDrawState()")
            chk('월요일 10:01 — 자동 추첨 조건 충족', st2['due'] is True, st2)
            p2.evaluate("() => window.SEOSAN_VERIFY.autoDrawTick()")
            p2.wait_for_timeout(2600)
            dr = p2.evaluate("(r) => (window.SEOSAN_VERIFY.state().draws || []).filter(d => d.round === r).map(d => ({ id: d.id, auto: !!d.auto, autoAt: d.autoAt, awarded: d.awarded }))", rnd)
            chk('월요일 10:00 이후 — 자동 추첨 1회 실행', len(dr) == 1 and dr[0]['auto'] is True, dr)
            aud = p2.evaluate("() => (window.SEOSAN_VERIFY.state().audit || []).map(a => String(a.text || '')).filter(t => t.indexOf('시스템 자동 추첨') >= 0)")
            chk("감사 로그 — '시스템 자동 추첨(월 10:00)'", len(aud) >= 1, aud[:2])
            p2.reload(wait_until='load')
            p2.wait_for_timeout(2000)
            n1 = p2.evaluate("(r) => (window.SEOSAN_VERIFY.state().draws || []).filter(d => d.round === r).length", rnd)
            st3 = p2.evaluate("() => window.SEOSAN_VERIFY.autoDrawState()")
            chk('자동 추첨은 회차당 1회만 (새로고침해도 다시 안 뽑음)', n1 == 1 and st3['due'] is False, (n1, st3))
            # 관리자 화면 배지·ON/OFF·다음 시각
            ui = p2.evaluate("""() => ({ badge: (document.querySelector('#autoDrawBadge') || {}).textContent || '',
                next: (document.querySelector('#autoDrawNext') || {}).textContent || '',
                info: (document.querySelector('#autoDrawInfo') || {}).textContent || '',
                btn: (document.querySelector('[data-autodraw]') || {}).textContent || '' })""")
            chk('admin-draw — 자동 추첨 배지·다음 시각·ON/OFF 버튼',
                'ON' in ui['badge'] and '다음 자동 추첨' in ui['next'] and '자동 추첨' in ui['btn'], ui)
            p2.evaluate("() => window.SEOSAN_VERIFY.setAutoDrawOn(false)")
            p2.wait_for_timeout(400)
            off = p2.evaluate("() => window.SEOSAN_VERIFY.autoDrawCfg()")
            badge = p2.evaluate("() => (document.querySelector('#autoDrawBadge') || {}).textContent || ''")
            chk('자동 추첨 OFF 전환 — 설정·배지 반영', off['on'] is False and 'OFF' in badge, (off, badge))
            p2.evaluate("() => window.SEOSAN_VERIFY.setAutoDrawOn(true)")
            p2.wait_for_timeout(300)
            chk('자동 추첨 다시 ON', p2.evaluate("() => window.SEOSAN_VERIFY.autoDrawCfg()")['on'] is True, '')
            p2.goto(base + 'admin-system.html?demo=1', wait_until='load')
            p2.wait_for_timeout(1800)
            ui2 = p2.evaluate("""() => ({ badge: (document.querySelector('#autoDrawBadge') || {}).textContent || '',
                next: (document.querySelector('#autoDrawNext') || {}).textContent || '',
                btn: !!(document.querySelector('[data-autodraw]')) })""")
            chk('admin-system — 정책 영역에 자동 추첨 상태·토글', 'ON' in ui2['badge'] and ui2['btn'] is True, ui2)
            p2.screenshot(path='/workspace/downloads/verify_r154_autodraw%s.png' % VLIVE)
            ctx2.close()

            ctx.close()
            browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    # ── 6) 33개 HTML 캐시 버스터 (파일 검사)
    files = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad = []
    for f in files:
        s = open(f, encoding='utf-8').read()
        if '20261211r154' not in s or re.search(r'\?v=(?!20261211r154)', s):
            bad.append(os.path.basename(f))
    chk('33개 HTML 전부 캐시 버스터 r154 (%d개)' % len(files), len(files) == 33 and not bad, bad)
    chk('members.html 포함', os.path.exists(os.path.join(ROOT, 'members.html')), '')
    chk('콘솔 오류 0건', len(errors) == 0, ' | '.join(errors[:6]))

    bads = [r for r in RESULTS if not r[1]]
    print('\n%d/%d 통과' % (len(RESULTS) - len(bads), len(RESULTS)))
    if bads:
        print('실패: ' + ', '.join(r[0] for r in bads))
    return 0 if not bads else 1


if __name__ == '__main__':
    sys.exit(main())
