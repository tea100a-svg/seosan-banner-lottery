# r176 — 게시위치 설치코스 표 5줄마다 굵은 가로 구분선

2026-12-26. 김재봉 님 지시 — `#56893` "게시위치 5줄마다 줄긋기".

## 1) 5줄마다 굵은 가로 구분선 (`assets/app.js` · `assets/style.css`)

- `renderLocDetail()`(화면 `#locDetail` · 인쇄 `printLoc` 공용)의 설치코스 표 데이터 행(`tbody tr`) 중
  **5번째·10번째·15번째·20번째… 행(`(i + 1) % 5 === 0`)** 에 `loc-row-5` 클래스를 붙입니다.
  - `var row5 = ((i + 1) % 5 === 0);`
  - `'<tr class="d-' + … + (rowOn ? ' addr-open' : '') + (row5 ? ' loc-row-5' : '') + '">'`
  - 5의 배수인 마지막 행(예: 20행·30행)에도 `loc-row-5` 가 붙습니다. 5의 배수가 아닌 마지막 행(예: 21·22행)은 `loc-row-5` 없이 기존 공통 규칙(`tr:last-child td{border-bottom:0}`)대로 아래 테두리가 없습니다.
- `style.css` — 일반 행 `border-bottom:1px solid var(--line)`(`#e2e8f2`)보다 한눈에 굵고 진하게:
  - `.loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}`
  - `@media print` 안 `body.print-loc .loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}`
