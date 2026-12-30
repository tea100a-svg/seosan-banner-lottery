# r195 — 작업지시서 원클릭 완료 버튼 (✅ 철거완료 · ✅ 확인완료 · ↩️ 완료취소)

2026-12-30. 김재봉 님 승인
- `"버튼 / 빈게시대는 확인버튼?"` · `"사실 그제 한서대 철거 안했거등"` · `"ㅇㅋ"` (`20261230r195`)

> r193·r194 는 게첨사진이 올라온 게시대·동만 기본 숨김했습니다. 하지만 현장에는
> ① **회수(철거)만 있고 이번 주 설치(게시)가 없는 동**(새로 걸 현수막이 없어 게첨사진이 올라올 일이 없음)과
> ② **회수·설치 모두 없는 빈 동**(현장에서 이상 없음을 눈으로 확인하고 넘김)이 목록에 계속 남았습니다.
> r195 는 이 두 경우에만, 동마다 원클릭 완료 버튼을 붙입니다 — 회수만 있으면 **✅ 철거완료**, 빈 동이면 **✅ 확인완료**.

## 1) 데이터 모델 — `db.woDone`

- `db.woDone[wkS][dongKey] = { kind: 'remove' | 'empty', at: new Date().toISOString() }`
  - `dongKey = p.id + '|' + codeLetter` — 동 글자가 있으면 `A1`→`A`, 1대 게시대(1~5)는 `P24|` 처럼 동 글자 빈 문자열.
- 시드 2곳(`excelSeedDatabase` · `seedDatabase`)에 `woDone: {}` · 부팅(`initCore`)과 `sbApplyRemote` 에서 `if (!db.woDone || typeof db.woDone !== 'object' || Array.isArray(db.woDone)) db.woDone = {};` 로 정규화.
- 저장 — 작업지시서 버튼은 `save()` 를 부릅니다. `save()` 는 `trimDbCopy(JSON.parse(JSON.stringify(db)))` 사본을 localStorage(`seosan-banner-lottery-v6`)에 쓰고, `SYNC.enabled && SYNC.ready` 면 `sbQueueSave()` → 공용 DB `lottery_state` 스냅샷(state JSON — `db` 전체에서 `session` 만 뺀 것)에 `woDone` 이 그대로 함께 실립니다. 새로고침하면 `row.state` 에서 그대로 복원됩니다.
- 완료가 하나도 없는 주차는 `delete db.woDone[wkS]` 로 주차 키를 지웁니다.

## 2) 대상 판정 · 숨김 (`assets/app.js` · `renderWorkOrder()`)

- 각 행에 `dongKey` · `hasInstall: !!(pa || ct)` · `hasRemove: !!ra` 를 담습니다(`pa` = 이번 주 설치, `ct` = 이어 게시, `ra` = 회수 대상).
- 게시대·동(`dongKey`) 단위 집계:

```js
rows.forEach(function (r) {
  var g = dongAgg[r.dongKey] || (dongAgg[r.dongKey] = { photo: false, install: false, remove: false });
  if (r.dongPhoto) g.photo = true;
  if (r.hasInstall) g.install = true;
  if (r.hasRemove) g.remove = true;
});
Object.keys(dongAgg).forEach(function (k) {
  var g = dongAgg[k];
  g.eligible = !g.photo && !g.install;
  g.kind = g.remove ? 'remove' : 'empty';
  g.done = !!(g.eligible && doneWk && doneWk[k]);
});
rows.forEach(function (r) {
  var g = dongAgg[r.dongKey] || null;
  r.woDoneEligible = !!(g && g.eligible);
  r.woDoneKind = r.woDoneEligible ? g.kind : '';
  r.isManualDone = !!(g && g.done);
  r.hide = !showPhotoDone && (!!r.dongPhoto || r.isManualDone) && !r.miss;
  if (r.hide) photoHiddenN += 1;
});
```

- **버튼 대상** — `!hasDongPhoto && !hasInstall` 인 동만. 회수(`ra`) 행이 1건이라도 있으면 `kind 'remove'`(✅ 철거완료), 없으면 `kind 'empty'`(✅ 확인완료).
- **설치(`pa`)·이어게시(`ct`)가 있는 동**은 게첨사진으로 완료되어야 하므로 버튼이 없습니다. **게시대·동 사진이 있는 동**도 버튼이 없습니다.
- **숨김** — `r.hide = !showPhotoDone && (!!r.dongPhoto || r.isManualDone) && !r.miss;` (r194 게시완료 숨김 + r195 수동 완료 숨김). 완료된 동은 `빈자리 포함 동 전체`가 숨고 `#woInfo` 의 「게시 완료 N건 숨김」 집계에 함께 들어갑니다. 요약·구분선(`wo-dong-end`) 재계산·📦 묶음 분할·인쇄는 종전 그대로(보이는 행 기준).
- `WO_LAST_PLAN`(검증 훅 `woRowPlan()`)에 `dongKey · hasInstall · hasRemove · woDoneEligible · woDoneKind · isManualDone` 을 추가했습니다.

