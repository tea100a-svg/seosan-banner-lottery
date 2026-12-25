# r171 — 엑셀·접수대장·미니앱 유래 공문(`official:true`) 전 화면 공문 인정·집계 + 게시위치 광고건/설치지역 별도 역순

2026-12-25.
- 이전 조사(`handoffs/📋-홈페이지-엑셀-기준-공문-처리-반영`): 라이브 `lottery_state` 의 2026-12-21 주차 등에는 엑셀 `접수대장` 공문 14건(87면)이 이미 `db.apps[].official === true` 로 정확히 저장되어 있는데도, 홈페이지 코드가 `db.official`(홈페이지 공문 우선접수, 현재 `[]`)만 공문으로 세어 화면에 "공문 0면"·"일반"으로 나오던 결함.
- 김재봉 님 추가 지시(`#56463` "광고건, 설치지역 별도 역순"): `admin-loc.html` 게시위치의 역순을 **광고건 순서**와 **설치지역(코스) 순서** 두 개의 독립 토글로 분리.

## 0) 원칙 — `db.official` 에 복사하지 않는다

`db.official` 에 공문 앱을 복사해 넣으면 `weekAggOf()` 가 앱 배정 + `db.official` pids 를 둘 다 더해 **이중집계**되고, `buildSchedWeekIndex.fastPlan` 이 공문을 먼저 슬롯에 앉혀 일반 앱 자리와 **슬롯 충돌**이 납니다. 그래서 데이터는 그대로 두고 **코드에서 `a.official === true` 를 공문으로 인정**하게 고쳤습니다. 공용 DB `lottery_state` 는 건드리지 않았습니다(읽기 전용 · version 191 유지).

## 1) 공통 판별 (assets/app.js)

```js
var OFFICIAL_APP_VOID = ['반려', '미입고취소', '미입금취소', '강제취소', '본인취소', '접수취소', '부족당첨취소'];
function isOfficialApp(a) { return !!(a && a.official === true); }
function officialAppSeatsOf(a) { return (isOfficialApp(a) && OFFICIAL_APP_VOID.indexOf(a.status) < 0) ? awardedOf(a) : 0; }
function officialAppsOf(week) { ... }   // 그 주차의 official:true 앱 (취소·반려 제외)
```

## 2) 화면별 수정

### ① `weekStatsOf()` — 공문 면수(`official`)·공문 건수(`officialN`)
- `db.official` 활성 건(기존)에 더해 그 주차 `official:true` 앱의 **배정 면수**(`awardedOf(a)`, 일반게시대 P + 공문전용 저단 L 포함)와 **건수**를 합산 — 서로 다른 기록을 합치는 것이라 이중집계 없음(`officialApps` 필드 추가).
- 2026-12-21: 공문 **87면 / 14건** (일반게시대 76면 + 공문전용 저단 11면). `배정 415매` 는 기존 규칙대로 일반게시대(정원 580면) 기준이라 저단 11면은 포함하지 않음 — 두 값의 기준은 그대로.
- 함께 고쳐지는 화면: `status.html` 카드(`신청 426매 · 배정 415매 · 공문 87면`, 예전 "공문 0면") · 주차 상세 KPI `공문 배정 N면` · `admin-draw` `#drawWeekInfo`·`weekResultHTML`·`ledgerSheetHTML`·`drawResultSheetHTML` · `admin-official` `#offInfo`/`#offWeekNow`.

### ② `drawKindOf()` · `kindCnt.official` · `drawMatch()` — 접수대장 구분
- `drawKindOf(a)` — `isOfficialApp(a) → 'official'` 최우선(그다음 정치행정·행사·일반).
- `drawMatch(a)` — 예전에는 `kindD === 'official'` 이면 앱 필터를 건너뛰었는데, 이제 `drawKindOf(a) !== kindD` 로 정상 필터(공문 칩 → `official:true` 앱만).
- `kindCnt.official` = 홈페이지 공문접수(`offHomeN`) + `official:true` 앱. 전체 칩 수는 `drawTotalN = allRows.length + offHomeN`.
- 2026-12-21: 전체 76 · 일반 62 · 행사 0 · **공문 14** · 정치 0. 접수대장 공문 행에 `공문`(초록 `b-green`) 배지.

