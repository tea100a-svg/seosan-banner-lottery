# r175 — 게시위치 사전준비 완료 색상 강조 · 광고건 목록 공문 건 뒤쪽 정렬

2026-12-26. 김재봉 님 지시 — `#56783` "사전 준비완료는 광고건에서 색을 넣어주면 보기 편할꺼 같어 / 글고 공문은 현수막입고가 늦어.. 뒤쪽으로 보내줘".

## 1) 사전준비 완료 광고건 색상 강조 (`assets/app.js` · `assets/style.css`)

- `renderLoc()` — 왼쪽 광고건 목록(`#locList`)의 각 항목 `<button type="button" class="loc-item …">` 에 `a.locPrep` 이 참이면 `is-prep` 클래스를 붙입니다.
  - 사전준비 미완료: `class="loc-item"` (선택 중이면 `class="loc-item on"`) — 흰 배경 그대로.
  - 사전준비 완료: `class="loc-item is-prep"` (선택 중이면 `class="loc-item is-prep on"`).
- `style.css` (`.loc-item.on` 바로 뒤 세 줄)
  - `.loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}` — 연초록 배경 `#eaf7ed` + 왼쪽 초록 강조선 `4px solid #2e7d32` + 연초록 테두리.
  - `.loc-item.is-prep:hover{border-color:#66a86b;border-left-color:#2e7d32}` — 마우스를 올려도 왼쪽 초록선은 유지.
  - `.loc-item.is-prep.on{border-color:var(--blue);border-left-color:#2e7d32;background:#e1f2e6;box-shadow:0 0 0 2px rgba(28,111,184,.2)}` — **선택(`.on`) + 사전준비 완료(`.is-prep`)** 항목. 위·오른쪽·아래는 파란 선택 테두리(`#1c6fb8`)와 파란 선택 그림자로 선택 상태를 나타내고, 왼쪽은 초록 강조선 4px, 배경은 초록 계열 `#e1f2e6` 로 남겨 사전준비 완료 표시를 함께 보여 줍니다.
  - 일반 선택 항목(`.loc-item.on`)은 r174 그대로 `border-color:var(--blue); background:#f3f8ff; box-shadow:0 0 0 2px rgba(28,111,184,.12)`.
  - 선언 순서 — `border-color` 를 먼저 쓰고 `border-left`(또는 `border-left-color`)를 뒤에 써서 왼쪽 색이 초록으로 남게 했습니다. `.is-prep.on` 규칙이 `:hover` 보다 뒤에 있습니다.
- 목록 항목의 초록 글씨 `사전준비 완료` 표시(`li-sub`)와 오른쪽 상세의 `게첨 사전준비` 칸은 그대로입니다.

## 2) 공문 건 뒤쪽 정렬 (`assets/app.js` `locApps()`)

- 요일(`ui.locDay`)·검색(`ui.locq`) 필터를 거친 목록을 두 묶음으로 나눕니다 — `isOfficialApp(a)`(`a.official === true`) 이면 `locOffs`, 아니면 `locNormal`.
- `ui.locAppRev`(최상단 플로팅 바 `광고건 [↕ 정순][↕ 역순]`)가 꺼져 있으면 `locNormal.concat(locOffs)` — 일반 광고건이 앞, 공문 건이 맨 뒤.
- `ui.locAppRev` 가 켜져 있으면 `locNormal.reverse()` · `locOffs.reverse()` 를 각각 한 뒤 이어 붙입니다 — 일반끼리 역순, 공문끼리도 역순이되 공문은 계속 맨 뒤.
- `renderLoc()` 의 순번(`1. 업체명`)·건별 누적 매수·누적 퍼센트(`누적 N매 (X%)`, `data-loccum`·`data-loccumpct`)는 `locApps()` 가 돌려준 이 표시 순서 그대로 위에서부터 누적합니다(마지막 건 `누적 423매 (100.0%)` — 그 주 전체 매수 423매). 역순에서도 새 순서를 따라 누적합니다.
- 선택 기본값(`ui.locSel`)은 목록 첫 항목 = 일반 광고건 첫 항목 그대로입니다.

## 3) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261226r174` → **`20261226r175`**.

## 4) 검증

