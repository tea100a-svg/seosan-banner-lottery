# r173 — 게시위치 플로팅 바 · 작업 종료 예정시간 · 누적 매수 · 게시장소(게시대+동+단) · 요일 행 색

2026-12-26. 김재봉 님 지시 — `#56589` "게시 위치에서 정순 역순 / 퍼센트 / 플로팅으로 / 그창에선 항상 떠있게 해주고 / 작업 종료 예정시개 추가" · `#56627` "이렇게 붙여주면 고맙겠어" · `#56641` "아니 게첨 지역이 / 게시대동단 이 붙어 있게".

## 1) 게시위치 전용 플로팅 바 `#locFloatBar` — `admin-loc.html` · `assets/app.js` `renderLocFloat()` · `assets/style.css` `.loc-float`

- `admin-loc.html` 에만 `<div class="loc-float" id="locFloatBar" role="region" …></div>` 를 둡니다(다른 32개 페이지에는 없음). `renderLoc()` 이 매번 다시 그리고, 내용이 비면 `:empty{display:none}`.
- `position: fixed; left: 50%; bottom: 14px; transform: translateX(-50%); z-index: 65; width: min(1120px, 100vw - 24px)` — 화면을 위아래로 스크롤해도 항상 떠 있는 하단 중앙 컴팩트 네이비 카드. 760px 이하에서는 줄바꿈 반응형.
- 머리말(`.site-header`, sticky top)과는 위·아래가 반대라 겹치지 않고, 「맨 위로」`#btnTop` 은 `body[data-page="admin-loc"] .to-top{bottom:110px}`(모바일 180px)로 바 위로 올렸습니다. 본문은 `main.main` 아래 여백(128px / 모바일 200px)으로 목록·표 끝이 바에 가리지 않게 했고, 토스트도 바 위(96px / 152px)에 뜹니다.
- `@media print{ #locFloatBar,.loc-float{display:none !important;visibility:hidden !important} }` — 인쇄물에는 나오지 않습니다.
- 들어 있는 세 가지
  1. **정순·역순 토글** — `광고건 [↕ 정순][↕ 역순]` · `설치지역 [↕ 정순][↕ 역순]` (`data-locapprev` · `data-locrowrev`). 기존 `#locRevChips` 와 같은 `ui.locAppRev`·`ui.locRowRev` 를 쓰므로 어느 쪽을 눌러도 `renderLoc()` 이 둘 다 즉시 다시 그립니다(양방향 동기화).
  2. **진행 퍼센트(%)** — r172 기준인 설치현수막 수량(매수) 대비: `사전준비 21.3% (90/423매)` · `입고 38.5% (163/423매)` (`pg.prepRowPct` · `pg.delivRowPct`).
  3. **작업 종료 예정시간** — `⏱️ 종료 예정 HH:MM` + 보조 `실측 매당 1.8분` / `예상(매당 2분)` / `100% 완료`.

## 2) 작업 종료 예정시간 — `assets/app.js` `locEtaInfo()` · `setLocPrep()`

- `setLocPrep(id, on)`: 체크 시 `a.locPrepAt = Date.now()`(숫자 ms), 해제 시 `delete a.locPrepAt`. `save()` 흐름은 그대로.
- 상세의 사전준비 칸은 `locPrepAtTxt()` 로 숫자 타임스탬프를 `YYYY-MM-DD HH:MM` 으로 표시(옛 문자열 값은 그대로 읽음).
- 계산(현재 주차 `locBaseApps()`·`locProgress()` 기준)
  - `rem = pg.rows - pg.prep.rows` ≤ 0 → `⏱️ 완료!` / `100% 완료`.
  - 이번 주 앱 중 `a.locPrep && 숫자 a.locPrepAt` 타임스탬프가 **2건 이상**, 서로 다른 시점(최소 경과 ≥ 1분 = 60,000ms), `doneWithTs > 0` → 실측 `secPerRow = 경과초 / doneWithTs` — **15초 ~ 15분(900초)/매 클램프** → `at = now + rem × secPerRow` → `HH:MM` + `실측 매당 N분`.
  - 그 외(타임스탬프 2건 미만 · 옛 문자열 `locPrepAt` · 없음) → 기본 **1매당 2분(120초)** → `예상(매당 2분)`.
  - `doneWithTs` = 타임스탬프가 있는(숫자 `locPrepAt`) 체크 건들의 매수 합, `spanMs` = 가장 이른 ↔ 가장 늦은 타임스탬프의 차이.