## 3) 버튼 UI · 클릭 · 인쇄

- **위치** — 그 동의 **첫 번째 보이는 행**의 「게시 할 현수막」 **광고내용 칸**(td index 3). 행 HTML 에 `<span class="wo-done-slot"></span>` 자리표시자를 두고, 보이는 행을 그릴 때 `woDoneSlotHTML(r.html, doneBtn)` 으로 그 동의 첫 행에만 버튼을 넣습니다(대상 동 행에는 `data-wo-done="remove|empty"`).
- **라벨·클래스**
  - 미완료: `class="wo-done-btn remove"` → **✅ 철거완료** (파랑) · `class="wo-done-btn empty"` → **✅ 확인완료** (초록)
  - 완료된 동을 「게시 완료 보기」로 다시 볼 때: `class="wo-done-btn undo"` → **↩️ 완료취소** (회색)
  - 공통: `type="button"` · `data-wodone="1"` · `data-wodonekey="<dongKey>"` · `data-wodonekind="remove|empty"` · `title` 설명
- **클릭** — 문서 클릭 위임 목록에 `[data-wodone]` 추가 → `woDoneToggle(key, kind)`:
  - 미완료 → `db.woDone[wkS][key] = { kind, at }` → `save()` → `renderWorkOrder()` → toast `철거완료 처리했습니다 — 목록에서 숨겼습니다…` / `확인완료 처리했습니다 — 목록에서 숨겼습니다…`
  - 완료 상태 → `delete db.woDone[wkS][key]`(비면 주차 키 삭제) → `save()` → `renderWorkOrder()` → toast `완료를 취소했습니다 — 다시 작업지시서에 표시됩니다.`
- **인쇄** — `@media print{ .wo-done-btn{display:none !important} body.print-wo .wo-done-btn{display:none !important} }` — 화면에서만 보이고 인쇄물에는 나오지 않습니다.
- **CSS** (`assets/style.css` 끝 r195 절) — `#woTable .wo-done-btn{… font-size:10.5px; padding:1px 7px; white-space:nowrap; border-radius:5px; …}` · `.remove` 파랑 `#1d4ed8/#eff6ff` · `.empty` 초록 `#15803d/#f0fdf4` · `.undo` 회색 `#475569/#f8fafc` · `tr[data-wo-done-done="1"] > td.wo-slot` 왼쪽 회색 선.

## 4) 안내 문구 · 캐시 버스터

- `admin-docs.html` 안내 문구 끝에 한 줄 추가 — `게첨사진이 없고 이번 주 설치·이어 게시도 없는 게시대·동에는 ✅ 철거완료(회수만 있는 동) · ✅ 확인완료(빈 동) 버튼이 붙고, 누르면 완료 처리해 표에서 숨깁니다(「게시 완료 보기」에서 ↩️ 완료취소로 되돌리고, 인쇄에는 나오지 않습니다).`
- 캐시 버스터 `20261230r194` → **`20261230r195`** (전 페이지 33개 · `?v=` 97곳).

## 5) 실데이터 (2026-12-30 ~11:35 KST · 공용 DB v327 · 2026-12-28 주차)

| 구분 | r194 | r195 |
|---|---|---|
| 전체 게시대·동 | 118개 | 118개 |
| 버튼 대상 동 — `!hasDongPhoto && !hasInstall` | — | **19개** = ✅ 철거완료 **6** + ✅ 확인완료 **13** |
| 제외 — 설치·이어게시 있는 동(사진 없음) / 게첨사진 있는 동 | — | 9개 / 90개 |
| 대상 동 행 `data-wo-done` | — | 95행 |
| 기본 표시/숨김 (woDone 없음) | 141 / 439 | 141 / 439 (같음) |
| 버튼 있는 행 높이 | — | 최대 28px (버튼 없는 행 최대 24px + 4) |

- **✅ 철거완료 6개 동** — 한서대입구(1대 · 회수 2행) · 세무서사거리 수석A(회수 5행) · 오토밸리입구A(3) · 대산종합시장A(3) · 화곡삼거리B(3) · 독곶사거리(1)
  - `"사실 그제 한서대 철거 안했거등"` 의 한서대입구가 회수만 있는 동으로 잡혀 ✅ 철거완료 버튼이 붙습니다.
- **✅ 확인완료 13개 동**(빈 동) — 용장리 · 원터삼거리 · 성우가든앞 · 부석중학교 · 고잠교차로 · 무장고가교 · 다이모스삼거리 · 오스카빌후문A · 대산종합시장B · 화천리육교 · 무장리입구 · 삼길포 · 기은LG@입구
- 설치 있는 동 예) 영탑리(5행 · 설치·이어게시 4행) — 버튼 0 · `data-wo-done` 0.
- 다른 주차 — 2026-12-21 대상 15개 · 2027-01-04 대상 5개 · 요일 필터 수 12 / 월 3 / 화 4 · 「빈 게시대 포함(전체)」 해제 시 대상 6개(모두 ✅ 철거완료).

## 6) 검증 결과