### 로컬 `verify_r175.py` — 38/38 PASS (Chromium · 로컬 서버 · 공용 DB 읽기 전용 주입 · version 206 · 2026-12-28 주차 67건 = 일반 61 + 공문 6 · 사전준비 완료 16건 · 423매)
- 정적 8: 캐시 버스터 33개/97곳 `20261226r175` · 구버전(`20261226r174`/`r173`) 0 · `.loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}` · `:hover` · `.loc-item.is-prep.on{border-color:var(--blue);border-left-color:#2e7d32;background:#e1f2e6;box-shadow:0 0 0 2px rgba(28,111,184,.2)}` (규칙 순서: `.loc-item.on` → `.is-prep` → `:hover` → `.is-prep.on`) · `locApps()` `locNormal`/`locOffs` 분리 → 각각 reverse → concat (옛 `list.slice().reverse()` 없음) · `renderLoc()` `class="loc-item' + (a.locPrep ? ' is-prep' : '') + (a.id === ui.locSel ? ' on' : '')` · r174 기능 유지(locFloatBar 최상단 · locDefaultWeek · 게시기간 날짜 굵은 글씨) · `WORK_ORDER_SEQ 108` · `EXCEL_SEED_REV 9` · README r175 절 · 릴리스 문서.
- 동작 30 (데스크톱 1440 · 모바일 390):
  - **기본 상태** — `admin-loc` 진입만으로 2026-12-28 주차(12월 5주차) · 목록 67건 = 일반 광고건 61건 + 공문 6건 · 사전준비 완료 16건 · 총 423매 (공용 상태에서 독립 계산한 기대값과 일치).
  - **정순 순서** — DOM id 순서 = 일반 61건 + 공문 6건(맨 뒤). 첫 공문은 **62번째**, 그 뒤 전부 공문, 일반 구간에 공문 0건. 순번 `1. … 67.` 이 DOM 순서대로.
  - **`.is-prep` 표시** — DOM 16건 = 상태의 `locPrep === true` 16건과 정확히 일치. 실제 `background-color` **rgb(234, 247, 237) = #eaf7ed** (일반 항목 rgb(255, 255, 255) = #ffffff) · 초록 계열(g > r, g > b) · `border-left` **4px rgb(46, 125, 50) = #2e7d32** (일반 1px). 초록 글씨 `사전준비 완료` 병기 유지.
  - **기본 선택(.on)** — 목록 첫 항목 `BM-261224-162 거산애드`(일반 · 사전준비 완료) = `.is-prep.on` · 배경 rgb(225, 242, 230) = #e1f2e6.
  - **선택+사전준비** — 선택 안 된 사전준비 항목(`BM-261224-122 구진광고`)을 고르면 `.is-prep.on`: 배경 #e1f2e6(초록 계열) · 왼쪽 초록선 4px #2e7d32 유지 · 위/오른쪽/아래 파란 선택 테두리 rgb(29, 95, 214) = `--blue #1d5fd6` · 그림자 `rgba(28,111,184,.2) 0 0 0 2px` → 선택 아님 `.is-prep`(#eaf7ed · 그림자 없음 · 초록 테두리)와 구분. 이전 선택 항목은 `.is-prep`(#eaf7ed · 그림자 없음)으로 원복.
  - **일반 선택(.on)** — 연파랑 배경 rgb(243, 248, 255) = #f3f8ff · 파란 테두리 #1d5fd6 · 그림자 · `border-left` 1px · `is-prep` 아님 — r174 그대로.
  - **누적 매수·퍼센트** — 정순: 위에서부터 단조 증가, 기대 누적과 일치, 마지막 `누적 423매 (100.0%)`. 역순: 새 순서(일반 역순 → 공문 역순) 그대로 누적, 마지막 `누적 423매 (100.0%)`.
  - **역순([광고건 ↕ 역순])** — 일반 61건 역순 · 공문 6건도 역순이되 계속 맨 뒤(첫 공문 62번째). `.is-prep` 16건 그대로 초록 강조. 정순 복귀 시 원래 순서.
  - **요일 필터(월요일)** — 47건 중 공문 4건이 44번째부터 뒤쪽 · 일반 먼저 · 누적 마지막 367매 (100.0%).
  - **검색** — `광고랜드`: 4건(일반 1 + 공문 3) 일반 먼저·공문 뒤쪽(2번째부터), 누적 31매 (100.0%). `유박사`: 5건 공문 0건, 기대 순서 그대로, `is-prep` 4건 초록 강조(선택 `.on` 항목 #e1f2e6). 필터 해제 시 원래 정순 67건 복귀.
  - **모바일 390×844** — 정순/역순 목록 순서 같음 · `.is-prep` 16건 초록 배경(#eaf7ed, 선택 `.on` 은 #e1f2e6) · 왼쪽 초록선 4px · `scrollWidth 390` 가로 넘침 0.
  - 콘솔 오류 0 · 검증 중 공용 DB 쓰기 요청 차단 4건(POST·PATCH) · 검증 중 version 206 · state 해시 그대로.
- 증적: `seosan-banner-lottery/evidence/r175/` — `local_admin-loc_r175_list_fwd.png` · `local_admin-loc_r175_list_rev.png` · `local_admin-loc_r175_list.png` · `local_admin-loc_r175_mobile.png`.

### 라이브 `verify_live_r175.py` — 23/23 PASS (GitHub Pages · version 206 · 감사 로그 최신 id 135 그대로)
- 배포 `app.js` — `locApps()` `locNormal`/`locOffs` 분리 → `ui.locAppRev` 면 각각 reverse → `locNormal.concat(locOffs)` (옛 `list.slice().reverse()` 없음) · `renderLoc()` `class="loc-item' + (a.locPrep ? ' is-prep' : '') + (a.id === ui.locSel ? ' on' : '')` · r174 기능(locFloatSpaceSync · locDefaultWeek) 유지. 배포 `admin-loc.html` — `app.js?v=20261226r175` · `style.css?v=20261226r175` · `#locFloatBar`. 배포 `style.css` — `.loc-item.is-prep{border-color:#9ccf9f;border-left:4px solid #2e7d32;background:#eaf7ed}` · `.loc-item.is-prep:hover` · `.loc-item.is-prep.on{border-color:var(--blue);border-left-color:#2e7d32;background:#e1f2e6;box-shadow:0 0 0 2px rgba(28,111,184,.2)}`.
- 라이브 2026-12-28 주차 — 목록 67건 = 일반 광고건 61건 + 공문 6건 · 사전준비 완료 16건 · 총 423매 (공용 상태 version 206 에서 독립 계산).
  - **정순 순서** — DOM id 순서 = 일반 61건 + 공문 6건(맨 뒤) · 첫 공문 62번째 · 그 앞 공문 0건 · 순번 `1. … 67.` DOM 순서대로.
  - **`.is-prep`** — 16건 = 상태 `locPrep` 16건 · `background-color` rgb(234, 247, 237) = #eaf7ed vs 일반 rgb(255, 255, 255) · 녹색 계열(g > r, g > b) · `border-left` 4px rgb(46, 125, 50) = #2e7d32 (일반 1px).
  - **선택+사전준비(.is-prep.on)** — 초록 배경 rgb(225, 242, 230) = #e1f2e6 · 왼쪽 초록선 4px #2e7d32 유지 · 위/오른쪽/아래 파란 선택 테두리 rgb(29, 95, 214) = `--blue` · 그림자 `rgba(28,111,184,.2) 0 0 0 2px` — 선택 아님 `.is-prep`(#eaf7ed · 그림자 없음)와 구분. 일반 항목 선택(.on)은 rgb(243, 248, 255) = #f3f8ff · 파란 테두리 · `border-left` 1px 그대로.
  - **누적 매수·퍼센트** — 정순: 단조 증가 · 마지막 `누적 423매 (100.0%)`. 역순: 새 순서(일반 역순 → 공문 역순)대로 누적 · 마지막 `누적 423매 (100.0%)`.
  - **역순([광고건 ↕ 역순])** — 일반 61건 역순 · 공문 6건 역순이되 계속 맨 뒤(62번째부터) · `.is-prep` 16건 초록 강조 그대로 · 정순 복귀 시 원래 순서.
  - **모바일 390px** — 정순/역순 순서 같음 · `.is-prep` 16건 초록 배경(#eaf7ed, 선택 `.on` 은 #e1f2e6) · 왼쪽 초록선 4px · `scrollWidth 390` 가로 넘침 0.
  - 콘솔 오류 0 · 비GET 요청 차단 4건 · 공용 DB version 206 · state 해시 · 감사 로그 최신 id 135 그대로.
- 증적: `seosan-banner-lottery/evidence/r175/` — `live_admin-loc_r175_list_fwd.png` · `live_admin-loc_r175_list_rev.png` · `live_admin-loc_r175_list.png` · `live_admin-loc_r175_mobile.png`.
- 참고 — 검증 중 공용 DB `lottery_state` 는 version 206 그대로였고(로컬·라이브 모두 같은 상태: 12-28 주차 67건 · 게첨 완료 111/423매 26.2% · 16/67건), 우리 검증은 비GET 요청을 차단해 쓰기를 하지 않았습니다.

## 5) 변경 파일

- `multipage/assets/app.js` — `locApps()` 정렬 · `renderLoc()` `is-prep` 클래스
- `multipage/assets/style.css` — `.loc-item.is-prep` · `:hover` · `.loc-item.is-prep.on`
- `multipage/*.html` (33개) — 캐시 버스터 `20261226r175`
- `multipage/README.md` · `multipage/docs/releases-r175.md` · `multipage/verify_r175.py` · `multipage/verify_live_r175.py` (+ `_deploy/` 동기화)