- 갱신: 체크할 때마다 `renderLoc()` 로 즉시, 그 밖에는 30초(`setInterval 30000`)마다 `refreshLocEta()` 가 종료 예정시간 칸(`#locFloatEta`·`#locProgEta`)만 다시 그립니다(목록·상세는 다시 그리지 않음).
- `#locProgress` 안에도 `#locProgEta` 한 줄 — `⏱️ 종료 예정 23:27` `예상(매당 2분) · 남은 333매`.

## 3) 상단 요약 줄(`#locInfo`·`#locCount`) 매수 기준 통일

- `locPrepSummary = pg.prep.rows + '/' + pg.rows + '매 (' + pg.prepRowPct.toFixed(1) + '%) · ' + pg.prep.apps + '/' + pg.apps + '건'`
- `#locInfo` — `2026년 12월 5주차 67건 · 배정 완료 67건 · 미입고 44건 · 게첨 완료 90/423매 (21.3%) · 10/67건`
- `#locCount` — `미입고 현수막 44건 · 목록 67건 · 게첨 완료 90/423매 (21.3%) · 10/67건`
- r170의 건수 기준(`10/67건 (14.9%)`)은 없앴습니다 — `#locProgress`·플로팅 바와 퍼센트가 같습니다.

## 4) 왼쪽 광고건 목록(`#locList`) 건별 누적 매수 · 누적 퍼센트(`#56627`)

- `renderLoc()` — 현재 목록 순서(`locApps()`: 정순·역순·요일 필터 반환이 그대로 반영)대로 위에서부터 `locRowsOf(a).length`(설치현수막 매수)를 누적합니다. 분모는 그 목록의 총 매수(필터 없음 = 그 주 대상 매수 `pg.rows`, 2026-12-28 주차 423매).
- 각 행 — `<b>20매</b> · <b class="li-cum">누적 20매 (4.7%)</b> · 월요일 시작 …` (기존 `접수 수량 · 게시대 N곳` 대신 매수 = 게시대 수이므로 중복 제거). `data-locrows`·`data-loccum`·`data-loccumpct` 속성도 둡니다.
- 마지막 건 `누적 423매 (100.0%)`. 광고건 역순이면 새 순서대로 다시 누적하고, 요일 필터에서는 그 날 목록의 총 매수 기준으로 마지막 건이 100.0% 가 됩니다.

## 5) 오른쪽 설치코스 표(`#locDetail`) · 인쇄 표 — `#56627` · `#56641`

- `게시동`·`게시열` 두 칸을 **`게시장소` 한 칸**으로 합쳤습니다 — `locPlaceTxt(r)`:
  - A/B/C/D동이 있는 게시대: `게시대명 + 동 + 단수` → `잠홍삼거리B3` · `코아루삼거리(후문)B2` · `세무서사거리D1` · `캐슬아파트 입구B3` · `예천사거리B3` (2026-12-28 주차 `BM-261224-138` 유박사 건 — 엑셀 원본 사진과 같은 순서·표기)
  - 동 구분 없는 1동짜리 게시대: `게시대명 + N단` → `국립농산물품질관리원5단`
  - 동 전체: `게시대명 + B동 전체` · 위치 무관: `게시대명`
