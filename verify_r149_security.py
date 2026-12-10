# -*- coding: utf-8 -*-
"""r149 보안 대비 패치 검증 (2026-12-11) — 난수 · 명단 확인 도장 · 중복 추첨 잠금 · XSS.

    로컬:  LD_LIBRARY_PATH=/workspace/.preview-run/syslibs python3 verify_r149_security.py
    라이브: LD_LIBRARY_PATH=/workspace/.preview-run/syslibs python3 verify_r149_security.py --live

① 소스 정적 점검  ② SHA-256·암호학적 난수  ③ 전산 추첨(명단 도장·로그·화면·감사 기록)
④ 같은 회차 중복 추첨 차단  ⑤ 명단 변조 감지  ⑥ XSS(입력값 스크립트 주입) 0건
⑦ 전 페이지 콘솔 오류 0 · 가로 넘침 0
"""
import hashlib
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.request

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, 'multipage') if os.path.isdir(os.path.join(HERE, 'multipage')) else HERE
LIVE = '--live' in sys.argv
PORT = 8991
BASE = 'https://tea100a-svg.github.io/seosan-banner-lottery/'
results = []
PAGES = sorted(f for f in os.listdir(ROOT) if f.endswith('.html'))


def ok(name, cond, detail=''):
    results.append((bool(cond), name, detail))
    print('%s %-58s %s' % ('✅' if cond else '❌', name, detail))


def strip_esc(s):
    out, i, n = [], 0, len(s)
    pat = re.compile(r'\besc\(')
    while i < n:
        m = pat.search(s, i)
        if not m:
            out.append(s[i:])
            break
        out.append(s[i:m.start()])
        j, d = m.end(), 1
        while j < n and d:
            if s[j] == '(':
                d += 1
            elif s[j] == ')':
                d -= 1
            j += 1
        out.append(' ' * (j - m.start()))
        i = j
    return ''.join(out)


# ── ① 소스 정적 점검 ────────────────────────────────────────────────────────────
src = open(os.path.join(ROOT, 'assets', 'app.js'), encoding='utf-8').read()
_code = re.sub(r'/\*.*?\*/', '', src, flags=re.S)              # 주석을 걷어낸 실제 코드만 본다
_code = '\n'.join(l for l in _code.split('\n') if not l.strip().startswith('//'))
math_uses = len(re.findall(r'Math\.random\s*\(', _code))
if not LIVE:
    ok('S-1 추첨·시드 경로에 Math.random 없음 (옛 브라우저 대체 1곳만)', math_uses == 1,
       '실제 호출 %d곳 (cryptoRandU32 의 최후 수단)' % math_uses)
ok('S-2 crypto.getRandomValues 사용', 'getRandomValues' in src)
ok('S-3 SHA-256 (crypto.subtle.digest + 자체 계산)', 'subtle.digest' in src and 'SHA-256' in src and 'sha256HexSync' in src)
ok('S-4 명단 확인 도장 생성 함수', 'function drawRosterText' in src and 'function drawSealOf' in src)
ok('S-5 같은 회차 중복 추첨 차단 함수', 'function drawOfRoundId' in src and src.count('drawOfRoundId(ROUND.id)') >= 2)
ok('S-6 확정 결과 잠금 표시(locked)', 'locked: true' in src and '재추첨 불가' in src)
ok('S-7 128비트 추첨 엔진(sfc32) · 지난 회차 재현 유지', "DRAW_ENGINE = 'sfc32-r149'" in src and 'mulberry32(hash32(s))' in src)

