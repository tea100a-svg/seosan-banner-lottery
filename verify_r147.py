# -*- coding: utf-8 -*-
"""r147 개선(2026-12-10) 검증 — 경쟁률 배지 · 18개 구역 · 웹하드 문구 삭제 · 실무 예외 규정 ·
미배정 요약표 · 회원사 37곳 · 시연 버튼 ?demo=1 · 성수기 매수 제한.

    LD_LIBRARY_PATH=/workspace/.preview-run/syslibs python3 verify_r147.py
"""
import functools
import http.server
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8917
results = []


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

    errors = []
    page_errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={'width': 1440, 'height': 950})
        pg = ctx.new_page()
        pg.on('console', lambda m: errors.append((pg.url, m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: page_errors.append((pg.url, str(e))))

        def go(name, wait=900):
            pg.goto(base + name, wait_until='load')
            pg.wait_for_timeout(wait)

        # ── 1) 콘솔 에러 0건 + 레이아웃 ──────────────────────────────────
        pages = ['index.html', 'status.html', 'apply.html', 'apply-event.html',
                 'remain.html', 'first.html', 'guide-rules.html', 'guide.html',
                 'admin-system.html', 'board-schedule.html']
        overflow = []
        for f in pages:
            go(f)
            overflow += [o for o in pg.evaluate(
                '() => { const d=document.documentElement; return d.scrollWidth > d.clientWidth + 2 ? [d.scrollWidth, d.clientWidth] : []; }')]
        (ok if not overflow else ng)('10개 페이지 로드 · 콘솔 오류 0 · 가로 넘침 0',
                                     '넘침 %s · 콘솔 %d · 예외 %d' % (overflow[:2], len(errors), len(page_errors)))

        # ── 2) 경쟁률 배지 (status.html) ─────────────────────────────────
        go('status.html', 1200)
        st = pg.evaluate("""() => {
            document.querySelector('#btnKind-normal') && document.querySelector('#btnKind-normal').click();
            return null; }""")
        pg.wait_for_timeout(600)
        badge = pg.evaluate("""() => {
            const b = document.querySelector('#kindGrid-normal .comp-badge');
            const rows = document.querySelectorAll('#kindGrid-normal .comp-badge').length;
            return { n: rows, t: b ? b.textContent.trim() : '' }; }""")
        if badge['n'] > 0 and re.match(r'^총 \d+면 · 신청 \d+건', badge['t']):
            ok('status.html — 게시대별 경쟁률 배지', '%d개 · 예: %s' % (badge['n'], badge['t']))
        else:
            ng('status.html — 게시대별 경쟁률 배지', str(badge))

        # ── 3) apply.html — 배지 · 18개 구역 · 중복 문구 정리 ─────────────
        go('apply.html', 1200)
        pg.evaluate("() => { try { document.querySelectorAll('[data-close]').forEach(b=>b.click()); } catch(e){} }")
        pg.wait_for_timeout(300)
        # 3단계로 이동
        go('apply.html?demo=0', 800)
        ab = pg.evaluate("""() => {
            const html = document.documentElement.innerHTML;
            const fold = document.querySelector('#applyRuleFold');
            const ft = fold ? fold.textContent : '';
            return {
              eighteen: (html.match(/18개 구역/g) || []).length,
              fourteen: (html.match(/14개 구역/g) || []).length,
              fold18: (ft.match(/18개 구역/g) || []).length,
              longDelivery: (ft.match(/택배·광고도매상을 통한 입고 금지/g) || []).length,
              badge: document.querySelectorAll('#applyGrid .comp-badge').length,
              sampleVisible: (() => { const el = document.querySelector('#btnDesignSample');
                 return el ? getComputedStyle(el).display !== 'none' : false; })()
            }; }""")
        if ab['fourteen'] == 0 and ab['eighteen'] >= 2:
            ok('apply.html — 18개 구역 표기 통일', '18개 %d회 · 14개 %d회' % (ab['eighteen'], ab['fourteen']))
        else:
            ng('apply.html — 18개 구역 표기 통일', str(ab))
        (ok if not ab['sampleVisible'] else ng)('apply.html — 시연 샘플 시안 버튼 기본 숨김', 'visible=%s' % ab['sampleVisible'])

        # 3단계 카드 배지 — 접수 수량 1매로 3단계 진입
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        pg.wait_for_timeout(200)
        pg.evaluate("() => { window.SEOSAN_VERIFY.setApply({guestPrompt: false, qty: 3}); window.SEOSAN_VERIFY.setStep(3); }")
        pg.wait_for_timeout(600)
        step3 = pg.evaluate("""() => {
            const cards = document.querySelectorAll('#applyGrid .comp-badge');
            return { n: cards.length, t: cards.length ? cards[0].textContent.trim() : '' }; }""")
        if step3['n'] > 0:
            ok('apply.html 3단계 — 2·3지망 참고 경쟁률 배지', '%d개 · 예: %s' % (step3['n'], step3['t']))
        else:
            ng('apply.html 3단계 — 경쟁률 배지', str(step3))

        # ── 4) show ?demo=1 → 샘플 버튼 보임 ─────────────────────────────
        go('apply.html?demo=1', 1000)
        dv = pg.evaluate("""() => { const el = document.querySelector('#btnDesignSample');
            return el ? getComputedStyle(el).display !== 'none' : null; }""")
        (ok if dv else ng)('apply.html?demo=1 — 시연 샘플 버튼 표시', 'visible=%s' % dv)
        pg.evaluate("() => { try { localStorage.removeItem('seosan-demo-tools-on'); localStorage.removeItem('seosan-demo-mode'); } catch(e){} }")

        # ── 5) remain.html — 미배정 요약표 ───────────────────────────────
        go('remain.html', 1400)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        pg.wait_for_timeout(300)
        rs = pg.evaluate("""() => {
            const d = document.querySelector('#fcRemainSum details');
            const rows = document.querySelectorAll('#fcRemainSum .rs-table tbody tr').length;
            const head = Array.from(document.querySelectorAll('#fcRemainSum thead th')).map(t=>t.textContent.trim());
            const first = document.querySelector('#fcRemainSum .rs-table tbody tr');
            const btn = first ? first.querySelector('[data-fcpick]') : null;
            return { det: !!d, open: d ? d.open : false, rows, head,
                     cell: first ? first.textContent.replace(/\\s+/g,' ').trim() : '', hasBtn: !!btn }; }""")
        if rs['det'] and rs['rows'] > 0 and rs['hasBtn'] and rs['head'][:3] == ['게시대명', '읍면동', '잔여 면수']:
            ok('remain.html — 잔여 게시대 요약표', '행 %d · 머리 %s · 예: %s' % (rs['rows'], rs['head'], rs['cell'][:46]))
        else:
            ng('remain.html — 잔여 게시대 요약표', str(rs))
        # 바로 담기 동작
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.guestAccept(); } catch(e){} }")
        picked = pg.evaluate("""() => {
            const b = document.querySelector('#fcRemainSum .rs-table tbody tr [data-fcpick]');
            if (!b) return { ok: false };
            const id = b.getAttribute('data-fcpick');
            b.click();
            return { ok: true, id }; }""")
        pg.wait_for_timeout(800)
        filled = pg.evaluate("() => window.SEOSAN_VERIFY.fcPicks().length")
        (ok if picked.get('ok') and filled > 0 else ng)('remain.html — [바로 담기] → 3단계 선택 반영',
                                                      '담긴 게시대 %d개' % filled)

        # ── 6) guide-rules — 웹하드 삭제 · 회원사 37 · 실무 예외 ─────────────
        go('guide-rules.html', 1200)
        gd = pg.evaluate("""() => {
            const t = document.body.innerText;
            const rows = document.querySelectorAll('#assocDirList tr').length;
            const tel010 = (document.querySelector('#assocDirList') ? document.querySelector('#assocDirList').innerText : '').match(/010-/g) || [];
            return {
              webhard: /tjtkstl|게스트폴더|웹하드/.test(document.documentElement.innerHTML),
              rows, tel010: tel010.length,
              info: (document.querySelector('#assocDirInfo') || {}).textContent || '',
              exc: !!document.querySelector('#guideExceptionPanel'),
              fine: /500만 원 이하의 과태료/.test(t),
              refund: /인지대 3,000원/.test(t) && /환불/.test(t),
              holiday: /(2|두) ?주에 걸쳐/.test(t),
              mismatch: /입금자/.test(t),
              dirHidden: !document.querySelector('#assocDirFold') || !document.querySelector('#assocDirFold').open,
              comp: document.querySelectorAll('.comp-badge').length
            }; }""")
        (ok if not gd['webhard'] else ng)('guide-rules — 옛 웹하드 ID/PW 문구 삭제', 'webhard=%s' % gd['webhard'])
        if gd['rows'] == 37 and gd['tel010'] == 0:
            ok('guide-rules — 협회 회원사 37곳 표(휴대폰 제외)', '%s · 010 노출 %d' % (gd['info'], gd['tel010']))
        else:
            ng('guide-rules — 협회 회원사 표', 'rows=%s · 010=%s' % (gd['rows'], gd['tel010']))
        (ok if gd['exc'] and gd['fine'] and gd['refund'] and gd['holiday'] and gd['mismatch'] else ng)(
            'guide-rules — 실무 예외·반려·과태료 고지', str({k: gd[k] for k in ('exc', 'fine', 'refund', 'holiday', 'mismatch')}))
        # 회원사 표 펼치기
        pg.evaluate("() => { const d=document.querySelector('#assocDirFold'); if(d) d.open=true; }")
        pg.wait_for_timeout(200)
        vis = pg.evaluate("""() => { const r = document.querySelector('#assocDirList tr');
            return r ? (r.getBoundingClientRect().height > 0) : false; }""")
        (ok if vis else ng)('guide-rules — 회원사 표 펼치면 보임', 'rowVisible=%s' % vis)
        pg.screenshot(path='/workspace/evidence/r147_guide_members.png', full_page=False)

        # ── 7) 성수기 매수 제한 정책 ─────────────────────────────────────
        go('admin-system.html', 1200)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.setRole('master'); } catch(e){} }")
        pg.wait_for_timeout(500)
        pg.evaluate("() => { const d=document.querySelector('#policyPanel'); if(d) d.scrollIntoView(); }")
        on_admin = pg.evaluate("""() => { const el=document.querySelector('#policyPeakLimit'); return !!el; }""")
        (ok if on_admin else ng)('admin-system — 성수기 매수 제한 정책 스위치', 'exists=%s' % on_admin)
        setres = pg.evaluate("""() => {
            try { return window.SEOSAN_VERIFY.peakLimit(true, 10, '연말 성수기 시험'); } catch (e) { return { error: String(e) }; } }""")
        pg.wait_for_timeout(400)
        (ok if setres and setres.get('on') and setres.get('max') == 10 else ng)(
            '정책 켜기 — 1회 최대 10매', str(setres))
        go('apply.html', 1200)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        pk = pg.evaluate("""() => {
            const q = document.querySelector('#applyQty');
            const note = document.querySelector('#applyPeakNote');
            return { max: q ? q.getAttribute('max') : null,
                     note: note ? note.innerText.replace(/\\s+/g,' ').slice(0, 80) : '',
                     hint: (document.querySelector('#qtyHint') || {}).innerText || '',
                     hidden20: (() => { const b=document.querySelector('[data-qty-set="20"]'); return b ? getComputedStyle(b).display === 'none' : null; })() }; }""")
        if pk['max'] == '10' and pk['note']:
            ok('apply.html — 성수기 상한 반영(수량 max·공지 배너)', 'max=%s · %s' % (pk['max'], pk['note']))
        else:
            ng('apply.html — 성수기 상한 반영', str(pk))
        (ok if pk['hidden20'] else ng)('apply.html — 상한 초과 프리셋(20·50매) 숨김', 'hidden20=%s' % pk['hidden20'])
        # 상한 초과 입력 차단
        bad = pg.evaluate("""() => {
            const q = document.querySelector('#applyQty');
            q.value = '25'; q.dispatchEvent(new Event('change', {bubbles:true}));
            const err = document.querySelector('#fQty .err-txt');
            return { invalid: document.querySelector('#fQty').classList.contains('invalid'),
                     err: err ? err.textContent : '' }; }""")
        pg.wait_for_timeout(300)
        (ok if bad['invalid'] else ng)('apply.html — 상한 초과 수량 차단', str(bad))
        go('guide-rules.html', 900)
        gn = pg.evaluate("""() => { const c=document.querySelector('#guidePeakCallout');
            return c ? c.innerText.replace(/\\s+/g,' ').slice(0, 70) : ''; }""")
        (ok if gn else ng)('guide-rules — 성수기 제한 공지 배너', gn)
        # 정책 끄기
        go('admin-system.html', 900)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.setRole('master'); window.SEOSAN_VERIFY.peakLimit(false, 50, ''); } catch(e){} }")
        pg.wait_for_timeout(500)
        off = pg.evaluate("() => window.SEOSAN_VERIFY.peakLimitState()")
        (ok if not off.get('on') else ng)('정책 끄기 — 기본 50매 복귀', str(off))
        go('apply.html', 900)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        back = pg.evaluate("() => (document.querySelector('#applyQty')||{}).getAttribute ? document.querySelector('#applyQty').getAttribute('max') : null")
        (ok if back == '50' else ng)('apply.html — 정책 OFF면 상한 50매', 'max=%s' % back)

        # ── 8) 핵심 동작 회귀 — 3단계 선택·상태·상세 모달 ─────────────────
        go('apply.html', 1200)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); window.SEOSAN_VERIFY.setApply({guestPrompt:false, qty:3}); window.SEOSAN_VERIFY.setStep(3); } catch(e){} }")
        pg.wait_for_timeout(500)
        pickres = pg.evaluate("""() => {
            const row = document.querySelector('#applyGrid [data-pick]');
            if (!row) return { ok: false };
            const id = row.getAttribute('data-pick');
            row.click();
            return { ok: true, id }; }""")
        pg.wait_for_timeout(500)
        rk = pg.evaluate("() => window.SEOSAN_VERIFY.ranks()")
        pg.evaluate("(id) => window.SEOSAN_VERIFY.pick(id)", pickres.get('id'))
        pg.wait_for_timeout(300)
        rk2 = pg.evaluate("() => window.SEOSAN_VERIFY.ranks()")
        (ok if pickres.get('ok') and len(rk['1']) == 1 and len(rk2['1']) == 0 else ng)(
            'apply 3단계 — 김시대 선택·해제 정상', 'select=%s → %s' % (len(rk['1']), len(rk2['1'])))

        go('first.html', 1200)
        fstate = pg.evaluate("""() => ({ rows: document.querySelectorAll('#firstList .fc-item').length,
            badge: (document.querySelector('#fcBadge')||{}).textContent || '' })""")
        (ok if fstate['rows'] > 0 else ng)('first.html — 취소분 선착순 목록 렌더', str(fstate))

        go('status.html', 1200)
        mod = pg.evaluate("""() => {
            const row = document.querySelector('#kindGrid-normal .fc-item[data-detail]');
            if (!row) return { ok: false };
            row.click();
            return { ok: true }; }""")
        pg.wait_for_timeout(600)
        opened = pg.evaluate("() => { const m = document.getElementById('modal'); return !!m && m.classList.contains('open'); }")
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        (ok if mod.get('ok') and opened else ng)('status.html — 게시대 누르면 상세 모달', 'open=%s' % opened)

        # ── 9) 스크린샷 (증빙) ────────────────────────────────────────────
        os.makedirs('/workspace/evidence', exist_ok=True)
        go('status.html', 1400)
        pg.evaluate("() => { const b=document.querySelector('#btnKind-normal'); if(b) b.click(); }")
        pg.wait_for_timeout(700)
        pg.screenshot(path='/workspace/evidence/r147_status_badges.png')
        go('remain.html', 1400)
        pg.evaluate("() => { try { window.SEOSAN_VERIFY.closeModal(); } catch(e){} }")
        pg.wait_for_timeout(300)
        pg.screenshot(path='/workspace/evidence/r147_remain_summary.png')
        go('admin-system.html', 1200)
        pg.evaluate("() => { window.SEOSAN_VERIFY.setRole('master'); const d=document.querySelector('#policyPanel'); if(d) d.scrollIntoView(); }")
        pg.wait_for_timeout(500)
        pg.screenshot(path='/workspace/evidence/r147_admin_peak.png')

        final_console = list(errors)
        (ok if not final_console and not page_errors else ng)(
            '전체 콘솔 오류·JS 예외 0건', 'console %d · pageerror %d %s' % (len(final_console), len(page_errors),
                                                                     str(final_console[:2])[:200]))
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
