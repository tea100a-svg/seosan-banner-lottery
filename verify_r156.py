# -*- coding: utf-8 -*-
"""r156 수정 검증 — 표 버튼 한 줄 · 결재 표기 · 지도 팝업 접수 · 대리결재 기록 · 인쇄 4종.

    python3 seosan-banner-lottery/verify_r156.py [--live]

[1] 표 안 버튼 한 줄 — admin-loc '📦 입고확인' 이 '입고확 / 인' 으로 꺾이지 않는다
    · 1280·1440·1800·1920 폭에서 버튼 글자가 한 줄 · 칸 밖으로 넘치지 않음 · 본문 가로 넘침 0
[2] 다른 표 버튼도 같은 규칙 (전 페이지 표 버튼 글자 줄 수 = 1 · 칸 넘침 0)
[3] 특별심사 승인 현황 '○ 미승인' 한 줄 (결재 0/2 · ○ 미승인 — '0/2명' 없음)
[4] 정치행정 승인 현황 — '○ 미승인 · 0/2명' → 배지(결재 N/M) + 이름만
[5] status.html 지도 핀 팝업 [접수] — 접수 중인 회차에만 (지난 게시 주에는 없음)
[6] 대리결재 감사 로그에 실제 누른 직원 이름 · 부재 결재권자 후보에서 본인 제외
[7] 인쇄 — 게첨 확인서(사진)·게시위치 백지 → 정상 / 접수대장·추첨결과 빈 장 0 / 별지 일괄 118장
[8] 캐시 버스터 r156 (33개 HTML) · 콘솔·페이지 오류 0

종료 코드 0 = 전 항목 통과, 1 = 실패.
"""
import functools
import glob
import http.server
import io
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = BASE if os.path.exists(os.path.join(BASE, 'admin-loc.html')) else os.path.join(BASE, 'multipage')
CHROME = '/workspace/.preview-run/chrome-headless-shell'
os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')

LIVE = '--live' in sys.argv
LIVE_BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
VLIVE = '_live' if LIVE else ''
RESULTS = []
SHOT = '/workspace/downloads/verify_r156' + VLIVE


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:400]))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


# ── 공통 브라우저 도우미 ─────────────────────────────────────────────────────
BTN_LINES = """(sel) => {
  const out = [];
  document.querySelectorAll(sel).forEach(b => {
    const cs = getComputedStyle(b);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !b.getBoundingClientRect().width) return;
    let n = 0;
    const r = document.createRange();
    b.childNodes.forEach(x => {
      if (x.nodeType === 3 && x.textContent.trim()) {
        r.selectNodeContents(x);
        const tops = new Set(Array.from(r.getClientRects()).filter(q => q.width > 0.5).map(q => Math.round(q.top)));
        n = Math.max(n, tops.size || 1);
      }
    });
    const rb = b.getBoundingClientRect();
    const td = b.closest('td') || b.closest('th');
    const rt = td ? td.getBoundingClientRect() : null;
    out.push({ t: (b.innerText || '').replace(/\\s+/g, ' ').trim(), lines: n || 1,
      w: Math.round(rb.width), h: Math.round(rb.height),
      sw: b.scrollWidth, cw: b.clientWidth,
      over: rt ? Math.round(rb.right - rt.right) : 0, vover: rt ? Math.round(rb.bottom - rt.bottom) : 0 });
  });
  return out;
}"""

TEXT_LINES = """(sel) => {
  const b = document.querySelector(sel); if (!b) return -1;
  let n = 0; const r = document.createRange();
  b.childNodes.forEach(x => {
    if (x.nodeType === 3 && x.textContent.trim()) {
      r.selectNodeContents(x);
          const tops = new Set(Array.from(r.getClientRects()).filter(q => q.width > 0.5).map(q => Math.round(q.top)));
      n = Math.max(n, tops.size || 1);
    }
  });
  return n || 1;
}"""

OVERFLOW = """() => ({
  doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  body: document.body ? document.body.scrollWidth - document.body.clientWidth : 0
})"""

NO_TIMERS = """() => {
  if (!window.__st) window.__st = window.setTimeout;
  window.setTimeout = function (fn, t) { if (t >= 500 && t <= 900) return 0; return window.__st.apply(window, arguments); };
  if (!window.__pr) window.__pr = window.print;
  window.print = function () { };
  return true;
}"""


def close_modal(page):
    try:
        page.evaluate("""() => {
          const m = document.querySelector('#modal.open'); if (!m) return false;
          const b = m.querySelector('[data-close]'); if (b) { b.click(); return true; }
          return false;
        }""")
        page.wait_for_timeout(220)
    except Exception:
        pass


def login(page, role='super'):
    page.evaluate("(r) => { try { window.SEOSAN_VERIFY.roleLogin(r); } catch (e) {} }", role)
    page.wait_for_timeout(700)
    close_modal(page)