# 정적 XSS 스캔 — 사용자 입력 필드가 esc() 밖에서 HTML 로 들어가는 곳
FIELDS = 'company|text|memo|note|phone|addr|address|content|reply|reason|remark|ceo|bizNo|email|sender|message|desc|org|owner'
field_re = re.compile(r'[\w$\)\]]\.(' + FIELDS + r')\b')
html_re = re.compile(r'<[a-zA-Z/]')
sinks = []
for fn in ['assets/app.js'] + PAGES:
    path = os.path.join(ROOT, fn) if fn.endswith('.html') else os.path.join(ROOT, fn)
    for i, line in enumerate(open(path, encoding='utf-8').read().split('\n'), 1):
        if not html_re.search(line):
            continue
        bare = strip_esc(line)
        for m in field_re.finditer(bare):
            # 조건식 안에서만 쓰인 참조(예: m.phone ? ... : '')는 출력이 아니므로 제외
            after = bare[m.end():m.end() + 3]
            if after.strip().startswith('?'):
                continue
            # 문자열 잇기에 실제로 얹힌 값만 본다 (앞에 + 가 있어야 출력)
            if not re.search(r'\+\s*[\(\[]*\s*$', bare[:m.start()]):
                continue
            sinks.append('%s:%d %s' % (fn, i, line.strip()[:100]))
            break
if not LIVE:
    ok('S-8 XSS 위험 지점(esc 없는 사용자 입력 → HTML) 0건', len(sinks) == 0, ('%d건: %s' % (len(sinks), sinks[:2])) if sinks else '')

# ── 공통 서버 (로컬) ────────────────────────────────────────────────────────────
if not LIVE:
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=ROOT, **kw)

        def log_message(self, *a):
            pass

    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    LOCAL = 'http://127.0.0.1:%d/' % PORT

