# -*- coding: utf-8 -*-
"""r148 검증 (2026-12-10) — 데이터·일정·수수료 표기 전수 점검 + status.html 지도 중심 현황.

    LD_LIBRARY_PATH=/workspace/.preview-run/syslibs python3 verify_r148.py
"""
import http.server
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8918
results = []
FOOT = '일반 77개소(575면) + 공문전용·정치행정 32개소(32면) = 전체 109개소(607면)'
ROUND4 = '2026년 12월 4주차 주간 추첨'
EXPECT_ROUND = {'first.html': '2026년 12월 3주차 주간 추첨',
                'remain.html': '이번 주 진행 중 상시접수',
                'status.html': '2026년 12월 2주차 게시 중'}


def ok(name, detail=''):
    results.append(('PASS', name, detail))
    print('  PASS  %s %s' % (name, ('— ' + detail) if detail else ''), flush=True)


def ng(name, detail=''):
    results.append(('FAIL', name, detail))
    print('  FAIL  %s %s' % (name, ('— ' + detail) if detail else ''), flush=True)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


def main():
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % PORT
    os.makedirs('/workspace/evidence', exist_ok=True)

    errors, page_errors = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={'width': 1440, 'height': 950})
        pg = ctx.new_page()
        pg.on('console', lambda m: errors.append((pg.url, m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: page_errors.append((pg.url, str(e))))

        def go(name, wait=900):
            pg.goto(base + name, wait_until='load')
            pg.wait_for_timeout(wait)

        # ── 1) 32개 전체 HTML — 로드·콘솔·넘침·공통 문구 ─────────────────────
        pages = sorted(f for f in os.listdir(ROOT) if f.endswith('.html'))
        overflow, no_foot, bad_round, fee_bad = [], [], [], []
        for f in pages:
            go(f, 750)
            ov = pg.evaluate("() => { const d=document.documentElement; return d.scrollWidth > d.clientWidth + 2 ? [d.scrollWidth, d.clientWidth] : null; }")
            if ov:
                overflow.append((f, ov))
            info = pg.evaluate("""() => {
                const el = document.querySelector('.footer .links'); 
                return { foot: el ? el.innerText.replace(/\\s+/g,' ') : '',
                         rn: (document.getElementById('roundName')||{}).textContent.trim
                             ? document.getElementById('roundName').textContent.trim() : '',
                         body: (document.body.innerText||'').replace(/\\s+/g,' ') }; }""")
            if '(607면)' not in info['foot']:
                no_foot.append(f)
            exp = EXPECT_ROUND.get(f, ROUND4)
            if info['rn'] != exp:
                bad_round.append((f, info['rn'], exp))
            if '탈부착·관리 7,700' in info['body'] or '(탈부착·관리 7,700원 + 시청 인지대' in info['body']:
                fee_bad.append(f)
            # 회차 목록(주차 선택)에는 지난 회차가 정상 노출된다 — 헤더 회차 표기만 본다

        (ok if not overflow else ng)('%d개 HTML 로드 · 가로 넘침 0' % len(pages), str(overflow[:3]))
        (ok if not no_foot else ng)('전 페이지 하단 개소·면수 표기 통일', '예: ' + FOOT if not no_foot else str(no_foot))
        (ok if not bad_round else ng)('전 페이지 회차 표기 일치', str(bad_round[:4]))
        (ok if not fee_bad else ng)('수수료 세부 항목 표기 혼용 없음', str(fee_bad[:4]))

        # ── 2) status.html — 개소·면수 집계 ─────────────────────────────────
        go('status.html', 2500)
        st = pg.evaluate("""() => {
            const t=id=>{const e=document.getElementById(id); return e?e.textContent.trim():null;};
            const v=window.SEOSAN_VERIFY;
            return { count:t('stCount'), cap:t('stCap'), note:t('stKindNote'),
                     kn:t('kindCount-normal'), ko:t('kindCount-official'), kp:t('kindCount-political'),
                     chips:t('statusKindChips'), req:t('statusReqInfo'), stats:t('statusStats'),
                     map:hiddenCheck() };
            function hiddenCheck(){ return null; } }""")
        if st['count'] == '109' and st['cap'] == '607' and (st['kn'], st['ko'], st['kp']) == ('77', '30', '2'):
            ok('status — 개소·정원 집계', '지정게시대 109개소 · 정원 607면 · 일반 77 / 공문전용 30 / 정치행정 2')
        else:
            ng('status — 개소·정원 집계', str(st)[:200])
        caps = pg.evaluate("() => window.SEOSAN_VERIFY.boardCaps()")
        if (caps['normal'], caps['official'], caps['political'], caps['total']) == (575, 30, 2, 607) and \
           (caps['cards']['normal'], caps['cards']['total']) == (81, 113) and \
           (caps['locs']['normal'], caps['locs']['official'], caps['locs']['political'], caps['locs']['all']) == (77, 30, 2, 109):
            ok('실데이터 개소·면수 합계', '일반 81장·575면 / 공문전용 30·30 / 정치행정 2·2 = 113장·607면 · 위치 109개소')
        else:
            ng('실데이터 개소·면수 합계', str(caps)[:220])
        if st['chips'] and '109' in st['chips'] and '77' in st['chips'] and '30' in st['chips'] and '2' in st['chips']:
            ok('status — 구분 필터 칩 개소수', st['chips'].replace('\n', ' '))
        else:
            ng('status — 구분 필터 칩 개소수', str(st['chips']))

        # ── 3) 수수료 세부 항목 (guide-rules·apply·apply-event) ──────────────
        go('guide-rules.html', 900)
        fee = pg.evaluate("""() => {
            const rows = Array.from(document.querySelectorAll('table tr')).map(tr=>tr.innerText.replace(/\\s+/g,' ').trim());
            const body = document.body.innerText.replace(/\\s+/g,' ');
            return { rows: rows.filter(r=>/탈부착|부가세|인지대|10,700/.test(r)).slice(0,6),
                     sum: /탈부착·관리비 7,000원 \\+ 부가세 700원 \\+ 시청 인지대 3,000원 = 10,700원/.test(body),
                     refund: /탈부착·관리비 7,700원\\(부가세 포함\\)/.test(body) }; }""")
        (ok if fee['sum'] and fee['refund'] else ng)('guide-rules — 1매 10,700원 세부 항목·환불 기준', str(fee['rows']))
        for f in ('apply.html', 'apply-event.html'):
            go(f, 900)
            pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
            txt = pg.evaluate("() => document.body.textContent.replace(/\\s+/g,' ')")
            hit = '탈부착·관리비 7,000원 + 부가세 700원 + 시청 인지대 3,000원' in txt
            (ok if hit else ng)('%s — 수수료 세부 항목 통일' % f, '1매 10,700원(탈부착·관리비 7,000원 + 부가세 700원 + 시청 인지대 3,000원)')

        # ── 4) 회차·주차 표기 (적용 화면·선착순 화면) ────────────────────────
        go('apply.html', 1100)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        rd = pg.evaluate("""() => ({ line: (document.getElementById('applyRoundLine')||{}).textContent,
            week: (document.getElementById('applyWeekNow')||{}).textContent })""")
        if rd['line'] and '12월 4주차' in rd['line'] and '12.21 ~ 12.27' in rd['line']:
            ok('apply — 접수 회차 안내(12월 4주차·12.21~12.27)', rd['line'][:80])
        else:
            ng('apply — 접수 회차 안내', str(rd))
        go('first.html', 1100)
        fr = pg.evaluate("() => (document.getElementById('firstRoundLine')||{}).textContent")
        if fr and '12월 3주차' in fr and '12.14' in fr:
            ok('first — 취소분 선착순 회차 안내(12월 3주차)', fr[:80])
        else:
            ng('first — 취소분 선착순 회차 안내', str(fr))

        # ── 5) 지도 — 인라인·기본 펼침·핀 120 ────────────────────────────────
        go('status.html', 3000)
        mp = pg.evaluate("""() => {
            const v = window.SEOSAN_VERIFY, t=id=>{const e=document.getElementById(id); return e?e.textContent.trim():null;};
            return { hidden:(document.getElementById('statusMapBox')||{}).hidden,
                     state:v.mapState(), count:t('statusMapCount'), btn:t('btnStatusMap'),
                     legend: Array.from(document.querySelectorAll('.map-legend .mleg')).map(e=>e.className),
                     hint:t('statusMapHint'), tiles: document.querySelectorAll('#statusMapCanvas img.leaflet-tile').length,
                     bar: (document.getElementById('statusFilterBar')||{}).hidden }; }""")
        if mp['hidden'] is False and mp['state']['markerDom'] == 120 and mp['state']['leaflet']:
            ok('status — 인라인 지도 기본 펼침 · 핀 120개', 'markers %d · tiles %d · %s' % (mp['state']['markerDom'], mp['tiles'], mp['count']))
        else:
            ng('status — 인라인 지도 기본 펼침·핀', str({k: mp[k] for k in ('hidden', 'state', 'count')})[:260])
        if len(mp['legend']) >= 5 and any('mleg-hot' in x for x in mp['legend']) and any('mleg-full' in x for x in mp['legend']):
            ok('status — 지도 범례(구분 3색 + 마감 임박/마감)', ', '.join(mp['legend']))
        else:
            ng('status — 지도 범례', str(mp['legend']))
        (ok if mp['bar'] is False else ng)('status — 필터 바 항상 노출(지도·목록 공통)', 'hidden=%s' % mp['bar'])

        # ── 6) 필터 연동 — 구분·읍면동·요일·검색어 ──────────────────────────
        def snap():
            return pg.evaluate("""() => {
                const v = window.SEOSAN_VERIFY;
                return { pins: document.querySelectorAll('#statusMapCanvas .leaflet-marker-icon').length,
                         cards: document.querySelectorAll('.kind-sec:not(.kind-sec-hidden) .fc-item').length,
                         shown: v.mapState().shown,
                         officialHidden: getComputedStyle(document.querySelector('.kind-sec[data-kind="official"]')).display,
                         politicalHidden: getComputedStyle(document.querySelector('.kind-sec[data-kind="political"]')).display }; }""")

        pg.evaluate("() => document.querySelector('#statusKindChips [data-mapkind=\"normal\"]').click()")
        pg.wait_for_timeout(1200)
        s = snap()
        if s['pins'] == 87 and s['cards'] == 81 and s['officialHidden'] == 'none' and s['politicalHidden'] == 'none':
            ok('구분=일반 — 핀 87·목록 81장 동시 필터', str(s))
        else:
            ng('구분=일반 — 핀·목록 동시 필터', str(s))
        pg.evaluate("() => document.querySelector('#statusKindChips [data-mapkind=\"official\"]').click()")
        pg.wait_for_timeout(900)
        s = snap()
        (ok if s['pins'] == 31 and s['cards'] == 30 else ng)('구분=공문전용 — 핀 31(분리 1곳)·목록 30', str(s))
        pg.evaluate("() => document.querySelector('#statusKindChips [data-mapkind=\"political\"]').click()")
        pg.wait_for_timeout(900)
        s = snap()
        (ok if s['pins'] == 2 and s['cards'] == 2 else ng)('구분=정치행정 — 핀 2·목록 2', str(s))

        pg.evaluate("() => document.querySelector('#statusKindChips [data-mapkind=\"\"]').click()")
        pg.wait_for_timeout(900)
        pg.evaluate("""() => { const s=document.getElementById('statusDong'); s.value='해미면'; s.dispatchEvent(new Event('change',{bubbles:true})); }""")
        pg.wait_for_timeout(1300)
        s = snap()
        if s['pins'] == 6 and s['cards'] == 6:
            ok('읍면동=해미면 — 핀 6·목록 6 동시 필터', str(s))
        else:
            ng('읍면동=해미면 — 핀·목록 동시 필터', str(s))
        pg.screenshot(path='/workspace/evidence/r148_status_map_haemi.png')

        pg.evaluate("""() => { const s=document.getElementById('statusDong'); s.value=''; s.dispatchEvent(new Event('change',{bubbles:true})); }""")
        pg.wait_for_timeout(1000)
        pg.evaluate("() => document.querySelector('#statusDayChips [data-day=\"월\"]').click()")
        pg.wait_for_timeout(1200)
        s = snap()
        (ok if s['pins'] > 0 and s['cards'] > 0 and s['pins'] >= s['cards'] and s['pins'] < 120 else ng)(
            '요일=월요일 — 핀·목록 동시 필터', '핀 %d · 목록 %d' % (s['pins'], s['cards']))

        pg.evaluate("() => document.querySelector('#statusDayChips [data-day=\"\"]').click()")
        pg.wait_for_timeout(900)
        pg.evaluate("""() => { const el=document.getElementById('statusSearch'); el.value='의료원'; el.dispatchEvent(new Event('input',{bubbles:true})); }""")
        pg.wait_for_timeout(1200)
        s = snap()
        if s['pins'] == 2 and s['cards'] == 2:
            ok('검색어=의료원 — 핀 2·목록 2 동시 필터', str(s))
        else:
            ng('검색어=의료원 — 핀·목록 동시 필터', str(s))
        pg.evaluate("""() => { const el=document.getElementById('statusSearch'); el.value=''; el.dispatchEvent(new Event('search',{bubbles:true})); }""")
        pg.wait_for_timeout(1000)

        # ── 7) 핀 클릭 팝업 — 게시대명·총 면수·경쟁률 배지·로드뷰·상세 ────────
        pg.evaluate("() => document.querySelectorAll('#statusMapCanvas .leaflet-marker-icon')[0].click()")
        pg.wait_for_timeout(700)
        pop = pg.evaluate("""() => { const el=document.querySelector('.leaflet-popup-content');
            if (!el) return null;
            return { text: el.innerText.replace(/\\s+/g,' ').trim(),
                     badge: (el.querySelector('.comp-badge')||{}).textContent || '',
                     btns: Array.from(el.querySelectorAll('[data-mappop]')).map(b=>b.textContent.trim()),
                     name: (el.querySelector('.map-pop-name')||{}).textContent || '' }; }""")
        if pop and re.search(r'총 \d+면 · 신청 \d+건', pop['badge']) and '📷 로드뷰' in pop['btns'] and '상세 보기' in pop['btns']:
            ok('핀 팝업 — 게시대명·총 면수·경쟁률 배지·로드뷰·상세 보기', pop['text'][:96])
        else:
            ng('핀 팝업 내용', str(pop)[:260])
        pg.screenshot(path='/workspace/evidence/r148_status_map_popup.png')

        # 상세 보기 → 기존 상세 모달
        pg.evaluate("() => document.querySelector('.leaflet-popup-content [data-mappop=\"detail\"]').click()")
        pg.wait_for_timeout(700)
        det = pg.evaluate("""() => { const m=document.getElementById('modal');
            return { open: !!m && m.classList.contains('open'), title: (document.getElementById('modalTitle')||{}).textContent || '',
                     body: ((document.getElementById('modalBody')||{}).innerText||'').slice(0,60) }; }""")
        (ok if det['open'] and det['title'] else ng)('핀 팝업 [상세 보기] → 게시대 상세 모달', str(det)[:160])
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        pg.wait_for_timeout(300)

        # 로드뷰 → 카카오 로드뷰 팝업 창
        pg.evaluate("() => document.querySelectorAll('#statusMapCanvas .leaflet-marker-icon')[0].click()")
        pg.wait_for_timeout(600)
        try:
            with ctx.expect_page(timeout=5000) as newp:
                pg.evaluate("() => document.querySelector('.leaflet-popup-content [data-mappop=\"road\"]').click()")
            np = newp.value
            url = np.url
            np.close()
            (ok if 'map.kakao.com' in url else ng)('핀 팝업 [📷 로드뷰] → 카카오 로드뷰 창', url[:90])
        except Exception as e:
            ng('핀 팝업 [📷 로드뷰] → 카카오 로드뷰 창', str(e)[:120])
        pg.wait_for_timeout(300)

        # ── 8) 접기/펼치기 ───────────────────────────────────────────────────
        pg.evaluate("() => document.getElementById('btnStatusMap').click()")
        pg.wait_for_timeout(400)
        c1 = pg.evaluate("() => ({ hidden:(document.getElementById('statusMapBox')||{}).hidden, btn:document.getElementById('btnStatusMap').innerText.trim() })")
        pg.evaluate("() => document.getElementById('btnStatusMap').click()")
        pg.wait_for_timeout(1400)
        c2 = pg.evaluate("() => ({ hidden:(document.getElementById('statusMapBox')||{}).hidden, markers:document.querySelectorAll('#statusMapCanvas .leaflet-marker-icon').length })")
        (ok if c1['hidden'] and c2['hidden'] is False and c2['markers'] == 120 else ng)(
            '지도 접기/펼치기 동작', '접힘 %s · 펼침 %s · 핀 %s' % (c1['hidden'], c2['hidden'], c2['markers']))

        # ── 9) 기존 회귀 — 목록 상세 모달·경쟁률 배지·미배정 요약·회원사 표 ──
        d = pg.evaluate("""() => {
            const row = document.querySelector('#kindGrid-normal .fc-item[data-detail]');
            if (!row) return { ok:false };
            row.click(); return { ok:true }; }""")
        pg.wait_for_timeout(600)
        opened = pg.evaluate("() => { const m=document.getElementById('modal'); return !!m && m.classList.contains('open'); }")
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        (ok if d.get('ok') and opened else ng)('status — 목록에서 상세 모달 열림', 'open=%s' % opened)

        go('status.html', 1600)
        pg.evaluate("() => { const b=document.querySelector('#btnKind-normal'); if(b && b.getAttribute('aria-expanded')==='false') b.click(); }")
        pg.wait_for_timeout(700)
        badges = pg.evaluate("""() => { const b=document.querySelector('#kindGrid-normal .comp-badge');
            return { n: document.querySelectorAll('#kindGrid-normal .comp-badge').length, t: b?b.textContent.trim():'' }; }""")
        (ok if badges['n'] > 0 and '총' in badges['t'] else ng)('r147 회귀 — 게시대별 경쟁률 배지', str(badges))

        go('remain.html', 1400)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        rs = pg.evaluate("""() => ({ det: !!document.querySelector('#fcRemainSum details'),
            rows: document.querySelectorAll('#fcRemainSum .rs-table tbody tr').length })""")
        (ok if rs['det'] and rs['rows'] > 0 else ng)('r147 회귀 — 미배정 잔여 요약표', str(rs))

        go('guide-rules.html', 1100)
        gm = pg.evaluate("""() => ({ rows: document.querySelectorAll('#assocDirList tr').length,
            tel: ((document.getElementById('assocDirList')||{}).innerText||'').match(/010-/g) })""")
        (ok if gm['rows'] == 37 and not gm['tel'] else ng)('r147 회귀 — 협회 회원사 37곳(휴대폰 제외)', str(gm))

        go('admin-system.html', 1200)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.setRole('master'); } catch(e){} }")
        pg.wait_for_timeout(500)
        pk = pg.evaluate("""() => ({ el: !!document.getElementById('policyPeakLimit'),
            st: (()=>{ try { return window.SEOSAN_VERIFY.peakLimitState(); } catch(e){ return String(e); } })() })""")
        (ok if pk['el'] else ng)('r147 회귀 — 성수기 매수 제한 정책 스위치', str(pk['st'])[:80])

        # ── 10) 기본 화면 스크린샷 ───────────────────────────────────────────
        go('status.html', 2600)
        pg.screenshot(path='/workspace/evidence/r148_status_map_full.png')

        final_console = list(errors)
        (ok if not final_console and not page_errors else ng)(
            '전체 콘솔 오류·JS 예외 0건', 'console %d · pageerror %d %s' % (len(final_console), len(page_errors), str(final_console[:2])[:200]))
        ctx.close()
        browser.close()
    srv.shutdown()

    passed = [r for r in results if r[0] == 'PASS']
    fails = [r for r in results if r[0] == 'FAIL']
    print('\n  총 %d개 검사 · 통과 %d · 실패 %d' % (len(results), len(passed), len(fails)))
    for r in fails:
        print('   - %s — %s' % (r[1], r[2]))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