### ③ `reportRowsOf()` — 시청 신고 표지(`admin-report.html`)
- `official:true` 앱은 일반(`gen`)이 아니라 **공문(`off`)** 으로 집계 — 업체명 + `(공문)` 으로 묶고 인지대 `-`(면제).
- 2026-12-21: 76건 426매 → 공문 14건 87매 / 일반 62건 339매. 인지대 **339매 × 3,000 = 1,017,000원** (예전 426매 × 3,000 = 1,278,000원 → 261,000원 과다), 금액 **4,297,200원** (일반 339×10,700 + 공문 87×7,700).

### ④ `desigData()` — 게시 지정서
- 앱 경로에서 `out.official = isOfficialApp(a)` → 공문 건은 "공문 접수 1매 7,700원 (탈부착·관리비 7,000 + 부가세 700) · **시청 인지대 0원 (공문 면제)** 또는 공문 별도정산"으로 출력(일반 10,700원·인지대 3,000 문구 아님). 일반 건은 종전과 같음.

### ⑤ `sheetFeeOf()` — A4 접수대장 금액
- `officialFeeOf(qty) = FEE.official × qty` (1매 7,700원) · `sheetFeeOf(a)` 는 `official:true` 앱이면 이 단가, 아니면 종전 `feeFor(...)=10,700원/매`.
  예) G-2026-W50-01 24면 184,800원(엑셀 총계와 일치) · G-2026-W50-02 1면 7,700원 · G-2026-W50-13 4면 30,800원.
- 금액 합계 4,297,200원. 접수대장 안내문에 "공문(official) 건은 1매 7,700원(탈부착·관리비 7,000 + 부가세 700 · 시청 인지대 0원 면제)" 추가.

### ⑥ `admin-official.html` — 공문 접수 화면에 읽기 전용 목록
- `db.official` 이 비어도 그 주차 `official:true` 앱을 **"📄 접수대장·엑셀 공문 N건 (M면) — 읽기 전용"** 표(`#offAppBox`, 행 `tr[data-offapp]`)로 보여 줍니다: 접수번호(엑셀 번호)·공문 배지·업체(대행)·문구·면수·게시기간·상태·`게시 지정서` 버튼.
- 기존 공문 우선접수 표(`#offTable`, `db.official`)와 등록·해제·결재 동작은 **분리 그대로** — 목록에서 조회·지정서 출력만 하고 `db.official`·`db.apps` 를 바꾸지 않습니다.
- `#offInfo` 에 `접수대장·엑셀 14건 87면` · `사전 배정 87면` 표시, `#offWeekNow` 는 `공문 14건`(예전 0건).
- 검증 훅: `SEOSAN_VERIFY.offAppList(wk)` · `offWeekShow(s)` · `offPanel().appbox`.

## 3) 게시위치 — 광고건 / 설치지역 별도 역순 (지시 `#56463`)

r170 의 `ui.locRev` 하나가 목록(`locApps()`)과 설치지역 행(`locRowsOf()`)을 동시에 뒤집던 것을 두 개의 독립 토글로 분리했습니다.

- **`ui.locAppRev`** — 왼쪽 **광고건 목록** 순서(`locApps()`). 칩 `광고건 [↕ 정순] [↕ 역순]` (`data-locapprev`). `#locCount` 에 `(광고건 ↕ 역순)` 표시.
- **`ui.locRowRev`** — 오른쪽 상세 표·인쇄(`printLoc`)의 **설치지역(코스) 행** 순서(`locRowsOf()`). 칩 `설치지역 [↕ 정순] [↕ 역순]` (`data-locrowrev`). 상세 머리에 `↕ 설치지역 역순` 표시.
- 두 토글은 서로 독립 — 광고건만 역순(목록만 뒤집힘 · 행 정순) · 설치지역만 역순(행만 뒤집힘 · 목록 정순) · 둘 다 · 둘 다 정순. 인쇄(A4 세로)는 선택한 광고건의 설치코스 표이므로 `설치지역 역순` 이 그대로 적용되고 `광고건 역순` 상태와 무관합니다.
- 옛 `ui.locRev`·`data-locrev` 제거. 검증 훅 `SEOSAN_VERIFY.locAppRev(on)` · `locRowRev(on)` · `locRev(on)`(둘 다 설정).
- `assets/style.css` — `.loc-rev-grp` · `.loc-rev-lbl` (두 그룹 구분선).
- r170 요일별 게시 시작일·진행률·공문 예외 기간은 그대로.

