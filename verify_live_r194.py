# -*- coding: utf-8 -*-
"""r194 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인.

    python3 seosan-banner-lottery/_deploy/verify_live_r194.py

  · 김재봉 님 지시(2026-12-30 10:33): "회수요청 있어도 게시 완료는 숨김"
  · 배포 파일 — admin-docs.html · style.css · app.js ?v=20261230r194 · 구버전(20261230r193 · 20261230r192 · 20261229r191) 없음 · r194 코드/안내 문구
  · 공용 DB — lottery_state 읽기 전용 (비GET 전부 차단 · version/hash 회귀 확인)
  · 라이브 admin-docs.html — 기본 2026-12-28: 「게시 완료 보기」 미체크
      → 게시대·동 단위 숨김: 게첨사진 있는 게시대·동은 빈자리·📦 회수요청까지 그 동 전체 숨김(r194)
      → 📦 회수요청 6자리 모두 숨김 · ⚠️ 미입고 1행(빨강)만 남김 · 📷 게시완료 일반 행 0 · 동 구분선 재계산 · 요약 유지
    → 체크박스 클릭 → 전 행(580) · 숨겼던 빈자리 4곳 복원 · 📦 회수요청 6행 보라 복원 · 이어 게시 회수 칸 전주 현수막 + 🔁 이어 게시(유지) 배지
    → 다시 끄기 → 숨김 복귀 · 묶음 분할 6등분 경계선(숨김: 보이는 행만 / 보기: 18개) · 인쇄(print) · 동 구분선
    → 2026-12-21(지난 주) 숨김(빈자리 포함) · 2027-01-04 숨김 없음 · 콘솔 오류 0
  · 기대값은 실행 시점의 공용 DB 상태로 계산(현장 게첨사진 업로드로 건수가 바뀌어도 따라감)
"""
import datetime
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261230r194'
OLD = '20261230r193'
OLD2 = '20261230r192'
OUT = '/workspace/seosan-banner-lottery/evidence/r194'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
V0 = [None]
H0 = [None]
BLOCKED = []
WO_STATUS = ['입고대기', '입고완료', '게시중', '잔여석확정']
PREV_STATUS = ['게시중', '입고완료', '게시종료']


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest():
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=HDR)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def week_of(a):
    return str(a.get('start') or a.get('week') or '')[:10]


def fetch(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', errors='replace')


# ── oracle ──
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


def sim_marks(plan, byday, n):
    tg = {}
    for d in ('월', '화', '수'):
        total = float(byday.get(d, 0) or 0)
        tg[d] = [js_round(js_round(total * k / n * 10) / 10.0) for k in range(1, n + 1)]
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


def shot(pg, name):
    try:
        pg.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.className = 'toast'; }")
        pg.wait_for_timeout(120)
        os.makedirs(OUT, exist_ok=True)
        pg.screenshot(path=os.path.join(OUT, name))
    except Exception:
        pass


def guard_route(route):
    rq = route.request
    if rq.method == 'GET':
        route.continue_()
    else:
        BLOCKED.append(rq.method + ' ' + rq.url.split('?')[0].split('/rest/v1/')[-1])
        route.fulfill(status=200, content_type='application/json', body='[]')