- 요일별 행 배경(`tr.d-mon` #fbe9dc · `tr.d-tue` #e7f2de · `tr.d-wed` #e1eef9) 위에서도 구분선은 `#475569` · 2.5px 그대로이며(행 배경은 유지),
  인쇄(`@media print` · `body.print-loc`)에서도 같은 두께·색으로 선명하게 유지됩니다. 6칸 모두 같은 `border-bottom` 이라 표 전체 폭으로 이어집니다.
- 설치지역 역순(`ui.locRowRev`)에서도 뒤집힌 표시 순서 기준 5n 번째 행마다 같은 구분선이 그어집니다.
- Chromium 계산값은 화면·인쇄 모두 `2px` (CSS 2.5px 를 1x 기기 픽셀로 내림) · 색 `rgb(71, 85, 105)` = `#475569`, 일반 행은 `1px` · `rgb(226, 232, 242)` = `#e2e8f2`.
  인쇄 PDF 에서는 `#475569` 채움 사각형(약 1.5pt 높이)이 5n 행마다 6칸씩 이어져 그려집니다.

## 2) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261226r175` → **`20261226r176`**.

## 3) 검증

### 로컬 `verify_r176.py` — 28/28 PASS (Chromium · 로컬 서버 · 공용 DB 읽기 전용 주입 · version 213 · 2026-12-28 주차 67건 · 424매)
- 정적 7: 캐시 버스터 33개/97곳 `20261226r176` · 구버전(`20261226r175`/`r174`) 0 · style.css 5줄 구분선 규칙(`2.5px solid #475569 !important` · 인쇄 색 보정 exact · 인쇄 규칙) · r175 `.loc-item.is-prep` 등 유지 · app.js `renderLocDetail()` `(i + 1) % 5 === 0` → `loc-row-5` · r175 기능 유지 · README r176 절 · `docs/releases-r176.md`.
- 동작 21:
  - **대상 광고건** — 현재 2026-12-28 주차에서 행이 가장 많은 **바우광고 30행**(이번 주차에 `박광규` 광고건은 없어 최대 행 광고건으로 대체) · DOM 30행 = 기대 30행.
  - **5n 행 표시** — `loc-row-5` 가 [5, 10, 15, 20, 25, 30] 에만 붙음(5·10·15·20 모두 포함) · 마지막 30행도 5의 배수라 구분선 있음.
  - **화면 스타일** — 5n 행 모든 칸(6칸) `border-bottom` 계산 **2px** · **rgb(71, 85, 105) = #475569** · solid vs 일반 행 **1px** · rgb(226, 232, 242) = #e2e8f2. 5·10·15·20행 모두 6칸 같은 굵기·색(표 전체 폭으로 이어짐).
  - **요일 배경 위** — 5n 행 요일 분포 `월 [5, 10] · 화 [15, 20] · 수 [25, 30]` · 그 행 배경은 요일 색(#fbe9dc / #e7f2de / #e1eef9) 유지 · 테두리는 #475569 그대로.
  - **마지막 행이 5의 배수 아닌 건** — 한도광고 22행: `loc-row-5` [5, 10, 15, 20] · 마지막 22행은 loc-row-5 아님(기존 last-child 0px) · 나머지 일반 1px.
  - **5줄 미만 건** — 디자인신세계 4행: `loc-row-5` 없음 · 마지막 행 제외 일반 1px.
  - **설치지역 역순** — 뒤집힌 표시 순서에서도 [5, 10, 15, 20, 25, 30] 번째 행마다 구분선 · 5·10·15·20행 굵은 #475569 · 순번 1…30 그대로.
  - **인쇄 진입(printLoc)** — `@page{size:A4 portrait;margin:8mm}` · `body.print-loc` · 5n 행 `loc-row-5` [5, 10, 15, 20, 25, 30] 유지.
  - **인쇄 표** — 5n 행 모든 칸 `border-bottom` 계산 2px · rgb(71, 85, 105) #475569 · solid · `print-color-adjust: exact` · 글자 9.5px · 일반 행 1px rgb(226, 232, 242). 요일 배경 위 5n 행도 같은 구분선·배경 유지.
  - **인쇄 PDF(vector)** — A4 2쪽 · #475569 가로 구분선 원시 7줄(15행 아래 선이 페이지 경계에 걸려 1쪽 끝 0.75pt 조각 + 2쪽 맨 위 1.5pt 로 두 번 그려진 것 1줄 보정) → **6줄 = 30행의 5줄마다 6줄** · 줄마다 6칸 이어짐(폭 ~516pt) · 두께 1.5pt(경계 조각 0.75pt) · 1쪽에 3줄.
  - **인쇄 해제 정리** — `body.print-loc` 제거 · `@page` 규칙 비움 · 화면 5n 행 구분선 유지.
  - **모바일 390px** — 대상 30행 · [5, 10, 15, 20, 25, 30] 구분선(계산 2px · #475569) · 일반 1px · `scrollWidth 390` 가로 넘침 0.
  - 콘솔 오류 0(데스크톱·모바일) · 검증 중 공용 DB 쓰기 요청 차단 4건(PATCH·POST) · **version 213 그대로 · state 해시 그대로**.
- 증적: `seosan-banner-lottery/evidence/r176/` — `local_admin-loc_r176_table.png` · `local_admin-loc_r176_full.png` · `local_admin-loc_r176_print_table.png` · `local_admin-loc_r176_print_p1.png` · `local_admin-loc_r176_print.pdf` · `local_admin-loc_r176_mobile.png`.

### 라이브 `verify_live_r176.py` — 17/17 PASS (GitHub Pages · version 215 · 감사 로그 최신 id 142 그대로)
- 배포 `app.js` — `var row5 = ((i + 1) % 5 === 0);` · `(row5 ? ' loc-row-5' : '')` · r175 기능(locApps 공문 뒤쪽 · is-prep · locFloatBar · locDefaultWeek) 유지.
- 배포 `admin-loc.html` · `style.css` — `app.js?v=20261226r176` · `style.css?v=20261226r176` · `.loc-table tr.loc-row-5 td{border-bottom:2.5px solid #475569 !important;…}` · `body.print-loc` 인쇄 규칙 · r175 `.is-prep`·요일 배경 규칙 유지.
- 라이브 2026-12-28 주차 — **바우광고 30행** DOM 30행 · `loc-row-5` [5, 10, 15, 20, 25, 30] · 5n 행 border-bottom 계산 2px rgb(71, 85, 105) vs 일반 1px rgb(226, 232, 242) · 요일 배경 `월 [5,10] · 화 [15,20] · 수 [25,30]` 위에서도 같은 구분선.
  - **한도광고 22행** — `loc-row-5` [5, 10, 15, 20] · 마지막 22행 loc-row-5 아님.
  - **인쇄(printLoc)** — `@page A4 세로` · `body.print-loc` · 5n 행 2px #475569 solid · 인쇄 색 보정 exact · 일반 1px.
  - **인쇄 PDF** — A4 2쪽 · #475569 구분선 7줄(경계 중복 1 보정 후 6줄) · 6칸 이어짐(~516pt) · 1쪽 3줄.
  - **모바일 390px** — 30행 · [5, 10, 15, 20, 25, 30] 구분선(2px · #475569) · 가로 넘침 390.
  - 콘솔 오류 0 · 비GET 요청 차단 4건 · **공용 DB version 215 · state 해시 · 감사 로그 최신 id 142 그대로**.
- 증적: `seosan-banner-lottery/evidence/r176/` — `live_admin-loc_r176_table.png` · `live_admin-loc_r176_full.png` · `live_admin-loc_r176_print_p1.png` · `live_admin-loc_r176_print.pdf` · `live_admin-loc_r176_mobile.png`.
- 참고 — 검증 중 공용 DB `lottery_state` 는 version 215 그대로였고(로컬 시점 213 → 이후 사용자 쪽 변경으로 215), 우리 검증은 비GET 요청을 차단해 쓰기를 하지 않았습니다.

## 4) 변경 파일

- `multipage/assets/app.js` — `renderLocDetail()` `loc-row-5` 클래스
- `multipage/assets/style.css` — `.loc-table tr.loc-row-5 td` · 인쇄 규칙
- `multipage/*.html` (33개) — 캐시 버스터 `20261226r176`
- `multipage/README.md` · `multipage/docs/releases-r176.md` · `multipage/verify_r176.py` · `multipage/verify_live_r176.py` (+ `_deploy/` 동기화)
