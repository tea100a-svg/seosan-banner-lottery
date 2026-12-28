# r188 — 게첨사진이 올라온 게시대·자리는 '📷 게시완료' 처리

2026-12-28. 김재봉 님 지시
- `"게첨사진 올라온 게시대는 개시완료 처리"` (계획서 r188 · `20261228r188`)

> ① 게첨사진(`db.photos`)이 **그 주차(week) + 게시대(pid) + 동(dong)** 에 1장 이상 있으면 그 자리를 **`📷 게시완료`** 로 판정·표시합니다.
>   기존 매칭 규칙 그대로 — 접수 `assignedPlaces[].slot` 의 동 글자(`A2`→`A`)와 사진 `dong`(`A`)을 비교하고, **한쪽이 `''`(동 미지정·1면)** 이면 그 게시대 전체와 매칭합니다.
> ② 기존 `app.status === '게시종료'` 인 지난 주차 건은 사진이 있어도 **그대로 `게시종료`** 유지합니다.
> ③ 접수 건의 **모든 배정 자리**에 사진이 다 올라오면 게시 전 상태(`입고대기`·`입고완료`·`잔여석확정`)를 **`게시중`으로 자동 승격**합니다.
>   일부 자리만 사진이 올라온 혼합 건은 사진 있는 자리만 `게시완료`, 나머지 자리·건 상태는 기존 그대로입니다.
> ④ 모든 판정은 **파생 헬퍼**(`hasPhotoForSlot(week, pid, slot)` · `effectiveSlotStatus(app, place, week)` · `effectiveAppStatus(app, week)`)가 `db.photos` 를 그때그때 보고 계산하므로,
>   **사진을 지우면 표시도 원래 `app.status` 로 저절로 돌아갑니다**(자동 승격도 `photoPromotedFrom` 으로 되돌림).
> ⑤ 공용 DB(`lottery_state`) 기존 데이터는 건드리지 않았습니다(코드 변경만 · 읽기 전용 검증).
> ⑥ 캐시 버스터 `20261228r188` (전 페이지 33개 · `?v=` 97곳).

## 1) 판정 규칙 — 파생 헬퍼 (`assets/app.js`)

```js
var PHOTO_DONE_STATUS = '게시완료';
var PHOTO_PRE_POST_STATUS = ['입고대기', '입고완료', '잔여석확정', '승인'];

function hasPhotoForSlot(week, pid, slot) {          /* 그 주차·게시대·자리(동)에 게첨사진이 1장 이상인가 */
  var idx = photoDongIndexOf(week, pid);             /* 주차|pid 별 사진 dong 색인(캐시) */
  if (!idx.any) return false;
  var L = String(dongLetterOfSlot(slot) || '').toUpperCase();
  if (!L) return true;                               /* 접수 자리에 동 글자가 없으면(1면·위치 무관) 게시대 전체 매칭 */
  if (idx.dongs['']) return true;                    /* 사진 dong 이 ''(동 미지정·1면)면 게시대 전체 매칭 */
  return (idx.dongs[L] || 0) > 0;
}

function effectiveSlotStatus(app, place, week) {     /* 자리 표시 상태 */
  var st = (app && app.status) ? String(app.status) : '';
  if (st === '게시종료') return st;                  /* 지난 주차 게시종료 건은 그대로 */
  if (hasPhotoForSlot(appPhotoWeekOf(app, week), place.pid, place.slot || '')) return '게시완료';
  return st;                                         /* 사진 없는 자리는 원래 app.status */
}

function effectiveAppStatus(app, week) {             /* 접수 건 표시 상태 */
  var st = String(app.status || '');
  if (st === '게시종료') return st;
  if (PHOTO_PRE_POST_STATUS.indexOf(st) >= 0) {
    var pr = appSlotPhotoProgress(app, week);        /* 배정 자리별 사진 유무 합계 */
    if (pr.total > 0 && pr.done >= pr.total) return '게시중';   /* 전 자리 사진 → 게시중 자동 승격 */
  }
  return st;
}
```

- `photoReconcileAppStatus(week)` — 사진을 **올릴 때**(`addPhotoRecord`)와 **지울 때**(`deletePhoto` → `removeLocal`) 호출합니다.
  - 모든 자리에 사진이 올라온 게시 전 건: `a.photoPromotedFrom = 원래 상태` 를 남기고 `a.status = '게시중'` · `photoPromotedAt` · `audit('게시완료', …)`.
  - 그렇게 승격된 건에서 사진이 빠지면: `photoPromotedFrom` 으로 `a.status` 를 되돌리고 표식을 지웁니다.
  - 이미 `게시중`으로 처리된 건(관리자가 직접 게시 시작 등 · `photoPromotedFrom` 없음)은 사진을 지워도 `게시중` 그대로입니다.
- 사진 판정 캐시 `PHOTO_SLOT_CACHE` 는 사진이 바뀌거나 `save()` · 원격 상태 적용(`sbApplyRemote`) 때 `photoSlotCacheClear()` 로 비웁니다.

## 2) 화면별 반영