## 4) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261225r170` → **`20261225r171`**.

## 5) 검증

### 로컬 `verify_r171.py` — 56/56 PASS (Chromium · 로컬 서버 · 공용 DB는 읽기 전용 주입 · version 191)
- 정적 11: 캐시 버스터 33개/97곳 r171 · 구버전 0 · `isOfficialApp`/`officialAppsOf`/`officialAppSeatsOf` · `weekStatsOf`(off·offN·officialApps) · `drawKindOf`·`drawMatch`·`kindCnt`/`drawTotalN` · `reportRowsOf` 공문 집계 · `desigData` `out.official` · `officialFeeOf`/`sheetFeeOf` 7,700원 · `offAppListHTML`/`#offAppBox`/`#offInfo`/`#offWeekNow` · 게시위치 `ui.locAppRev`/`ui.locRowRev`·`data-locapprev`/`data-locrowrev`·옛 `ui.locRev` 없음 · `admin-official.html #offAppBox` · `style.css .loc-rev-grp/.loc-rev-lbl` · `WORK_ORDER_SEQ 108`·`EXCEL_SEED_REV 9` 유지 · README/릴리스 문서.
- 동작 45:
  - `weekStatsOf` — 2026-12-21 **76건 · 426매 · 배정 415매 · 공문 87면 · 공문 14건** (독립 계산 일치) · 2026-12-14 124면/29건 · 2026-12-28 40면/6건(미니앱 유래) · 2027-01-04 18면/4건 (지난·다음 주차 결함도 함께 정상).
  - `status.html` 12월 4주차 카드 **"신청 426매 · 배정 415매 · 공문 87면"** ("공문 0면" 아님).
  - `admin-draw` — `#drawWeekInfo` `접수 76건 · 신청 426매 · 배정 415매 · 공문 87면` · 구분 칩 전체 76/일반 62/공문 14 · 접수대장 G-2026-W50-01·02 배지 `공문`(official) · 홈페이지 공문 행 0 · 공문 칩 필터 14건(모두 official) · 일반 칩 62건 · 전체 76건 · `#drawWeekResult` `공문 87면 · 참여 76건 · 배정 415매`.
  - A4 접수대장 — G-2026-W50-01 184,800원 · 02 7,700원 · 13 30,800원 · 금액 합계 **4,297,200원** · 안내문 공문 7,700원 · A4 추첨결과 `공문 87면 · 76건 · 426매`.
  - `admin-report` — 공문 14건 87매 / 일반 62건 339매(공문 행 11개 업체 + `(공문)`) · 인지대 **1,017,000원** · 금액 **4,297,200원** · 표지 `426 매 - 87매(공문) = 339 매` · `76 건 - 14건(공문) = 62 건` · 공문 칸 `-`.
  - 게시지정서 — G-2026-W50-01 `out.official true` · 24매 · `시청 인지대 0원 (공문 면제)` · 일반 건은 `시청 인지대 3,000` 그대로.
  - `admin-official` — 기본 주차 `#offWeekNow 공문 4건`(0건 아님) · `#offInfo` `접수대장·엑셀 4건 18면` · 2026-12-21 `공문 14건 … 접수대장·엑셀 14건 87면 … 사전 배정 87면` · 읽기 전용 목록 `접수대장·엑셀 공문 14건 (87면)` · `tr[data-offapp]` 14 · 지정서 버튼 14 · G-2026-W50-01 포함 · 기존 `#offTable` "등록된 시청 공문 우선배정이 없습니다" 분리 유지 · 지정서 클릭 → 모달 `시청 인지대 0원 (공문 면제)` · 조회 후 `db.official 0건`·apps 1623·official:true 299 무변경.
  - 게시위치 별도 역순 — 두 그룹 칩(광고건·설치지역 각 `[↕ 정순][↕ 역순]`) · **광고건만 역순**: 목록 76건 정확히 역순, 설치지역 행은 정순 그대로, 활성 칩 `↕ 역순@광고건`·`↕ 정순@설치지역` · **설치지역만 역순**: 설치지역 25행 정확히 역순(첫 행 수 `화곡삼거리` · 끝 행 월), 목록 정순 그대로, 머리 `↕ 설치지역 역순` · **둘 다 역순** · 인쇄(A4 세로) 설치지역 역순(첫 행 수요일) · PDF A4 세로 2쪽 · **광고건만 역순·설치지역 정순**이면 인쇄 표는 정순(첫 행 월요일) · 정순 복귀 · 공문 건(24면)도 설치지역 역순 적용 · r170 요일별 날짜 유지.
  - 콘솔 오류 0 · 공용 DB 쓰기 요청 차단 10건(POST·PATCH) · 검증 중 version 191·state 해시 그대로.

