# -*- coding: utf-8 -*-
"""r195 검증 — 작업지시서 원클릭 완료 버튼 ✅ 철거완료 · ✅ 확인완료 · ↩️ 완료취소

   · 김재봉 님 승인(2026-12-30 10:4x): "버튼 / 빈게시대는 확인버튼?" · "사실 그제 한서대 철거 안했거등" · "ㅇㅋ"
   · 게첨사진(dongPhoto)이 없고 이번 주 설치(pa)·이어게시(ct)도 없는 게시대·동에만 버튼:
       - 회수(ra)만 있는 동 → ✅ 철거완료 (kind remove) · 빈 동 → ✅ 확인완료 (kind empty)
       - 설치·이어게시 있는 동 / 게시대·동 사진 있는 동 → 버튼 없음(게첨사진으로 완료)
   · 버튼은 그 동의 첫 번째 보이는 행 '게시 할 현수막' 광고내용 칸에 1개 · 작은 인라인(.wo-done-btn)
   · 클릭 → db.woDone[wkS][dongKey] = { kind, at } 저장(localStorage + 공용 DB lottery_state 스냅샷) → 기본 숨김
   · 「게시 완료 보기」 체크 → ↩️ 완료취소로 표시 · 클릭 시 db.woDone[wkS][dongKey] 삭제 → 미완료 복원
   · 인쇄(@media print · body.print-wo) → .wo-done-btn display:none !important
   · 캐시 버스터 20261230r195 (전 페이지 33개 · ?v= 97곳)
   · 공용 DB 는 읽기 전용(검증 중 비GET 전부 차단) · 기대값은 실행 시점의 공용 DB 상태로 계산
"""
import copy
import datetime
import functools
import glob
import hashlib
import http.server
import json
import math
import os
import re
import socketserver
import sys
import threading
import time
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'multipage') if os.path.isdir(os.path.join(BASE, 'multipage')) else BASE
CHROME = '/workspace/.preview-run/chrome-headless-shell'
VER = '20261230r195'
OLD = ['20261230r194', '20261230r193', '20261230r192']
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
RESULTS = []
SHOTS = os.path.join(os.path.dirname(ROOT), 'evidence', 'r195')
V0 = [None]
H0 = [None]
BLOCKED = []
PREV_STATUS = ['게시중', '입고완료', '게시종료']
WO_STATUS = ['입고대기', '입고완료', '게시중', '잔여석확정']


def chk(name, ok, det=''):
    RESULTS.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest_state():
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=h)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def week_of(a):
    return str(a.get('start') or a.get('week') or '')[:10]


# ---------- Python oracle — r188 사진 판정 · r183 미입고 · r186 회수요청 · r190 이어 게시 ----------
def _norm(s):
    return re.sub(r'\s+', '', str(s if s is not None else '')).strip()


def same_banner(a, b):
    ta, tb = _norm(a.get('text')), _norm(b.get('text'))
    if not ta or ta != tb:
        return False
    ca = _norm(a.get('company') or a.get('advertiser'))
    cb = _norm(b.get('company') or b.get('advertiser'))
    return (not ca) or (not cb) or ca == cb


def mon(iso):
    d = datetime.date.fromisoformat(str(iso)[:10])
    return (d - datetime.timedelta(days=d.weekday())).isoformat()


def photo_index(state, wk):
    idx = {}
    for ph in (state.get('photos') or []):
        if str(ph.get('week') or '')[:10] != wk:
            continue
        s = idx.setdefault(str(ph.get('pid') or ''), {'any': False, 'dongs': set()})
        s['any'] = True
        s['dongs'].add(str(ph.get('dong') or '').upper())
    return idx


def letter_of(code):
    c = str(code or '')
    return c[:1].upper() if re.match(r'[A-Ga-g]', c[:1] or '') else ''


def photo_done(idx, pid, code):
    s = idx.get(str(pid))
    if not s or not s['any']:
        return False
    L = letter_of(code)
    if not L:
        return True
    return ('' in s['dongs']) or (L in s['dongs'])


def miss_keys(state, wk):
    out = set()
    for a in (state.get('apps') or []):
        if week_of(a) != wk or a.get('status') not in WO_STATUS:
            continue
        for k in (a.get('missingSlots') or []):
            out.add(str(k))
    return out


def ret_labels(state, wk):
    prev = (datetime.date.fromisoformat(wk) - datetime.timedelta(days=7)).isoformat()
    names = {p['id']: p.get('name', '') for p in (state.get('placements') or [])}
    out = set()
    for a in (state.get('apps') or []):
        if week_of(a) != prev or a.get('returnRequested') is not True:
            continue
        for pl in (a.get('assignedPlaces') or []):
            if pl and pl.get('pid'):
                out.add(names.get(pl['pid'], '') + str(pl.get('slot') or ''))
    return out


def oracle_wo_cont(state, wk):
    """작업지시서(woData) 기준 이어 게시 — { '게시대+단': (prev_app_id, text, company) }"""
    apps = state.get('apps') or []
    placements = {p['id']: p for p in (state.get('placements') or [])}
    names = {p['id']: p.get('name', '') for p in (state.get('placements') or [])}
    prev = (datetime.date.fromisoformat(wk) - datetime.timedelta(days=7)).isoformat()
    post = {}
    for a in apps:
        stw = a.get('start') or a.get('week')
        if not stw or mon(stw) != wk or a.get('status') not in WO_STATUS:
            continue
        for pl in (a.get('assignedPlaces') or []):
            if not pl or not pl.get('pid') or pl['pid'] not in placements:
                continue
            post.setdefault(pl['pid'], []).append((a, str(pl.get('slot') or '')))
    out = {}
    for a in apps:
        stw = a.get('start') or a.get('week')
        if not stw or mon(stw) != prev or a.get('status') not in PREV_STATUS:
            continue
        for pl in (a.get('assignedPlaces') or []):
            if not pl or not pl.get('pid') or pl['pid'] not in placements:
                continue
            slot = str(pl.get('slot') or '')
            same = False
            for (b, bslot) in post.get(pl['pid'], []):
                if b is a or not same_banner(a, b):
                    continue
                if (not slot) or (not bslot) or slot == bslot:
                    same = True
            if same:
                out[names.get(pl['pid'], '') + slot] = (a.get('id'), a.get('text') or '', a.get('advertiser') or a.get('company') or '')
    return out


def js_round(x):
    return int(math.floor(x + 0.5))


def split_targets(byday, n):
    out = {}
    for d in ('월', '화', '수'):
        total = float(byday.get(d, 0) or 0)
        out[d] = [js_round(js_round(total * k / n * 10) / 10.0) for k in range(1, n + 1)]
    return out


def sim_marks(plan, byday, n):
    """r192 묶음 경계 — 누적은 전체 행(숨김 포함), 표시는 보이는 행에 닿는 경계만."""
    tg = split_targets(byday, n)
    out = []
    cum = {'월': 0, '화': 0, '수': 0}
    idx = {'월': 0, '화': 0, '수': 0}
    for i, r in enumerate(plan):
        if not r.get('assoc'):
            continue
        d = r.get('day')
        cum[d] += 1
        while idx[d] < len(tg[d]) and cum[d] >= tg[d][idx[d]]:
            out.append({'i': i, 'day': d, 'k': idx[d] + 1, 't': tg[d][idx[d]], 'cum': cum[d], 'visible': not r.get('hide')})
            idx[d] += 1
    return out


def static_checks():
    pages = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    bad, old = [], []
    nv = 0
    for f in pages:
        s = open(f, encoding='utf-8').read()
        vs = re.findall(r'\?v=([0-9a-z]+)', s)
        nv += len(vs)
        if vs and any(v != VER for v in vs):
            bad.append((os.path.basename(f), sorted(set(vs))))
        for oi in OLD:
            if oi in s:
                old.append(os.path.basename(f))
    chk('캐시 버스터 전 페이지(33개 · ?v= %d곳) %s' % (nv, VER), len(pages) == 33 and nv == 97 and not bad, (len(pages), nv, bad[:4]))
    chk('구버전 캐시 버스터(%s) 잔존 0' % '/'.join(OLD), not old, old[:4])

    app = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    rel = os.path.join(ROOT, 'docs', 'releases-r195.md')
    reldoc = open(rel, encoding='utf-8').read() if os.path.exists(rel) else ''
    hdocs = open(os.path.join(ROOT, 'admin-docs.html'), encoding='utf-8').read()

    chk('admin-docs.html 안내 문구 — r195 원클릭 완료 버튼 설명(✅ 철거완료 · ✅ 확인완료 · ↩️ 완료취소 · 인쇄 미출력) + r194 문구 유지',
        '게첨사진이 없고 이번 주 설치·이어 게시도 없는 게시대·동에는 <b>✅ 철거완료</b>(회수만 있는 동) · <b>✅ 확인완료</b>(빈 동) 버튼이 붙고, 누르면 완료 처리해 표에서 숨깁니다(「게시 완료 보기」에서 <b>↩️ 완료취소</b>로 되돌리고, 인쇄에는 나오지 않습니다).' in hdocs
        and '체크하면 함께 보여 줍니다(⚠️ 미입고 자리는 그대로 표시).' in hdocs
        and 'id="woShowPhotoDoneChk"' in hdocs and '<span>게시 완료 보기</span>' in hdocs)

    chk('app.js — r195 db.woDone 기본값·정규화(시드 2곳 · 부팅 · sbApplyRemote) + 공용 DB 스냅샷(db JSON 직렬화)에 함께 저장',
        app.count('woDone: {},') >= 2
        and app.count("if (!db.woDone || typeof db.woDone !== 'object' || Array.isArray(db.woDone)) db.woDone = {};") >= 2
        and 'function sbServerSnapshot() {' in app
        and 'function sbApplyRemote(row) {' in app)

    chk('app.js — r195 원클릭 완료 판정(동 단위 dongKey · hasInstall · hasRemove → eligible = !photo && !install · kind remove/empty) · 숨김 r.hide = !showPhotoDone && (dongPhoto || isManualDone) && !miss',
        "dongKey: p.id + '|' + codeLetter, hasInstall: !!(pa || ct), hasRemove: !!ra," in app
        and "g.eligible = !g.photo && !g.install;" in app
        and "g.kind = g.remove ? 'remove' : 'empty';" in app
        and "g.done = !!(g.eligible && doneWk && doneWk[k]);" in app
        and "r.hide = !showPhotoDone && (!!r.dongPhoto || r.isManualDone) && !r.miss;" in app
        and "r.hide = !showPhotoDone && !!r.dongPhoto && !r.miss;" not in app)

    chk('app.js — r195 버튼(첫 보이는 행 게시 할 현수막 광고내용 칸 · ✅ 철거완료/✅ 확인완료/↩️ 완료취소 · data-wodone) · 클릭 처리(woDoneToggle → db.woDone[wkS][dongKey] 저장 → save → renderWorkOrder · 완료 상태면 삭제)',
        '''var WO_DONE_SLOT = '<span class="wo-done-slot"></span>';''' in app
        and "function woDoneBtnHTML(r) {" in app
        and "var label = kind === 'remove' ? '✅ 철거완료' : '✅ 확인완료';" in app
        and ">↩️ 완료취소</button>" in app
        and 'data-wodone="1" data-wodonekey="' in app
        and "function woDoneToggle(key, kind) {" in app
        and "m[key] = { kind: k, at: new Date().toISOString() };" in app
        and "delete m[key];" in app
        and "if (el.hasAttribute('data-wodone')) { woDoneToggle(el.getAttribute('data-wodonekey') || '', el.getAttribute('data-wodonekind') || ''); return; }" in app
        and "[data-wosplitn],[data-woftoggle],[data-wodone],[data-woday]" in app
        and "if (r.woDoneEligible && !woDoneBtnPlaced[r.dongKey]) { woDoneBtnPlaced[r.dongKey] = true; doneBtn = woDoneBtnHTML(r); }" in app
        and "body += woDoneSlotHTML(r.html, doneBtn).replace(" in app
        and "woDoneMap: function () { return JSON.parse(JSON.stringify(db.woDone || {})); }," in app)

    chk('style.css — r195 .wo-done-btn(확인완료 초록 · 철거완료 파랑 · 완료취소 회색) + @media print display:none !important + body.print-wo + r194 규칙 유지',
        '#woTable .wo-done-btn{' in css
        and '#woTable .wo-done-btn.remove{' in css
        and '#woTable .wo-done-btn.undo{' in css
        and '.wo-done-btn{display:none !important}' in css
        and 'body.print-wo .wo-done-btn{display:none !important}' in css
        and '#woTable tbody tr.wo-row-cont > td.wo-cont-cell.wo-ret-cell{background:#f3e8ff !important;' in css)

    chk('README r195 절 · docs/releases-r195.md 존재 · 캐시 버스터 %s 기재' % VER,
        'r195' in readme and VER in readme
        and len(reldoc) > 800 and 'r195' in reldoc and VER in reldoc, (len(reldoc), os.path.exists(rel)))


