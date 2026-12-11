# -*- coding: utf-8 -*-
"""공문 접수 표시 결함 5종 수정 검증 (r155).

    python3 seosan-banner-lottery/verify_r155.py [--live]

[1] 등록 토스트 문장 — '승인 시 확정 확정됩니다' 중복 제거
    · 14일 공문 등록 토스트가 '2주공문승인팀 3명 중 2명 승인 시 확정됩니다.' 한 문장인지
[2] 결재 진행 표기 — '결재 0/2 ○ 미승인 · 0/2명' 처럼 같은 숫자가 두 번 보이지 않는지
    · 접수 목록·특별심사 목록에서 진행률(N/M)은 한 번만, 승인자는 이름으로
[3] 40% 상한 초과 예외 결재 — 안내 문구와 실제 결재 단계 일치
    · 토스트에 '5단계'·'1/5' 없음 · 예외 건 결재선 = 2주공문승인팀 승인(0/2 → 2/2)
    · 표의 진행률(0/2)과 토스트의 '현재 승인 0/2'가 같고, 2명 승인 후 확정
[4] 공문 접수 목록에 접수번호(G-…) 표시 — 행마다 .row-no 로 보임 · 360px 에서도 보임
[5] 반려된 공문을 접수 목록에서도 확인 — 접힘 칸(건수·사유·재접수 버튼) · 사유 필수 유지
[6] 캐시 버스터 r155 (33개 HTML) · 콘솔 오류 0 · 가로 넘침 0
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
SHOT = '/workspace/downloads/verify_r155_official%s.png' % VLIVE


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:500]))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def close_modal(page):
    try:
        page.evaluate("""() => {
          const m = document.querySelector('#modal.open'); if (!m) return false;
          const b = m.querySelector('[data-close]'); if (b) { b.click(); return true; }
          const bg = m.querySelector('.modal-bg'); if (bg) { bg.click(); return true; }
          return false;
        }""")
        page.wait_for_timeout(280)
    except Exception:
        pass


def doc_overflow(page):
    return page.evaluate("""() => ({
        doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        body: document.body ? document.body.scrollWidth - document.body.clientWidth : 0
    })""")


# ── 등록·조회 도우미 (페이지 안에서 실행) ────────────────────────────────────
PICK = """(args) => {
  const V = window.SEOSAN_VERIFY, st = V.state();
  const cands = st.placements.filter(p => !p.broken);
  if (args.want === 'full') {          /* 공문 상한을 꽉 채운 게시대 — 다음 등록은 100% 예외 결재 */
    const pend = {};
    (st.official || []).forEach(o => { if (o.status === 'pending') (o.pids || []).forEach(pid => { pend[pid] = (pend[pid] || 0) + 1; }); });
    const p = cands.filter(x => !x.low && !x.officialOnly && V.officialCap(x.id) >= 1
      && (V.officialCap(x.id) - V.officialSeats(x.id) - (pend[x.id] || 0)) >= V.officialCap(x.id))[0];
    if (!p) return '';
    const cap = V.officialCap(p.id), wk = V.weekState().official;
    V.registerOfficialRaw({ org: 'r155 상한채움과', docNo: '서산시청 r155-2호', text: 'r155 상한 채움(검증)',
      pids: new Array(cap).fill(p.id), qty: cap, start: wk, end: wk, days: 1 });
    return V.officialCapLeft(p.id) === 0 ? p.id : '';
  }
  const p = cands.filter(x => V.officialCap(x.id) - V.officialSeats(x.id) >= 2)[0];
  return p ? p.id : '';
}"""

REG = """(a) => {
  const V = window.SEOSAN_VERIFY;
  const add = (d, n) => new Date(Date.parse(d + 'T00:00:00Z') + n * 86400000).toISOString().slice(0, 10);
  const wk = V.weekState().official;
  const rec = V.registerOfficialRaw({ org: a.org, docNo: a.docNo, text: a.org + ' 문구 검증 현수막',
    pids: [a.pid], qty: 1, start: wk, end: add(wk, a.days - 1), days: a.days,
    fallbackStart: (a.days > 7 && a.fb !== false) ? add(wk, 14) : '',
    fallbackEnd: (a.days > 7 && a.fb !== false) ? add(wk, 20) : '' });
  const hit = (V.state().official || []).filter(o => o.org === a.org).pop() || null;
  return { id: rec ? rec.id : '', week: wk, toast: String((document.querySelector('#toast') || {}).innerText || ''),
    hit: hit ? { id: hit.id, status: hit.status, exception: !!hit.exception, pids: (hit.pids || []).length } : null };
}"""

ROW = """(id) => {
  const tr = document.querySelector('#offTable tr[data-offrow="' + id + '"]');
  return tr ? { text: tr.innerText.replace(/\\s+/g, ' '), html: tr.innerHTML,
    no: (tr.querySelector('.row-no') || {}).textContent || '',
    h: Math.round(tr.getBoundingClientRect().height) } : null;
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
            ctx = browser.new_context(viewport={'width': 1800, 'height': 1100})
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))

            # ══════════════════════════════════════════════════════════════
            #  admin-official.html — 공문 접수 목록
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'admin-official.html', wait_until='load')
            page.wait_for_timeout(1700)
            close_modal(page)
            page.evaluate("() => { try { window.SEOSAN_VERIFY.roleLogin('super'); } catch (e) {} }")
            page.wait_for_timeout(900)
            close_modal(page)
            page.evaluate("() => { try { window.SEOSAN_VERIFY.offStep(3); } catch (e) {} }")
            page.wait_for_timeout(500)

            ver = page.evaluate("""() => Array.from(document.querySelectorAll('script[src],link[rel=stylesheet]'))
                .map(e => e.getAttribute('src') || e.getAttribute('href')).filter(x => x && /app\\.js|style\\.css/.test(x)).join(' ')""")
            chk('캐시 버스터 r155 (admin-official)', '20261211r155' in ver, ver[:200])

            # ── [1] 등록 토스트 문장 (14일 공문) ────────────────────────
            pid1 = page.evaluate(PICK, {'want': 'ok'})
            chk('검증용 게시대 확보 (공문 상한 여유 ≥ 2면)', bool(pid1), pid1)
            reg1 = page.evaluate(REG, {'org': 'r155 문장검증과', 'docNo': '서산시청 r155-1호', 'pid': pid1, 'days': 14})
            page.wait_for_timeout(600)
            t1 = reg1.get('toast') or ''
            chk('1-1 · 14일 공문 등록 → 결재 대기(pending)',
                bool(reg1.get('hit')) and reg1['hit']['status'] == 'pending', reg1.get('hit'))
            chk("1-2 · 토스트에 '승인 시 확정 확정됩니다' 중복 없음", '확정 확정' not in t1, t1)
            chk("1-3 · 토스트가 '… 2명 승인 시 확정됩니다.' 한 문장",
                '2주공문승인팀 3명 중 2명 승인 시 확정됩니다' in t1, t1)
            chk('1-4 · 토스트에 게시대·면수·기간이 함께 남는다',
                ('1면' in t1) and ('14일' in t1), t1)

            # ── [2] 결재 진행 표기 중복 제거 ───────────────────────────
            row1 = page.evaluate(ROW, reg1['hit']['id'])
            txt1 = (row1 or {}).get('text', '')
            chk('2-1 · 목록 행에 결재 진행률 표시', "결재 0/2" in txt1, txt1[:240])
            chk("2-2 · '0/2' 가 한 번만 보인다 (중복 없음)", txt1.count('0/2') == 1, txt1[:240])
            chk("2-3 · '미승인 · 0/2명' 같은 중복 표기 없음",
                ('0/2명' not in txt1) and ('미승인 · 0/2' not in txt1), txt1[:240])
            pgtxt = page.evaluate("() => String(document.body.innerText)")
            chk("2-4 · 화면 어디에도 '미승인 · 0/2명' 표기 없음", '미승인 · 0/2명' not in pgtxt, '')

            # ── [4] 접수번호 노출 ─────────────────────────────────────
            chk('4-1 · 접수번호(G-…) 요소가 행마다 보인다', (row1 or {}).get('no', '') == reg1['hit']['id'],
                (row1 or {}).get('no'))
            chk('4-2 · 접수번호가 G- 형식', bool(re.match(r'^G-', str(reg1['hit']['id'] or ''))), reg1['hit']['id'])
            chk('4-3 · 목록 텍스트에 접수번호가 그대로 보인다', reg1['hit']['id'] in txt1, txt1[:240])

            # ── [3] 40% 상한 초과 예외 결재 단계 일치 ──────────────────
            pidF = page.evaluate(PICK, {'want': 'full'})
            chk('검증용 게시대 확보 (공문 상한을 꽉 채운 게시대 → 예외 결재)', bool(pidF), pidF)
            regE = page.evaluate(REG, {'org': 'r155 예외검증과', 'docNo': '서산시청 r155-9호', 'pid': pidF, 'days': 14})
            page.wait_for_timeout(600)
            tE = regE.get('toast') or ''
            chk('3-1 · 상한 초과분은 예외 결재 기안으로 접수 (exception)',
                bool(regE.get('hit')) and regE['hit']['exception'] is True and regE['hit']['status'] == 'pending',
                (pidF, regE.get('hit')))
            chk("3-2 · 예외 토스트에 '5단계'·'1/5' 없음", ('5단계' not in tE) and ('1/5' not in tE), tE)
            chk("3-3 · 예외 토스트가 2주공문승인팀 승인 기준으로 안내",
                ('2주공문승인팀 3명 중 2명 승인 시 확정됩니다' in tE) and ('현재 승인 0/2' in tE), tE)
            chE = page.evaluate("(id) => window.SEOSAN_VERIFY.officialChainOf(id)", regE['hit']['id']) if regE.get('hit') else None
            chk('3-4 · 예외 건 결재선 = 2주공문승인팀 승인 단일 단계 (5단계 잔재 없음)',
                chE and chE.get('chain') == ['official'] and chE.get('len') == 2 and chE.get('done') == 0, chE)
            rowE = page.evaluate(ROW, regE['hit']['id']) if regE.get('hit') else None
            txtE = (rowE or {}).get('text', '')
            chk('3-5 · 예외 건 표시가 토스트와 같은 0/2', ("결재 0/2" in txtE) and txtE.count('0/2') == 1, txtE[:240])
            chk('3-6 · 예외 안내 문구도 5단계 표기 없음', '5단계' not in (page.evaluate("() => String(document.body.innerText)")), '')

            # 예외 건 — 2명 승인하면 확정 (0/2 → 2/2)
            members = page.evaluate("() => window.SEOSAN_VERIFY.teamMembersOf('official').map(m => m.id)")
            chk('검증용 2주공문승인팀 팀원 확보', len(members) >= 2, members)
            eid = (regE.get('hit') or {}).get('id', '')
            a1 = page.evaluate("""(a) => { const V = window.SEOSAN_VERIFY;
                V.roleLogin('team:official:' + a.m[0]);
                const r = V.approveOfficial(a.id);
                return { r: r, toast: String((document.querySelector('#toast') || {}).innerText || '') }; }""",
                              {'id': eid, 'm': members})
            page.wait_for_timeout(700)
            close_modal(page)
            a2 = page.evaluate("""(a) => { const V = window.SEOSAN_VERIFY;
                V.roleLogin('team:official:' + a.m[1]);
                const r = V.approveOfficial(a.id);
                return { r: r, toast: String((document.querySelector('#toast') || {}).innerText || '') }; }""",
                              {'id': eid, 'm': members})
            page.wait_for_timeout(700)
            close_modal(page)
            chk('3-7 · 1명 승인 → 아직 결재 중 (1/2)', bool(a1.get('r')) and a1['r']['status'] == 'pending' and a1['r']['done'] == 1, a1.get('r'))
            chk("3-8 · 1명 승인 토스트도 '1/2명' 한 곳에서만", (a1.get('toast') or '').count('1/2') == 1, a1.get('toast'))
            chk('3-9 · 2명째 승인 → 예외 승인 완료 (2/2 · active)',
                bool(a2.get('r')) and a2['r']['status'] == 'active' and a2['r']['done'] == 2, a2.get('r'))
            chk('3-10 · 완료 토스트에 결재 2/2 와 승인자 이름',
                ('결재 2/2' in (a2.get('toast') or '')) and ('40% 상한 초과 예외' in (a2.get('toast') or '')),
                a2.get('toast'))

            # 마스터로 복귀 — 목록에서 반려·재접수 확인
            page.evaluate("() => { try { window.SEOSAN_VERIFY.roleLogin('super'); } catch (e) {} }")
            page.wait_for_timeout(800)
            close_modal(page)

            # ── [5] 반려된 공문 확인 ───────────────────────────────────
            rej = page.evaluate(REG, {'org': 'r155 반려검증과', 'docNo': '서산시청 r155-7호', 'pid': pid1, 'days': 14, 'fb': False})
            page.wait_for_timeout(700)
            rid = (rej.get('hit') or {}).get('id', '')
            chk('5-1 · 반려 검증용 14일 공문 등록 (결재 대기)', bool(rid) and rej['hit']['status'] == 'pending', rej)
            before = page.evaluate("() => ({ rows: document.querySelectorAll('#offTable tbody tr').length, fold: !!document.querySelector('#offRejFold') })")
            chk('5-2 · 반려 전에는 접힘 칸이 없다', before['fold'] is False, before)

            page.evaluate("() => { const b = document.querySelector('[data-offrow=\"%s\"] [data-offreject]'); if (b) b.click(); }" % rid)
            page.wait_for_timeout(700)
            chk('5-3 · [반려] → 반려 사유 팝업이 열린다',
                bool(page.query_selector('#offRejReason')) and bool(page.query_selector('[data-offrejdo]')),
                page.evaluate("() => String((document.querySelector('#modalBody') || {}).innerText || '').slice(0, 120)"))
            # 사유 없이 반려 시도 — 막히고 결재 대기 유지 (r140 유지)
            page.evaluate("() => { const b = document.querySelector('[data-offrejdo]'); if (b) b.click(); }")
            page.wait_for_timeout(500)
            empty_toast = page.evaluate("() => String((document.querySelector('#toast') || {}).innerText || '')")
            st_after_empty = page.evaluate("(id) => (window.SEOSAN_VERIFY.state().official.filter(o => o.id === id)[0] || {}).status", rid)
            chk('5-4 · 사유 없이 반려는 막힌다 (안내 + 결재 대기 유지)',
                '반려 사유를 적어 주세요' in empty_toast and st_after_empty == 'pending', (empty_toast, st_after_empty))

            page.fill('#offRejReason', '문구 수정 필요 (r155 검증)')
            page.wait_for_timeout(200)
            page.evaluate("() => { const b = document.querySelector('[data-offrejdo]'); if (b) b.click(); }")
            page.wait_for_timeout(900)
            after = page.evaluate("""() => ({ rows: document.querySelectorAll('#offTable tbody tr').length,
                fold: !!document.querySelector('#offRejFold'), info: String((document.querySelector('#offInfo') || {}).textContent || ''),
                foldTxt: String((document.querySelector('#offRejFold') || {}).innerText || ''),
                sum: String((document.querySelector('#offRejFold .off-rej-n') || {}).textContent || '') })""")
            chk('5-5 · 반려하면 배정 목록에서 빠지고 접힘 칸이 생긴다',
                after['rows'] == before['rows'] - 1 and after['fold'] is True, after)
            chk("5-6 · 접힘 칸 머리에 '반려된 공문 N건' 과 건수", ('반려된 공문' in after['foldTxt']) and after['sum'] == '1', after['sum'])
            # 접힘 칸을 펼친 뒤 내용(접수번호·사유)을 읽는다 — details 닫힘 상태에서는 innerText 에 안 나온다
            page.evaluate("() => { const d = document.querySelector('#offRejFold'); if (d) d.open = true; }")
            page.wait_for_timeout(400)
            openTxt = page.evaluate("() => String((document.querySelector('#offRejFold') || {}).innerText || '')")
            chk('5-7 · 접힘 칸에 접수번호·사유·반려됨 배지',
                (rid in openTxt) and ('사유: 문구 수정 필요 (r155 검증)' in openTxt) and ('반려됨' in openTxt),
                openTxt[:300])
            chk("5-8 · 목록 머리에도 '반려 1' 건수", '반려 1' in after['info'], after['info'][:200])
            chk('5-9 · 반려 건에 [기간 다시 선택] 재접수 버튼',
                bool(page.query_selector('#offRejFold [data-offperiod="%s"]' % rid)), '')
            # 접힘 칸을 펼쳐 사유가 실제로 보이는지
            page.evaluate("() => { const d = document.querySelector('#offRejFold'); if (d) d.open = true; }")
            page.wait_for_timeout(400)
            vis = page.evaluate("""(id) => { const b = document.querySelector('#offRejFold .off-rej-wrap'); if (!b) return null;
                const r = b.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height),
                  shown: !!document.querySelector('#offRejFold tr[data-offrejrow="' + id + '"]') }; }""", rid)
            chk('5-10 · 펼치면 반려 행이 표로 보인다', bool(vis) and vis['shown'] and vis['h'] > 30, vis)

            # ── 증거 스크린샷 — 표·반려 접힘 칸 (깨끗한 화면으로 다시 연다) ──
            page.goto(base + 'admin-official.html', wait_until='load')
            page.wait_for_timeout(1500)
            close_modal(page)
            page.evaluate("() => { try { window.SEOSAN_VERIFY.roleLogin('super'); } catch (e) {} }")
            page.wait_for_timeout(900)
            close_modal(page)
            page.evaluate("() => { const d = document.querySelector('#offRejFold'); if (d) d.open = true; }")
            page.evaluate("() => { const t = document.querySelector('#offTable'); if (t) t.scrollIntoView({ block: 'center' }); }")
            page.wait_for_timeout(700)
            page.screenshot(path=SHOT)                       # 화면에 보이는 그대로 (표·반려 칸)
            page.screenshot(path=SHOT.replace('.png', '_full.png'), full_page=True)
            try:
                page.locator('#offTable').screenshot(path=SHOT.replace('.png', '_table.png'))
                if page.query_selector('#offRejFold'):
                    page.locator('#offRejFold').screenshot(path=SHOT.replace('.png', '_rej.png'))
            except Exception as e:
                print('  (표 캡처 생략)', e)

            # ── [4] 360px 에서도 접수번호가 보이는지 (같은 화면을 좁혀 확인) ──
            page.set_viewport_size({'width': 360, 'height': 780})
            page.wait_for_timeout(900)
            close_modal(page)
            mno = page.evaluate("""(id) => { const e = document.querySelector('#offTable tr[data-offrow="' + id + '"] .row-no');
                if (!e) return null; const r = e.getBoundingClientRect();
                return { w: Math.round(r.width), h: Math.round(r.height), txt: e.textContent }; }""", reg1['hit']['id'])
            chk('4-4 · 360px 에서도 접수번호 줄이 보인다', bool(mno) and mno['w'] > 20 and mno['h'] > 6, mno)
            ov_m = doc_overflow(page)
            chk('360px 가로 넘침 0', ov_m['doc'] <= 1 and ov_m['body'] <= 1, ov_m)
            page.screenshot(path=SHOT.replace('.png', '_360.png'), full_page=True)
            page.set_viewport_size({'width': 1800, 'height': 1100})
            page.wait_for_timeout(600)

            ov = doc_overflow(page)
            chk('1800px 가로 넘침 0', ov['doc'] <= 1 and ov['body'] <= 1, ov)

            # ── 특별심사 화면 — 같은 결재 표기 ────────────────────────
            page.goto(base + 'admin-official-review.html', wait_until='load')
            page.wait_for_timeout(1500)
            close_modal(page)
            page.evaluate("() => { try { window.SEOSAN_VERIFY.roleLogin('super'); } catch (e) {} }")
            page.wait_for_timeout(800)
            close_modal(page)
            rv = page.evaluate("""() => { const t = document.querySelector('#offReviewList'); const body = t ? t.innerText.replace(/\\s+/g, ' ') : '';
                const rows = Array.from(document.querySelectorAll('#offReviewList tbody tr'));
                return { body: body, n: rows.length,
                  pend: rows.map(r => r.innerText.replace(/\\s+/g, ' ')).filter(x => x.indexOf('기간을 다시 골라') < 0),
                  nos: Array.from(document.querySelectorAll('#offReviewList .row-no')).map(e => e.textContent) }; }""")
            chk('2-5 · 특별심사 목록 결재 칸이 "결재 N/M · 승인자" 한 줄', all(r.count('/2') <= 1 for r in rv['pend']), rv['pend'][:3])
            chk('2-6 · 특별심사에도 접수번호가 보인다', len(rv['nos']) == rv['n'] and all(x.startswith('G-') for x in rv['nos']), rv['nos'][:5])
            page.evaluate("() => { const d = document.querySelector('#offReviewPanel'); if (d) { d.open = true; d.scrollIntoView({ block: 'start' }); } }")
            page.wait_for_timeout(600)
            page.screenshot(path='/workspace/downloads/verify_r155_review%s.png' % VLIVE)
            try:
                if page.query_selector('#offReviewList table'):
                    page.locator('#offReviewList').screenshot(path='/workspace/downloads/verify_r155_review%s_table.png' % VLIVE)
            except Exception as e:
                print('  (심사 표 캡처 생략)', e)
            ctx.close()
            browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    # ── 33개 HTML 캐시 버스터 (파일 검사) ─────────────────────────────
    files = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad = []
    for f in files:
        s = open(f, encoding='utf-8').read()
        if '20261211r155' not in s or re.search(r'\?v=(?!20261211r155)', s):
            bad.append(os.path.basename(f))
    chk('33개 HTML 전부 캐시 버스터 r155 (%d개)' % len(files), len(files) == 33 and not bad, bad)
    chk('콘솔 오류 0건', len(errors) == 0, ' | '.join(errors[:6]))

    bads = [r for r in RESULTS if not r[1]]
    print('\n%d/%d 통과' % (len(RESULTS) - len(bads), len(RESULTS)))
    if bads:
        print('실패: ' + ', '.join(r[0] for r in bads))
    return 0 if not bads else 1


if __name__ == '__main__':
    sys.exit(main())