### 라이브 `verify_live_r171.py` — 29/29 PASS (GitHub Pages · version 191 · 감사 로그 최신 id 119 그대로)
- 배포 `app.js`·`admin-official.html`·`admin-loc.html`·`style.css` r171 내용 · `?v=20261225r171` 확인.
- 라이브 `admin-draw.html?v=20261225r171` — app.js r171 · 공용 서버 연결(v191) · `weekStats('2026-12-21')` 76건 426매 공문 87면 14건 · `#drawWeekInfo` `접수 76건 · 신청 426매 · 배정 415매 · 공문 87면` · 구분 칩 전체 76/일반 62/공문 14 · G-2026-W50-01 배지 `공문`(official) · 공문 칩 14건 · `#drawWeekResult` `공문 87면` · A4 접수대장 184,800원·합계 4,297,200원·공문 7,700원 안내.
- 라이브 `status.html` 12월 4주차 카드 — `신청 426매 · 배정 415매 · 공문 87면`.
- 라이브 `admin-report.html` — 공문 14건 87매 · 일반 62건 339매 · 인지대 1,017,000원 · 금액 4,297,200원 · 표지 `426매 - 87매(공문) = 339매` · `76건 - 14건(공문) = 62건`.
- 라이브 `admin-official.html` — 기본 주차 읽기 전용 공문 목록 4건·`#offWeekNow 공문 4건` · 2026-12-21 `공문 14건 … 접수대장·엑셀 14건 87면 … 사전 배정 87면` · `tr[data-offapp]` 14 · 지정서 버튼 14 · 기존 `#offTable` 분리 유지 · 지정서 모달 `시청 인지대 0원 (공문 면제)`.
- 라이브 게시지정서 G-2026-W50-01 — `out.official true` · 24매 · `시청 인지대 0원 (공문 면제)`.
- 라이브 `admin-loc.html` — 두 그룹 칩(광고건·설치지역) · **광고건만 역순** 목록 76건 역순·행 정순 그대로 · **설치지역만 역순** 25행 역순(첫 행 수 화곡삼거리·끝 행 월)·목록 정순 그대로·머리 `↕ 설치지역 역순` · 둘 다 역순 · 인쇄 표 역순(첫 행 수요일)·A4 세로 2쪽 PDF · 설치지역 정순 복귀(광고건 역순 유지).
- 콘솔 오류 0 · 비GET 요청 차단 10건(POST·PATCH는 브라우저에서만 응답, 서버로 보내지 않음) · 공용 DB version 191·state 해시·감사 로그 최신 id 119 그대로.
- 증적: `seosan-banner-lottery/evidence/r171/` — `local_*`·`live_*` 스크린샷(`admin-draw`, `status`, `admin-report`, `admin-official`, `admin-loc_apprev`, `admin-loc_rowrev`), `r171_loc_rowrev.pdf`·`live_r171_loc_rowrev.pdf`, `local_print_rowrev_p1.png`·`live_print_rowrev_p1.png`.

### 참고
- 검증 중 공용 DB `lottery_state` 는 **version 191**(2026-12-25 15:40, 협사직원 `BM-261224-247 광고드 입고확인`) 그대로었습니다(읽기 전용).
