# r174 — 게시위치 플로팅 바 최상단 이동 · 왼쪽 목록 위 중복 정순/역순 버튼 삭제 · 설치코스 표 게시기간 날짜 굵은 글씨

2026-12-26. 김재봉 님 지시 — `#56691` "플로팅 위치를 홈페이지 최상단으로" · `#56703` "광고 건 위에 정순 역순 버튼 삭제" · `#56715` "날짜 굵은 글씨".

## 1) 게시위치 플로팅 바 `#locFloatBar` — 화면 최상단 고정 (`assets/style.css` · `assets/app.js`)

- `.loc-float` — `position: fixed; left: 50%; top: 8px; bottom: auto; transform: translateX(-50%); z-index: 65;` (r173 의 `bottom: 14px` 하단 중앙 → **화면 최상단**). 크기(`width: min(1120px, calc(100vw - 24px))`)·모양·안쪽 요소(광고건/설치지역 정순·역순, 사전준비·입고 퍼센트, 종료 예정시간)는 r173 그대로.
- **머리말과 겹치지 않게 (admin-loc 에서만)**
  - `body[data-page="admin-loc"] .site-header{position:relative;top:auto}` — 이 페이지에서만 머리말의 `sticky` 를 풀었습니다. 스크롤하면 머리말·탭은 화면 밖으로 올라가고 최상단 플로팅 바만 남습니다(바가 로고·탭을 덮지 않음). 다른 32개 페이지의 머리말은 `sticky` 그대로입니다.
  - `body[data-page="admin-loc"]{padding-top: var(--loc-float-space, 0px)}` — 맨 위(scroll 0)에서도 바가 머리말 로고·탭을 가리지 않도록 본문을 바 높이만큼 내립니다.
  - `app.js` `locFloatSpaceSync()` — `#locFloatBar` 의 실제 높이(`offsetHeight`)를 재어 `--loc-float-space = 바 높이 + 14px`(top 8px + 아래 여백 6px)로 설정합니다. `renderLocFloat()` 끝에서 부르고, 창 크기·줄바꿈이 바뀌면 `resize` 에서 다시 잽니다(80ms 디바운스). 바가 비면(`:empty{display:none}`) `0px`.
  - 실측: 1440px 바 높이 44.9px → padding-top 59px · 768px 77.3px → 91px · 390px 99.1px → 113px · 360px 129.5px → 144px. 어느 폭에서도 머리말 top = padding-top ≥ 바 bottom.
- **r173 하단 플로팅용 여백은 원래대로 되돌림** — `body[data-page="admin-loc"] main.main{padding-bottom:128px}` · `.to-top{bottom:110px}` · `.toast{bottom:96px}` · 모바일/기기뷰의 200/212/180/190/152px 규칙 삭제 → 기본값(`main.main` 56px · `.to-top` 92px · `.toast` 26px)으로 복귀.
- **인쇄** — `@media print` 에서 `#locFloatBar,.loc-float{display:none !important;visibility:hidden !important}` · `body.print-loc #locFloatBar{display:none !important}` 유지. 더해서 `body[data-page="admin-loc"]{padding-top:0 !important}` · `.site-header{position:static !important}` — 종이에 위 여백이 남지 않습니다.
- 760px 이하 반응형은 `padding:7px 10px; font-size:12px` · `.lfb-eta{margin-left:0}` · `.lfb-pct{gap:2px 10px}` 그대로(하단 `bottom:10px` 만 제거).

## 2) 왼쪽 광고건 목록 위 중복 정순/역순 버튼 삭제 (`admin-loc.html` · `assets/app.js` · `assets/style.css`) — `#56703`

- `admin-loc.html` `.loc-tools` 안의 `<div class="chips loc-rev-chips" id="locRevChips">` 삭제.
- `app.js` `renderLoc()` 의 `#locRevChips` 렌더링 블록(`locRevChipsHTML` 포함) 삭제. `style.css` 의 `.loc-rev-chips` · `.loc-rev-grp` · `.loc-rev-lbl` 규칙도 삭제.
- 최상단 플로팅 바 `#locFloatBar` 안의 `광고건 [↕ 정순][↕ 역순]` · `설치지역 [↕ 정순][↕ 역순]`(`data-locapprev` · `data-locrowrev`) 토글은 그대로이며, 이제 이 페이지의 정순/역순 버튼은 이 4개뿐입니다(`ui.locAppRev`·`ui.locRowRev` → `renderLoc()` 이 목록·상세·바를 다시 그림).

## 3) 설치코스 표 게시기간 날짜 굵은 글씨 (`assets/app.js` · `assets/style.css`) — `#56715`

- `renderLocDetail()` 의 게시기간 칸 — `<td class="mono loc-date" title="…"><b>12/28~01/03</b></td>`. 화면 표(`#locDetail`)와 인쇄(`printLoc()` → `body.print-loc`, 같은 표)에 함께 적용됩니다.
- `style.css` — `.loc-table td.loc-date b{font-weight:800;letter-spacing:-.01em;color:var(--ink,#0f1b2d)}` (인쇄 CSS 의 `9.5px` 글자에도 굵기 유지).