def pdf_make(page, name):
    """현재 인쇄 조건으로 PDF를 만들고 (페이지별 글자 수, 바이트)를 돌려준다. PDF는 downloads 에도 남긴다."""
    data = page.pdf(prefer_css_page_size=True, print_background=True)
    try:
        open(SHOT + '_' + name + '.pdf', 'wb').write(data)
    except Exception:
        pass
    rd = PdfReader(io.BytesIO(data))
    return [len((p.extract_text() or '').strip()) for p in rd.pages], data


def pdf_png(name, data, pages=(0,)):
    """인쇄 결과 PDF의 지정 페이지를 PNG로 (사용자가 보는 종이 그대로)."""
    try:
        import fitz
        doc = fitz.open(stream=data, filetype='pdf')
        for i, idx in enumerate(pages):
            if idx >= len(doc):
                continue
            pix = doc[idx].get_pixmap(dpi=110)
            suffix = ('_p%d.png' % (idx + 1)) if len(pages) > 1 else '.png'
            pix.save(SHOT + '_' + name + suffix)
        return True
    except Exception:
        return False


def print_state(page, cls, rule):
    page.evaluate("""(a) => {
      const r = document.querySelector('#printPageRule'); if (r && a.rule) r.textContent = a.rule;
      a.cls.split(' ').forEach(c => { if (c) document.body.classList.add(c); });
    }""", {'cls': cls, 'rule': rule})


def print_reset(page, cls):
    page.emulate_media(media='screen')
    page.evaluate("""(a) => {
      a.cls.split(' ').forEach(c => { if (c) document.body.classList.remove(c); });
      const r = document.querySelector('#printPageRule'); if (r) r.textContent = '';
    }""", {'cls': cls})


PICK_OK = """() => {
  const V = window.SEOSAN_VERIFY, st = V.state();
  const p = st.placements.filter(x => !x.broken && !x.low && !x.officialOnly && V.officialCap(x.id) >= 2)[0];
  return p ? p.id : '';
}"""