def shot(pg, name):
    try:
        pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.className = 'toast'; }")
        pg.wait_for_timeout(120)
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name))
    except Exception:
        pass


def route_maker(rowbox):
    def route_st(route):
        rq = route.request
        if rq.method == 'GET' and '/rest/v1/lottery_state' in rq.url:
            route.fulfill(status=200, content_type='application/json', body=json.dumps([rowbox['row']], ensure_ascii=False))
        elif rq.method != 'GET' and '/rest/v1/' in rq.url:
            BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
            route.fulfill(status=200, content_type='application/json', body='[]')
        else:
            route.continue_()
    return route_st


def new_page(browser, rowbox, viewport=(1440, 1000)):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
    ctx.route('**/rest/v1/**', route_maker(rowbox))
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    return ctx, pg, errs


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=40000)
    except Exception:
        pass


def open_page(pg, base, page):
    pg.goto(base + page, wait_until='domcontentloaded')
    wait_sync(pg)
    pg.wait_for_timeout(700)


STATE_JS = """() => {
  const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark):not(.wo-empty-row)'));
  const marks = Array.from(document.querySelectorAll('#woTable tbody tr.wo-bundle-mark'));
  const chk = document.querySelector('#woShowPhotoDoneChk');
  const byDay = {};
  rows.forEach(tr => { const d = tr.getAttribute('data-wo-day'); byDay[d] = (byDay[d] || 0) + 1; });
  const vp = rows.filter(t => t.getAttribute('data-wo-photo') === '1');
  return {
    week: SEOSAN_VERIFY.woWeek(),
    chkExists: !!chk, chkChecked: !!(chk && chk.checked),
    chkLabel: chk && chk.closest('label') ? chk.closest('label').textContent.trim() : '',
    info: (document.querySelector('#woInfo') || {}).textContent || '',
    lines: (document.querySelector('#woLines') || {}).innerText.replace(/\\s+/g, ' '),
    n: rows.length, byDay: byDay, marks: marks.length,
    photo: vp.length,
    photoRet: vp.filter(t => t.getAttribute('data-wo-ret') === '1').length,
    photoMiss: vp.filter(t => t.getAttribute('data-wo-miss') === '1').length,
    photoPlain: vp.filter(t => t.getAttribute('data-wo-ret') !== '1' && t.getAttribute('data-wo-miss') !== '1').length,
    ret: rows.filter(t => t.getAttribute('data-wo-ret') === '1').length,
    miss: rows.filter(t => t.getAttribute('data-wo-miss') === '1').length,
    cont: rows.filter(t => t.getAttribute('data-cont') === '1').length,
    dongEnd: rows.filter(t => t.getAttribute('data-dong-end') === '1').length,
    blankCells: document.querySelectorAll('#woTable td.wo-cont-blank').length,
    photoTags: (document.querySelector('#woTable').innerText.match(/📷 게시완료/g) || []).length,
    emptyRows: document.querySelectorAll('#woTable tr.wo-empty-row').length,
    plan: SEOSAN_VERIFY.woRowPlan().length,
    slots: rows.map(t => (t.querySelector('td') || {}).innerText ? t.querySelector('td').innerText.trim() : '')
  };
}"""

PLAN_JS = "() => SEOSAN_VERIFY.woRowPlan()"

DONG_JS = """() => {
  const plan = SEOSAN_VERIFY.woRowPlan();
  const vis = plan.filter(r => !r.hide);
  const trs = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark):not(.wo-empty-row)'));
  if (vis.length !== trs.length) return { ok: false, why: 'len', vis: vis.length, trs: trs.length };
  let bad = 0, ex = [], shifted = 0;
  const visIdx = []; plan.forEach((r, i) => { if (!r.hide) visIdx.push(i); });
  for (let i = 0; i < vis.length; i++) {
    const exp = (i === vis.length - 1) || (vis[i + 1].dong !== vis[i].dong) || (vis[i + 1].pid !== vis[i].pid);
    const got = trs[i].getAttribute('data-dong-end') === '1';
    if (exp !== got) { bad++; if (ex.length < 3) ex.push([i, vis[i].pid, vis[i].dong, exp, got]); }
    if (got !== trs[i].classList.contains('wo-dong-end')) bad++;
    const pi = visIdx[i];
    const oldExp = (pi === plan.length - 1) || (plan[pi + 1].dong !== plan[pi].dong) || (plan[pi + 1].pid !== plan[pi].pid);
    if (oldExp !== exp) shifted++;
  }
  return { ok: bad === 0, bad: bad, ex: ex, total: vis.length, dongEnd: trs.filter(t => t.getAttribute('data-dong-end') === '1').length,
    hidden: plan.filter(r => r.hide).length, shifted: shifted };
}"""

CONT_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr[data-cont="1"]')).map(tr => {
  const tds = Array.from(tr.querySelectorAll('td'));
  return { slot: tds[0].innerText.trim(),
    rmCls: tds[1].className, rmBlank: tds[1].classList.contains('blank') || tds[2].classList.contains('blank'),
    rmBadge: (tds[1].querySelector('.wo-cont-badge') || {}).textContent || '',
    rmRetTag: (tds[1].querySelector('.wo-ret-tag') || {}).textContent || '',
    rmText: tds[1].innerText.replace(/\\s+/g, ' ').trim(), rmCo: tds[2].innerText.trim(),
    rmTitle: tds[1].getAttribute('title') || '', rmCoTitle: tds[2].getAttribute('title') || '',
    rmColor: getComputedStyle(tds[1]).color, rmBg: getComputedStyle(tds[1]).backgroundColor,
    rmCoColor: getComputedStyle(tds[2]).color,
    psBadge: (tds[3].querySelector('.wo-cont-badge') || {}).textContent || '',
    psPhoto: !!tds[3].querySelector('.wo-photo-tag'),
    psText: tds[3].innerText.replace(/\\s+/g, ' ').trim(), psColor: getComputedStyle(tds[3]).color,
    blankCell: !!tr.querySelector('td.wo-cont-blank'),
    trColor: getComputedStyle(tds[0]).color, dongEnd: tr.getAttribute('data-dong-end') === '1' };
})"""

MARKS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr.wo-bundle-mark')).map(x => ({
    day: x.getAttribute('data-bundle-day'), k: +x.getAttribute('data-bundle-k'), n: +x.getAttribute('data-bundle-n'),
    t: +x.getAttribute('data-bundle-target'), cum: +x.getAttribute('data-bundle-cum'),
    txt: x.innerText.replace(/\\s+/g, ' ').trim() }))"""


def btn_oracle(plan):
    """r195 — 작업지시서 원클릭 완료 버튼 oracle.
       게시대·동(dongKey = pid + '|' + 동 글자) 단위: 게첨사진 없음(dongPhoto 거짓) && 이번 주 설치(pa)·이어게시(ct) 없음(hasInstall 거짓) 이면 버튼 대상.
       회수(hasRemove)가 있으면 kind remove(✅ 철거완료) · 없으면 kind empty(✅ 확인완료)."""
    agg = {}
    for r in plan:
        k = r.get('dongKey') or (str(r['pid']) + '|' + str(r.get('dong') or ''))
        g = agg.setdefault(k, {'photo': False, 'install': False, 'remove': False, 'n': 0})
        g['n'] += 1
        if r.get('dongPhoto'):
            g['photo'] = True
        if r.get('hasInstall'):
            g['install'] = True
        if r.get('hasRemove'):
            g['remove'] = True
    out = {}
    for k, g in agg.items():
        if (not g['photo']) and (not g['install']):
            kind = 'remove' if g['remove'] else 'empty'
            out[k] = {'kind': kind, 'label': '✅ 철거완료' if kind == 'remove' else '✅ 확인완료', 'n': g['n']}
    return out


BTN_JS = """() => Array.from(document.querySelectorAll('#woTable .wo-done-btn')).map(b => {
  const tr = b.closest('tr'); const tds = Array.from(tr.querySelectorAll('td'));
  const td = b.closest('td'); const br = b.getBoundingClientRect(), dr = td.getBoundingClientRect();
  return { key: b.getAttribute('data-wodonekey'), kind: b.getAttribute('data-wodonekind'), text: b.textContent.trim(),
    cls: b.className, type: b.getAttribute('type'), title: b.getAttribute('title') || '',
    trSlot: tds[0].innerText.trim(), tdIndex: tds.indexOf(td),
    display: getComputedStyle(b).display, fontSize: getComputedStyle(b).fontSize,
    fits: br.right <= dr.right + 1 && br.bottom <= dr.bottom + 1 && br.left >= dr.left - 1 && br.top >= dr.top - 1,
    rowH: Math.round(tr.getBoundingClientRect().height),
    rowDone: tr.getAttribute('data-wo-done') || '', doneDone: tr.getAttribute('data-wo-done-done') || '' };
})"""

ROWSTAT_JS = """() => { const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark):not(.wo-empty-row)'));
  const wb = rows.filter(t => t.querySelector('.wo-done-btn')).map(t => Math.round(t.getBoundingClientRect().height));
  const nb = rows.filter(t => !t.querySelector('.wo-done-btn')).map(t => Math.round(t.getBoundingClientRect().height));
  return { withBtn: wb.length, maxWith: Math.max.apply(null, wb.concat([0])), maxNo: Math.max.apply(null, nb.concat([0])), n: rows.length }; }"""