| 화면 | 반영 |
|---|---|
| `board-schedule.html` (게시현황 1주·4주) | `placeSchedCell` 이 `effectiveSlotStatus` 로 판정 — 사진 있는 자리는 **`📷 게시완료`** 칸(청록 `photo` 클래스 · 1주 `xl-slot.photo` / 4주 `st-photo`) · 범례에 `📷 게시완료` 추가 · `게시종료` 주차는 그대로 |
| `status.html` (게시대 현황) | 게시대 카드에 **`📷 게시완료`** 태그(`tag photo-done`, 그 주차 배정 자리 중 사진 있는 자리 수 · 전부면 `📷 게시완료`, 일부면 `📷 게시완료 N/M`) · `slotGridHTML(p, week)` 자리 격자에서 사진 있는 칸은 `📷 게시완료`(`sm-c.photo`) |
| `admin-loc.html` (게시위치) | 설치코스 표의 **입고확인** 칸이 사진 있는 자리는 **`📷 게시완료`** 배지(`badge b-photo loc-photo-badge` · 행 `loc-row-photo`) — 입고대기/입고완료·입고확인 버튼 대신 · 사진 없는 자리는 기존 그대로 · 왼쪽 목록에 `📷 게시완료 N/M` · 모든 자리 사진이면 목록 배지도 `📷 게시완료` · 상세 머리 상태는 `effectiveAppStatus` |
| `admin-photos.html` (게첨사진) | 배정 접수 목록 상태 배지(`photo-award-status`) — 그 게시대·동에 사진이 있으면 `📷 게시완료`, 없으면 접수 건 상태(전 자리 사진이면 `게시중`) · 폴더 카드 배지 `📷 게시완료 · N장`(`data-pfcstatus="done"`) |
| `mypage.html` · `mypage-detail.html` | 목록 행 상태 배지 `effectiveAppStatus` + `📷 게시완료 N/M` 배지 · 상세 머리·카드 상태 `effectiveAppStatus` · **배정 자리별 상태**(`awardPhotoStatusHTML` — 사진 있는 자리 `📷 게시완료`, 없으면 `app.status`) · 전 자리 사진이면 입고대기 안내 대신 게시중 안내 |
| `admin-docs.html` (작업지시서) | '게시 할 현수막' 칸 앞에 **`📷 게시완료`** 태그(`wo-photo-tag` · 행 `data-wo-photo="1"` · 왼쪽 청록 띠 · title 에도 포함) — `게시종료` 주차 제외 · r185 한 줄 말줄임·title 원문 그대로 |

- `statusBadge('게시완료')` — `BADGE_MAP['게시완료'] = ['b-photo', '📷 게시완료']` (청록 `#ccfbf1` / `#0f766e`) · `STATUS_TXT` · 타임라인 4단계.
- `style.css` r188 절 — `.b-photo` · `.badge.b-photo` · `.tag.photo-done` · `.xl-lg.photo` · `.xl-tbl td.xl-slot.photo` · `.xl-4w-tbl td.st-photo` · `.pd-tag.photo` · `.sm-c.photo` · `.award-status-list` · `.loc-row-photo` · `.wo-photo-tag` · 인쇄(`print-wo`·`print-loc`) 색 유지.

## 3) 검증 훅 (`SEOSAN_VERIFY`)

- `photoSlotDone(week, pid, slot)` → bool = `hasPhotoForSlot`
- `photoSlotProgress(appId, week)` → `{ done, total }`
- `effectiveSlot(appId, pid, slot, week)` → 자리 표시 상태 (`게시완료` · `게시중` · `입고대기` · `게시종료` …)
- `effectiveApp(appId, week)` → 접수 건 표시 상태
- `photoReconcile(week)` → 승격/되돌림 변경 목록
- `photoPick(pid, dong)` → 게첨사진 화면 게시대·동 선택
- `photoBoardProgress(pid, week)` → `{ done, total }`

## 4) 공용 DB · 배포

- 코드 변경만 배포했고 라이브 `lottery_state` 데이터는 변경하지 않았습니다(검증도 읽기 전용 · 비GET 차단).
- 캐시 버스터 `20261228r188` (33개 html · 97곳).
- 문서: 이 파일 · `README.md` r188 절 · `verify_r188.py` · `verify_live_r188.py`.

## 5) 검증 결과

- 로컬: `python3 verify_r188.py` — **49/49 PASS** (`evidence/r188/r188_local_verify.log`)
- 라이브: `python3 verify_live_r188.py` — **23/23 PASS** (`evidence/r188/r188_live_verify.log`)
  — board-schedule 2026-12-21 📷 게시완료 408칸(4주 408칸) · status 2026-12-21 카드 태그 67개·P01 격자 20칸 ·
  admin-loc G-2026-W50-01 24행 전부·G-2026-W50-03 사진 4자리만 · admin-photos P01 A동 5/5 ·
  mypage G-2026-W50-07 10행 중 8개 · admin-docs 2026-12-21 407행(2026-12-14 0행) · 기본 2026-12-28 580줄·2320칸 ·
  콘솔 오류 0 · 공용 DB v316 해시 그대로.
- 증적 스크린샷: `evidence/r188/` (`local_*` · `live_*`).
