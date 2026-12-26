# r177 — 게시위치 종료 예정시간 근무시간 기준 · 현수막 섞는 시간(80장마다 10분) · 5줄 구분선 3px #0f172a 강화

2026-12-26. 김재봉 님 지시 —
- `#56977` "게시 위치 시간계산은 근무시간만 넣은거지?" → "근무시간만 계산하자"
- `#57005` (퍼센트별 휴게 15분 → `#57082` 로 대체) "휴게 시간이 아니라 내가 대략 80장 정도마다 현수막 섞는 타임 약 10분정도 소요"
- `#57031` "다섯장 마다 줄긋기 안 되 있어"

## 1) 근무시간 기준 종료 예정시간 (`assets/app.js` · `locEtaInfo()`)

### 근무시간 달력 — `locAddWorkMs()` · `locWorkMsBetween()`

- 근무시간 창: **평일(월~금) 09:00~12:00(3시간) + 13:00~18:00(5시간) = 하루 8시간**, 점심 **12:00~13:00 제외**.
  - `var LOC_WORK_WINDOWS = [[9 * 60, 12 * 60], [13 * 60, 18 * 60]];`
- **주말(토·일) 예외** — 계산 시점(`now`)이 토·일 **09:00~18:00 사이**면 그날 `18:00`까지는 당일 근무로 인정하고(점심 12~13시 제외),
  그날 18:00을 넘는 잔여 시간은 **다음 평일(월요일 09:00)** 부터 이어 센다.
  - 토요일 16:05 시작이면 오늘 18:00까지 115분을 쓰고 남은 시간은 월요일 09:00부터.
  - 주말 야간(예: 토 20:00) · 주말 09:00 이전(토 08:00)이면 주말 근무가 아니므로 다음 평일 09:00부터.
- 근무시간 밖이면 다음 근무 시작 시각부터 남은 시간을 더한다 — 점심 12:30이면 오늘 13:00, 18:30이면 다음 평일 09:00, 금요일 17:50 뒤는 월요일 09:00.
- `locAddWorkMs(startMs, needMs)` — `startMs`부터 근무시간만 `needMs` 쌓아 도달하는 시각(`at`).
- `locWorkMsBetween(a, b, inclWeekend)` — 두 시각 사이의 **근무시간(ms)만** 합산.
- 날짜 표기 `locClockOf(ms, nowMs)`: 오늘이면 `HH:MM` · 내일이면 `익일 HH:MM` · 그 이후(예: 금요일 저녁/토요일 → 월요일)는 **`M/D(요일) HH:MM`** (예: `12/28(월) 09:07`). `locWeekKor()` — 일월화수목금토.

### 실측 페이스(`secPerRow`)도 근무시간 기준

- `locEtaInfo()`의 경과 `span` = `locWorkMsBetween(ts[0], ts[ts.length - 1], true)` — 단순 ms 차이가 아니라 두 체크 사이의 **근무시간(초)만** 합산.
  - 예: 전날 17:50 체크 ~ 다음 날 09:10 체크 → 밤 시간을 빼고 **근무 경과 20분**.
  - 토·일에 찍힌 타임스탬프도 그날 `09:00~12:00 · 13:00~18:00` 구간은 근무시간으로 포함(`inclWeekend = true`).
- 근무시간 경과가 `LOC_ETA_MIN_SPAN_MS`(1분) 미만이면 기존처럼 기본값(매당 2분 = 120초). 클램프 15초~15분/매 그대로.
- 체크 구간 사이에 이미 지나간 섞는 시간은 근무시간 경과(실제로 흐른 시간)에 그대로 들어가 있으므로 따로 빼지 않는다 — 남은 섞는 시간은 아래 `remMixMin`으로 더한다.

### 현수막 섞는 시간 — `locMixPlan(rows, doneRows)` (매수 기준 80장마다 10분)

- 퍼센트 기반 휴게는 없앴습니다 — 지시 `#57082` "휴게 시간이 아니라 내가 대략 80장 정도마다 현수막 섞는 타임 약 10분정도 소요".
- 마일스톤: **80장마다 10분** — `[80, 160, 240, 320, 400, …]` 중 `k < pg.rows` 인 80의 배수만 (작업 완료 시점 제외).
  - `var LOC_MIX_EVERY = 80;` · `var LOC_MIX_MIN = 10;`
  - 424매 → `[80, 160, 240, 320, 400]` · 320매 → `[80, 160, 240]` · 321매 → `[80, 160, 240, 320]` · 80매 → 없음.
