# -*- coding: utf-8 -*-
"""r169 라이브 검증 — GitHub Pages 배포 후 실제 페이지에서 확인.

  · 배포 app.js r169 — 가산점 코드/문구 0건 · weightedShuffle 없음 · 명단 도장 v2(SBL-ROSTER-v2, rosterVer 2)
  · 배포 HTML — admin-members 가산점 패널 없음 · admin-roles 3개 팀 · apply urgentHint 없음 · 캐시 버스터 20261225r169
  · 라이브 주요 9페이지 — 가산/가중치 텍스트 0건 · 콘솔 오류 0건 · 공용 DB v190 연결
  · 라이브 추첨 probe — 같은 조건 두 접수 60시드 승률 균등 · 옛 가산점 필드 있어도 결과 동일 · stat 가산점 필드 없음
  · 공용 DB version·감사 로그 변화 없음(읽기 전용 — 비GET 요청 차단)

    python3 seosan-banner-lottery/_deploy/verify_live_r169.py
"""
import json
import os
import re
import sys
import urllib.request

os.environ['LD_LIBRARY_PATH'] = '/workspace/.preview-run/syslibs:/workspace/.preview-run/libs:/workspace/.preview-run:' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.sync_api import sync_playwright

BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
CHROME = '/workspace/.preview-run/chrome-headless-shell'
SB = 'https://bnkxjvetecaumnqotijw.supabase.co'
KEY = 'sb_publishable_CLsMSWbAfXtSaaWTlprtTg_22oK0RkF'
VER = '20261225r169'
OUT = '/workspace/seosan-banner-lottery/evidence/r169'
RES = []
HDR = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
MAIN_PAGES = ['index', 'guide', 'apply', 'mypage', 'admin-draw', 'admin-members', 'admin-grades', 'admin-roles', 'admin-system']


def chk(name, ok, det=''):
    RES.append((name, bool(ok), det))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  — ' + str(det)[:700]))


def rest():
    req = urllib.request.Request(SB + '/rest/v1/lottery_state?id=eq.main&select=id,version,updated_at,updated_by,state', headers=HDR)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))[0]


def rest_audit_top():
    req = urllib.request.Request(SB + '/rest/v1/lottery_audit?select=id,created_at&order=id.desc&limit=1', headers=HDR)
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.loads(r.read().decode('utf-8') or 'null')
    return rows[0]['id'] if rows else None