def main():
    static_checks()
    row = rest_state()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    st = row['state']
    apps = st.get('apps') or []
    print('  공용 DB version', row['version'], '· updated', row.get('updated_at'))
    chk('REST /lottery_state 읽기 — HTTP 200 · version %s' % row['version'], int(row.get('version') or 0) >= 325)
    chk('공용 DB 읽기 전용 — 이번 리비전은 DB 를 바꾸지 않음 (version %s · delivered+입고대기 0건 확인)' % row['version'],
        not [a.get('id') for a in apps if a.get('delivered') is True and a.get('status') == '입고대기'])

    wk = '2026-12-28'
    pidx = photo_index(st, wk)
    mkeys = miss_keys(st, wk)
    rlabels = ret_labels(st, wk)
    exp_cont = oracle_wo_cont(st, wk)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            box = {'row': copy.deepcopy(row)}
            ctx, pg, errs = new_page(browser, box)
            open_page(pg, base, 'admin-docs.html')
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(300)

            # ── 1) 기본 상태 — 게시 완료 숨김 (체크박스 미체크)
            s0 = pg.evaluate(STATE_JS)
            plan0 = pg.evaluate(PLAN_JS)
            n_plan = len(plan0)
            hidden_exp = [r for r in plan0 if (r['dongPhoto'] and not r['miss'])]   # r194 — ret 예외 없음
            vis_exp = [r for r in plan0 if not (r['dongPhoto'] and not r['miss'])]
            byday_exp = {}
            for r in vis_exp:
                byday_exp[r['day']] = byday_exp.get(r['day'], 0) + 1
            vis_photo_exp = [r for r in vis_exp if r['photo']]
            hidden_empty = [r for r in hidden_exp if not r['photo']]
            # oracle — 사진 판정(r188) · 게시대·동 단위 사진(r193) · 미입고(r183)
            bad_photo = [r['pid'] + ':' + r['code'] for r in plan0 if bool(r['photo']) != (bool(r['assoc']) and photo_done(pidx, r['pid'], r['code']))]
            bad_dongphoto = [r['pid'] + ':' + r['code'] for r in plan0 if bool(r['dongPhoto']) != photo_done(pidx, r['pid'], r['code'])]
            bad_miss = [r['pid'] + ':' + r['code'] for r in plan0 if bool(r['miss']) != (str(r['pid']) + ':' + str(r['code']) in mkeys)]
            chk('oracle 대조 — 580행 게시완료(📷) 판정 일치(불일치 %d) · 게시대·동 사진(dongPhoto) 판정이 공용 DB state.photos 와 100%% 일치(불일치 %d) · ⚠️ 미입고 판정 일치(불일치 %d) · 게시완료 행 %d(회수요청 %d · 미입고 %d) · dongPhoto 행 %d'
                % (len(bad_photo), len(bad_dongphoto), len(bad_miss), len(hidden_exp) + len(vis_photo_exp),
                   sum(1 for r in plan0 if r['photo'] and r['ret']), sum(1 for r in plan0 if r['photo'] and r['miss']),
                   sum(1 for r in plan0 if r['dongPhoto'])),
                not bad_photo and not bad_dongphoto and not bad_miss, (bad_photo[:4], bad_dongphoto[:4], bad_miss[:4]))
            # r193 — 게시대·동(pid + dong) 단위: 한 동 안의 모든 행이 같은 dongPhoto 값을 갖고, 사진 있는 동은 빈자리까지 숨김(예외 ret/miss 만 표시)
            grp = {}
            for r in plan0:
                k = r['pid'] + '|' + (r['dong'] or '')
                g = grp.setdefault(k, {'n': 0, 'dp': 0, 'hid': 0, 'visExc': 0, 'visOther': []})
                g['n'] += 1
                if r['dongPhoto']: g['dp'] += 1
                if r['hide']: g['hid'] += 1
                elif r['miss']: g['visExc'] += 1      # r194 — 표시 예외는 ⚠️ 미입고뿐(📦 회수요청도 숨김)
                else: g['visOther'].append(r['code'])
            mixed = [k for k, g in grp.items() if 0 < g['dp'] < g['n']]
            photo_dongs = [k for k, g in grp.items() if g['dp'] == g['n'] and g['n'] > 0]
            nonphoto_dongs = [k for k, g in grp.items() if g['dp'] == 0]
            bad_photo_dong = [k for k in photo_dongs if grp[k]['hid'] + grp[k]['visExc'] != grp[k]['n'] or grp[k]['visOther']]
            bad_nonphoto_dong = [k for k in nonphoto_dongs if grp[k]['hid'] != 0]
            chk('r194 게시대·동 단위 판정 — 사진 있는 동 %d개(모든 행 dongPhoto) · 동 안 혼합 0 · 사진 있는 동에서 남는 행은 예외(⚠️미입고)뿐(어기는 동 %d · 📦회수요청 남은 동 0) · 사진 없는 동(%d개) 숨김 0(어기는 동 %d) · 빈자리 포함 숨김 %d행'
                % (len(photo_dongs), len(bad_photo_dong), len(nonphoto_dongs), len(bad_nonphoto_dong), len(hidden_empty)),
                not mixed and not bad_photo_dong and not bad_nonphoto_dong and len(hidden_empty) > 0,
                (mixed[:3], bad_photo_dong[:3], bad_nonphoto_dong[:3], len(hidden_empty)))
            # r193 — 대표 예시(오사삼거리B · 테크노밸리 주거지역C · 테크노밸리 상업지역B): 빈자리까지 숨기고 보드 전체가 표에서 사라짐
            pname = {p['id']: p.get('name', '') for p in (st.get('placements') or [])}
            name2pid = {v: k for k, v in pname.items()}
            ex = []
            for nm, codes in (('오사삼거리', ['B1']), ('테크노밸리 주거지역', ['C1', 'C5']), ('테크노밸리 상업지역', ['B5'])):
                pid = name2pid.get(nm)
                rows_nm = [r for r in plan0 if r['pid'] == pid]
                ex.append({'name': nm, 'pid': pid, 'n': len(rows_nm), 'hidden': sum(1 for r in rows_nm if r['hide']),
                           'codes': {c: next((('hidden' if r['hide'] else 'VISIBLE') + ('/photo' if r['photo'] else '/empty') for r in rows_nm if r['code'] == c), 'NO-ROW') for c in codes},
                           'inDom': [c for c in codes if (nm + c) in s0['slots']]})
            chk('r194 대표 예시 — 오사삼거리B1 · 테크노밸리 주거지역C1·C5 · 테크노밸리 상업지역B5(빈자리)가 숨김 · 그 보드의 모든 행이 표에서 사라짐: %s'
                % ' / '.join('%s %d/%d행 codes=%s' % (e['name'], e['hidden'], e['n'], e['codes']) for e in ex),
                all(e['pid'] and e['n'] > 0 and e['hidden'] == e['n'] and not e['inDom'] and all(v.startswith('hidden/empty') for v in e['codes'].values()) for e in ex), ex)
            chk('admin-docs 기본(2026-12-30 수 · 이번 주 2026-12-28) — 「게시 완료 보기」 체크박스 존재 · 기본 미체크',
                s0['week'] == wk and s0['chkExists'] and s0['chkChecked'] is False and s0['chkLabel'] == '게시 완료 보기'
                and pg.evaluate("SEOSAN_VERIFY.woShowPhotoDoneChecked()") is False, s0)
            chk('기본 숨김 — %d행 중 %d행 표시 · 숨김 %d · 일별 %s · info 「게시 완료 %d건 숨김」'
                % (n_plan, len(vis_exp), len(hidden_exp), byday_exp, len(hidden_exp)),
                s0['n'] == len(vis_exp) and s0['plan'] == n_plan and s0['byDay'] == byday_exp
                and s0['info'] == '이번 회차 배정 424매 · 회수 417매 · 게시 완료 ' + str(len(hidden_exp)) + '건 숨김', s0)
            chk('기본 숨김 — 화면에 남은 📷 게시완료 행 %d(📦 회수요청 %d + ⚠️ 미입고 %d)뿐 · 일반 게시완료 0 · 📷 태그 %d개 · wo-cont-blank 0'
                % (len(vis_photo_exp), sum(1 for r in vis_photo_exp if r['ret']), sum(1 for r in vis_photo_exp if r['miss']), len(vis_photo_exp)),
                s0['photo'] == len(vis_photo_exp) and s0['photoRet'] == sum(1 for r in vis_photo_exp if r['ret'])
                and s0['photoMiss'] == sum(1 for r in vis_photo_exp if r['miss'])
                and s0['photoPlain'] == 0 and s0['photoTags'] == len(vis_photo_exp) and s0['blankCells'] == 0, s0)
            vis_other_in_photo = [r['pid'] + ':' + r['code'] for r in vis_exp if r['dongPhoto'] and not r['miss']]
            chk('기본 숨김 — 게시완료 동(사진 있는 게시대·동)에서 남은 행은 예외(⚠️미입고)뿐 · 빈자리·일반 완료·📦회수요청 행 표시 %d · 숨긴 빈자리 %d행'
                % (len(vis_other_in_photo), len(hidden_empty)),
                not vis_other_in_photo and len(hidden_empty) > 0, (vis_other_in_photo[:4], len(hidden_empty)))
            chk('기본 숨김 — 요약 줄·설치 요약 전체 기준 그대로(철거 417 · 🔁 이어 게시 9매는 회수 제외 (전주 게시 426매 중) · 설치 424 · 협회설치 424 월177/화156/수91)',
                '철거(회수) : 총 417매 ( 월 168매, 화 156매, 수 93매 )' in s0['lines']
                and '🔁 이어 게시 9매는 회수 제외 (전주 게시 426매 중)' in s0['lines']
                and '설치(게시) : 총 424매 ( 월 177매, 화 156매, 수 91매 )' in s0['lines']
                and '총 424매 설치 / 협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 )' in s0['lines'], s0['lines'][:400])
            d0 = pg.evaluate(DONG_JS)
            chk('기본 숨김 — 게시동 굵은 구분선(wo-dong-end)을 보이는 %d행 기준으로 재계산(불일치 0 · 구분선 %d행 · 숨김 때문에 위치가 바뀐 구분선 %d행)'
                % (len(vis_exp), d0.get('dongEnd', -1), d0.get('shifted', -1)),
                d0['ok'] and d0['total'] == len(vis_exp) and d0['hidden'] == len(hidden_exp) and d0.get('shifted', 0) > 0, d0)
            shot(pg, 'local_admin-docs_r195_default_hidden.png')
            pg.evaluate("""() => { const tr = document.querySelector('#woTable tbody tr[data-wo-miss="1"]'); if (tr) tr.scrollIntoView({block:'center'}); }""")
            pg.wait_for_timeout(250)
            shot(pg, 'local_admin-docs_r195_default_miss_only.png')

            # ── 2) r194 기본 상태 — 📦 회수요청 6자리는 게시완료 동(dongPhoto)이라 기본 숨김 · ⚠️ 미입고 빨강만 남는다
            ret_plan = [r for r in plan0 if r['ret'] and not r['cont']]
            ret_vis = [r for r in ret_plan if not r['hide']]
            ret_names = set(pname.get(r['pid'], '') + r['code'] for r in ret_plan)
            ret_dom = pg.evaluate("""() => Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-ret="1"]')).map(tr => tr.querySelector('td').innerText.trim())""")
            chk('r194 기본 숨김 — 📦 회수요청 %d자리 전부 숨김(게시대·동 사진 있음 %d · 표시 %d · 표에 남은 회수요청 행 %d) · oracle 회수요청 6자리 일치'
                % (len(ret_plan), sum(1 for r in ret_plan if r['dongPhoto']), len(ret_vis), len(ret_dom)),
                len(ret_plan) == 6 and ret_names == rlabels and all(r['dongPhoto'] for r in ret_plan)
                and len(ret_vis) == 0 and len(ret_dom) == 0 and not (ret_names & set(s0['slots'])),
                (ret_plan[:2], ret_names, rlabels, ret_dom))
            if ret_vis or ret_dom:
                pass
            miss_row = pg.evaluate("""() => { const tr = document.querySelector('#woTable tbody tr[data-wo-miss="1"]'); if (!tr) return null;
                const tds = Array.from(tr.querySelectorAll('td'));
                return { slot: tds[0].innerText.trim(), ps: tds[3].innerText.replace(/\\s+/g, ' ').trim(), color: getComputedStyle(tds[3]).color,
                  miss: !!tds[3].querySelector('.wo-miss-tag'), photo: !!tds[3].querySelector('.wo-photo-tag'), photoAttr: tr.getAttribute('data-wo-photo') }; }""")
            chk('기본 상태 r183 미입고 1행(석림주공사거리2) — 빨간 글씨(rgb(220,38,38)) · ⚠️ 미입고 태그 · 사진 매칭이어도 숨기지 않음',
                miss_row and miss_row['slot'] == '석림주공사거리2' and miss_row['miss'] and miss_row['color'] == 'rgb(220, 38, 38)'
                and miss_row['photoAttr'] == '1', miss_row)
            c0 = pg.evaluate(CONT_JS)
            vis_cont_exp = [r for r in plan0 if r['cont'] and not r['hide']]
            ok_c0 = len(c0) == len(vis_cont_exp) and all(
                not c['rmBlank'] and c['rmBadge'] == '🔁 이어 게시(유지)' and c['rmCo'] == exp_cont.get(c['slot'], ('', '', ''))[2]
                and exp_cont.get(c['slot'], ('', '', ''))[1] in c['rmText'] and c['rmColor'] == 'rgb(29, 78, 216)'
                and c['rmBg'] == 'rgb(244, 247, 253)' and c['rmTitle'].startswith('🔁 이어 게시(유지) ') and not c['blankCell'] for c in c0)
            chk('기본 상태 남은 이어 게시 %d행(게시완료 동 사진 때문에 모두 숨김 · 0 기대) — 회수 칸 전주 현수막 + 🔁 이어 게시(유지) 배지 · 파란 글씨 · 빈 칸 아님'
                % len(vis_cont_exp),
                len(vis_cont_exp) == 0 and ok_c0, (c0, vis_cont_exp))

            # ── 3) 체크박스 클릭 — 게시 완료 보기
            pg.locator('#woShowPhotoDoneChk').click()
            pg.wait_for_timeout(450)
            s1 = pg.evaluate(STATE_JS)
            plan1 = pg.evaluate(PLAN_JS)
            photo_all = sum(1 for r in plan1 if r['photo'])
            cont_all = sum(1 for r in plan1 if r['cont'])
            chk('「게시 완료 보기」 클릭 → 체크 · %d행 전부 표시 · 📷 게시완료 %d행 · 이어 게시 %d행 · info 숨김 문구 사라짐'
                % (len(plan1), photo_all, cont_all),
                s1['chkChecked'] and pg.evaluate("SEOSAN_VERIFY.woShowPhotoDoneChecked()") is True
                and s1['n'] == len(plan1) and s1['photo'] == photo_all and s1['cont'] == cont_all
                and s1['ret'] == len(rlabels) and '숨김' not in s1['info'] and s1['info'] == '이번 회차 배정 424매 · 회수 417매', s1)
            d1 = pg.evaluate(DONG_JS)
            chk('게시 완료 보기 — %d행 전체에서 게시동 구분선 %d행(불일치 0 · 숨김 0 · shifted 0)' % (len(plan1), d1.get('dongEnd', -1)),
                d1['ok'] and d1['total'] == len(plan1) and d1['hidden'] == 0 and d1['shifted'] == 0, d1)
            shot(pg, 'local_admin-docs_r195_checked_show.png')
            ex_back = [nm + c for nm, c in (('오사삼거리', 'B1'), ('테크노밸리 주거지역', 'C1'), ('테크노밸리 주거지역', 'C5'), ('테크노밸리 상업지역', 'B5')) if (nm + c) in s1['slots']]
            chk('게시 완료 보기 — r193 으로 숨겼던 빈자리(오사삼거리B1 · 테크노밸리 주거지역C1·C5 · 테크노밸리 상업지역B5) 복원 표시 %d/4' % len(ex_back),
                len(ex_back) == 4, (ex_back, s1['slots'][:10]))
            ret_rows = pg.evaluate("""() => Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-ret="1"]')).map(tr => {
                const tds = Array.from(tr.querySelectorAll('td'));
                return { slot: tds[0].innerText.trim(), tag: (tds[1].querySelector('.wo-ret-tag') || {}).textContent || '',
                  txt: tds[1].innerText.replace(/\\s+/g, ' ').trim(), color: getComputedStyle(tds[1]).color, bg: getComputedStyle(tds[1]).backgroundColor }; })""")
            chk('게시 완료 보기 — r194 로 숨겼던 📦 회수요청 %d행 복원 표시 · r186 보라 강조(rgb(91,33,182) · 배경 rgb(243,232,255) · 📦 회수요청 · 서산포도5년연속수출달성28톤) 그대로'
                % len(ret_rows),
                len(ret_rows) == len(rlabels) and set(r['slot'] for r in ret_rows) == rlabels
                and all(r['tag'] == '📦 회수요청' and r['color'] == 'rgb(91, 33, 182)' and r['bg'] == 'rgb(243, 232, 255)'
                        and '서산포도5년연속수출달성28톤' in r['txt'] for r in ret_rows), (ret_rows[:2], rlabels))
            pg.evaluate("""() => { const tr = document.querySelector('#woTable tbody tr[data-wo-ret="1"]'); if (tr) tr.scrollIntoView({block:'center'}); }""")
            pg.wait_for_timeout(250)
            shot(pg, 'local_admin-docs_r195_checked_ret.png')

            # ── 4) 이어 게시 전부 — 회수 칸 복원(oracle 대조) · 회수요청 oracle
            c1 = pg.evaluate(CONT_JS)
            ok_cont = len(c1) == len(exp_cont) and set(c['slot'] for c in c1) == set(exp_cont.keys())
            det = []
            for c in c1:
                e = exp_cont.get(c['slot'])
                if not e:
                    ok_cont = False
                    det.append((c['slot'], 'no-oracle'))
                    continue
                if not (not c['rmBlank'] and c['rmBadge'] == '🔁 이어 게시(유지)' and e[1] and e[1] in c['rmText']
                        and c['rmCo'] == e[2] and c['rmColor'] == 'rgb(29, 78, 216)' and c['rmCoColor'] == 'rgb(29, 78, 216)'
                        and c['rmBg'] == 'rgb(244, 247, 253)' and c['rmTitle'] == '🔁 이어 게시(유지) ' + e[1]
                        and c['rmCoTitle'] == '🔁 이어 게시(유지) ' + e[2] and not c['blankCell'] and not c['rmRetTag']):
                    ok_cont = False
                    det.append((c['slot'], c['rmText'], c['rmCo'], c['rmTitle'], e))
            chk('이어 게시 %d행 — 회수 두 칸에 전주 현수막(광고내용·업체 oracle 일치) · 🔁 이어 게시(유지) 배지 · 파란 글씨 rgb(29,78,216) · 배경 rgb(244,247,253) · title · 빈 칸 0' % len(exp_cont),
                ok_cont, det[:3] or (len(c1), sorted(exp_cont.keys())))
            chk('이어 게시 %d행 — 게시 칸 r190 표시 유지(🔁 이어 게시 배지 · 파란 글씨 · 📷 게시완료 %d행) · 행 전체 파란 글씨'
                % (len(c1), sum(1 for c in c1 if c['psPhoto'])),
                all(c['psBadge'] == '🔁 이어 게시' and c['psColor'] == 'rgb(29, 78, 216)' and c['trColor'] == 'rgb(29, 78, 216)' for c in c1)
                and sum(1 for c in c1 if c['psPhoto']) == sum(1 for r in plan1 if r['cont'] and r['photo'])
                and all((exp_cont[c['slot']][1] in c['psText']) for c in c1 if c['slot'] in exp_cont), c1[:2])
            ret_slots = [s1['slots'][i] for i, r in enumerate(plan1) if r['ret'] and not r['cont']]
            chk('회수요청(r186) oracle 대조 — 전주 2026-W50-56 returnRequested 6자리와 작업지시서 회수요청 행 %d 일치' % len(ret_slots),
                set(ret_slots) == rlabels and len(ret_slots) == 6, (ret_slots, rlabels))
            pg.evaluate("""() => { const tr = document.querySelector('#woTable tbody tr[data-cont="1"]'); if (tr) tr.scrollIntoView({block:'center'}); }""")
            pg.wait_for_timeout(300)
            shot(pg, 'local_admin-docs_r195_checked_cont.png')

            # ── 5) 다시 끄기 → 숨김 복귀
            pg.locator('#woShowPhotoDoneChk').click()
            pg.wait_for_timeout(450)
            s2 = pg.evaluate(STATE_JS)
            chk('체크박스 다시 끄기 → %d행 · 게시 완료 %d건 숨김 복귀 · 체크박스 미체크' % (len(vis_exp), len(hidden_exp)),
                s2['chkChecked'] is False and s2['n'] == len(vis_exp) and ('게시 완료 ' + str(len(hidden_exp)) + '건 숨김') in s2['info']
                and pg.evaluate("SEOSAN_VERIFY.woShowPhotoDoneChecked()") is False, s2)

            # ── 6) 묶음 분할 6등분 — 숨김 상태에서는 보이는 행에 닿는 경계만 · 게시 완료 보기 시 전부
            pg.evaluate("SEOSAN_VERIFY.woSplitSelSet('6')")
            pg.wait_for_timeout(400)
            summary = pg.evaluate("SEOSAN_VERIFY.woSummary()")
            byday_assoc = summary['assoc']['byDay']
            sim = sim_marks(plan0, byday_assoc, 6)
            exp_vis_marks = [m for m in sim if m['visible']]
            mk0 = pg.evaluate(MARKS_JS)
            cap = pg.evaluate("(document.querySelector('#woSplitFloat .wof-cap') || {}).textContent || ''")
            chk('묶음 분할 6등분 + 기본 숨김 — 경계선 %d개(전체 누적 기준 %d개 중 보이는 행에 닿는 것만) · day/k/target/cum DOM=oracle 일치 · 분할표 협회설치 월%s/화%s/수%s 그대로'
                % (len(exp_vis_marks), len(sim), byday_assoc['월'], byday_assoc['화'], byday_assoc['수']),
                len(mk0) == len(exp_vis_marks) and [(m['day'], m['k'], m['t'], m['cum']) for m in mk0] == [(m['day'], m['k'], m['t'], m['cum']) for m in exp_vis_marks]
                and all(not m['visible'] or True for m in sim)
                and ('월 %d매' % byday_assoc['월']) in cap and ('화 %d매' % byday_assoc['화']) in cap and ('수 %d매' % byday_assoc['수']) in cap,
                (mk0, exp_vis_marks, cap))
            if mk0:
                last = mk0[-1]['txt']
                chk('묶음 분할 6등분 + 기본 숨김 — 마지막 경계선 문구에 등분·누적 표시(「%s」)' % last[:50],
                    ('6묶음 끝' in last or '묶음 끝' in last) and ('누적 %d매' % mk0[-1]['cum']) in last, last)
            shot(pg, 'local_admin-docs_r195_split6_hidden.png')
            pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(true)")
            pg.wait_for_timeout(400)
            mk1 = pg.evaluate(MARKS_JS)
            exp_all_marks = sim
            chk('묶음 분할 6등분 + 게시 완료 보기 — 경계선 %d개(전체 행 기준 월·화·수 각 6) · oracle 일치' % len(exp_all_marks),
                len(mk1) == len(exp_all_marks) and [(m['day'], m['k'], m['t'], m['cum']) for m in mk1] == [(m['day'], m['k'], m['t'], m['cum']) for m in exp_all_marks]
                and sum(1 for m in mk1 if m['day'] == '월') == 6 and sum(1 for m in mk1 if m['day'] == '화') == 6 and sum(1 for m in mk1 if m['day'] == '수') == 6,
                (len(mk1), len(exp_all_marks)))
            pg.evaluate("SEOSAN_VERIFY.woSplitSelSet('')")
            pg.wait_for_timeout(250)
            pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(false)")
            pg.wait_for_timeout(250)

            # ── 7) 필터 조합 — 빈 게시대 제외 · 요일 필터
            pg.evaluate("SEOSAN_VERIFY.woSetAll(false)")
            pg.wait_for_timeout(300)
            s3 = pg.evaluate(STATE_JS)
            plan3 = pg.evaluate(PLAN_JS)
            h3 = sum(1 for r in plan3 if r['hide'])
            chk('기본 숨김 + 「빈 게시대 포함(전체)」 해제 — 전체 %d행 중 %d행 표시(숨김 %d) · info 숨김 문구 · 구분선 재계산 ok'
                % (len(plan3), len(plan3) - h3, h3),
                s3['n'] == len(plan3) - h3 and s3['plan'] == len(plan3) and ('게시 완료 %d건 숨김' % h3) in s3['info']
                and pg.evaluate(DONG_JS)['ok'], s3)
            pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
            pg.wait_for_timeout(200)
            for day in ('수', '월', '화'):
                pg.evaluate("(d) => SEOSAN_VERIFY.woFilter(d)", day)
                pg.wait_for_timeout(300)
                sd = pg.evaluate(STATE_JS)
                pland = pg.evaluate(PLAN_JS)
                hd = sum(1 for r in pland if r['hide'])
                okd = sd['n'] == len(pland) - hd and ('%s요일만' % day) in sd['info'] and (('게시 완료 %d건 숨김' % hd) in sd['info'] if hd else '숨김' not in sd['info'])
                chk('기본 숨김 + %s요일만 — 전체 %d행 중 %d행 표시(숨김 %d) · info 그대로 · 구분선 재계산 ok' % (day, len(pland), len(pland) - hd, hd),
                    okd and pg.evaluate(DONG_JS)['ok'], sd)
            pg.evaluate("SEOSAN_VERIFY.woFilter('')")
            pg.wait_for_timeout(250)

            # ── 8) 다른 주차 — 2027-01-04(사진 0) · 2026-12-21(사진 있는 지난 주)
            pg.evaluate("SEOSAN_VERIFY.woSetWeek('2027-01-04')")
            pg.wait_for_timeout(400)
            s6 = pg.evaluate(STATE_JS)
            plan6 = pg.evaluate(PLAN_JS)
            h6 = sum(1 for r in plan6 if r['hide'])
            chk('2027-01-04 — 게시완료 %d행(사진 없음) · 숨김 %d · 표시 %d행' % (sum(1 for r in plan6 if r['photo']), h6, len(plan6) - h6),
                s6['photo'] == 0 and h6 == 0 and s6['n'] == len(plan6) and '숨김' not in s6['info'] and pg.evaluate(DONG_JS)['ok'], s6)
            pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-21')")
            pg.wait_for_timeout(400)
            s7 = pg.evaluate(STATE_JS)
            plan7 = pg.evaluate(PLAN_JS)
            h7 = sum(1 for r in plan7 if r['hide'])
            p7 = sum(1 for r in plan7 if r['photo'])
            de7 = sum(1 for r in plan7 if r['dongPhoto'])
            h7_exp = sum(1 for r in plan7 if r['dongPhoto'] and not r['miss'])
            chk('2026-12-21(지난 주) — 표시 %d행 · 숨김 %d건(게시대·동 사진 %d행 · 📷 게시완료 %d행 + 빈자리 %d행) · 📷 0 · 구분선 재계산 ok'
                % (len(plan7) - h7, h7, de7, p7, h7 - p7),
                s7['n'] == len(plan7) - h7 and h7 == h7_exp and h7 - p7 > 0 and ('게시 완료 %d건 숨김' % h7) in s7['info'] and s7['photo'] == 0
                and pg.evaluate(DONG_JS)['ok'], (s7, h7, p7, de7, h7_exp))
            shot(pg, 'local_admin-docs_r195_20261221_hidden.png')
            pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(true)")
            pg.wait_for_timeout(350)
            s7b = pg.evaluate(STATE_JS)
            chk('2026-12-21 — 게시 완료 보기 → %d행 · 📷 게시완료 %d행 · 이어 게시 %d행'
                % (len(plan7), p7, sum(1 for r in plan7 if r['cont'])),
                s7b['n'] == len(plan7) and s7b['photo'] == p7 and s7b['cont'] == sum(1 for r in plan7 if r['cont']), s7b)
            pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(false)")
            pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-28')")
            pg.wait_for_timeout(400)

            # ── 9) 인쇄(body.print-wo · @media print) — 화면 체크박스 상태 그대로
            pg.evaluate("SEOSAN_VERIFY.woSplitSelSet('6')")
            pg.wait_for_timeout(300)
            pg.evaluate("document.body.classList.add('print-wo')")
            pg.emulate_media(media='print')
            pg.wait_for_timeout(300)
            pr0 = pg.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark):not(.wo-empty-row)'));
                const de = rows.filter(t => t.getAttribute('data-dong-end') === '1')[0];
                return { rows: rows.length, marks: document.querySelectorAll('#woTable tr.wo-bundle-mark').length,
                  floatHidden: getComputedStyle(document.querySelector('#woSplitFloat')).display === 'none',
                  dongEndBorder: de ? getComputedStyle(de.querySelector('td')).borderBottomWidth : '' }; }""")
            chk('인쇄(print 미디어 · body.print-wo) + 기본 숨김 — 인쇄 행 %d(화면과 동일) · 묶음 경계선 %d · 플로팅 분할표 숨김 · 동 구분선 굵게(%s) 유지'
                % (len(vis_exp), len(exp_vis_marks), pr0['dongEndBorder']),
                pr0['rows'] == len(vis_exp) and pr0['marks'] == len(exp_vis_marks) and pr0['floatHidden'] and pr0['dongEndBorder'] not in ('', '0px'), pr0)
            shot(pg, 'local_admin-docs_r195_print_hidden.png')
            # 인쇄 + 게시 완료 보기: 이어 게시 회수 칸 파란 배지·글씨 · 회수요청 보라 유지
            pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(true)")
            pg.wait_for_timeout(400)
            pr1 = pg.evaluate("""() => { const tr = document.querySelector('#woTable tbody tr[data-cont="1"]'); const tds = tr ? Array.from(tr.querySelectorAll('td')) : [];
                const ret = document.querySelector('#woTable tbody tr[data-wo-ret="1"]'); const rtds = ret ? Array.from(ret.querySelectorAll('td')) : [];
                return { contColor: tds[1] ? getComputedStyle(tds[1]).color : '', contBg: tds[1] ? getComputedStyle(tds[1]).backgroundColor : '',
                  badge: tds[1] && tds[1].querySelector('.wo-cont-badge') ? tds[1].querySelector('.wo-cont-badge').textContent : '',
                  retColor: rtds[1] ? getComputedStyle(rtds[1]).color : '', retBg: rtds[1] ? getComputedStyle(rtds[1]).backgroundColor : '',
                  retTag: rtds[1] && rtds[1].querySelector('.wo-ret-tag') ? rtds[1].querySelector('.wo-ret-tag').textContent : '' }; }""")
            chk('인쇄 + 게시 완료 보기 — 이어 게시 회수 칸 파란 글씨 rgb(29,78,216) · 배경 rgb(244,247,253) · 🔁 이어 게시(유지) 배지 · 회수요청 보라 rgb(91,33,182)/rgb(243,232,255) 유지',
                pr1['contColor'] == 'rgb(29, 78, 216)' and pr1['contBg'] == 'rgb(244, 247, 253)' and pr1['badge'] == '🔁 이어 게시(유지)'
                and pr1['retColor'] == 'rgb(91, 33, 182)' and pr1['retBg'] == 'rgb(243, 232, 255)' and pr1['retTag'] == '📦 회수요청', pr1)
            pg.emulate_media(media='screen')
            pg.evaluate("document.body.classList.remove('print-wo')")
            pg.evaluate("SEOSAN_VERIFY.woSplitSelSet('')")
            pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(false)")
            pg.wait_for_timeout(250)

            # ── 10) 합성(메모리 복사본) — r194: 이어 게시 + 📦 회수요청 겹침도 게시완료 동이면 기본 숨김(보기에서 보라 강조) · 숨긴 행에 ⚠️ 미입고가 생긴 경우
            cont_photo_slots = set(pname.get(r['pid'], '') + r['code'] for r in plan1 if r['cont'] and r['dongPhoto'])
            some_cont = next((c['slot'] for c in c1 if c['slot'] in exp_cont and c['slot'] in cont_photo_slots), None)
            ct_prev_id = exp_cont.get(some_cont, ('', '', ''))[0]
            syn1 = pg.evaluate("""(id) => { const a = SEOSAN_VERIFY.apps().find(x => x.id === id); if (!a) return null;
                a.returnRequested = true; SEOSAN_VERIFY.woSetShowPhotoDone(false); return true; }""", ct_prev_id)
            pg.wait_for_timeout(350)
            syn_ct_hidden = pg.evaluate("""(slot) => { const tr = Array.from(document.querySelectorAll('#woTable tbody tr[data-cont="1"]')).find(t => t.querySelector('td').innerText.trim() === slot);
                return tr ? true : false; }""", some_cont)
            syn_st0 = pg.evaluate(STATE_JS)
            chk('합성(r194) — 이어 게시 전주 현수막에 📦 회수요청이 겹쳐도 게시완료 동(dongPhoto)이면 기본 숨김(「%s」 표에 없음 · 표시 %d행 그대로 · 숨김 %d 그대로)'
                % (some_cont, syn_st0['n'], len(hidden_exp)),
                syn1 and some_cont is not None and not syn_ct_hidden and syn_st0['n'] == len(vis_exp)
                and ('게시 완료 %d건 숨김' % len(hidden_exp)) in syn_st0['info'], (some_cont, syn_ct_hidden, syn_st0))
            pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(true)")
            pg.wait_for_timeout(350)
            syn_ct = pg.evaluate("""(slot) => { const tr = Array.from(document.querySelectorAll('#woTable tbody tr[data-cont="1"]')).find(t => t.querySelector('td').innerText.trim() === slot);
                if (!tr) return null; const tds = Array.from(tr.querySelectorAll('td'));
                return { ret: tr.getAttribute('data-wo-ret'), rmRetTag: (tds[1].querySelector('.wo-ret-tag') || {}).textContent || '',
                  badge: (tds[1].querySelector('.wo-cont-badge') || {}).textContent || '', color: getComputedStyle(tds[1]).color,
                  bg: getComputedStyle(tds[1]).backgroundColor, txt: tds[1].innerText.replace(/\\s+/g, ' ').trim() }; }""", some_cont)
            chk('합성(r194) — 「게시 완료 보기」 체크 시 📦 회수요청 겹친 이어 게시 행 복원 · 보라 rgb(91,33,182)/배경 rgb(243,232,255) · 📦 회수요청 + 🔁 이어 게시(유지) 태그 둘 다',
                syn1 and syn_ct and syn_ct['ret'] == '1' and syn_ct['rmRetTag'] == '📦 회수요청' and syn_ct['badge'] == '🔁 이어 게시(유지)'
                and syn_ct['color'] == 'rgb(91, 33, 182)' and syn_ct['bg'] == 'rgb(243, 232, 255)'
                and exp_cont[some_cont][1] in syn_ct['txt'], (some_cont, syn_ct))
            pg.evaluate("""(id) => { const a = SEOSAN_VERIFY.apps().find(x => x.id === id); if (a) delete a.returnRequested; SEOSAN_VERIFY.woSetShowPhotoDone(false); }""", ct_prev_id)
            pg.wait_for_timeout(300)

            syn2 = pg.evaluate("""() => {
                const wk = '2026-12-28'; const apps = SEOSAN_VERIFY.apps();
                for (const a of apps) {
                  if ((a.start || a.week || '').slice(0, 10) !== wk) continue;
                  if (['입고대기', '입고완료', '게시중', '잔여석확정'].indexOf(a.status) < 0) continue;
                  for (const pl of (a.assignedPlaces || [])) {
                    if (!pl || !pl.pid) continue;
                    const slot = String(pl.slot || '');
                    if (SEOSAN_VERIFY.photoSlotDone(wk, pl.pid, slot) && !(a.missingSlots || []).includes(pl.pid + ':' + slot)) {
                      a.missingSlots = (a.missingSlots || []).concat([pl.pid + ':' + slot]);
                      a._r192syn = [pl.pid + ':' + slot];
                      SEOSAN_VERIFY.woSetShowPhotoDone(false);
                      return { app: a.id, key: pl.pid + ':' + slot };
                    }
                  }
                }
                return null;
            }""")
            pg.wait_for_timeout(400)
            syn_miss = pg.evaluate(STATE_JS)
            chk('합성 — 숨긴 게시완료 행의 게시분에 ⚠️ 미입고가 생기면 숨김에서 빠진다(표시 %d행(기본+1) · 📷 행 %d · 숨김 %d(기본-1) · ⚠️ 미입고 %d행)'
                % (len(vis_exp) + 1, len(vis_photo_exp) + 1, len(hidden_exp) - 1, s0['miss'] + 1),
                syn2 and syn_miss['n'] == len(vis_exp) + 1 and syn_miss['photo'] == len(vis_photo_exp) + 1
                and syn_miss['photoMiss'] == s0['photoMiss'] + 1 and syn_miss['miss'] == s0['miss'] + 1
                and ('게시 완료 %d건 숨김' % (len(hidden_exp) - 1)) in syn_miss['info'], (syn2, syn_miss))
            pg.evaluate("""() => { SEOSAN_VERIFY.apps().forEach(a => { if (a._r192syn) { a.missingSlots = (a.missingSlots || []).filter(k => k !== a._r192syn[0]); delete a._r192syn; if (a.missingSlots && !a.missingSlots.length) delete a.missingSlots; } }); SEOSAN_VERIFY.woSetShowPhotoDone(false); }""")
            pg.wait_for_timeout(300)
            s_back = pg.evaluate(STATE_JS)
            chk('합성 복원 — 다시 %d행 · 게시 완료 %d건 숨김' % (len(vis_exp), len(hidden_exp)),
                s_back['n'] == len(vis_exp) and ('게시 완료 %d건 숨김' % len(hidden_exp)) in s_back['info'], s_back)

            # ── 11) r194 합성 — 게시대·동 단위 숨김이 state.photos 를 그대로 따르는지(메모리 복사본)
            #  (a) 오사삼거리 B동의 게첨사진을 메모리에서 빼면 B1(빈자리)·B2~B5 가 다시 보인다
            p57 = name2pid.get('오사삼거리')
            rm_n = pg.evaluate("""(pid) => { const st = SEOSAN_VERIFY.state(); window._r194removed = [];
                for (let i = st.photos.length - 1; i >= 0; i--) { const ph = st.photos[i];
                  if (String(ph.week || '').slice(0, 10) === '2026-12-28' && String(ph.pid) === String(pid) && String(ph.dong || '').toUpperCase() === 'B') window._r194removed.push(st.photos.splice(i, 1)[0]); }
                SEOSAN_VERIFY.photoCacheClear(); SEOSAN_VERIFY.woSetShowPhotoDone(false); return window._r194removed.length; }""", p57)
            pg.wait_for_timeout(350)
            s_rm = pg.evaluate(STATE_JS)
            plan_rm = pg.evaluate(PLAN_JS)
            b_rows = [r for r in plan_rm if r['pid'] == p57 and r['dong'] == 'B']
            chk('r194 합성(a) — 오사삼거리B동 게첨사진 %d장을 메모리에서 빼면 B동 %d행(B1 빈자리 포함)이 다시 보인다(표시 %d행(기본+%d) · 숨김 %d(기본-%d) · 사진 태그 0)'
                % (rm_n, len(b_rows), s_rm['n'], len(b_rows), sum(1 for r in plan_rm if r['hide']), len(b_rows)),
                rm_n > 0 and len(b_rows) == 5 and all(not r['hide'] and not r['photo'] for r in b_rows)
                and s_rm['n'] == len(vis_exp) + 5 and s_rm['photo'] == len(vis_photo_exp)
                and ('게시 완료 %d건 숨김' % (len(hidden_exp) - 5)) in s_rm['info']
                and '오사삼거리B1' in s_rm['slots'] and '오사삼거리B2' in s_rm['slots'], (rm_n, b_rows, s_rm['n']))
            pg.evaluate("""() => { const st = SEOSAN_VERIFY.state(); (window._r194removed || []).forEach(function (ph) { st.photos.push(ph); }); window._r194removed = []; SEOSAN_VERIFY.photoCacheClear(); SEOSAN_VERIFY.woSetShowPhotoDone(false); }""")
            pg.wait_for_timeout(350)
            s_rb = pg.evaluate(STATE_JS)
            chk('r194 합성(a) 복원 — 사진 되돌리면 다시 %d행 · 게시 완료 %d건 숨김 · 오사삼거리B1 다시 숨김' % (len(vis_exp), len(hidden_exp)),
                s_rb['n'] == len(vis_exp) and ('게시 완료 %d건 숨김' % len(hidden_exp)) in s_rb['info'] and '오사삼거리B1' not in s_rb['slots'], s_rb)
            #  (b) 사진이 없던 게시대·동에 사진을 하나 넣으면(메모리) 그 동 전체(빈자리 포함)가 숨는다
            cand_add = sorted([k for k in nonphoto_dongs if grp[k]['visExc'] == 0 and grp[k]['n'] >= 2], key=lambda k: -grp[k]['n'])
            tgt = cand_add[0]
            tgt_pid, tgt_dong = tgt.split('|')
            tgt_n = grp[tgt]['n']
            tgt_codes = [r['code'] for r in plan0 if r['pid'] == tgt_pid and (r['dong'] or '') == tgt_dong]
            pg.evaluate("""(o) => { const st = SEOSAN_VERIFY.state(); st.photos.push({ id: 'PH-9998', week: '2026-12-28', pid: o.pid, dong: o.dong, at: '2026-12-30 10:00', uploadedAt: '2026-12-30 10:00', by: 'test', name: 'test.png' });
                SEOSAN_VERIFY.photoCacheClear(); SEOSAN_VERIFY.woSetShowPhotoDone(false); return true; }""", {'pid': tgt_pid, 'dong': tgt_dong})
            pg.wait_for_timeout(350)
            s_add = pg.evaluate(STATE_JS)
            plan_add = pg.evaluate(PLAN_JS)
            t_rows = [r for r in plan_add if r['pid'] == tgt_pid and (r['dong'] or '') == tgt_dong]
            chk('r194 합성(b) — 사진 없던 동(%s %s · %d행)에 게첨사진을 하나 넣으면 그 동 전체가 숨는다(BOARD 전체 %d행 중 %d행 숨김 · 표시 %d행(기본-%d) · info 「게시 완료 %d건 숨김」)'
                % (pname.get(tgt_pid, tgt_pid), tgt_dong or '1대', len(t_rows), tgt_n, sum(1 for r in t_rows if r['hide']), s_add['n'], tgt_n, len(hidden_exp) + tgt_n),
                all(r['hide'] and r['dongPhoto'] for r in t_rows) and s_add['n'] == len(vis_exp) - tgt_n
                and ('게시 완료 %d건 숨김' % (len(hidden_exp) + tgt_n)) in s_add['info']
                and not any((pname.get(tgt_pid, '') + c) in s_add['slots'] for c in tgt_codes), (tgt, tgt_codes, s_add['n']))
            pg.evaluate("""() => { const st = SEOSAN_VERIFY.state(); st.photos = st.photos.filter(function (ph) { return ph.id !== 'PH-9998'; }); SEOSAN_VERIFY.photoCacheClear(); SEOSAN_VERIFY.woSetShowPhotoDone(false); }""")
            pg.wait_for_timeout(350)
            s_ab = pg.evaluate(STATE_JS)
            chk('r194 합성(b) 복원 — 넣은 사진을 빼면 다시 %d행 · 게시 완료 %d건 숨김' % (len(vis_exp), len(hidden_exp)),
                s_ab['n'] == len(vis_exp) and ('게시 완료 %d건 숨김' % len(hidden_exp)) in s_ab['info'], s_ab)

            #  (c) r194 합성 — 📦 회수요청 자리의 게시대·동 사진을 메모리에서 빼면 그 행이 다시 보이고 r186 보라 강조 그대로
            ret_tgt = next((r for r in ret_plan if (r['dong'] or '') != ''), ret_plan[0])
            ret_slot = pname.get(ret_tgt['pid'], '') + ret_tgt['code']
            rm_ret_n = pg.evaluate("""(o) => { const st = SEOSAN_VERIFY.state(); window._r194retRemoved = [];
                for (let i = st.photos.length - 1; i >= 0; i--) { const ph = st.photos[i];
                  if (String(ph.week || '').slice(0, 10) === '2026-12-28' && String(ph.pid) === String(o.pid) && (String(ph.dong || '').toUpperCase() === o.dong || String(ph.dong || '') === '')) window._r194retRemoved.push(st.photos.splice(i, 1)[0]); }
                SEOSAN_VERIFY.photoCacheClear(); SEOSAN_VERIFY.woSetShowPhotoDone(false); return window._r194retRemoved.length; }""", {'pid': ret_tgt['pid'], 'dong': ret_tgt['dong'] or ''})
            pg.wait_for_timeout(350)
            ret_after = pg.evaluate("""(slot) => { const tr = Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-ret="1"]')).find(t => t.querySelector('td').innerText.trim() === slot);
                if (!tr) return null; const tds = Array.from(tr.querySelectorAll('td'));
                return { tag: (tds[1].querySelector('.wo-ret-tag') || {}).textContent || '', color: getComputedStyle(tds[1]).color,
                  bg: getComputedStyle(tds[1]).backgroundColor, txt: tds[1].innerText.replace(/\\s+/g, ' ').trim() }; }""", ret_slot)
            chk('r194 합성(c) — 📦 회수요청 자리(%s)의 게시대·동 사진 %d장을 메모리에서 빼면 그 행이 다시 보이고 보라 rgb(91,33,182)/배경 rgb(243,232,255) · 📦 회수요청 태그 그대로'
                % (ret_slot, rm_ret_n),
                rm_ret_n > 0 and ret_after and ret_after['tag'] == '📦 회수요청' and ret_after['color'] == 'rgb(91, 33, 182)'
                and ret_after['bg'] == 'rgb(243, 232, 255)' and '서산포도5년연속수출달성28톤' in ret_after['txt'], (ret_slot, rm_ret_n, ret_after))
            pg.evaluate("""() => { const st = SEOSAN_VERIFY.state(); (window._r194retRemoved || []).forEach(function (ph) { st.photos.push(ph); }); window._r194retRemoved = []; SEOSAN_VERIFY.photoCacheClear(); SEOSAN_VERIFY.woSetShowPhotoDone(false); }""")
            pg.wait_for_timeout(350)
            s_rc = pg.evaluate(STATE_JS)
            chk('r194 합성(c) 복원 — 사진 되돌리면 다시 %d행 · 게시 완료 %d건 숨김 · %s 다시 숨김' % (len(vis_exp), len(hidden_exp), ret_slot),
                s_rc['n'] == len(vis_exp) and ('게시 완료 %d건 숨김' % len(hidden_exp)) in s_rc['info'] and ret_slot not in s_rc['slots'], s_rc)

            # ══ r195 — 작업지시서 원클릭 완료 버튼 ✅ 철거완료 · ✅ 확인완료 · ↩️ 완료취소 ═════════════════════════
            pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-28')")
            pg.evaluate("SEOSAN_VERIFY.woFilter('')")
            pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
            pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(false)")
            pg.wait_for_timeout(450)
            sB = pg.evaluate(STATE_JS)
            planB = pg.evaluate(PLAN_JS)
            exp_btn = btn_oracle(planB)
            bt0 = pg.evaluate(BTN_JS)
            aggB = {}
            for r in planB:
                g = aggB.setdefault(r['dongKey'], {'n': 0, 'photo': 0, 'install': 0, 'remove': 0})
                g['n'] += 1
                if r['dongPhoto']: g['photo'] += 1
                if r['hasInstall']: g['install'] += 1
                if r['hasRemove']: g['remove'] += 1
            non_elig_inst = [k for k, g in aggB.items() if g['photo'] == 0 and g['install'] > 0]
            non_elig_photo = [k for k, g in aggB.items() if g['photo'] > 0]
            n_rm = sum(1 for v in exp_btn.values() if v['kind'] == 'remove')
            n_em = sum(1 for v in exp_btn.values() if v['kind'] == 'empty')
            chk('r195 버튼 대상 판정 oracle — 전체 게시대·동 %d개 중 대상 %d개(✅ 철거완료 %d · ✅ 확인완료 %d) · 제외: 설치·이어게시 있는 동(사진 없음) %d개 · 게첨사진 있는 동 %d개 · 기본 숨김/표시는 r194 와 동일(%d/%d)'
                % (len(aggB), len(exp_btn), n_rm, n_em, len(non_elig_inst), len(non_elig_photo), len(hidden_exp), sB['n']),
                len(exp_btn) > 0 and n_rm > 0 and n_em > 0 and len(non_elig_inst) > 0 and len(non_elig_photo) > 0
                and sB['n'] == len(vis_exp) and sB['plan'] == len(planB), (n_rm, n_em, len(non_elig_inst), len(non_elig_photo)))
            bt_map = {}
            dup = []
            for b in bt0:
                if b['key'] in bt_map: dup.append(b['key'])
                bt_map[b['key']] = b
            bad_lbl = [(k, bt_map.get(k, {}).get('text'), v['label']) for k, v in exp_btn.items()
                       if k not in bt_map or bt_map[k]['text'] != v['label'] or bt_map[k]['kind'] != v['kind']
                       or ('wo-done-btn ' + v['kind']) != bt_map[k]['cls'] or bt_map[k]['type'] != 'button']
            extra = [k for k in bt_map if k not in exp_btn]
            chk('r195 버튼 DOM = oracle — 대상 동 %d개 각 1개(중복 %d · 누락/라벨·클래스 불일치 %d · 대상 아닌 동 버튼 %d) · ✅ 철거완료 %d · ✅ 확인완료 %d · type=button · class wo-done-btn remove/empty'
                % (len(exp_btn), len(dup), len(bad_lbl), len(extra), n_rm, n_em),
                not dup and not bad_lbl and not extra and len(bt0) == len(exp_btn), (bad_lbl[:3], extra[:3], bt0[:2]))
            exp_first = {}
            for r in planB:
                k = r['dongKey']
                if k in exp_btn and k not in exp_first and not r['hide']:
                    exp_first[k] = pname.get(r['pid'], '') + r['code']
            bad_pos = [(k, bt_map[k]['trSlot'], exp_first.get(k), bt_map[k]['tdIndex']) for k in bt_map
                       if k not in exp_first or bt_map[k]['trSlot'] != exp_first[k] or bt_map[k]['tdIndex'] != 3]
            done_rows_dom = pg.evaluate("() => Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-done]')).length")
            exp_done_rows = sum(v['n'] for v in exp_btn.values())
            slot_left = pg.evaluate("() => document.querySelectorAll('#woTable .wo-done-slot').length")
            chk('r195 버튼 위치 — 대상 동마다 그 동의 첫 번째 보이는 행 · 「게시 할 현수막」 광고내용 칸(td index 3)에 1개(위치 불일치 %d) · 대상 동 행 data-wo-done %d/%d행 · 잔여 빈 자리표시자(.wo-done-slot) %d'
                % (len(bad_pos), done_rows_dom, exp_done_rows, slot_left),
                not bad_pos and done_rows_dom == exp_done_rows and slot_left == 0
                and all(bool(r['woDoneEligible']) == (r['dongKey'] in exp_btn) for r in planB), bad_pos[:3])
            rsB = pg.evaluate(ROWSTAT_JS)
            fits = [b['key'] for b in bt0 if not b['fits']]
            chk('r195 버튼 크기·배치 — 버튼 %d개 모두 셀(td) 안에 들어감(넘침 %d) · 화면 표시(display %s · font-size %s) · 버튼 있는 행 최대 높이 %spx ≤ 버튼 없는 행 최대 %spx + 4'
                % (len(bt0), len(fits), bt0[0]['display'] if bt0 else '', bt0[0]['fontSize'] if bt0 else '', rsB['maxWith'], rsB['maxNo']),
                not fits and len(bt0) > 0 and all(b['display'] != 'none' for b in bt0) and rsB['maxWith'] <= rsB['maxNo'] + 4, (fits[:3], rsB))
            ex_inst = sorted(non_elig_inst)[0]
            inst_rows = [r for r in planB if r['dongKey'] == ex_inst]
            ex_inst_name = pname.get(ex_inst.split('|')[0], '') + ex_inst.split('|')[1]
            inst_slots = [pname.get(r['pid'], '') + r['code'] for r in inst_rows if not r['hide']]
            inst_btn = pg.evaluate("(slots) => Array.from(document.querySelectorAll('#woTable tbody tr')).filter(t => slots.indexOf((t.querySelector('td') || {}).innerText ? t.querySelector('td').innerText.trim() : '') >= 0 && t.querySelector('.wo-done-btn')).length", inst_slots)
            chk('r195 설치·이어게시 있는 동엔 버튼 없음 — 예) %s (%d행 · 설치·이어게시 %d행 · 표시 %d행) · 버튼 %d · oracle 대상 제외 · data-wo-done 0'
                % (ex_inst_name, len(inst_rows), sum(1 for r in inst_rows if r['hasInstall']), len(inst_slots), inst_btn),
                ex_inst not in exp_btn and inst_btn == 0 and len(inst_slots) > 0
                and all(r['woDoneEligible'] is False for r in inst_rows) and ex_inst not in bt_map, (ex_inst, inst_rows[:2]))
            chk('r195 게첨사진 있는 동·수동 완료 없는 기본 상태 — 버튼 %d개(=대상 동) · 사진 있는 동(%d개) 버튼 0 · 수동 완료 0 · info 그대로 「게시 완료 %d건 숨김」'
                % (len(bt0), len(non_elig_photo), len(hidden_exp)),
                all(k not in bt_map for k in non_elig_photo)
                and all(not r['isManualDone'] for r in planB)
                and sB['info'] == '이번 회차 배정 424매 · 회수 417매 · 게시 완료 ' + str(len(hidden_exp)) + '건 숨김', sB['info'])
            pg.evaluate("""() => { const b = document.querySelector('#woTable .wo-done-btn.remove'); if (b) b.closest('tr').scrollIntoView({block:'center'}); }""")
            pg.wait_for_timeout(250)
            shot(pg, 'local_admin-docs_r195_default_buttons.png')

            # ── 13) ✅ 철거완료 클릭 → 숨김 + 저장(db.woDone · localStorage · 공용 DB PATCH 시도)
            n_vis0 = sB['n']; n_hid0 = len(planB) - n_vis0; n_btn0 = len(bt0)
            k_rm = sorted([k for k, v in exp_btn.items() if v['kind'] == 'remove'])[0]
            rm_n = exp_btn[k_rm]['n']; rm_slot = exp_first[k_rm]
            nb0 = len(BLOCKED)
            pg.locator('#woTable .wo-done-btn[data-wodonekey="%s"]' % k_rm).click()
            pg.wait_for_timeout(650)
            sC = pg.evaluate(STATE_JS); planC = pg.evaluate(PLAN_JS); btC = pg.evaluate(BTN_JS)
            dmC = pg.evaluate("() => SEOSAN_VERIFY.woDoneMap()")
            locC = pg.evaluate("() => { try { return (JSON.parse(localStorage.getItem('seosan-banner-lottery-v6')) || {}).woDone || {}; } catch (e) { return {}; } }")
            done_rm = ((dmC.get(wk) or {}).get(k_rm) or {})
            at_ok = bool(re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', str(done_rm.get('at') or '')))
            new_blocked = BLOCKED[nb0:]
            c_rm_rows = [r for r in planC if r['dongKey'] == k_rm]
            chk('r195 ✅ 철거완료(%s · %d행) 클릭 → db.woDone[%s][%s] = { kind:%s, at:%s } · localStorage 사본에도 저장 · 숨김 %d→%d · 표시 %d→%d · 버튼 %d→%d · info 「게시 완료 %d건 숨김」 · 공용 DB 저장 PATCH 시도 차단(%d)'
                % (rm_slot, rm_n, wk, k_rm, done_rm.get('kind'), str(done_rm.get('at'))[:19], n_hid0, n_hid0 + rm_n, n_vis0, sC['n'], n_btn0, len(btC), n_hid0 + rm_n, len(new_blocked)),
                done_rm.get('kind') == 'remove' and at_ok and ((locC.get(wk) or {}).get(k_rm) or {}).get('kind') == 'remove'
                and sC['n'] == n_vis0 - rm_n and sum(1 for r in planC if r['hide']) == n_hid0 + rm_n
                and len(btC) == n_btn0 - 1 and ('게시 완료 %d건 숨김' % (n_hid0 + rm_n)) in sC['info']
                and len(c_rm_rows) == rm_n and all(r['hide'] and r['isManualDone'] for r in c_rm_rows)
                and any(x.startswith('PATCH') and 'lottery_state' in x for x in new_blocked)
                and rm_slot not in sC['slots'] and k_rm not in [b['key'] for b in btC]
                and pg.evaluate(DONG_JS)['ok'], (dmC, locC.get(wk), sC['info'], len(btC), new_blocked))
            toast_rm = pg.evaluate("() => { const t = document.querySelector('#toast'); return t ? t.textContent : ''; }")
            shot(pg, 'local_admin-docs_r195_after_remove_done.png')

            # ── 14) ✅ 확인완료 클릭
            k_em = sorted([k for k, v in exp_btn.items() if v['kind'] == 'empty'])[0]
            em_n = exp_btn[k_em]['n']; em_slot = exp_first[k_em]
            pg.locator('#woTable .wo-done-btn[data-wodonekey="%s"]' % k_em).click()
            pg.wait_for_timeout(650)
            sD0 = pg.evaluate(STATE_JS); planD0 = pg.evaluate(PLAN_JS); btD0 = pg.evaluate(BTN_JS)
            dmD = pg.evaluate("() => SEOSAN_VERIFY.woDoneMap()")
            done_em = ((dmD.get(wk) or {}).get(k_em) or {})
            chk('r195 ✅ 확인완료(%s · %d행) 클릭 → db.woDone[%s][%s] = { kind:%s } · 숨김 %d→%d · 표시 %d→%d · 버튼 %d→%d · info 「게시 완료 %d건 숨김」 · 앞서 완료한 %s 유지'
                % (em_slot, em_n, wk, k_em, done_em.get('kind'), n_hid0 + rm_n, n_hid0 + rm_n + em_n, n_vis0 - rm_n, sD0['n'], n_btn0 - 1, len(btD0), n_hid0 + rm_n + em_n, k_rm),
                done_em.get('kind') == 'empty' and ((dmD.get(wk) or {}).get(k_rm) or {}).get('kind') == 'remove'
                and sD0['n'] == n_vis0 - rm_n - em_n and len(btD0) == n_btn0 - 2
                and ('게시 완료 %d건 숨김' % (n_hid0 + rm_n + em_n)) in sD0['info']
                and em_slot not in sD0['slots'] and pg.evaluate(DONG_JS)['ok'],
                (dmD.get(wk), sD0['info'], len(btD0)))

            # ── 15) 「게시 완료 보기」 체크 → 완료된 두 동은 ↩️ 완료취소로 복원 표시
            pg.locator('#woShowPhotoDoneChk').click()
            pg.wait_for_timeout(550)
            sE = pg.evaluate(STATE_JS); planE = pg.evaluate(PLAN_JS); btE = pg.evaluate(BTN_JS)
            btE_map = {b['key']: b for b in btE}
            undoE = [b for b in btE if b['cls'] == 'wo-done-btn undo']
            chk('r195 「게시 완료 보기」 체크 → %d행 전체 표시 · 완료 동 2개 버튼이 ↩️ 완료취소(↩️ %d개 · class wo-done-btn undo · text 「↩️ 완료취소」 · data-wodonekind 유지 · 첫 행 유지) · 나머지 대상 동 %d개 ✅ 버튼 그대로 · 수동 완료 행 data-wo-done-done=1 %d/%d행'
                % (len(planE), len(undoE), len(exp_btn) - 2, sum(1 for r in planE if r['isManualDone']), rm_n + em_n),
                sE['n'] == len(planE) and len(undoE) == 2
                and all(r['isManualDone'] for r in planE if r['dongKey'] in (k_rm, k_em))
                and all((not r['isManualDone']) for r in planE if r['dongKey'] not in (k_rm, k_em))
                and all(b['text'] == '↩️ 완료취소' and b['kind'] == exp_btn[b['key']]['kind'] and b['tdIndex'] == 3 for b in undoE)
                and btE_map.get(k_rm, {}).get('text') == '↩️ 완료취소' and btE_map.get(k_em, {}).get('text') == '↩️ 완료취소'
                and btE_map.get(k_rm, {}).get('trSlot') == exp_first[k_rm] and btE_map.get(k_em, {}).get('trSlot') == exp_first[k_em]
                and all(b['text'] == ('✅ 철거완료' if exp_btn[b['key']]['kind'] == 'remove' else '✅ 확인완료') for b in btE if b['key'] not in (k_rm, k_em))
                and sum(1 for r in planE if r['isManualDone']) == rm_n + em_n,
                (len(undoE), btE_map.get(k_rm), btE_map.get(k_em), len(btE)))
            pg.evaluate("""(slot) => { const tr = Array.from(document.querySelectorAll('#woTable tbody tr')).find(t => (t.querySelector('td') || {}).innerText && t.querySelector('td').innerText.trim() === slot); if (tr) tr.scrollIntoView({block:'center'}); }""", rm_slot)
            pg.wait_for_timeout(250)
            shot(pg, 'local_admin-docs_r195_checked_undo.png')

            # ── 16) 인쇄(@media print · body.print-wo) — .wo-done-btn 은 display:none !important
            pg.evaluate("document.body.classList.add('print-wo')")
            pg.emulate_media(media='print')
            pg.wait_for_timeout(350)
            prb = pg.evaluate("""() => { const bs = Array.from(document.querySelectorAll('#woTable .wo-done-btn')); return { n: bs.length, shown: bs.filter(b => getComputedStyle(b).display !== 'none').length, disp: bs[0] ? getComputedStyle(bs[0]).display : '', undo: bs.filter(b => b.classList.contains('undo')).length }; }""")
            chk('r195 인쇄(print 미디어 · body.print-wo · 게시 완료 보기 상태) — .wo-done-btn %d개(↩️ 완료취소 %d 포함) DOM 에 있으나 인쇄에 보이는 버튼 %d · display %s'
                % (prb['n'], prb['undo'], prb['shown'], prb['disp']),
                prb['n'] == len(exp_btn) and prb['undo'] == 2 and prb['shown'] == 0 and prb['disp'] == 'none', prb)
            shot(pg, 'local_admin-docs_r195_print_no_btn.png')
            pg.emulate_media(media='screen')
            pg.evaluate("document.body.classList.remove('print-wo')")
            pg.wait_for_timeout(250)

            # ── 17) ↩️ 완료취소 클릭 → db.woDone[wk][key] 삭제 → 미완료 복원
            pg.locator('#woTable .wo-done-btn.undo[data-wodonekey="%s"]' % k_rm).click()
            pg.wait_for_timeout(600)
            sF = pg.evaluate(STATE_JS); dmF = pg.evaluate("() => SEOSAN_VERIFY.woDoneMap()"); btF = pg.evaluate(BTN_JS)
            btF_map = {b['key']: b for b in btF}
            undo_cnt_f = len([b for b in btF if b['cls'] == 'wo-done-btn undo'])
            chk('r195 ↩️ 완료취소(%s) 클릭 → db.woDone[%s][%s] 삭제(남은 완료 %s) · 게시 완료 보기 상태라 %d행 유지 · 버튼이 ✅ 철거완료(class remove)로 복원 · ↩️ %d개'
                % (rm_slot, wk, k_rm, sorted((dmF.get(wk) or {}).keys()), sF['n'], undo_cnt_f),
                k_rm not in (dmF.get(wk) or {}) and k_em in (dmF.get(wk) or {})
                and sF['n'] == len(planE)
                and btF_map.get(k_rm, {}).get('text') == '✅ 철거완료' and btF_map.get(k_rm, {}).get('kind') == 'remove'
                and btF_map.get(k_rm, {}).get('cls') == 'wo-done-btn remove'
                and btF_map.get(k_rm, {}).get('trSlot') == rm_slot
                and undo_cnt_f == 1
                and btF_map.get(k_em, {}).get('text') == '↩️ 완료취소', (dmF.get(wk), btF_map.get(k_rm), sF['n']))

            # 다시 끄기 → 확인완료 동만 숨김
            pg.locator('#woShowPhotoDoneChk').click()
            pg.wait_for_timeout(550)
            sG = pg.evaluate(STATE_JS); planG = pg.evaluate(PLAN_JS); btG = pg.evaluate(BTN_JS)
            chk('r195 「게시 완료 보기」 끄기 — 확인완료 동(%s) %d행만 숨김(표시 %d→%d · 숨김 %d→%d · 버튼 %d→%d) · 철거완료 취소한 %s 다시 보이고 ✅ 철거완료 버튼 복귀 · info 「게시 완료 %d건 숨김」'
                % (em_slot, em_n, n_vis0, sG['n'], n_hid0, sum(1 for r in planG if r['hide']), n_btn0, len(btG), rm_slot, n_hid0 + em_n),
                sG['n'] == n_vis0 - em_n and sum(1 for r in planG if r['hide']) == n_hid0 + em_n
                and len(btG) == n_btn0 - 1 and ('게시 완료 %d건 숨김' % (n_hid0 + em_n)) in sG['info']
                and rm_slot in sG['slots'] and em_slot not in sG['slots'] and pg.evaluate(DONG_JS)['ok'],
                (sG['n'], sG['info'], len(btG)))

            # 남은 ↩️ 완료취소까지 되돌리면 기본 상태로 복귀 · db.woDone 비움
            pg.locator('#woShowPhotoDoneChk').click()
            pg.wait_for_timeout(500)
            pg.locator('#woTable .wo-done-btn.undo[data-wodonekey="%s"]' % k_em).click()
            pg.wait_for_timeout(600)
            dmH = pg.evaluate("() => SEOSAN_VERIFY.woDoneMap()")
            pg.locator('#woShowPhotoDoneChk').click()
            pg.wait_for_timeout(550)
            sI = pg.evaluate(STATE_JS); btI = pg.evaluate(BTN_JS); planI = pg.evaluate(PLAN_JS)
            chk('r195 완료 취소 후 기본 상태 복귀 — db.woDone 비움(%s · 주차 키 삭제) · 표시 %d행 · 숨김 %d · 버튼 %d개 · info 「게시 완료 %d건 숨김」'
                % (json.dumps(dmH, ensure_ascii=False), sI['n'], sum(1 for r in planI if r['hide']), len(btI), n_hid0),
                dmH == {} and sI['n'] == n_vis0 and sum(1 for r in planI if r['hide']) == n_hid0 and len(btI) == n_btn0
                and ('게시 완료 %d건 숨김' % n_hid0) in sI['info'] and pg.evaluate(DONG_JS)['ok'], (dmH, sI['n'], sI['info']))

            # ── 18) 다른 주차·요일 필터·빈 게시대 제외 — 버튼 oracle 대조
            def _btn_check(plan, bt):
                exp = btn_oracle(plan)
                got = {}
                dups = []
                for b in bt:
                    if b['key'] in got: dups.append(b['key'])
                    got[b['key']] = b
                bad = [k for k, v in exp.items() if k not in got or got[k]['text'] != v['label'] or got[k]['kind'] != v['kind']
                       or ('wo-done-btn ' + v['kind']) != got[k]['cls'] or got[k]['tdIndex'] != 3]
                ext = [k for k in got if k not in exp]
                return (not dups and not bad and not ext and len(bt) == len(exp)), (len(exp), len(bt), bad[:2], ext[:2], dups[:2])
            for _wk in ('2026-12-21', '2027-01-04'):
                pg.evaluate("(w) => SEOSAN_VERIFY.woSetWeek(w)", _wk)
                pg.wait_for_timeout(450)
                plw = pg.evaluate(PLAN_JS); btw = pg.evaluate(BTN_JS)
                okw, detw = _btn_check(plw, btw)
                chk('r195 다른 주차 %s — 버튼 oracle 대조(대상 동 %d · DOM 버튼 %d · 라벨/클래스/칸 불일치 0 · 대상 아닌 동 버튼 0)'
                    % (_wk, detw[0], detw[1]), okw and detw[0] > 0, detw)
            pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-28')")
            pg.wait_for_timeout(450)
            for day in ('수', '월', '화'):
                pg.evaluate("(d) => SEOSAN_VERIFY.woFilter(d)", day)
                pg.wait_for_timeout(350)
                pld = pg.evaluate(PLAN_JS); btd = pg.evaluate(BTN_JS)
                okd, detd = _btn_check(pld, btd)
                chk('r195 %s요일만 — 버튼 oracle 대조(대상 동 %d · DOM 버튼 %d)' % (day, detd[0], detd[1]), okd, detd)
            pg.evaluate("SEOSAN_VERIFY.woFilter('')")
            pg.wait_for_timeout(300)
            pg.evaluate("SEOSAN_VERIFY.woSetAll(false)")
            pg.wait_for_timeout(400)
            pln = pg.evaluate(PLAN_JS); btn = pg.evaluate(BTN_JS)
            okn, detn = _btn_check(pln, btn)
            chk('r195 「빈 게시대 포함(전체)」 해제 — 표시 행만으로 대상 동 %d개(모두 ✅ 철거완료 · ✅ 확인완료 %d) · DOM 버튼 %d · oracle 일치'
                % (detn[0], len([b for b in btn if b['kind'] == 'empty']), detn[1]),
                okn and len(btn) > 0 and all(b['kind'] == 'remove' for b in btn), detn)
            pg.evaluate("SEOSAN_VERIFY.woSetAll(true)")
            pg.wait_for_timeout(400)

            # ── 19) 저장 왕복 — 공용 DB 스냅샷(row.state)에 담긴 db.woDone 을 새로고침으로 복원
            pg.locator('#woTable .wo-done-btn[data-wodonekey="%s"]' % k_rm).click()
            pg.wait_for_timeout(650)
            snap = pg.evaluate("() => { const s = JSON.parse(JSON.stringify(SEOSAN_VERIFY.state())); delete s.session; return s; }")
            box['row'] = {'id': 'main', 'version': int(row['version']) + 1, 'updated_at': '2026-12-30T02:40:00+00:00', 'updated_by': 'verify-r195', 'state': snap}
            pg.reload(wait_until='domcontentloaded')
            wait_sync(pg)
            pg.wait_for_timeout(800)
            pg.evaluate("SEOSAN_VERIFY.setRole('super')")
            pg.wait_for_timeout(400)
            sJ = pg.evaluate(STATE_JS); planJ = pg.evaluate(PLAN_JS); btJ = pg.evaluate(BTN_JS); dmJ = pg.evaluate("() => SEOSAN_VERIFY.woDoneMap()")
            chk('r195 저장 왕복(새로고침) — 공용 DB 스냅샷 state.db.woDone 복원(%s) · 완료 동(%s) %d행 숨김(표시 %d · 숨김 %d) · 버튼 %d개 · info 「게시 완료 %d건 숨김」'
                % (json.dumps(dmJ.get(wk) or {}, ensure_ascii=False), rm_slot, rm_n, sJ['n'], sum(1 for r in planJ if r['hide']), len(btJ), n_hid0 + rm_n),
                ((dmJ.get(wk) or {}).get(k_rm) or {}).get('kind') == 'remove' and sJ['n'] == n_vis0 - rm_n
                and sum(1 for r in planJ if r['hide']) == n_hid0 + rm_n and len(btJ) == n_btn0 - 1
                and ('게시 완료 %d건 숨김' % (n_hid0 + rm_n)) in sJ['info'] and rm_slot not in sJ['slots'],
                (dmJ.get(wk), sJ['n'], sJ['info'], len(btJ)))
            pg.locator('#woShowPhotoDoneChk').click()
            pg.wait_for_timeout(550)
            btJ2 = pg.evaluate(BTN_JS)
            undoJ = [b for b in btJ2 if b['cls'] == 'wo-done-btn undo']
            chk('r195 저장 왕복 후 「게시 완료 보기」 — 복원된 완료 동 버튼 ↩️ 완료취소 %d개 · 나머지 대상 동 ✅ 버튼 %d개'
                % (len(undoJ), len(btJ2) - len(undoJ)),
                len(undoJ) == 1 and undoJ[0]['key'] == k_rm and undoJ[0]['text'] == '↩️ 완료취소' and len(btJ2) == n_btn0, (undoJ, len(btJ2)))
            pg.locator('#woTable .wo-done-btn.undo[data-wodonekey="%s"]' % k_rm).click()
            pg.wait_for_timeout(600)
            dmK = pg.evaluate("() => SEOSAN_VERIFY.woDoneMap()")
            pg.locator('#woShowPhotoDoneChk').click()
            pg.wait_for_timeout(550)
            sK = pg.evaluate(STATE_JS)
            chk('r195 저장 왕복 후 ↩️ 완료취소 → db.woDone 비움(%s) → 기본 상태 복귀(표시 %d행 · 숨김 %d · info 「게시 완료 %d건 숨김」)'
                % (json.dumps(dmK, ensure_ascii=False), sK['n'], sum(1 for r in pg.evaluate(PLAN_JS) if r['hide']), n_hid0),
                dmK == {} and sK['n'] == n_vis0 and ('게시 완료 %d건 숨김' % n_hid0) in sK['info'], (dmK, sK['n'], sK['info']))

            chk('admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
            ctx.close()
            browser.close()
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass

    nblock = len(BLOCKED)
    kinds = sorted(set(x.split(' ')[0] for x in BLOCKED))
    chk('읽기 전용 — 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (nblock, ', '.join(kinds) or '없음'),
        set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (nblock, kinds))
    row2 = rest_state()
    if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0]:
        chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0], True)
    else:
        time.sleep(4)
        row3 = rest_state()
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%s → v%s (다른 기기 저장 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row3['version'], nblock),
            row3['version'] >= row2['version'] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (row2['version'], row3['version']))
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n=== r195 LOCAL — %d/%d PASS ===' % (ok, len(RESULTS)))
    for n, o, d in RESULTS:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