- 로컬 `python3 verify_r195.py` — **77/77 PASS** (`evidence/r195_local_verify.log` → `evidence/r195/r195_local_verify.log`) — 공용 DB **v327** 그대로(읽기 전용)
  - 정적 — 캐시 버스터 33페이지 97곳 `20261230r195` · 구버전 0 · admin-docs 안내 문구 · app.js r195 코드 · style.css `.wo-done-btn`/인쇄 숨김 · README·release 문서
  - r194 회귀 — 580행 · 기본 숨김 439/표시 141(월 16/화 20/수 105) · 📦 회수요청 6자리 숨김 · ⚠️ 미입고 1행 빨강 · 이어 게시 9행 회수 칸 전주 현수막+🔁 배지 · 게시 완료 보기 580 복원 · 6등분 경계 3/18 · 2026-12-21 487/93 · 2027-01-04 0 · 인쇄 동일 · 합성 3종 복원
  - **r195 버튼** — 대상 동 19개 oracle 일치(✅ 철거완료 6 · ✅ 확인완료 13) · 대상 아닌 동(설치 9 · 사진 90) 버튼 0 · 동마다 첫 보이는 행 · 광고내용 칸(td index 3)에 1개 · 잔여 자리표시자 0 · 셀 안에 들어감 · 버튼 있는 행 높이 28px ≤ 24+4
  - **클릭** — ✅ 철거완료(한서대입구1 · 5행): `db.woDone['2026-12-28']['P24|']={kind:'remove',at:…}` · localStorage 사본 저장 · 숨김 439→444 · 표시 141→136 · 버튼 19→18 · info 「게시 완료 444건 숨김」 · 공용 DB 저장 PATCH 시도는 검증 중 차단됨
  - ✅ 확인완료(원터삼거리1 · 5행): `P25|={kind:'empty'}` · 숨김 444→449 · 표시 136→131 · 버튼 18→17
  - **게시 완료 보기** — 580행 전체 · 완료 동 2개 버튼 ↩️ 완료취소(class `wo-done-btn undo` · kind 유지 · 첫 행 유지) · 나머지 17개 ✅ 그대로 · `data-wo-done-done` 10/10행
  - **인쇄**(print 미디어 · body.print-wo · 게시 완료 보기 상태) — `.wo-done-btn` 19개(↩️ 2 포함) DOM 에 있으나 보이는 버튼 0 · display none
  - **↩️ 완료취소** — `delete db.woDone[wk][P24|]` · 남은 완료 `P25|` · 버튼 ✅ 철거완료(class remove)로 복원 · ↩️ 1개 → 「게시 완료 보기」 끄면 확인완료 동만 숨김(141→136 · 숨김 444) · 남은 ↩️ 취소 후 `db.woDone {}` · 기본 141/439/버튼 19 복귀
  - **저장 왕복** — 완료 상태를 공용 DB 스냅샷(`row.state`)으로 해 새로고침 → `db.woDone` 복원 · 완료 동 5행 숨김(136/444) · 버튼 18 · ↩️ 1개 · 취소 후 기본 복귀
  - 콘솔 오류 0 · 공용 DB 쓰기 요청 13건 전부 차단(PATCH·POST) · version 327 · state 해시 그대로

- 라이브 `python3 _deploy/verify_live_r195.py` — **35/35 PASS** (`evidence/r195_live_verify.log` → `evidence/r195/r195_live_verify.log`) · 공용 DB **v327** 그대로 · 배포 파일 `?v=20261230r195`(admin-docs.html · style.css · app.js)
  - r194 회귀 — 580행 중 141행 표시·439 숨김(월 16/화 20/수 105) · 📦 회수요청 6자리 숨김 · ⚠️ 미입고 1행(석림주공사거리2) 빨강 · 게시 완료 보기 580·📷 389·이어 게시 9 · 6등분 3/18 · 인쇄 580 · 2026-12-21 숨김 487/표시 93 · 2027-01-04 0
  - **r195 라이브 버튼** — 대상 19개 동(✅ 철거완료 6 · ✅ 확인완료 13) DOM 버튼 19개 일치 · 설치 있는 동 버튼 0 · 사진 있는 동 버튼 0 · 첫 보이는 행 광고내용 칸(td index 3) · 셀 안에 들어감 · 행 높이 28px ≤ 24+4
  - **라이브 클릭** — ✅ 철거완료(한서대입구1 · 5행): `db.woDone['2026-12-28']['P24|']={kind:'remove',at:…}` · 숨김 439→444 · 표시 141→136 · 버튼 19→18 · 「게시 완료 보기」에서 ↩️ 완료취소 1개 → 클릭 시 `db.woDone[2026-12-28] {}` · 기본 141/439/버튼 19 복귀 · **인쇄에는 버튼 표시 0**(display none) · 공용 DB 쓰기 요청 5건 전부 차단(PATCH·POST) · version 327 · state 해시 그대로 · 콘솔 오류 0
  - 다른 주차 — 2026-12-21 대상 15개 · 2027-01-04 대상 5개 oracle 일치