def fetch(path):
    with urllib.request.urlopen(BASE + path, timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def main():
    row0 = rest()
    v0 = row0['version']
    a0 = rest_audit_top()
    print('server before: version %s · audit top id %s' % (v0, a0))

    # 배포 파일 내용 (캐시 버스터 경로 그대로)
    try:
        js = fetch('assets/app.js?v=' + VER)
        toks = ['가산점', 'bonusCaps', 'GRANT_LIMIT', 'drawWeight', 'urgentStateOf', 'urgentGrants', 'assocFixed',
                'weightedShuffle', 'renderUrgentGrantPanel', 'renderBonusCapPanel', 'renderGrantPanel', 'grantSumChipHTML']
        hit = [t for t in toks if t in js]
        chk('배포 app.js r169 — 가산점 코드/문구 0건 · weightedShuffle 없음 · SBL-ROSTER-v2 · rosterVer 2',
            not hit and "'SBL-ROSTER-v2\\n'" in js and 'rosterVer: 2' in js
            and 'function drawEngine(pool, seedStr, weekOpt, engineName, opts) {' in js
            and "'석림육교',  /* 월 */" in js and "'의료원담장',  /* 월 — 석림육교 다음 (r168) */" in js,
            (hit[:5], len(js)))
        hm = fetch('admin-members.html?v=' + VER)
        hr = fetch('admin-roles.html?v=' + VER)
        ha = fetch('apply.html?v=' + VER)
        chk('배포 HTML — admin-members 가산점 패널 없음 · 회원 관리 서브탭 · admin-roles 3개 팀 · apply urgentHint 없음 · v=%s' % VER,
            'id="grantLimitPanel"' not in hm and 'id="urgentGrantPanel"' not in hm and '👥 회원 관리' in hm
            and '3개 팀' in hr and 'id="assocFixedPanel"' not in hr
            and 'id="urgentHint"' not in ha and (VER in hm) and (VER in hr) and (VER in ha))
    except Exception as e:
        chk('배포 파일 확인', False, e)

    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = br.new_context(viewport={'width': 1440, 'height': 1000})
        blocked = []

        def guard(route):
            rq = route.request
            if rq.method == 'GET':
                route.continue_()
            else:
                blocked.append(rq.method + ' ' + rq.url.split('?')[0])
                route.fulfill(status=200, content_type='application/json', body='[]')
        ctx.route(re.compile(r'/rest/v1/'), guard)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))

        pg.goto(BASE + 'admin-draw.html?v=' + VER, wait_until='domcontentloaded')
        pg.wait_for_timeout(4000)
        try:
            pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online && !s.saving; }", timeout=45000)
        except Exception:
            pass
        src = pg.evaluate("() => { const s = document.querySelector('script[src*=\"assets/app.js\"]'); return s ? s.getAttribute('src') : ''; }")
        sync = pg.evaluate("window.SEOSAN_VERIFY.syncState()")
        chk('라이브 admin-draw — app.js?v=%s · 공용 서버 연결(v%s) · 저장 중 아님' % (VER, sync.get('version')),
            (VER in (src or '')) and bool(sync.get('online')) and not sync.get('saving') and sync.get('version') == v0, (src, sync))

        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(600)
        for page in MAIN_PAGES:
            pg.goto(BASE + page + '.html?v=' + VER, wait_until='domcontentloaded')
            try:
                pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online; }", timeout=45000)
            except Exception:
                pass
            pg.wait_for_timeout(600)
            info = pg.evaluate("""() => {
              const t = document.body.innerText;
              return { gas: t.includes('가산'), gajung: t.includes('가중치'), len: t.length,
                badIds: ['urgentHint','grantLimitPanel','urgentGrantPanel','assocFixedPanel','grantLimitTable','urgentGrantTable','bonusCapTable','roleBonusChips'].filter(id => document.getElementById(id)),
                src: (document.querySelector('script[src*="assets/app.js"]') || {}).src || '' };
            }""")
            chk('라이브 %s.html — 가산/가중치 텍스트 0건 · 삭제 패널 0개 · app.js r169 · 콘솔 오류 0' % page,
                (not info['gas']) and (not info['gajung']) and (not info['badIds']) and (VER in info['src']) and len(errs) == 0,
                (info['gas'], info['gajung'], info['badIds'], errs[:3]))
            errs.clear()
            if page in ('admin-members', 'admin-roles', 'admin-draw'):
                try:
                    os.makedirs(OUT, exist_ok=True)
                    pg.screenshot(path=os.path.join(OUT, 'live_%s.png' % page))
                except Exception:
                    pass
            if page == 'admin-members':
                m = pg.evaluate("""() => ({ sub: Array.from(document.querySelectorAll('#adminSub a')).map(a => a.textContent.trim()),
                  assoc: document.querySelectorAll('#assocTable tbody tr').length,
                  penalty: !!document.getElementById('adminPenaltyTable'),
                  hasGrantPanel: !!document.getElementById('grantLimitPanel') || !!document.getElementById('urgentGrantPanel') })""")
                chk('라이브 admin-members — 서브탭 "회원 관리" · 협회 등록 회원사 %d줄 · 제재 현황 · 가산점 패널 없음' % m['assoc'],
                    '👥 회원 관리' in m['sub'] and m['assoc'] > 0 and m['penalty'] and not m['hasGrantPanel'], m)
            if page == 'admin-roles':
                m = pg.evaluate("""() => ({ head: Array.from(document.querySelectorAll('#permMatrix thead th')).map(x => x.textContent.trim()),
                  rows: document.querySelectorAll('#permMatrix tbody tr').length })""")
                chk('라이브 admin-roles — 권한 매트릭스 4열(행사·2주공문·정치행정·협회직원) · 17행',
                    len(m['head']) == 5 and m['head'][1:] == ['🎪 행사승인팀', '📋 2주공문승인팀', '⚖️ 정치행정승인팀', '🛠️ 협회직원']
                    and m['rows'] == 17, m)

        # 라이브 추첨 probe — 페이지 메모리 안에서만(쓰기 차단)
        pg.goto(BASE + 'admin-draw.html?v=' + VER, wait_until='domcontentloaded')
        try:
            pg.wait_for_function("() => { const s = window.SEOSAN_VERIFY.syncState(); return s.ready && s.online; }", timeout=45000)
        except Exception:
            pass
        pg.evaluate("SEOSAN_VERIFY.setRole('super')")
        pg.wait_for_timeout(500)
        probe_js = r"""() => {
          var V = window.SEOSAN_VERIFY;
          var pool = V.drawPool();
          if (!pool.length) return { error: 'pool empty' };
          var base = JSON.parse(JSON.stringify(pool[0]));
          var pids = V.placements().map(function (p) { return p.id; });
          function mk(id, pid, withOldBonus) {
            var x = JSON.parse(JSON.stringify(base));
            x.id = id; x.waitId = id; x.qty = 1; x.awardedQty = null; x.assignedPlaces = [];
            x.priority1 = [pid]; x.priority2 = []; x.priority3 = [];
            x.placements = [pid]; x.priority1Slots = []; x.priority2Slots = []; x.priority3Slots = [];
            x.designatedOnly = false; x.eco = false; x.eventApp = false; x.eventStatus = 'none'; x.polApp = false;
            x.maker = '검증업체'; x.oade = ''; x.company = '검증업체'; x.advertiser = '검증광고주';
            x.eventVotes = [];
            if (withOldBonus) {
              x.urgentGrants = [{ pct: 5, role: 'chief', label: '지부장', name: '옛데이터', at: '' }];
              x.assocGrants = [{ pct: 5, role: 'staff', label: '협회직원', name: '옛데이터', at: '' }];
              x.roleBonusType = 'chief'; x.assocMember = true; x.grantCap = 5;
            }
            return x;
          }
          var eng = V.engineName();
          function probe(pid, seed, withOld) {
            var r = V.drawEngine([mk('PROBE-A', pid, false), mk('PROBE-B', pid, withOld)], seed, eng);
            return { a: !!r.out['PROBE-A'], b: !!r.out['PROBE-B'], keys: Object.keys(r.stat) };
          }
          var chosen = null, limited = false;
          for (var i = 0; i < pids.length && !chosen; i++) {
            var t = probe(pids[i], 'R169-PROBE0', false);
            if (t.a !== t.b) { chosen = pids[i]; break; }
            V.oneSlotLeft(pids[i]);
            var tl = probe(pids[i], 'R169-PROBE0', false);
            if (tl.a !== tl.b) { chosen = pids[i]; limited = true; }
          }
          if (!chosen) return { error: 'no free slot pid' };
          var wa = 0, wb = 0, n = 60, stKeys = [];
          for (var s = 0; s < n; s++) {
            var t2 = probe(chosen, 'R169-FAIR-' + s, false);
            if (t2.a) wa++; if (t2.b) wb++;
            stKeys = t2.keys;
          }
          var same = 0;
          for (var k = 0; k < 10; k++) {
            var X = probe(chosen, 'R169-IGN-' + k, false), Y = probe(chosen, 'R169-IGN-' + k, true);
            if (X.a === Y.a && X.b === Y.b) same++;
          }
          var d1 = probe(chosen, 'R169-DET', false), d2 = probe(chosen, 'R169-DET', false);
          var rt = V.drawRosterText(pool).split('\n');
          return { pid: chosen, limited: limited, wa: wa, wb: wb, n: n, same: same, det: (d1.a === d2.a && d1.b === d2.b),
            statKeys: stKeys, rosterHead: rt[0], rosterCols: (rt.length > 1 ? rt[1].split('\t').length : -1),
            hasBonusStat: stKeys.some(function (k) { return /urgent|assoc|grant/i.test(k); }), pool: pool.length };
        }"""
        pr = pg.evaluate(probe_js)
        if pr.get('error'):
            chk('라이브 같은 확률 추첨 probe', False, pr)
        else:
            chk('라이브 — 같은 조건 두 접수 60시드 승률 균등 (A %d승 · B %d승, 추첨 대기 %d건)' % (pr['wa'], pr['wb'], pr['pool']),
                12 <= pr['wa'] <= 48 and 12 <= pr['wb'] <= 48 and pr['wa'] + pr['wb'] == pr['n'], pr)
            chk('라이브 — 옛 가산점 필드가 붙어도 결과 동일(10/10) · stat 가산점 필드 없음 · 명단 도장 v2(%s) · %d칸' % (pr['rosterHead'], pr['rosterCols']),
                pr['same'] == 10 and pr['det'] and (not pr['hasBonusStat']) and pr['rosterHead'] == 'SBL-ROSTER-v2' and pr['rosterCols'] == 6, pr)

        chk('라이브 페이지 콘솔 오류 0', len(errs) == 0, errs[:4])
        ctx.close()
        br.close()

    row1 = rest()
    a1 = rest_audit_top()
    chk('읽기 전용 — 공용 DB version 그대로 (%s) · 감사 로그 최신 id 그대로 (%s) · 쓰기 요청 차단 %d건' % (v0, a0, len(blocked)),
        row1['version'] == v0 and a1 == a0, (row1['version'], a1))
    ok = sum(1 for _, o, _ in RES if o)
    print('\n=== r169 LIVE — %d/%d PASS ===' % (ok, len(RES)))
    for n, o, d in RES:
        if not o:
            print('FAIL:', n, '—', str(d)[:400])
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    main()
