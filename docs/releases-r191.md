# r191 — 게시위치 입고확인 시 접수 상태를 '입고완료'로 반영

2026-12-29. 김재봉 님 지시
- `"내가 홈피에서 입고 완료 눌렀는데 아직도 입고 대기로 뜨는거야? 문제점 파악"` → `"응 난 게시위치에서 입고완료 눌렀어"` (계획서 r191 · `20261229r191`)

> ① `게시위치(admin-loc.html)`의 **📦 입고확인** 토글(`toggleLocDelivered`)이 `a.delivered` 만 바꾸고 `a.status` 를 그대로 두어,
>   입고를 확인해도 접수 상태가 **`'입고대기'`** 로 남던 버그를 고쳤습니다. 이제 입고 확인을 켜면 **`'입고완료'`** 로 함께 바뀝니다.
> ② 입고 확인을 켜면 `deliveredQty` 도 채우고, `입고대기`·`잔여석확정` 상태면 **게첨 주 기준**으로
>   — 이번 주(예: 2026-12-28) · 다음 주(2027-01-04) 건은 **`'입고완료'`** 로 두고, **지난 주** 게첨 건만 곧바로 `'게시중'` 으로 바꿉니다.
>   (이번 주 건은 아직 안 걸린 자리가 있어 `'게시중'` 으로 오해되지 않게 `'입고완료'` 로 둡니다.)
> ③ 배정된 **모든 자리에 게첨사진이 다 올라온 건**은 r188 규칙(`photoReconcileAppStatus`)이 그대로 **`'게시중'`** 으로 자동 승격합니다
>   (`입고대기` 뿐 아니라 `입고완료` 도 승격 대상 — `PHOTO_PRE_POST_STATUS` 에 둘 다 포함).
> ④ 입고 확인을 **해제**하면 `'입고완료'` → **`'입고대기'`** 로 되돌립니다(`'게시중'`·`'게시종료'` 는 유지 · 사진으로 승격된 건은 `photoPromotedFrom` 도 `'입고대기'` 로 보정해 사진 삭제 시 올바르게 되돌아감).
> ⑤ `confirmDeliver(ids)`(입고 화면의 입고 확인)도 `a.round === ROUND.id` 대신 **게첨 주 기준**으로 바꿔
>   이번 주·다음 주 입고 확인은 `'입고완료'`, 지난 주 건만 `'게시중'` 으로 일관되게 처리합니다.
> ⑥ 공용 DB(`lottery_state`)에서 `delivered === true && status === '입고대기'` 이던 **45건**을 `'입고완료'` 로 정리했습니다
>   (version **324 → 325** · 2026-12-28 35건 · 2027-01-04 4건 · 2027-01-25 3건 · 2027-02-01 3건 · 다른 필드·건 무변경).
> ⑦ 캐시 버스터 `20261229r191` (전 페이지 33개 · `?v=` 97곳).

## 1) 코드 변경 (`assets/app.js`)

```js
/* r191 — 입고 확인(delivered)과 접수 건 상태(status)를 서로 맞춘다 */
function deliveredStatusOf(a) {
  var wk = weekStartOf((a && (a.start || a.week || a.postStart)) || ROUND.postStart);
  return (wk < weekStartOf(getNowISO())) ? '게시중' : '입고완료';
}
function applyDeliveredStatus(a) {
  if (!a) return false;
  var st = String(a.status || '');
  if (st !== '입고대기' && st !== '잔여석확정') return false;
  a.status = deliveredStatusOf(a);
  if (a.status === '입고완료') {
    var wk = weekStartOf(a.start || a.week || a.postStart || ROUND.postStart);
    try { photoReconcileAppStatus(wk); } catch (e) { }   /* 전 자리 사진 → 게시중 승격(r188) */
  }
  return true;
}
```

- **`toggleLocDelivered(id)`**
  - 켤 때: `a.delivered = true` · `deliveredAt = nowStamp()` · **`a.deliveredQty = awardedOf(a) || qtyOf(a)`** · `applyDeliveredStatus(a)`.
  - 끌 때: `delete a.missingSlots` · `if (a.status === '입고완료') a.status = '입고대기'` ·
    `else if (a.status === '게시중' && a.photoPromotedFrom === '입고완료') a.photoPromotedFrom = '입고대기'`.