- 괄호 부연·중복 표기(`세무서사거리 (세무서사거리 석남) D동 · D1 1단`, `의료원사거리 (의료원담장) F동 · F1 1단`)는 `주소·위치설명 펼치기` 칸의 작은 줄(`.loc-addr-dong`, `locDongTxt(r)`)에만 둡니다. 표 열은 순번 · 설치요일 · 게시장소 · (게시주소·위치설명) · 게시기간 · 입고확인 6칸.
- 월·화·수 요일별 은은한 행 배경 — 월 `#fbe9dc` · 화 `#e7f2de` · 수 `#e1eef9` (`tr.d-mon td` / `tr.d-tue td` / `tr.d-wed td`), `-webkit-print-color-adjust:exact; print-color-adjust:exact` 로 인쇄에도 유지. 기존 첫 칸 색 띠는 그대로.

## 6) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261226r172` → **`20261226r173`**.

## 7) 검증

### 로컬 `verify_r173.py` — 57/57 PASS (Chromium · 로컬 서버 · 공용 DB는 읽기 전용 주입 · version 200 기준 · version 201 재실행도 57/57)
- 정적 15: 캐시 버스터 33개/97곳 `20261226r173` · 구버전 0 · 종료 예정 상수(기본 120초 · 클램프 15~900초 · 최소 경과 1분) · 문구(`⏱️ 종료 예정`·`실측 매당 N분`·`예상(매당 2분)`·`⏱️ 완료!`/`100% 완료`) · `setLocPrep`(Date.now/delete) · `renderLocFloat`/`#locFloatBar`/`data-locapprev`/`data-locrowrev` · 30초 타이머·`#locProgEta` · `#locInfo`·`#locCount` 매수 기준(`locPrepSummary`, 건수 퍼센트 없음) · 왼쪽 누적(`li-cum`·`locListRows`·`locCum`) · `locPlaceTxt`/`locDongTxt`·`게시장소`·게시동/게시열 제거 · `admin-loc.html` 에만 `#locFloatBar` · `.loc-float{position:fixed}`·print 숨김·`.li-cum`·`.loc-place`·`lp-eta` · 요일 행 배경(`#fbe9dc`/`#e7f2de`/`#e1eef9`)·`print-color-adjust:exact` · `WORK_ORDER_SEQ 108`·`EXCEL_SEED_REV 9` 유지 · README/릴리스 문서.
- 동작 42:
  - **플로팅 바** — `position: fixed` · `z-index 65` · viewport 하단 안(1000px 화면에서 bottom 986) · 스크롤 1100 뒤에도 같은 자리·viewport 안 · 화면 가운데가 바 자체 · 머리말(`.site-header`)·「맨 위로」(`#btnTop`)와 안 겹침.
  - **문구·퍼센트(매수)** — `광고건 [↕ 정순][↕ 역순]` · `설치지역 [↕ 정순][↕ 역순]` · `사전준비 21.3% (90/423매)` · `입고 38.5% (163/423매)`.
  - **종료 예정시간(기본)** — 2026-12-28 주차 rem 333매 · 120초/매 · `at = now + 333×120초` · 독립 계산 KST `HH:MM` 일치 · `예상(매당 2분) · 남은 333매` · `#locProgEta` 한 줄도 같은 시각. 옛 문자열 `locPrepAt` 10건은 타임스탬프로 세지 않음(`tsCount 0`).
  - **상단 요약** — `#locInfo`·`#locCount` 모두 `게첨 완료 90/423매 (21.3%) · 10/67건` (건수 14.9% 없음).
  - **왼쪽 목록 누적** — 67건 · 건별 매수 합 423매 · 순서대로 누적(1번 20매 누적 20매 4.7% · 2번 14매 누적 34매 8.0% …) · 마지막 건 `누적 423매 (100.0%)` · 요일 필터(월) 시 47건 총 367매 기준으로 다시 누적, 마지막 건 `누적 367매 (100.0%)` (#locProgress 는 423매 그대로).
  - **정순·역순 양방향** — 플로팅 바 `[광고건 ↕ 역순]` → 목록 역순·`#locRevChips`·플로팅 바 활성·역순 누적(마지막 100.0%) · 플로팅 바 `[설치지역 ↕ 역순]` → 상세 표 행 역순·독립 · `#locRevChips [광고건 ↕ 정순]` → 플로팅 바 정순 활성·목록 원복 · `[설치지역 ↕ 정순]` → 표 원복.
  - **오른쪽 표** — `BM-261224-138`: 게시장소 `잠홍삼거리B3` · `코아루삼거리(후문)B2` · `세무서사거리D1` · `캐슬아파트 입구B3` · `예천사거리B3` (6칸 · 게시동/게시열 없음) · 행 클래스 `d-mon`×2 `d-tue`×3 · 배경 `rgb(251,233,220)` / `rgb(231,242,222)` · `print-color-adjust: exact` · 괄호 부연 `세무서사거리 (세무서사거리 석남) D동 · D1 1단` 은 `.loc-addr-dong` 에만 · 수요일 행 `d-wed` `rgb(225,238,249)` · 1동짜리 `국립농산물품질관리원5단`.
  - **사전준비 체크(클릭)** — `BM-261224-198`(30매) → `locPrepAt` 숫자 ms(클릭 시각 ±5초) · 플로팅 바 `사전준비 28.4% (120/423매)` · `#locInfo` `게첨 완료 120/423매 (28.4%) · 11/67건` · 타임스탬프 1건이라 기본 모드·rem 303 재계산 · 상세 칸 `사무국 확인 YYYY-MM-DD HH:MM` · 해제 → `locPrepAt` 키 삭제·21.3% 원복.
  - **실측 페이스** — 5분 간격 타임스탬프 2건(1매×2) → 150초/매 · `실측 매당 2.5분` · `at = now + 331×150초` · 클램프 낮음(90초÷32매 → 15초/매 · `실측 매당 0.3분`) · 클램프 높음(3600초÷2매 → 900초/매 · `실측 매당 15분`) · 원복.
  - **100% 완료** — `⏱️ 완료!` · `100% 완료` · `사전준비 100.0% (423/423매)` · `#locProgEta` 도 `⏱️ 완료!` · 원복.
  - **인쇄** — `@media print`·`body.print-loc` 에서 `#locFloatBar` `display:none` · 해제 시 다시 `fixed`.
  - 갱신 함수 `refreshLocEta` 호출 시 종료 예정 칸을 지금 기준으로 다시 그림.
  - 콘솔 오류 0 · 공용 DB 쓰기 요청 차단 7건(POST·PATCH) · 검증 중 version 200·state 해시 그대로.
- 증적: `seosan-banner-lottery/evidence/r173/` — `local_admin-loc_r173_w51_table.png` · `local_admin-loc_r173_prep.png`.
- 위 수치는 version 200(사전준비 10건 90매) 기준. 이후 유박사 `BM-261224-138` 사전준비가 추가된 version 201(11건 95매 · 22.5% · rem 328매) 기준으로 다시 돌려도 57/57 PASS — 기대값을 상태에서 계산하므로 상태가 바뀌어도 그대로 통과합니다.

### 라이브 `verify_live_r173.py` — 23/23 PASS (GitHub Pages · version 201 · 감사 로그 최신 id 130 그대로)
- 배포 `app.js` r173 내용(locEtaInfo·renderLocFloat·setLocPrep Date.now/delete·li-cum·locPlaceTxt) · `admin-loc.html` `#locFloatBar`·`app.js?v=20261226r173` · `style.css` `.loc-float{position:fixed}`·print 숨김·요일 행 배경.
- 라이브 `admin-loc.html?v=20261226r173` — app.js r173 · 공용 서버 연결(v201) · 저장 중 아님.
- 라이브 플로팅 바 — `position: fixed` · `z-index 65` · viewport 하단 안 · 스크롤 1117 뒤에도 같은 자리 · 화면 가운데가 바 자체.
- 라이브 2026-12-28 주차(version 201: 유박사 `BM-261224-138` 사전준비 추가 → 11건 95매) — `사전준비 22.5% (95/423매)` · `입고 38.5% (163/423매)` · `⏱️ 종료 예정 23:23` + `예상(매당 2분) · 남은 328매` (rem 328매 × 120초, 독립 계산 KST HH:MM 일치) · `#locProgEta` 한 줄.
- 라이브 `#locInfo`·`#locCount` — `게첨 완료 95/423매 (22.5%) · 11/67건`.
- 라이브 왼쪽 목록 누적 — 67건 · 423매 · 마지막 건 `누적 423매 (100.0%)` · 플로팅 바 `[광고건 ↕ 역순]` → 목록 역순·`#locRevChips`·플로팅 바 활성·역순 누적 100.0% · `[설치지역 ↕ 역순]` → 상세 표 행 역순 · `#locRevChips` 정순 → 플로팅 바 정순 활성·원복.
- 라이브 표(BM-261224-138) — `잠홍삼거리B3` · `코아루삼거리(후문)B2` · `세무서사거리D1` · `캐슬아파트 입구B3` · `예천사거리B3` · `d-mon` `rgb(251, 233, 220)` 2행 · `d-tue` `rgb(231, 242, 222)` 3행 · 괄호 부연은 주소 칸에만 · BM-261224-132 `국립농산물품질관리원5단` · `음암교차로5단`.
- 라이브 인쇄(@media print) — 플로팅 바 `display:none` · 요일 행 배경 유지 · 모바일 390px — 플로팅 바 viewport 안·가로 넘침 없음.
- 콘솔 오류 0 · 비GET 요청 차단 2건 · 공용 DB version 201·state 해시·감사 로그 최신 id 130 그대로.
- 증적: `seosan-banner-lottery/evidence/r173/` — `live_admin-loc_r173_w51.png` · `live_admin-loc_r173_table.png` · `live_admin-loc_r173_mobile.png`.

### 참고 — 검증 중 공용 DB 상태 변화(외부 편집)
- 첫 라이브 검증 시작 시점 공용 DB `lottery_state` 는 **version 200**(2026-12-26 11:25 KST).
- 첫 라이브 검증 말미(12:26:40 KST)에 **유박사 `BM-261224-138` 게첨 사전준비 완료 체크**가 감사 로그 id 130 · version 201 로 저장되었습니다. 그 `locPrepAt` 값이 옛 형식 문자열 `"2026-12-26 12:26"` 인 것은 **r172 이전 화면(캐시된 옛 app.js)에서 누른 체크**라는 뜻입니다 — r173 화면은 숫자 ms(`Date.now()`)를 남깁니다.
- 우리 검증 브라우저는 모든 비GET 요청을 차단(2건)하고 state 해시가 그대로였으므로 이 편집은 검증이 한 것이 아닙니다(다른 화면/세션의 사용). 그래서 version 201 기준으로 라이브 검증을 다시 돌려 **23/23 PASS** 를 확인했습니다. 검증 중 공용 DB 는 읽기 전용으로만 확인했고 수정하지 않았습니다.
- 라이브 기존 사전준비 11건은 모두 옛 문자열 `locPrepAt` 이라 타임스탬프 2건 조건에 들지 않습니다 → 2026-12-28 주차는 지금 기본 매당 2분(`예상(매당 2분)`)으로 표시됩니다. r173 화면에서 사전준비를 체크한 건부터 숫자 ms 타임스탬프가 쌓여 2건(1분 이상 경과)이 되면 실측 페이스(`실측 매당 N분`)로 바뀝니다.
- 배포 직후 GitHub Pages CDN 이 잠시 r172 `app.js` 를 내려보내는 시간이 있어, r173 내용이 내려올 때까지 폴링한 뒤 라이브 검증을 돌렸습니다.