def wait_sync(pg):
    try:
        pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY && window.SEOSAN_VERIFY.syncState(); return s && s.ready && s.online; }", timeout=60000)
    except Exception:
        pass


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
    plan: SEOSAN_VERIFY.woRowPlan().length,
    slots: rows.map(t => t.querySelector('td') ? t.querySelector('td').innerText.trim() : '')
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
    rmBlank: tds[1].classList.contains('blank') || tds[2].classList.contains('blank'),
    rmBadge: (tds[1].querySelector('.wo-cont-badge') || {}).textContent || '',
    rmText: tds[1].innerText.replace(/\\s+/g, ' ').trim(), rmCo: tds[2].innerText.trim(),
    rmTitle: tds[1].getAttribute('title') || '', rmCoTitle: tds[2].getAttribute('title') || '',
    rmColor: getComputedStyle(tds[1]).color, rmBg: getComputedStyle(tds[1]).backgroundColor,
    rmCoColor: getComputedStyle(tds[2]).color,
    psBadge: (tds[3].querySelector('.wo-cont-badge') || {}).textContent || '',
    psPhoto: !!tds[3].querySelector('.wo-photo-tag'),
    psText: tds[3].innerText.replace(/\\s+/g, ' ').trim(), psColor: getComputedStyle(tds[3]).color,
    blankCell: !!tr.querySelector('td.wo-cont-blank'), trColor: getComputedStyle(tds[0]).color };
})"""

MARKS_JS = """() => Array.from(document.querySelectorAll('#woTable tbody tr.wo-bundle-mark')).map(x => ({
    day: x.getAttribute('data-bundle-day'), k: +x.getAttribute('data-bundle-k'), n: +x.getAttribute('data-bundle-n'),
    t: +x.getAttribute('data-bundle-target'), cum: +x.getAttribute('data-bundle-cum'),
    txt: x.innerText.replace(/\\s+/g, ' ').trim() }))"""


def main():
    ts = str(int(time.time()))
    hdoc = fetch(BASE + 'admin-docs.html?x=' + ts)
    css = fetch(BASE + 'assets/style.css?v=' + VER + '&x=' + ts)
    app = fetch(BASE + 'assets/app.js?v=' + VER + '&x=' + ts)
    chk('라이브 배포 파일 — admin-docs.html · style.css · app.js ?v=%s · 구버전(%s/%s) 없음 · r194 코드/안내 문구' % (VER, OLD, OLD2),
        ('assets/app.js?v=' + VER) in hdoc and ('assets/style.css?v=' + VER) in hdoc and OLD not in hdoc and OLD2 not in hdoc
        and 'id="woShowPhotoDoneChk"' in hdoc and '<span>게시 완료 보기</span>' in hdoc
        and '<b>게시 완료 보기</b>는 기본으로 꺼져 있어 게첨사진이 올라온 게시대·동은 <b>빈자리를 포함해 그 동 전체</b>를 표에서 숨기고, 체크하면 함께 보여 줍니다(⚠️ 미입고 자리는 그대로 표시).' in hdoc
        and '(📦 회수요청·⚠️ 미입고 자리는 그대로 표시)' not in hdoc
        and '<b>회수 할 현수막 칸</b>에 전주 현수막이 <b>🔁 이어 게시(유지) 배지 + 파란 글씨</b>로' in hdoc
        and '회수 할 현수막 칸은 비웁니다' not in hdoc
        and 'var dongPhoto = hasPhotoForSlot(wkS, p.id, code);' in app
        and 'r.hide = !showPhotoDone && !!r.dongPhoto && !r.miss;' in app
        and 'r.hide = !showPhotoDone && !!r.dongPhoto && !r.miss && !r.ret;' not in app
        and 'r.hide = !showPhotoDone && !!r.photo && !r.miss && !r.ret;' not in app
        and "'<span class=\"wo-cont-badge\">🔁 이어 게시(유지)</span>'" in app
        and 'woSetShowPhotoDone: function (on)' in app
        and 'tr.wo-row-cont > td.wo-cont-cell.wo-ret-cell' in css
        and 'tr.wo-empty-row' in css)

    row = rest()
    V0[0] = row['version']
    H0[0] = state_hash(row['state'])
    chk('공용 DB /lottery_state 읽기 — v%s (>=325) · 읽기 전용' % row['version'], int(row.get('version') or 0) >= 325)
    print('  공용 DB version', row['version'], '· updated', row.get('updated_at'))

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route(re.compile(r'/rest/v1/'), guard_route)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        pg.goto(BASE + 'admin-docs.html?v=' + VER, wait_until='domcontentloaded')
        wait_sync(pg)
        pg.wait_for_timeout(800)
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        if sync.get('version') != row['version'] or state_hash(rest()['state']) != H0[0]:
            row = rest()
            V0[0] = row['version']
            H0[0] = state_hash(row['state'])
            chk('공용 DB 버전 확인 — 페이지 로드 중 v%s 로 갱신(현장 사진 업로드) · 이 상태로 기대값 재계산' % row['version'], True)
            pg.reload(wait_until='domcontentloaded')
            wait_sync(pg)
            pg.wait_for_timeout(800)
            sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-docs — 공용 서버 연결(v%s) · 2026-12-30(수) 이번 주 2026-12-28 기본 열림' % sync.get('version'),
            sync.get('online') and sync.get('ready') and sync.get('version') == V0[0] and pg.evaluate("SEOSAN_VERIFY.woWeek()") == '2026-12-28', sync)
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(300)

        st = row['state']
        wk = '2026-12-28'
        pidx = photo_index(st, wk)
        mkeys = miss_keys(st, wk)
        rlabels = ret_labels(st, wk)
        exp_cont = oracle_wo_cont(st, wk)

        # ── 기본 숨김
        s0 = pg.evaluate(STATE_JS)
        plan0 = pg.evaluate(PLAN_JS)
        hidden_exp = [r for r in plan0 if (r['dongPhoto'] and not r['miss'])]   # r194 — ret 예외 없음
        vis_exp = [r for r in plan0 if not (r['dongPhoto'] and not r['miss'])]
        byday_exp = {}
        for r in vis_exp:
            byday_exp[r['day']] = byday_exp.get(r['day'], 0) + 1
        vis_photo_exp = [r for r in vis_exp if r['photo']]
        hidden_empty = [r for r in hidden_exp if not r['photo']]
        bad_photo = [r['pid'] + ':' + r['code'] for r in plan0 if bool(r['photo']) != (bool(r['assoc']) and photo_done(pidx, r['pid'], r['code']))]
        bad_dongphoto = [r['pid'] + ':' + r['code'] for r in plan0 if bool(r['dongPhoto']) != photo_done(pidx, r['pid'], r['code'])]
        bad_miss = [r['pid'] + ':' + r['code'] for r in plan0 if bool(r['miss']) != (str(r['pid']) + ':' + str(r['code']) in mkeys)]
        chk('라이브 oracle 대조 — 580행 게시완료(📷)·게시대·동 사진(dongPhoto)·미입고 판정이 공용 DB 와 일치(불일치 %d/%d/%d) · 게시완료 행 %d(회수요청 %d · 미입고 %d) · dongPhoto 행 %d'
            % (len(bad_photo), len(bad_dongphoto), len(bad_miss), len(hidden_exp) + len(vis_photo_exp),
               sum(1 for r in plan0 if r['photo'] and r['ret']), sum(1 for r in plan0 if r['photo'] and r['miss']),
               sum(1 for r in plan0 if r['dongPhoto'])),
            not bad_photo and not bad_dongphoto and not bad_miss, (bad_photo[:4], bad_dongphoto[:4], bad_miss[:4]))
        grp = {}
        for r in plan0:
            k = r['pid'] + '|' + (r['dong'] or '')
            g = grp.setdefault(k, {'n': 0, 'dp': 0, 'hid': 0, 'visExc': 0, 'visOther': []})
            g['n'] += 1
            if r['dongPhoto']: g['dp'] += 1
            if r['hide']: g['hid'] += 1
            elif r['miss']: g['visExc'] += 1      # r194 — 표시 예외는 ⚠️ 미입고뿐
            else: g['visOther'].append(r['code'])
        mixed = [k for k, g in grp.items() if 0 < g['dp'] < g['n']]
        photo_dongs = [k for k, g in grp.items() if g['dp'] == g['n'] and g['n'] > 0]
        nonphoto_dongs = [k for k, g in grp.items() if g['dp'] == 0]
        bad_photo_dong = [k for k in photo_dongs if grp[k]['hid'] + grp[k]['visExc'] != grp[k]['n'] or grp[k]['visOther']]
        bad_nonphoto_dong = [k for k in nonphoto_dongs if grp[k]['hid'] != 0]
        chk('라이브 r194 게시대·동 단위 판정 — 사진 있는 동 %d개 · 동 안 혼합 0 · 사진 있는 동에서 남는 행은 예외(⚠️미입고)뿐(어기는 동 %d · 📦회수요청 남은 동 0) · 사진 없는 동(%d개) 숨김 0(어기는 동 %d) · 빈자리 포함 숨김 %d행'
            % (len(photo_dongs), len(bad_photo_dong), len(nonphoto_dongs), len(bad_nonphoto_dong), len(hidden_empty)),
            not mixed and not bad_photo_dong and not bad_nonphoto_dong and len(hidden_empty) > 0,
            (mixed[:3], bad_photo_dong[:3], bad_nonphoto_dong[:3], len(hidden_empty)))
        pname = {p['id']: p.get('name', '') for p in (st.get('placements') or [])}
        name2pid = {v: k for k, v in pname.items()}
        ex = []
        for nm, codes in (('오사삼거리', ['B1']), ('테크노밸리 주거지역', ['C1', 'C5']), ('테크노밸리 상업지역', ['B5'])):
            pid = name2pid.get(nm)
            rows_nm = [r for r in plan0 if r['pid'] == pid]
            ex.append({'name': nm, 'n': len(rows_nm), 'hidden': sum(1 for r in rows_nm if r['hide']),
                       'codes': {c: next((('hidden' if r['hide'] else 'VISIBLE') + ('/photo' if r['photo'] else '/empty') for r in rows_nm if r['code'] == c), 'NO-ROW') for c in codes},
                       'inDom': [c for c in codes if (nm + c) in s0['slots']]})
        chk('라이브 r194 대표 예시 — 오사삼거리B1 · 테크노밸리 주거지역C1·C5 · 테크노밸리 상업지역B5(빈자리) 숨김 · 그 보드 전체 행이 표에서 사라짐: %s'
            % ' / '.join('%s %d/%d행' % (e['name'], e['hidden'], e['n']) for e in ex),
            all(e['n'] > 0 and e['hidden'] == e['n'] and not e['inDom'] and all(v.startswith('hidden/empty') for v in e['codes'].values()) for e in ex), ex)
        chk('라이브 admin-docs 기본 — 「게시 완료 보기」 체크박스 존재 · 기본 미체크 · label 「게시 완료 보기」',
            s0['chkExists'] and s0['chkChecked'] is False and s0['chkLabel'] == '게시 완료 보기'
            and pg.evaluate("SEOSAN_VERIFY.woShowPhotoDoneChecked()") is False, s0)
        chk('라이브 기본 숨김 — %d행 중 %d행 표시 · 숨김 %d · 일별 %s · info 「게시 완료 %d건 숨김」'
            % (len(plan0), len(vis_exp), len(hidden_exp), byday_exp, len(hidden_exp)),
            s0['n'] == len(vis_exp) and s0['plan'] == len(plan0) and s0['byDay'] == byday_exp
            and s0['info'] == '이번 회차 배정 424매 · 회수 417매 · 게시 완료 ' + str(len(hidden_exp)) + '건 숨김', s0)
        chk('라이브 기본 숨김 — 남은 📷 게시완료 행 %d(📦 회수요청 %d + ⚠️ 미입고 %d)뿐 · 일반 게시완료 0 · 게시완료 동 빈자리·일반 완료 표시 0 · wo-cont-blank 0 · 요약 줄 전체 기준 그대로'
            % (len(vis_photo_exp), sum(1 for r in vis_photo_exp if r['ret']), sum(1 for r in vis_photo_exp if r['miss'])),
            s0['photo'] == len(vis_photo_exp) and s0['photoRet'] == sum(1 for r in vis_photo_exp if r['ret'])
            and s0['photoMiss'] == sum(1 for r in vis_photo_exp if r['miss']) and s0['photoPlain'] == 0 and s0['blankCells'] == 0
            and not [r for r in vis_exp if r['dongPhoto'] and not r['miss']]
            and '철거(회수) : 총 417매' in s0['lines'] and '🔁 이어 게시 9매는 회수 제외 (전주 게시 426매 중)' in s0['lines']
            and '설치(게시) : 총 424매 ( 월 177매, 화 156매, 수 91매 )' in s0['lines']
            and '총 424매 설치 / 협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 )' in s0['lines'], s0)
        d0 = pg.evaluate(DONG_JS)
        chk('라이브 기본 숨김 — 게시동 굵은 구분선을 보이는 %d행 기준으로 재계산(불일치 %d · 구분선 %d · 위치 바뀐 구분선 %d)'
            % (len(vis_exp), d0.get('bad', -1), d0.get('dongEnd', -1), d0.get('shifted', -1)),
            d0['ok'] and d0['total'] == len(vis_exp) and d0['hidden'] == len(hidden_exp), d0)
        shot(pg, 'live_admin-docs_r194_default_hidden.png')

        ret_dom0 = pg.evaluate("""() => Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-ret="1"]')).map(tr => tr.querySelector('td').innerText.trim())""")
        ret_plan = [r for r in plan0 if r['ret'] and not r['cont']]
        ret_names = set(pname.get(r['pid'], '') + r['code'] for r in ret_plan)
        miss_row = pg.evaluate("""() => { const tr = document.querySelector('#woTable tbody tr[data-wo-miss="1"]'); if (!tr) return null;
            const tds = Array.from(tr.querySelectorAll('td'));
            return { slot: tds[0].innerText.trim(), color: getComputedStyle(tds[3]).color, miss: !!tds[3].querySelector('.wo-miss-tag'),
              photoAttr: tr.getAttribute('data-wo-photo') }; }""")
        chk('라이브 r194 기본 상태 — 📦 회수요청 %d자리 전부 숨김(표에 남은 회수요청 행 %d · 게시대·동 사진 있음 %d) · ⚠️ 미입고 1행(석림주공사거리2) 빨강(rgb(220,38,38))만 유지'
            % (len(ret_plan), len(ret_dom0), sum(1 for r in ret_plan if r['dongPhoto'])),
            len(ret_plan) == 6 and ret_names == rlabels and all(r['dongPhoto'] for r in ret_plan)
            and len(ret_dom0) == 0 and not (ret_names & set(s0['slots']))
            and miss_row and miss_row['slot'] == '석림주공사거리2' and miss_row['miss'] and miss_row['color'] == 'rgb(220, 38, 38)' and miss_row['photoAttr'] == '1',
            (ret_plan[:2], ret_names, ret_dom0, miss_row))

        # ── 게시 완료 보기 클릭
        pg.locator('#woShowPhotoDoneChk').click()
        pg.wait_for_timeout(500)
        s1 = pg.evaluate(STATE_JS)
        plan1 = pg.evaluate(PLAN_JS)
        photo_all = sum(1 for r in plan1 if r['photo'])
        cont_all = sum(1 for r in plan1 if r['cont'])
        chk('라이브 「게시 완료 보기」 클릭 → 체크 · %d행 전부 · 📷 게시완료 %d행 · 이어 게시 %d행 · info 숨김 문구 사라짐'
            % (len(plan1), photo_all, cont_all),
            s1['chkChecked'] and pg.evaluate("SEOSAN_VERIFY.woShowPhotoDoneChecked()") is True
            and s1['n'] == len(plan1) and s1['photo'] == photo_all and s1['cont'] == cont_all and '숨김' not in s1['info'], s1)
        d1 = pg.evaluate(DONG_JS)
        chk('라이브 게시 완료 보기 — %d행 전체 게시동 구분선 %d행(불일치 %d · shifted %d)'
            % (len(plan1), d1.get('dongEnd', -1), d1.get('bad', -1), d1.get('shifted', -1)),
            d1['ok'] and d1['total'] == len(plan1) and d1['hidden'] == 0 and d1['shifted'] == 0, d1)
        shot(pg, 'live_admin-docs_r194_checked_show.png')
        ex_back = [nm + c for nm, c in (('오사삼거리', 'B1'), ('테크노밸리 주거지역', 'C1'), ('테크노밸리 주거지역', 'C5'), ('테크노밸리 상업지역', 'B5')) if (nm + c) in s1['slots']]
        chk('라이브 게시 완료 보기 — r193 으로 숨겼던 빈자리(오사삼거리B1 · 테크노밸리 주거지역C1·C5 · 테크노밸리 상업지역B5) 복원 표시 %d/4' % len(ex_back),
            len(ex_back) == 4, (ex_back, s1['slots'][:10]))
        ret_rows = pg.evaluate("""() => Array.from(document.querySelectorAll('#woTable tbody tr[data-wo-ret="1"]')).map(tr => {
            const tds = Array.from(tr.querySelectorAll('td'));
            return { slot: tds[0].innerText.trim(), tag: (tds[1].querySelector('.wo-ret-tag') || {}).textContent || '',
              txt: tds[1].innerText.replace(/\\s+/g, ' ').trim(), color: getComputedStyle(tds[1]).color, bg: getComputedStyle(tds[1]).backgroundColor }; })""")
        chk('라이브 게시 완료 보기 — r194 로 숨겼던 📦 회수요청 %d행 복원 표시 · r186 보라 강조(rgb(91,33,182)·배경 rgb(243,232,255)·📦 회수요청·서산포도5년연속수출달성28톤) 그대로'
            % len(ret_rows),
            len(ret_rows) == len(rlabels) and set(r['slot'] for r in ret_rows) == rlabels
            and all(r['tag'] == '📦 회수요청' and r['color'] == 'rgb(91, 33, 182)' and r['bg'] == 'rgb(243, 232, 255)'
                    and '서산포도5년연속수출달성28톤' in r['txt'] for r in ret_rows), (ret_rows[:2], rlabels))
        pg.evaluate("""() => { const tr = document.querySelector('#woTable tbody tr[data-wo-ret="1"]'); if (tr) tr.scrollIntoView({block:'center'}); }""")
        pg.wait_for_timeout(250)
        shot(pg, 'live_admin-docs_r194_checked_ret.png')
        pg.evaluate("""() => { const tr = document.querySelector('#woTable tbody tr[data-cont="1"]'); if (tr) tr.scrollIntoView({block:'center'}); }""")
        pg.wait_for_timeout(250)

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
                    and c['rmCoTitle'] == '🔁 이어 게시(유지) ' + e[2] and not c['blankCell']):
                ok_cont = False
                det.append((c['slot'], c['rmText'], c['rmCo'], c['rmTitle'], e))
        chk('라이브 이어 게시 %d행 — 회수 두 칸 전주 현수막(oracle 일치) · 🔁 이어 게시(유지) 배지 · 파란 글씨 rgb(29,78,216) · 배경 rgb(244,247,253) · title · 빈 칸 0' % len(exp_cont),
            ok_cont, det[:3] or (len(c1), sorted(exp_cont.keys())))
        chk('라이브 이어 게시 — 게시 칸 r190 표시(🔁 이어 게시 배지 · 파란 글씨 · 📷 게시완료 %d행) 유지 · 행 전체 파란 글씨'
            % sum(1 for c in c1 if c['psPhoto']),
            all(c['psBadge'] == '🔁 이어 게시' and c['psColor'] == 'rgb(29, 78, 216)' and c['trColor'] == 'rgb(29, 78, 216)' for c in c1)
            and sum(1 for c in c1 if c['psPhoto']) == sum(1 for r in plan1 if r['cont'] and r['photo']), c1[:2])
        ret_slots = [s1['slots'][i] for i, r in enumerate(plan1) if r['ret'] and not r['cont']]
        chk('라이브 회수요청 oracle — 전주 returnRequested 6자리와 회수요청 행 %d 일치' % len(ret_slots), set(ret_slots) == rlabels and len(ret_slots) == 6, (ret_slots, rlabels))
        pg.evaluate("""() => { const tr = document.querySelector('#woTable tbody tr[data-cont="1"]'); if (tr) tr.scrollIntoView({block:'center'}); }""")
        pg.wait_for_timeout(300)
        shot(pg, 'live_admin-docs_r194_checked_cont.png')

        # ── 다시 끄기
        pg.locator('#woShowPhotoDoneChk').click()
        pg.wait_for_timeout(450)
        s2 = pg.evaluate(STATE_JS)
        chk('라이브 체크박스 다시 끄기 → %d행 · 게시 완료 %d건 숨김 복귀' % (len(vis_exp), len(hidden_exp)),
            s2['chkChecked'] is False and s2['n'] == len(vis_exp) and ('게시 완료 ' + str(len(hidden_exp)) + '건 숨김') in s2['info'], s2)

        # ── 묶음 분할 6등분
        pg.evaluate("SEOSAN_VERIFY.woSplitSelSet('6')")
        pg.wait_for_timeout(400)
        summary = pg.evaluate("SEOSAN_VERIFY.woSummary()")
        byday_assoc = summary['assoc']['byDay']
        sim = sim_marks(plan0, byday_assoc, 6)
        exp_vis_marks = [m for m in sim if m['visible']]
        mk0 = pg.evaluate(MARKS_JS)
        cap = pg.evaluate("(document.querySelector('#woSplitFloat .wof-cap') || {}).textContent || ''")
        chk('라이브 묶음 분할 6등분 + 기본 숨김 — 경계선 %d개(전체 %d개 중 보이는 행에 닿는 것) · oracle 일치 · 분할표 월%s/화%s/수%s 그대로'
            % (len(exp_vis_marks), len(sim), byday_assoc['월'], byday_assoc['화'], byday_assoc['수']),
            len(mk0) == len(exp_vis_marks) and [(m['day'], m['k'], m['t'], m['cum']) for m in mk0] == [(m['day'], m['k'], m['t'], m['cum']) for m in exp_vis_marks]
            and ('월 %d매' % byday_assoc['월']) in cap and ('화 %d매' % byday_assoc['화']) in cap and ('수 %d매' % byday_assoc['수']) in cap,
            (mk0, exp_vis_marks, cap))
        shot(pg, 'live_admin-docs_r194_split6_hidden.png')
        pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(true)")
        pg.wait_for_timeout(400)
        mk1 = pg.evaluate(MARKS_JS)
        chk('라이브 묶음 분할 6등분 + 게시 완료 보기 — 경계선 %d개(월·화·수 각 6) · oracle 일치' % len(sim),
            len(mk1) == len(sim) and [(m['day'], m['k'], m['t'], m['cum']) for m in mk1] == [(m['day'], m['k'], m['t'], m['cum']) for m in sim]
            and sum(1 for m in mk1 if m['day'] == '월') == 6 and sum(1 for m in mk1 if m['day'] == '화') == 6 and sum(1 for m in mk1 if m['day'] == '수') == 6,
            (len(mk1), len(sim)))

        # ── 인쇄
        pg.evaluate("document.body.classList.add('print-wo')")
        pg.emulate_media(media='print')
        pg.wait_for_timeout(300)
        pr0 = pg.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#woTable tbody tr:not(.wo-bundle-mark):not(.wo-empty-row)'));
            const de = rows.filter(t => t.getAttribute('data-dong-end') === '1')[0];
            const tr = document.querySelector('#woTable tbody tr[data-cont="1"]'); const tds = tr ? Array.from(tr.querySelectorAll('td')) : [];
            return { rows: rows.length, marks: document.querySelectorAll('#woTable tr.wo-bundle-mark').length,
              floatHidden: getComputedStyle(document.querySelector('#woSplitFloat')).display === 'none',
              dongEndBorder: de ? getComputedStyle(de.querySelector('td')).borderBottomWidth : '',
              contColor: tds[1] ? getComputedStyle(tds[1]).color : '', contBg: tds[1] ? getComputedStyle(tds[1]).backgroundColor : '',
              badge: tds[1] && tds[1].querySelector('.wo-cont-badge') ? tds[1].querySelector('.wo-cont-badge').textContent : '' }; }""")
        chk('라이브 인쇄(print) + 게시 완료 보기 — 인쇄 행 %d(화면과 동일) · 경계선 %d · 플로팅 숨김 · 동 구분선 굵게(%s) · 이어 게시 회수 칸 파랑 rgb(29,78,216)/rgb(244,247,253) + 🔁 배지'
            % (len(plan1), len(sim), pr0['dongEndBorder']),
            pr0['rows'] == len(plan1) and pr0['marks'] == len(sim) and pr0['floatHidden'] and pr0['dongEndBorder'] not in ('', '0px')
            and pr0['contColor'] == 'rgb(29, 78, 216)' and pr0['contBg'] == 'rgb(244, 247, 253)' and pr0['badge'] == '🔁 이어 게시(유지)', pr0)
        shot(pg, 'live_admin-docs_r194_print.png')
        pg.emulate_media(media='screen')
        pg.evaluate("document.body.classList.remove('print-wo')")
        pg.evaluate("SEOSAN_VERIFY.woSplitSelSet('')")
        pg.evaluate("SEOSAN_VERIFY.woSetShowPhotoDone(false)")
        pg.wait_for_timeout(250)

        # ── 지난 주(2026-12-21) · 다음 주(2027-01-04)
        pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-21')")
        pg.wait_for_timeout(450)
        s7 = pg.evaluate(STATE_JS)
        plan7 = pg.evaluate(PLAN_JS)
        h7 = sum(1 for r in plan7 if r['hide'])
        p7 = sum(1 for r in plan7 if r['photo'])
        de7 = sum(1 for r in plan7 if r['dongPhoto'])
        h7_exp = sum(1 for r in plan7 if r['dongPhoto'] and not r['miss'])
        chk('라이브 2026-12-21(지난 주) — 표시 %d행 · 숨김 %d건(게시대·동 사진 %d행 · 📷 게시완료 %d행 + 빈자리 %d행) · 📷 0 · 구분선 재계산 ok'
            % (len(plan7) - h7, h7, de7, p7, h7 - p7),
            s7['n'] == len(plan7) - h7 and h7 == h7_exp and h7 - p7 > 0 and s7['photo'] == 0
            and ('게시 완료 %d건 숨김' % h7) in s7['info'] and pg.evaluate(DONG_JS)['ok'], (s7, h7, p7, de7))
        pg.evaluate("SEOSAN_VERIFY.woSetWeek('2027-01-04')")
        pg.wait_for_timeout(450)
        s6 = pg.evaluate(STATE_JS)
        plan6 = pg.evaluate(PLAN_JS)
        h6 = sum(1 for r in plan6 if r['hide'])
        chk('라이브 2027-01-04 — 사진 없음 · 숨김 %d · 표시 %d행' % (h6, s6['n']),
            h6 == 0 and s6['n'] == len(plan6) and '숨김' not in s6['info'], s6)
        pg.evaluate("SEOSAN_VERIFY.woSetWeek('2026-12-28')")
        pg.wait_for_timeout(300)

        chk('라이브 admin-docs 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()
        br.close()

    kinds = sorted(set(x.split(' ')[0] for x in BLOCKED))
    chk('읽기 전용 — 라이브 검증 중 공용 DB 쓰기 요청 차단(%d건: %s)' % (len(BLOCKED), ', '.join(kinds) or '없음'),
        set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (len(BLOCKED), kinds))
    row2 = rest()
    if row2['version'] == V0[0] and state_hash(row2['state']) == H0[0]:
        chk('읽기 전용 회귀 — 검증 중 공용 DB version %s 그대로 · state 해시 그대로' % V0[0], True)
    else:
        chk('읽기 전용 회귀 — 검증 중 공용 DB v%s → v%s (현장 사진 업로드 등 다른 기기 저장 · 브라우저 비GET %d건 전부 차단해 우리 쓰기 0)' % (V0[0], row2['version'], len(BLOCKED)),
            row2['version'] >= V0[0] and set(kinds) <= {'POST', 'PATCH', 'DELETE'}, (V0[0], row2['version']))
    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r194 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