REG = """(a) => {
  const V = window.SEOSAN_VERIFY;
  const add = (d, n) => new Date(Date.parse(d + 'T00:00:00Z') + n * 86400000).toISOString().slice(0, 10);
  const wk = V.weekState().official;
  const rec = V.registerOfficialRaw({ org: a.org, docNo: '서산시청 r156-1호', text: 'r156 표기 검증 현수막',
    pids: [a.pid], qty: 1, start: wk, end: add(wk, 13), days: 14,
    docNo: a.docNo || '서산시청 r156-1호',
    fallbackStart: add(wk, 14), fallbackEnd: add(wk, 20) });
  const hit = (V.state().official || []).filter(o => o.org === a.org).pop() || null;
  return { hit: hit ? { id: hit.id, status: hit.status } : null,
    toast: String((document.querySelector('#toast') || {}).innerText || '') };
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
            ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))

            # ══════════════════════════════════════════════════════════════
            # [1] admin-loc — 입고확인 버튼 한 줄
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'admin-loc.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            login(page, 'super')
            ver = page.evaluate("""() => Array.from(document.querySelectorAll('script[src],link[rel=stylesheet]'))
                .map(e => e.getAttribute('src') || e.getAttribute('href')).filter(x => x && /app\\.js|style\\.css/.test(x)).join(' ')""")
            chk('캐시 버스터 r156 (admin-loc)', '20261212r156' in ver, ver[:200])
            loc_id = page.evaluate("""() => {
              const ids = Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'));
              const V = window.SEOSAN_VERIFY, st = V.state();
              let hit = '';
              ids.forEach(id => {
                if (hit) return;
                const rows = V.locRows(id);
                if (rows.length && st.apps.filter(a => a.id === id).length) {
                  const a = st.apps.filter(x => x.id === id)[0];
                  a.delivered = false; hit = id;
                }
              });
              if (hit) V.locPick(hit);
              return hit;
            }""")
            chk('게시위치 — 입고확인 대상 업체 확보', bool(loc_id), loc_id)
            page.wait_for_timeout(400)
            worst = []
            for vw in (1280, 1440, 1800, 1920):
                page.set_viewport_size({'width': vw, 'height': 1000})
                page.wait_for_timeout(350)
                rows = page.evaluate(BTN_LINES, '#locDetail table button.btn, #locDetail table .badge')
                of = page.evaluate(OVERFLOW)
                bad = [r for r in rows if r['lines'] > 1 or r['over'] > 1 or r['sw'] > r['cw'] + 1]
                worst.append((vw, len(rows), bad, of))
                chk('1-%d · %dpx 입고확인 버튼 한 줄 (%d개)' % (vw, vw, len(rows)),
                    bool(rows) and not bad, bad[:3] if bad else of)
                chk('1-%d · %dpx 본문 가로 넘침 0' % (vw, vw), of['doc'] <= 0 and of['body'] <= 0, of)
                if vw == 1440:
                    page.screenshot(path=SHOT + '_admin_loc.png', full_page=False)
                if vw == 1280:
                    page.screenshot(path=SHOT + '_admin_loc_1280.png', full_page=False)
            cols = page.evaluate("""() => {
              const th = document.querySelector('#locDetail table th.loc-deliver-th');
              const btn = document.querySelector('#locDetail table td .btn.sm');
              return { th: th ? Math.round(th.getBoundingClientRect().width) : 0,
                btn: btn ? Math.round(btn.getBoundingClientRect().width) : 0,
                ws: btn ? getComputedStyle(btn).whiteSpace : '' };
            }""")
            chk('1-5 · 입고확인 열 폭 > 버튼 폭 (여유 확보)', cols['th'] > cols['btn'] > 0, cols)
            chk('1-6 · 표 버튼 white-space = nowrap', cols['ws'] == 'nowrap', cols)

            # ══════════════════════════════════════════════════════════════
            # [2] 다른 표 버튼 전수 (1280·1440)
            # ══════════════════════════════════════════════════════════════
            pages_roles = [
                ('admin-official.html', 'proxy_staff'), ('admin-official-review.html', 'proxy_staff'),
                ('admin-political.html', 'political'), ('admin-review.html', 'super'),
                ('admin-event.html', 'super'), ('admin-draw.html', 'super'), ('admin-deliver.html', 'super'),
                ('admin-pay.html', 'super'), ('admin-members.html', 'super'), ('admin-board.html', 'super'),
                ('admin-grades.html', 'super'), ('admin-roles.html', 'super'), ('admin-desig.html', 'super'),
                ('status.html', 'super'), ('mypage.html', 'super'), ('remain.html', 'super'),
            ]
            for vw in (1280, 1440):
                page.set_viewport_size({'width': vw, 'height': 1000})
                tot, bads = 0, []
                for pgname, role in pages_roles:
                    page.goto(base + pgname + '?demo=1', wait_until='load')
                    page.wait_for_timeout(750)
                    if role != 'super':
                        login(page, role)
                    else:
                        page.evaluate("() => { try { window.SEOSAN_VERIFY.roleLogin('super'); } catch (e) {} }")
                        page.wait_for_timeout(450)
                        close_modal(page)
                    rows = page.evaluate(BTN_LINES, 'table button, table a.btn, .table-wrap button, .table-wrap a.btn')
                    tot += len(rows)
                    for r in rows:
                        if r['lines'] > 1 or r['over'] > 1 or r['sw'] > r['cw'] + 1:
                            bads.append((pgname, r))
                    of = page.evaluate(OVERFLOW)
                    if of['doc'] > 0:
                        bads.append((pgname, {'doc': of}))
                chk('2-%d · 표 버튼 %d개 — 두 줄·칸 넘침·가로 넘침 0' % (vw, tot), tot > 0 and not bads, bads[:4])

            # [2b] 공문 접수 목록(#offTable) — 결재 버튼이 실제로 있을 때도 한 줄·칸 안
            for role, org in (('super', 'r156 버튼검증S'), ('official', 'r156 버튼검증T')):
                page.goto(base + 'admin-official.html?demo=1', wait_until='load')
                page.wait_for_timeout(1400)
                login(page, 'proxy_staff')
                pidb = page.evaluate(PICK_OK)
                rb = page.evaluate(REG, {'org': org, 'pid': pidb, 'docNo': '서산시청 r156-' + role}) if pidb else None
                page.wait_for_timeout(500)
                login(page, role)
                page.set_viewport_size({'width': 1280, 'height': 1000})
                page.wait_for_timeout(400)
                rowsb = page.evaluate(BTN_LINES, '#offTable button.btn')
                badb = [r for r in rowsb if r['lines'] > 1 or r['over'] > 1 or r['sw'] > r['cw'] + 1]
                chk('2b · %s — 공문 접수 목록 결재 버튼 %d개 한 줄·칸 안' % (role, len(rowsb)),
                    bool(rb and rb.get('hit')) and bool(rowsb) and not badb, (rb, rowsb[:3]))

            # ══════════════════════════════════════════════════════════════
            # [3] 특별심사 승인 현황 — ○ 미승인 한 줄
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'admin-official-review.html?demo=1', wait_until='load')
            page.wait_for_timeout(1400)
            login(page, 'proxy_staff')
            pid = page.evaluate(PICK_OK)
            reg = page.evaluate(REG, {'org': 'r156 표기검증과', 'pid': pid}) if pid else None
            page.wait_for_timeout(600)
            chk('3-1 · 14일 공문 등록 → 결재 대기', bool(reg and reg.get('hit')) and reg['hit']['status'] == 'pending', reg)
            # 특별심사 패널은 접힘(<details>) — 펼쳐야 화면 글자가 나온다 (사용자가 보는 상태)
            page.evaluate("() => { const d = document.querySelector('#offReviewPanel'); if (d) d.open = true; }")
            page.wait_for_timeout(400)
            cell = page.evaluate("""(id) => {
              const tr = document.querySelector('#offReviewList tr[data-reviewrow="' + id + '"]');
              if (!tr) return null;
              const td = tr.querySelector('td:nth-child(5)');
              const nw = td ? td.querySelector('.nw') : null;
              return { text: td ? td.innerText.replace(/\\s+/g, ' ').trim() : '', nw: nw ? nw.innerText.trim() : '',
                ws: nw ? getComputedStyle(nw).whiteSpace : '', h: td ? Math.round(td.getBoundingClientRect().height) : 0 };
            }""", (reg or {}).get('hit', {}).get('id', '') if reg and reg.get('hit') else '')
            chk('3-2 · 승인 현황 = 결재 0/2 · ○ 미승인', bool(cell) and ('결재 0/2' in cell['text']) and ('○ 미승인' in cell['text']), cell)
            chk("3-3 · '○ 미승인' white-space nowrap", bool(cell) and cell['ws'] == 'nowrap', cell)
            page.evaluate("""(id) => {
              const cs = document.createElement('style');
              cs.id = 'r156-korfont';
              cs.textContent = '#offReviewList{font-family:"Noto Sans CJK KR","Noto Sans KR","Malgun Gothic",sans-serif}';
              if (!document.getElementById('r156-korfont')) document.head.appendChild(cs);
            }""", (reg or {}).get('hit', {}).get('id', '') if reg and reg.get('hit') else '')
            nw_lines = page.evaluate(TEXT_LINES, '#offReviewList tr[data-reviewrow="%s"] td:nth-child(5) .nw' % (((reg or {}).get('hit') or {}).get('id') or ''))
            chk('3-4 · 승인 현황 글자 한 줄 (줄 수 1)', nw_lines == 1, nw_lines)
            pgtxt = page.evaluate("() => String(document.body.innerText)")
            chk("3-5 · 화면 어디에도 '0/2명' 없음", '0/2명' not in pgtxt, '')
            for vw in (1280, 1440):
                page.set_viewport_size({'width': vw, 'height': 1000})
                page.wait_for_timeout(350)
                m = page.evaluate("""() => {
                  const w = document.querySelector('#offReviewList'); const t = w ? w.querySelector('table') : null;
                  if (!t) return null;
                  const btns = Array.from(t.querySelectorAll('button.btn'));
                  const bad = btns.filter(b => { const cs = getComputedStyle(b);
                    const td = b.closest('td'); const rb = b.getBoundingClientRect(); const rt = td.getBoundingClientRect();
                    let n = 0; const r = document.createRange();
                    b.childNodes.forEach(x => { if (x.nodeType === 3 && x.textContent.trim()) { r.selectNodeContents(x);
                      n = Math.max(n, new Set(Array.from(r.getClientRects()).filter(q => q.width > 0.5).map(q => Math.round(q.top))).size || 1); } });
                    return n > 1 || rb.right - rt.right > 1; });
                  return { scroll: t.scrollWidth - w.clientWidth, bad: bad.map(b => b.innerText.trim()), n: btns.length };
                }""")
                chk('3-6 · %dpx 특별심사 표 — 가로 스크롤 없이 결재 버튼·한 줄 (%d개)' % (vw, (m or {}).get('n', 0)),
                    bool(m) and m['scroll'] <= 1 and not m['bad'], m)
            page.set_viewport_size({'width': 1440, 'height': 1000})
            page.wait_for_timeout(300)
            page.screenshot(path=SHOT + '_offreview.png', full_page=False)

            # ══════════════════════════════════════════════════════════════
            # [4] 정치행정 승인 현황 — 배지 + 이름만
            # ══════════════════════════════════════════════════════════════
            ctx2 = browser.new_context(viewport={'width': 1440, 'height': 1000})
            page = ctx2.new_page()
            page.goto(base + 'admin-political.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            login(page, 'super')
            pol = page.evaluate("""() => {
              const V = window.SEOSAN_VERIFY;
              let list = V.polApps();
              if (!list.length) {
                const picks = Array.from(document.querySelectorAll('#polRegForm [data-polpick]')).map(b => b.getAttribute('data-polpick'));
                if (picks.length) {
                  V.polRegister({ org: 'r156 정치행정검증', advertiser: 'r156 검증후보', phone: '010-1234-5678',
                    text: 'r156 정치행정 승인 표기 검증 현수막', qty: 1, pids: [picks[0]], week: V.weekState().current,
                    doc: 'r156-증빙.pdf' });
                  list = V.polApps();
                }
              }
              return list;
            }""")
            page.wait_for_timeout(500)
            target = [x for x in (pol or []) if x.get('status') == '정치심사중' and x.get('done', 0) == 0]
            target = target[0] if target else (pol[0] if pol else None)
            chk('4-1 · 정치행정 검증 건 확보', bool(target), target)
            chain0 = page.evaluate("(id) => window.SEOSAN_VERIFY.polChain(id)", target['id']) if target else ''
            chk("4-2 · 정치행정 결재 표기 = '○ 미승인' (N/M명 없음)", chain0 == '○ 미승인', chain0)
            rowtxt0 = page.evaluate("""(id) => { const tr = document.querySelector('#polList tr[data-polrow="' + id + '"]');
                return tr ? tr.innerText.replace(/\\s+/g, ' ').trim() : ''; }""", target['id'] if target else '')
            need = page.evaluate("() => window.SEOSAN_VERIFY.teamNeed('political')")
            chk('4-3 · 목록 행에 결재 0/%s 배지 한 번' % need, ('결재 0/%s' % need) in rowtxt0, rowtxt0[:200])
            bodytxt = page.evaluate("() => String(document.body.innerText)")
            chk("4-4 · 화면에 '/%s명' 표기 없음" % need, ('/%s명' % need) not in bodytxt, '')
            # 팀원 승인 1명 → 이름만 (숫자는 배지)
            #  · 협회직원 겸 정치행정승인팀 계정(예: 최수석)은 대리결재 경로가 되므로,
            #    순수 팀원 계정으로 전환해 일반 승인 표기를 본다.
            res5 = page.evaluate("""(a) => {
              const V = window.SEOSAN_VERIFY;
              const ms = V.teamMembersOf('political') || [];
              let chose = '';
              for (const m of ms) {
                V.roleLogin('team:political:' + (m.id || m.memberId));
                if (V.role() === 'political') { chose = (m.id || m.memberId); break; }
              }
              if (!chose) return { err: 'no pure member' };
              const res = V.polApprove(a.id, '');
              return { mid: chose, res: res, chain: V.polChain(a.id),
                toast: String((document.querySelector('#toast') || {}).innerText || '') };
            }""", {'id': target['id'] if target else ''})
            page.wait_for_timeout(400)
            chain1 = (res5 or {}).get('chain', '')
            chk('4-5 · 팀원 계정 확보 (협회직원 겸임 제외)',
                bool(res5 and res5.get('mid')) and (res5.get('res') is not None or chain1.startswith('✓ ')), res5)
            chk("4-6 · 1명 승인 표기 = '✓ 이름' (숫자·유선 없음)",
                chain1.startswith('✓ ') and '명' not in chain1 and '유선' not in chain1, chain1)
            rowtxt1 = page.evaluate("""(id) => { const tr = document.querySelector('#polList tr[data-polrow="' + id + '"]');
                return tr ? tr.innerText.replace(/\\s+/g, ' ').trim() : ''; }""", target['id'] if target else '')
            chk('4-7 · 목록 행 진행률은 배지 결재 1/%s 한 번' % need,
                ('결재 1/%s' % need) in rowtxt1 and rowtxt1.count('1/%s' % need) == 1, rowtxt1[:220])
            page.screenshot(path=SHOT + '_pol.png', full_page=False)
            ctx2.close()
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('pageerror:' + str(e)))

            # ══════════════════════════════════════════════════════════════
            # [5] status.html 지도 핀 팝업 [접수]
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'status.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            login(page, 'super')
            info = page.evaluate("() => window.SEOSAN_VERIFY.applyWeekInfo()")
            chk('5-1 · 게시대현황 기본 조회 주 = 게시 중(추첨 끝난) 주', info['viewWeek'] == info['liveWeek'], info)
            pid2 = page.evaluate("""() => { const st = window.SEOSAN_VERIFY.state();
                const p = st.placements.filter(x => !x.broken && !x.low && !x.officialOnly)[3];
                return p ? p.id : ''; }""")
            pop_live = page.evaluate("(pid) => window.SEOSAN_VERIFY.mapPopup(pid)", pid2)
            chk('5-2 · 지난 게시 주 핀 팝업에 [접수] 없음',
                'data-mappop="apply"' not in pop_live and '>접수<' not in pop_live, pop_live[:300])
            chk('5-3 · 핀 팝업에 로드뷰·상세·카카오맵은 그대로',
                all(k in pop_live for k in ('data-mappop="road"', 'data-mappop="detail"', 'data-mappop="kakao"')), pop_live[:200])
            page.evaluate("(w) => window.SEOSAN_VERIFY.statusWeekSet(w)", info['openWeek'])
            page.wait_for_timeout(600)
            pop_open = page.evaluate("(pid) => window.SEOSAN_VERIFY.mapPopup(pid)", pid2)
            chk('5-4 · 접수 중인 회차(%s) 핀 팝업에는 [접수] 있음' % info['openWeek'],
                'data-mappop="apply"' in pop_open, pop_open[:300])
            applys = page.evaluate("""() => Array.from(document.querySelectorAll('#statusKindSections [data-apply]'))
                .map(b => b.getAttribute('data-week'))""")
            chk('5-5 · 목록 [접수] 버튼은 접수 중인 회차만 (%d개)' % len(applys),
                all(w == info['openWeek'] for w in applys) if applys else True, applys[:5])
            page.evaluate("(w) => window.SEOSAN_VERIFY.statusWeekSet(w)", info['liveWeek'])
            page.wait_for_timeout(500)
            live_applys = page.evaluate("() => document.querySelectorAll('#statusKindSections [data-apply]').length")
            live_wkapply = page.evaluate("() => document.querySelectorAll('[data-weekapply]').length")
            chk('5-6 · 게시 중 주에는 목록 [접수]·[주차 접수] 버튼 0', live_applys == 0 and live_wkapply == 0,
                (live_applys, live_wkapply))
            page.screenshot(path=SHOT + '_status.png', full_page=False)

            # ══════════════════════════════════════════════════════════════
            # [6] 대리결재 — 직원 실명 기록 · 본인 제외
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'admin-official-review.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            login(page, 'proxy_staff')
            page.evaluate("() => { const d = document.querySelector('#offReviewPanel'); if (d) d.open = true; }")
            pid3 = page.evaluate("""() => {
              const V = window.SEOSAN_VERIFY, st = V.state();
              const p = st.placements.filter(x => !x.broken && !x.low && !x.officialOnly && V.officialCap(x.id) >= 2)[1];
              return p ? p.id : '';
            }""")
            reg2 = page.evaluate(REG, {'org': 'r156 대리결재검증과', 'pid': pid3, 'docNo': '서산시청 r156-대리1호'}) if pid3 else None
            if not (reg2 and reg2.get('hit')):
                for alt in page.evaluate("""() => { const V = window.SEOSAN_VERIFY, st = V.state();
                    return st.placements.filter(x => !x.broken && !x.low && !x.officialOnly && V.officialCap(x.id) >= 2).map(x => x.id).slice(0, 5); }"""):
                    reg2 = page.evaluate(REG, {'org': 'r156 대리결재검증과', 'pid': alt, 'docNo': '서산시청 r156-대리1호'})
                    if reg2 and reg2.get('hit'):
                        break
            page.wait_for_timeout(600)
            chk('6-1 · 대리결재 검증용 공문 확보', bool(reg2 and reg2.get('hit')), reg2)
            staff = page.evaluate("""() => {
              const st = window.SEOSAN_VERIFY.state();
              const ids = ['M-2004'];
              const m = (st.members || []).filter(x => ids.indexOf(x.id) >= 0)[0] ||
                (st.members || []).filter(x => /proxy|staff/.test(String(x.roleKey || '')))[0];
              return m ? { id: m.id, name: m.owner || m.company || '' } : null;
            }""")
            chk('6-2 · 대리결재 직원(협회직원) 확인', bool(staff) and bool(staff.get('name')), staff)
            page.evaluate("""(id) => { const b = document.querySelector('#offReviewList tr[data-reviewrow="' + id + '"] [data-offphone][data-pxdec="approve"]');
                if (b) b.click(); }""", ((reg2 or {}).get('hit') or {}).get('id', ''))
            page.wait_for_timeout(600)
            opts = page.evaluate("""() => { const s = document.querySelector('#phoneProxyOnBehalf');
                return s ? Array.from(s.options).map(o => ({ v: o.value, t: o.textContent.trim() })) : []; }""")
            chk('6-3 · 부재 결재권자 후보가 있다', bool(opts), opts)
            chk('6-4 · 후보에서 대리하는 본인 제외', bool(opts) and all(o['v'] != (staff or {}).get('id') for o in opts), (staff, opts))
            page.screenshot(path=SHOT + '_proxy_modal.png', full_page=False)
            who = opts[0]['v'] if opts else ''
            target_name = opts[0]['t'].split(' · ')[0] if opts else ''
            close_modal(page)
            page.evaluate("(a) => { try { window.SEOSAN_VERIFY.approveOfficial(a.id, a.who, '유선 확인 후 대리 승인'); } catch (e) {} }",
                          {'id': ((reg2 or {}).get('hit') or {}).get('id', ''), 'who': who})
            page.wait_for_timeout(600)
            audit0 = page.evaluate("() => String((window.SEOSAN_VERIFY.state().audit || [])[0].text || '')")
            chain2 = page.evaluate("(id) => { const o = window.SEOSAN_VERIFY.officialDone(id); return o ? o.chain : ''; }", ((reg2 or {}).get('hit') or {}).get('id', ''))
            chk('6-5 · 감사 로그에 실제 대리한 직원 이름', bool(staff) and staff['name'] in audit0, audit0)
            chk('6-6 · 감사 로그에 부재자 몫 · 대리 표기',
                bool(target_name) and (target_name in audit0) and ('대리' in audit0), (target_name, audit0))
            chk('6-7 · 결재 표기에도 두 이름(몫·대리자)', (target_name in chain2) and bool(staff) and staff['name'] in chain2, chain2)

            # ══════════════════════════════════════════════════════════════
            # [7-1] 게첨 확인서(사진) 인쇄 — 백지 → 정상
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'admin-photos.html?demo=1', wait_until='load')
            page.wait_for_timeout(1500)
            login(page, 'super')
            ph = page.evaluate("() => window.SEOSAN_VERIFY.photoAppIds()")
            ph = [x for x in (ph or []) if x.get('n', 0) > 0]
            chk('7-1 · 게첨사진이 붙은 접수 확보', bool(ph), ph[:2])
            if ph:
                page.evaluate("(a) => window.SEOSAN_VERIFY.openProof(a.id, 1)", ph[0])
                page.wait_for_timeout(500)
                page.evaluate("() => window.SEOSAN_VERIFY.printPhoto()")
                page.wait_for_timeout(120)
                print_state(page, 'print-photo', '@page{size:A4 portrait;margin:8mm}')
                page.emulate_media(media='print')
                page.wait_for_timeout(260)
                vis = page.evaluate("""() => { const e = document.querySelector('#photoProof');
                    return e ? getComputedStyle(e).visibility : 'none'; }""")
                chk('7-2 · 인쇄 조건에서 #photoProof 가 보인다 (백지 아님)', vis == 'visible', vis)
                rows, pdfd = pdf_make(page, 'print_photo')
                chk('7-3 · 게첨 확인서 PDF — 1장 이상 · 글자 있음 (빈 장 0)',
                    bool(rows) and rows[0] > 0 and all(n > 0 for n in rows), rows[:6])
                pdf_png('print_photo', pdfd)
                print_reset(page, 'print-photo')
                page.evaluate("() => { const r = document.querySelector('#printPageRule'); if (r) r.textContent = ''; }")

            # ══════════════════════════════════════════════════════════════
            # [7-2] 게시위치 인쇄 — 백지 → 정상
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'admin-loc.html?demo=1', wait_until='load')
            page.wait_for_timeout(1400)
            login(page, 'super')
            loc2 = page.evaluate("""() => { const ids = Array.from(document.querySelectorAll('#locList [data-locpick]')).map(b => b.getAttribute('data-locpick'));
                const V = window.SEOSAN_VERIFY;
                return ids.filter(id => V.locRows(id).length)[0] || ''; }""")
            page.evaluate("(id) => window.SEOSAN_VERIFY.locPrint(id)", loc2)
            page.wait_for_timeout(120)
            print_state(page, 'print-loc', '@page{size:A4 portrait;margin:8mm}')
            page.emulate_media(media='print')
            page.wait_for_timeout(240)
            vis2 = page.evaluate("""() => { const e = document.querySelector('#locPanel');
                return e ? getComputedStyle(e).visibility : 'none'; }""")
            chk('7-4 · 인쇄 조건에서 #locPanel 이 보인다 (백지 아님)', vis2 == 'visible', vis2)
            rows2, pdfd2 = pdf_make(page, 'print_loc')
            chk('7-5 · 게시위치 PDF — 글자 있음', bool(rows2) and sum(rows2) > 100, rows2[:6])
            pdf_png('print_loc', pdfd2)
            print_reset(page, 'print-loc')
            page.evaluate("() => { const r = document.querySelector('#printPageRule'); if (r) r.textContent = ''; }")

            # ══════════════════════════════════════════════════════════════
            # [7-3] 접수대장 · 추첨결과 A4 — 뒤 빈 장 0
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'admin-draw.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            login(page, 'super')
            page.evaluate("() => window.SEOSAN_VERIFY.showPrintSheet('ledger')")
            page.wait_for_timeout(400)
            page.evaluate("() => window.SEOSAN_VERIFY.doPrint()")
            page.wait_for_timeout(120)
            print_state(page, 'print-sheet print-ledger', '@page{size:A4 landscape;margin:8mm}')
            page.emulate_media(media='print')
            page.wait_for_timeout(300)
            rowsL, pdfL = pdf_make(page, 'print_ledger')
            chk('7-6 · 접수대장 PDF — 빈 장 0 (%d장)' % len(rowsL),
                bool(rowsL) and all(n > 0 for n in rowsL), rowsL)
            pdf_png('print_ledger', pdfL, (0, len(rowsL) - 1))
            print_reset(page, 'print-sheet print-ledger')
            page.evaluate("() => window.SEOSAN_VERIFY.showPrintSheet('result')")
            page.wait_for_timeout(400)
            page.evaluate("() => window.SEOSAN_VERIFY.doPrint()")
            page.wait_for_timeout(120)
            print_state(page, 'print-sheet', '@page{size:A4 portrait;margin:10mm}')
            page.emulate_media(media='print')
            page.wait_for_timeout(300)
            rowsR, pdfR = pdf_make(page, 'print_result')
            chk('7-7 · 추첨결과 PDF — 빈 장 0 (%d장)' % len(rowsR),
                bool(rowsR) and all(n > 0 for n in rowsR), rowsR)
            pdf_png('print_result', pdfR, (0, len(rowsR) - 1))
            print_reset(page, 'print-sheet')

            # ══════════════════════════════════════════════════════════════
            # [7-4] 별지 제1호서식 일괄 — 118장이 페이지로 나뉜다
            # ══════════════════════════════════════════════════════════════
            page.goto(base + 'admin-report.html?demo=1', wait_until='load')
            page.wait_for_timeout(1600)
            login(page, 'super')
            page.evaluate(NO_TIMERS)
            n_byeolji = page.evaluate("""() => {
              const d = document.querySelector('#byeoljiPanel'); if (d) d.open = true;
              const b = document.querySelector('#btnByeoljiBatchPrint');
              if (!b) return -1;
              b.click();
              const wrap = document.querySelector('#byeoljiBatchPrintWrap');
              return wrap ? wrap.querySelectorAll('.byeolji-sheet').length : -1;
            }""")
            page.wait_for_timeout(250)
            chk('7-8 · 별지 일괄 인쇄 시트 생성', isinstance(n_byeolji, int) and n_byeolji > 0, n_byeolji)
            page.emulate_media(media='print')
            page.wait_for_timeout(300)
            pos = page.evaluate("""() => { const w = document.querySelector('#byeoljiBatchPrintWrap');
                return w ? { pos: getComputedStyle(w).position, top: getComputedStyle(w).top, w: Math.round(w.getBoundingClientRect().width) } : null; }""")
            chk('7-9 · 일괄 인쇄 층이 absolute·top 0 (페이지 분할 + 앞 빈 장 없음)',
                bool(pos) and pos['pos'] == 'absolute' and pos['top'] in ('0px', '0'), pos)
            rowsB, pdfB = pdf_make(page, 'print_byeolji')
            blanks = [i for i, n in enumerate(rowsB) if n == 0]
            chk('7-10 · 별지 일괄 PDF — %s장 · 잘림 없음 (시트 %d장)' % (len(rowsB), n_byeolji),
                n_byeolji > 0 and len(rowsB) == n_byeolji and not blanks, (len(rowsB), n_byeolji, blanks[:5]))
            pdf_png('print_byeolji', pdfB, (0, len(rowsB) - 1))

            # ══════════════════════════════════════════════════════════════
            # [8] 33개 페이지 로드 · 오류 0 · 캐시 버스터
            # ══════════════════════════════════════════════════════════════
            page.emulate_media(media='screen')
            page.set_viewport_size({'width': 1440, 'height': 1000})
            errs2 = []
            page.close()
            page = ctx.new_page()
            page.on('console', lambda m: errs2.append('console:' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errs2.append('pageerror:' + str(e)))
            files = sorted(os.path.basename(f) for f in glob.glob(os.path.join(ROOT, '*.html')))
            oldver, newver = [], []
            for f in files:
                page.goto(base + f + '?demo=1', wait_until='load', timeout=30000)
                page.wait_for_timeout(300)
                v = page.evaluate("""() => Array.from(document.querySelectorAll('script[src],link[rel=stylesheet]'))
                    .map(e => e.getAttribute('src') || e.getAttribute('href')).join(' ')""")
                if '20261212r156' not in v:
                    oldver.append(f)
                if '20261211r155' in v:
                    newver.append(f)
            chk('8-1 · HTML 33개 전부 ?v=20261212r156', not oldver and len(files) == 33, (len(files), oldver[:4]))
            chk('8-2 · 구버전 ?v=20261211r155 잔존 0', not newver, newver[:4])
            chk('8-3 · 33개 페이지 콘솔·페이지 오류 0', not errs2, errs2[:3])
            chk('8-4 · 전 페이지 스모크 중 콘솔 오류 0', not errors, errors[:3])

            browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n결과: %d/%d 통과' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('  실패 — %s : %s' % (n, str(d)[:200]))
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
