# r176 — 게시위치 설치코스 표 5줄마다 굵은 가로 구분선

2026-12-26. 김재봉 님 지시 — `#56893` "게시위치 5줄마다 줄긋기".

## 1) 5줄마다 굵은 가로 구분선 (`assets/app.js` · `assets/style.css`)

- `renderLocDetail()`(화면 `#locDetail` · 인쇄 `printLoc` 공용)의 설치코스 표 데이터 행(`tbody tr`) 중
  **5번째·10번째·15번째·20번째… 행(`(i + 1) % 5 === 0`)** 에 `loc-row-5` 클래스를 붙입니다.
  - `var row5 = ((i + 1) % 5 === 0);`
  - `'<tr class="d-' + … + (rowOn ? ' addr-open' : '') + (row5 ? ' loc-row-5' : '') + '">'`
  - 5의 배수인 마지막 행(예: 20행)도 `loc-row-5` 가 붙습니다. 5의 배수가 아닌 마지막 행(예: 21·22행)은 그대로 일반 행입니다.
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

### 로컬 `verify_r176.py` — N/N PASS (Chromium · 로컬 서버 · 공용 DB 읽기 전용 주입 · version 210)
(검증 결과 기록 예정)

### 라이브 `verify_live_r176.py` — M/M PASS
(검증 결과 기록 예정)

## 4) 변경 파일

- `multipage/assets/app.js` — `renderLocDetail()` `loc-row-5` 클래스
- `multipage/assets/style.css` — `.loc-table tr.loc-row-5 td` · 인쇄 규칙
- `multipage/*.html` (33개) — 캐시 버스터 `20261226r176`
- `multipage/README.md` · `multipage/docs/releases-r176.md` · `multipage/verify_r176.py` · `multipage/verify_live_r176.py` (+ `_deploy/` 동기화)