- 아직 지나지 않은 횟수 `remMixCnt` = `doneRows < k` 인 마일스톤 개수 (`doneRows = pg.prep.rows`) · 남은 추가 시간 **`remMixMin = remMixCnt × 10`**.
  - 424매 · 0매 → 5회 = 50분 · **162매 → `[240, 320, 400]` 3회 = 30분** · 405매 → 0분.
- `needMs = workMs(남은 매수 × secPerRow) + mixMs(remMixMin × 60,000)` → `out.at = locAddWorkMs(now, needMs)`.
  - `out` 에 `mixEvery` · `mixMin` · `mixMarks` · `remMixCnt` · `remMixMin` · `workMs` · `mixMs` · `needMs` 를 함께 담는다.
- 100% 완료(`rem <= 0`)면 기존처럼 `⏱️ 완료!` · `100% 완료`, 남은 섞기 0분.
- 실측 페이스는 두 체크 사이에 실제로 흐른 근무시간(그 사이에 이미 있었던 섞는 시간 포함)을 그대로 재고, 남은 작업시간에 아직 안 지난 `remMixCnt × 10분`을 더합니다.

### 표시 문구 (`#locProgEta` · `#locFloatEta`)

- 기준 모드: `예상(매당 2분 · 근무시간)` · 실측 모드: `실측 매당 X분 · 근무시간`
- `locEtaSubTxt()` — 뒤에 ` · 남은 N매`, 남은 섞는 시간이 있으면 ` · 섞기 30분` 을 붙인다(0분이면 생략).
  - 예: `⏱️ 종료 예정 12/29(화) 13:18` / `실측 매당 2.8분 · 근무시간 · 남은 262매 · 섞기 30분`
- `#locProgEta` 한 줄에는 실측 모드일 때 ` · 타임스탬프 N건` 이 그대로 붙는다.
- 플로팅 바 `.loc-float` 최대 폭을 `1120px → 1200px` 로 넓혀 — 종료 예정 문구에 날짜·요일·근무시간·섞기가 붙어도 데스크톱에서 한 줄을 유지한다(모바일은 기존처럼 줄바꿈).

## 2) 5줄마다 굵은 구분선 더 굵고 진하게 (`assets/style.css`)

- r176의 `border-bottom: 2.5px solid #475569` 가 화면에서 흐려 보인다는 지시(`#57031`)로 **`3px solid #0f172a !important`** (거의 검정) 로 강화.
- `border-collapse: collapse` 경계에서 다른 행 테두리에 덮이지 않도록 **다음 행**에도 `border-top: 2px solid #0f172a !important` 를 준다 — 겹치는 경계는 더 굵은 3px #0f172a 가 이긴다.
  - `.loc-table tr.loc-row-5 td{border-bottom:3px solid #0f172a !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}`
  - `.loc-table tr.loc-row-5 + tr td{border-top:2px solid #0f172a !important}`
  - `@media print` 안 `body.print-loc .loc-table tr.loc-row-5 td{…}` · `body.print-loc .loc-table tr.loc-row-5 + tr td{…}` 도 같게.
- 5n 행 판정(`renderLocDetail()` `(i + 1) % 5 === 0` → `loc-row-5`) · 요일 행 배경 · 인쇄 규칙은 r176 그대로.

## 3) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261226r176` → **`20261226r177`**.

## 4) 검증
(작성 중)

## 5) 변경 파일

- `multipage/assets/app.js` — 근무시간 달력(`locAddWorkMs`·`locWorkMsBetween`·`locWeekKor`·`locClockOf`) · 현수막 섞는 시간(`locMixPlan`) · `locEtaInfo()` · `locEtaSubTxt()` · 검증 훅(`locEtaWith`·`locWorkMs`·`locAddWork`·`locMixPlan`·`locClock`·`locEtaText`)
- `multipage/assets/style.css` — `tr.loc-row-5 td` 3px #0f172a · `tr.loc-row-5 + tr td` 2px #0f172a · 인쇄 규칙 · `.loc-float` 최대 폭 1200px
- `multipage/*.html` (33개) — 캐시 버스터 `20261226r177`
- `multipage/README.md` · `multipage/docs/releases-r177.md` · `multipage/verify_r177.py` · `multipage/verify_live_r177.py` (+ `_deploy/` 동기화)