## 4) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261226r173` → **`20261226r174`**.

## 5) 검증

### 로컬 `verify_r174.py` — 45/45 PASS (Chromium · 로컬 서버 · 공용 DB는 읽기 전용 주입 · version 202)
- 정적 15: 캐시 버스터 33개/97곳 `20261226r174` · 구버전 0 · `.loc-float{position:fixed;left:50%;top:8px;bottom:auto;…;z-index:65}` · admin-loc 에서만 머리말 `relative` · `body[data-page="admin-loc"]{padding-top:var(--loc-float-space,0px)}` · r173 하단 여백(128/110/96/200/212/180/190/152) 제거 · 인쇄 숨김 + `padding-top:0 !important` + 머리말 static · `.loc-table td.loc-date b{font-weight:800}` · `#locRevChips` CSS 제거 · `locFloatSpaceSync()`(h+14 · 0px · resize 80ms) · `app.js` 에 `locRevChips` 문자열 없음 · 플로팅 바 `locFloatRevBtns` 유지 · `<td class="mono loc-date"><b>기간</b></td>` · `WORK_ORDER_SEQ 108` · `EXCEL_SEED_REV 9` · `admin-loc.html` 에만 `#locFloatBar` · 전 페이지 `#locRevChips` 없음 · README/릴리스 문서.
- 동작 30 (데스크톱 1440 · 모바일 390):
  - **스크롤 0px** — `position: fixed` · `top 8px`(0~24) · `z-index 65` · 가운데 정렬 · viewport 안 · 화면 가운데 `elementFromPoint` = 바 자체. 머리말 top 59.0 ≥ 바 bottom 52.9 · 탭 top ≥ 바 bottom → 겹침 없음. `body padding-top 59.0 = 바 높이 44.9 + 14` · `--loc-float-space 59px` · 머리말 top = padding-top. 바 버튼 4개 모두 `elementFromPoint` 로 닿음. 문구 `사전준비 22.7% (96/423매)` · `입고 38.5% (163/423매)` · `⏱️ 종료 예정`.
  - **스크롤 1100px** (1440×600) — 바는 그대로 `top 8px` · `fixed` · 화면 가운데 = 바 자체. 머리말은 스크롤되어 화면 밖(bottom −905.8) → 겹침 없음. 「맨 위로」(`#btnTop`)와도 겹치지 않음. 바 버튼 4개 클릭 가능.
  - **r173 하단 여백 원복** — `main.main padding-bottom 56px` · `.to-top bottom 92px` · `.toast bottom 26px`.
  - **중복 버튼 제거** — `#locRevChips` DOM 없음 · `[data-locapprev]`/`[data-locrowrev]` 는 `#locFloatBar` 안 4개뿐(밖 0개) · `.loc-tools` 글자에 정순/역순 없음.
  - **최상단 바 토글** — `[광고건 ↕ 역순]` → 목록 역순 · `lfb-btn on`·`aria-pressed=true` · `[설치지역 ↕ 역순]` → 상세 표 행 역순(광고건과 독립) · `[광고건 ↕ 정순]` → 목록 원복 · `[설치지역 ↕ 정순]` → 표 원복.
  - **게시기간 굵은 글씨** — `BM-261224-138` 5행 모두 `<b>` · `font-weight 800` · `12/28~01/03`, `12/29~01/04` … · `BM-261224-198` 30행 모두 굵게.
  - **인쇄(@media print + body.print-loc)** — 바 `display:none` · `body padding-top 0px` · 머리말 `display:none`·`static` · 인쇄 표 게시기간 날짜 `font-weight 800` 유지 · 해제 시 바 `fixed top 8px`·여백 복귀.
  - **다른 페이지** — `status.html` 머리말 `sticky` 유지 · `body padding-top 0`.
  - **모바일 390×844** — 바 `top 8px` · 좌우 viewport 안 · `scrollWidth 390`(가로 넘침 0) · 머리말 top 113.0 ≥ 바 bottom 107.1 · `padding-top 113.0 = 99.1 + 14` · 바 높이 12% · 버튼 4개 클릭 가능 · `#locRevChips` 없음 · 스크롤 1100px 뒤에도 `top 8px` · `[광고건 ↕ 역순]`·`[설치지역 ↕ 역순]` 클릭 동작.
  - 콘솔 오류 0 · 공용 DB 쓰기 요청 차단 4건(POST·PATCH) · 검증 중 version 202·state 해시 그대로.
- 증적: `seosan-banner-lottery/evidence/r174/` — `local_admin-loc_r174_top.png` · `local_admin-loc_r174_scrolled.png` · `local_admin-loc_r174_print.png` · `local_admin-loc_r174_mobile.png`.

### 라이브 `verify_live_r174.py` — (배포 후 기록)