# ── ⑦ 전 페이지 콘솔 오류 0 · 가로 넘침 0 ────────────────────────────────────────
page_errs = {}
overflow = []
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 1440, 'height': 950})
    pg = ctx.new_page()
    for name in PAGES:
        errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(LOCAL + name if not LIVE else BASE + name, wait_until='load')
        pg.wait_for_timeout(320)
        try:
            pg.evaluate("() => { const V = window.SEOSAN_VERIFY; if (V) { V.roleLogin('super'); V.renderAll(); } }")
            pg.wait_for_timeout(260)
        except Exception as e:
            errs.append('render: %s' % e)
        over = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        if over > 1:
            overflow.append('%s:%d' % (name, over))
        time_errs = [e for e in errs if 'favicon' not in e.lower()]
        if time_errs:
            page_errs[name] = time_errs[:3]
    ok('P-1 전 페이지(%d개) 콘솔 오류 0' % len(PAGES), len(page_errs) == 0, str(page_errs)[:300] if page_errs else '')
    ok('P-2 전 페이지 가로 넘침 0', len(overflow) == 0, ', '.join(overflow[:6]))

    if not LIVE:
        # ── ② SHA-256 · 암호학적 난수 ─────────────────────────────────────────
        pg.goto(LOCAL + 'admin-draw.html', wait_until='load')
        pg.wait_for_timeout(400)
        vecs = {'': hashlib.sha256(b'').hexdigest().upper(),
                'abc': hashlib.sha256(b'abc').hexdigest().upper(),
                '서산시 현수막 추첨 2026': hashlib.sha256('서산시 현수막 추첨 2026'.encode()).hexdigest().upper(),
                'a' * 200: hashlib.sha256(('a' * 200).encode()).hexdigest().upper()}
        js_ok = all(pg.evaluate("t => window.SEOSAN_VERIFY.sha256HexSync(t)", t) == h for t, h in vecs.items())
        sub_ok = all(pg.evaluate("async t => await window.SEOSAN_VERIFY.sha256Hex(t)", t) == h for t, h in vecs.items())
        ok('B-1 SHA-256 자체 계산 정확 (표준 시험값 4건)', js_ok)
        ok('B-2 SHA-256 crypto.subtle 경로도 같은 값', sub_ok)
        rnd = pg.evaluate("""() => {
          const V = window.SEOSAN_VERIFY, out = [];
          for (let i = 0; i < 20; i++) out.push(V.cryptoRandHex(16));
          return { list: out, digits: V.cryptoRandDigits(6), crypto: !!(window.crypto && window.crypto.getRandomValues) };
        }""")
        hexes = rnd['list']
        ok('B-3 암호학적 난수 128비트(32자) · 서로 다름', all(re.fullmatch(r'[0-9A-F]{32}', h) for h in hexes) and len(set(hexes)) == 20, hexes[0])
        ok('B-4 인증번호 6자리 난수', bool(re.fullmatch(r'\d{6}', rnd['digits'])), rnd['digits'])

        # ── ③ 전산 추첨 — 명단 도장 ────────────────────────────────────────────
        pg.goto(LOCAL + 'admin-draw.html', wait_until='load')
        pg.wait_for_timeout(500)
        prep = pg.evaluate("""() => {
          const V = window.SEOSAN_VERIFY, db = V.state();
          V.roleLogin('super');
          const R = V.round().ROUND;
          let pool = V.drawPool();
          if (pool.length < 3) {
            db.apps.slice(0, 5).forEach(a => {
              a.round = R.id; a.status = '추첨대기'; a.awardedQty = 0; a.assignedTo = null;
              a.assignedPlaces = []; a.drawId = null; a.drawKey = null;
            });
            V.renderAll(); pool = V.drawPool();
          }
          window.__drawBefore = db.draws.length;
          return { round: R.id, postStart: R.postStart, pool: pool.length, can: V.canRunDraw(), draws: db.draws.length };
        }""")
        ok('C-0 추첨 준비(마스터 권한·대상 접수)', prep['can'] and prep['pool'] >= 3, str(prep))

        # Math.random 을 쓰면 즉시 실패하게 만들어 두고 추첨한다 (난수 대체 확인)
        res = pg.evaluate("""() => {
          const V = window.SEOSAN_VERIFY;
          const orig = Math.random;
          Math.random = function () { throw new Error('Math.random 사용 금지(r149)'); };
          let ret = null, err = null;
          try { ret = V.executeDraw(V.drawPool()); } catch (e) { err = String(e); }
          Math.random = orig;
          return { promise: !!(ret && typeof ret.then === 'function'), err: err };
        }""")
        ok('C-1 추첨 실행이 Math.random 없이 동작', res['promise'] and not res['err'], str(res))
        try:
            pg.wait_for_function('n => window.SEOSAN_VERIFY.state().draws.length > n', arg=prep['draws'], timeout=30000)
        except Exception:
            pass
        pg.wait_for_timeout(800)
        draw = pg.evaluate("""() => {
          const V = window.SEOSAN_VERIFY, db = V.state();
          const d = db.draws[db.draws.length - 1];
          const box = document.querySelector('#drawResult');
          const txt = box ? box.innerText : '';
          const apps = db.apps.filter(a => a.drawId === d.id);
          return {
            n: db.draws.length, id: d.id, round: d.round,
            seal: d.poolSeal || '', sealShort: d.poolSealShort || '', resultSeal: d.resultSeal || '',
            engine: d.engine, locked: d.locked, rand: d.rand, count: d.poolSealCount, base: d.poolSealBase,
            awarded: d.awarded, losers: d.losers, seats: d.seats,
            audit: (db.audit.find(x => (x.text || '').indexOf('명단 도장') >= 0) || {}).text || '',
            auditTop: (db.audit[0] || {}).text || '',
            log: (document.querySelector('#drawLog') || {}).innerText || '',
            pageSeal: txt.indexOf('명단 확인 도장') >= 0,
            sealShown: txt.indexOf((d.poolSeal || '').slice(0, 12)) >= 0,
            lockShown: txt.indexOf('재추첨 불가') >= 0,
            apps: apps.length,
            seals: apps.map(a => a.id)
          };
        }""")
        ok('C-2 추첨 기록 1건 추가', draw['n'] == prep['draws'] + 1, '%s → %s' % (prep['draws'], draw['n']))
        ok('C-3 명단 도장 SHA-256(64자) 기록', bool(re.fullmatch(r'[0-9A-F]{64}', draw['seal'])), draw['seal'][:24] + '…')
        ok('C-4 결과 도장 SHA-256 기록', bool(re.fullmatch(r'[0-9A-F]{64}', draw['resultSeal'] or '')), (draw['resultSeal'] or '')[:24] + '…')
        ok('C-5 엔진·난수·잠금 표시 저장', draw['engine'] == 'sfc32-r149' and 'getRandomValues' in (draw['rand'] or '') and draw['locked'] is True, '%s / %s' % (draw['engine'], draw['rand']))
        ok('C-6 도장 대상 건수 = 추첨 대상 건수', draw['count'] == prep['pool'], '%s vs %s' % (draw['count'], prep['pool']))
        ok('C-7 추첨 로그에 "명단 확인 도장" 줄', '명단 확인 도장' in draw['log'] and draw['sealShort'][:8] in draw['log'], draw['sealShort'])
        ok('C-8 감사 로그에 명단 도장 기록', '명단 도장' in draw['audit'] and draw['sealShort'][:8] in draw['audit'])
        ok('C-9 결과 화면에 도장·잠금 표시', draw['pageSeal'] and draw['sealShown'] and draw['lockShown'], '도장 %s · 잠금 %s' % (draw['pageSeal'], draw['lockShown']))

        replay = pg.evaluate("""async () => {
          const V = window.SEOSAN_VERIFY, db = V.state();
          const d = db.draws[db.draws.length - 1];
          const apps = db.apps.filter(a => a.drawId === d.id);
          const seal = await V.drawSealOf(apps, d.poolSealBase);
          return { same: seal === d.poolSeal, n: apps.length, seal: seal.slice(0, 16) };
        }""")
        ok('C-10 추첨 뒤 번호가 바뀌어도 같은 도장이 다시 나옴', replay['same'], '%s (%d건)' % (replay['seal'], replay['n']))

        # ── ④ 같은 회차 중복 추첨 차단 ─────────────────────────────────────────
        dup = pg.evaluate("""() => {
          const V = window.SEOSAN_VERIFY, db = V.state();
          const d = db.draws[db.draws.length - 1];
          const R = V.round();
          const keep = R.ROUND.id;
          R.ROUND.id = d.round;                       /* 방금 뽑은 회차로 되돌려 다시 실행을 시도 */
          const before = db.draws.length;
          const r = V.executeDraw(V.drawPool());
          const after = db.draws.length;
          const found = V.drawOfRoundId(d.round);
          R.ROUND.id = keep;
          return { ret: r === null ? 'null' : typeof r, before, after, found: found ? found.id : null };
        }""")
        ok('D-1 같은 회차 다시 뽑기 차단(새 기록 없음)', dup['ret'] == 'null' and dup['after'] == dup['before'] and dup['found'], str(dup))

        # ── ⑤ 명단 변조 감지 ───────────────────────────────────────────────────
        tamper = pg.evaluate("""async () => {
          const V = window.SEOSAN_VERIFY, db = V.state();
          const d = db.draws[db.draws.length - 1];
          const apps = db.apps.filter(a => a.drawId === d.id);
          const a0 = apps[0];
          const before = await V.drawSealOf(apps, d.poolSealBase);
          const oldCo = a0.company;
          a0.company = '변조시도 상사';
          const after = await V.drawSealOf(apps, d.poolSealBase);
          a0.company = oldCo;
          const back = await V.drawSealOf(apps, d.poolSealBase);
          const qty = a0.qty; a0.qty = (Number(qty) || 1) + 2;
          const afterQty = await V.drawSealOf(apps, d.poolSealBase);
          a0.qty = qty;
          return { sameBefore: before === d.poolSeal, changed: after !== d.poolSeal,
                   restored: back === d.poolSeal, qtyChanged: afterQty !== d.poolSeal };
        }""")
        ok('E-1 신청자(상호) 바뀌면 도장이 달라짐', tamper['sameBefore'] and tamper['changed'] and tamper['restored'], str(tamper))
        ok('E-2 수량이 바뀌어도 도장이 달라짐', tamper['qtyChanged'])

        # ── ⑥ XSS — 입력값에 스크립트를 넣어 전 페이지 확인 ────────────────────
        PAY = '<img src=x onerror="window.__xss=(window.__xss||0)+1">'
        PAY2 = '"><svg onload="window.__xss=(window.__xss||0)+1">'
        PAY3 = "'><script>window.__xss=(window.__xss||0)+1</script>"
        ctx2 = br.new_context(viewport={'width': 1440, 'height': 950})
        pg2 = ctx2.new_page()
        pg2.goto(LOCAL + 'index.html', wait_until='load')
        pg2.wait_for_timeout(600)
        pg2.evaluate("""([p1, p2, p3]) => {
          const V = window.SEOSAN_VERIFY, db = V.state();
          db.apps.slice(0, 4).forEach((a, i) => {
            a.company = p1; a.text = p2; a.owner = p3; a.memo = p1;
            a.advertiser = a.advertiser || {}; a.advertiser.name = p2;
          });
          if (db.members && db.members[0]) { db.members[0].name = p1; db.members[0].owner = p2; }
          if (db.placements && db.placements[0]) db.placements[0].name = p1;
          db.notice = db.notice || {};
          db.notice.on = true; db.notice.title = p1; db.notice.body = p2 + '\\n\\n' + p3;
          if (db.notices && db.notices[0]) { db.notices[0].title = p1; db.notices[0].body = p2; db.notices[0].on = true; db.notices[0].popup = false; }
          (db.audit || []).unshift({ at: '2026-12-11 05:00', type: '기타', text: p1 });
          localStorage.setItem('seosan-banner-lottery-v6', JSON.stringify(db));
          return true;
        }""", [PAY, PAY2, PAY3])
        xss_hits, live_els, escaped_seen = [], [], []
        for name in PAGES:
            e2 = []
            pg2.on('console', lambda m: e2.append(m.text) if m.type == 'error' else None)
            pg2.goto(LOCAL + name, wait_until='load')
            pg2.wait_for_timeout(280)
            try:
                pg2.evaluate("() => { const V = window.SEOSAN_VERIFY; if (V) { V.roleLogin('super'); V.renderAll(); } }")
                pg2.wait_for_timeout(240)
            except Exception:
                pass
            st = pg2.evaluate("""() => ({
              xss: window.__xss || 0,
              live: document.querySelectorAll('img[onerror], svg[onload], [onerror]').length,
              esc: document.body.innerHTML.indexOf('&lt;img src=x') >= 0 || document.body.innerText.indexOf('<img src=x') >= 0
            })""")
            if st['xss'] or st['live']:
                xss_hits.append('%s(xss=%s,el=%s)' % (name, st['xss'], st['live']))
            if st['esc']:
                escaped_seen.append(name)
        ok('F-1 전 페이지 XSS 실행 0건', len(xss_hits) == 0, ', '.join(xss_hits[:5]))
        ok('F-2 주입한 문구가 글자로만 보임(이스케이프)', len(escaped_seen) >= 3, '%d개 화면' % len(escaped_seen))
        ctx2.close()

    br.close()