- **`confirmDeliver(ids)`** — `a.status = (a.round === ROUND.id) ? '입고완료' : '게시중';` 삭제 → `applyDeliveredStatus(a)`.
- **r188 승격/되돌림** — `PHOTO_PRE_POST_STATUS = ['입고대기', '입고완료', '잔여석확정', '승인']` 그대로(입고완료 포함 확인).
  `photoReconcileAppStatus(week)` 가 모든 자리 사진 시 `photoPromotedFrom = 원래 상태` 로 `'게시중'` 승격, 사진이 빠지면 원래 상태로 되돌림.
- **화면** — `admin-loc.html` 안내 문구에 입고확인 시 접수 상태도 `입고완료` 로 바뀌고(다시 누르면 `입고대기` 복원) 전 자리 사진 시 `게시중` 자동 승격 안내를 추가.
  `admin-deliver.html` 은 입고 확인된 `입고완료` 건에 `게시 시작` 버튼이 나오고, `mypage.html`·`mypage-detail.html` 은 `입고 완료 · 게시 대기` 배지로 표시됩니다.

## 2) 공용 DB 정리 (`lottery_state`, id='main')

- 패치 전: **version 324** — `delivered === true && status === '입고대기'` **45건**
  (2026-12-28 35건 · 2027-01-04 4건 · 2027-01-25 3건 · 2027-02-01 3건)
- 패치: 그 45건의 `status` 만 `'입고대기'` → `'입고완료'` (다른 필드·건·`apps` 외 키 무변경 · 검증 스크립트로 diff 확인)
- 패치 후: **version 325** — `delivered && 입고대기` 0건
  · 2026-12-28: 입고완료 35 · 게시중 32 (67건)
  · 2027-01-04: 입고완료 4 · 입고대기 111 외 시안심사중 10 · 낙첨 5 (130건)
  · 2027-01-25: 입고완료 3 · 2027-02-01: 입고완료 3
- CAS(`PATCH /rest/v1/lottery_state?id=eq.main&version=eq.324` → `version=325`).

## 3) 검증

- 로컬: `python3 verify_r191.py`
- 라이브: `python3 verify_live_r191.py`

## 4) 검증 결과

- 로컬: `python3 verify_r191.py` — **38/38 PASS** (`evidence/r191/r191_local_verify.log`)
  — 캐시 버스터 33페이지 97곳 `20261229r191` · 공용 DB v325(delivered+입고대기 0 · 2026-12-28 입고완료 35/게시중 32 · 2027-01-04 입고완료 4/입고대기 111 · 2027-01-25·02-01 입고완료 3·3) ·
  admin-loc 기본 주 2027-01-04 G-2026-W52-01 상세 `입고완료`·7행 `입고완료` · 해제 → `입고대기`(7행 📦 입고확인) → 다시 확인 → `입고완료`(deliveredQty 7) ·
  미입고 2026-W52-01 확인 → `입고완료`(deliveredQty 1 · 미입고 111→110) → 해제 → `입고대기` ·
  2026-12-28 BM-261224-162 상세 `입고완료`(게시중 아님) · 📷 게시완료 16 + 입고완료 4 · 해제/복원(deliveredQty 20) ·
  r188 승격(입고완료 → 게시중, photoPromotedFrom `입고완료`) · 승격 건 해제 시 photoPromotedFrom `입고대기` · 사진 삭제 → `입고대기` 복원 ·
  r188 승격(입고대기 → 게시중) · confirmDeliver 2026-12-28/2027-01-04 → `입고완료` · 지난 주(2026-12-21) → `게시중` ·
  admin-deliver 입고 대기 111건·입고 확인 10건·`게시 시작` 버튼 · mypage(M-3005) `입고 완료 · 게시 대기` 배지·`현수막 입고 대기` 0 · 콘솔 오류 0 · 비GET 40건 차단 · DB v325 해시 그대로.
- 라이브: `python3 verify_live_r191.py` — **18/18 PASS** (`evidence/r191/r191_live_verify.log`)
  — 라이브 `?v=20261229r191` · 공용 DB v325 · admin-loc 기본 주 2027-01-04 G-2026-W52-01 `입고완료`·7행 배지 ·
  토글 해제 `입고대기` → 다시 확인 `입고완료`(deliveredQty 7) · 미입고 2026-W52-01 토글 `입고완료`↔`입고대기` ·
  2026-12-28 BM-261224-162 `입고완료`·📷 16+입고완료 4 · 해제/복원(deliveredQty 20) ·
  admin-deliver 입고 대기 111건·입고 확인 10건·G-2026-W52-01 `입고 확인`+`게시 시작` · mypage M-3005 `입고 완료 · 게시 대기` ·
  콘솔 오류 0 · 비GET 8건 차단 · DB v325 해시 그대로.
- 증적 스크린샷: `evidence/r191/` (`local_*` · `live_*`).