if not LIVE:
    srv.shutdown()

# ── 라이브 확인 ────────────────────────────────────────────────────────────────
if LIVE:
    try:
        raw = urllib.request.urlopen(BASE + 'assets/app.js?v=20261211r149', timeout=30).read().decode('utf-8')
        ok('L-1 라이브 app.js 에 r149 보안 코드', "DRAW_ENGINE = 'sfc32-r149'" in raw and 'getRandomValues' in raw)
        html = urllib.request.urlopen(BASE + 'admin-draw.html', timeout=30).read().decode('utf-8')
        ok('L-2 라이브 캐시 버스터 ?v=20261211r149', '?v=20261211r149' in html)
        v = re.search(r'app\.js\?v=([0-9A-Za-z]+)', html)
        ok('L-3 라이브 app.js 버전 표기', bool(v) and v.group(1) == '20261211r149', v.group(1) if v else '')
    except Exception as e:
        ok('L-1 라이브 app.js 에 r149 보안 코드', False, str(e))

bad = [r for r in results if not r[0]]
print('\n%s  통과 %d / %d' % ('실패 있음' if bad else '전부 통과', len(results) - len(bad), len(results)))
if bad:
    for _, name, detail in bad:
        print('  ❌', name, detail)
sys.exit(1 if bad else 0)
