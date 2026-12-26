# r174 — 게시위치 플로팅 바 최상단 이동 · 왼쪽 목록 위 중복 정순/역순 버튼 삭제 · 게시기간 굵은 날짜를 게시장소 옆으로 · 게시위치 기본 회차(다음 주 준비)

2026-12-26. 김재봉 님 지시 — `#56691` "플로팅 위치를 홈페이지 최상단으로" · `#56703` "광고 건 위에 정순 역순 버튼 삭제" · `#56715` "날짜 굵은 글씨" · `#56737` "게시위치는 다음주 준비하는 페이지야. 다음주가 기본위치 / 일요일은 이번주가 기본위치" · `#56756` "날짜도 게시대동단 옆으로 옮겨줘".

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

## 3) 설치코스 표 게시기간 날짜 굵은 글씨 · 게시장소 바로 옆으로 (`assets/app.js` · `assets/style.css`) — `#56715` · `#56756`

- 열 순서 — `순번 | 설치요일 | 게시장소 | 게시기간 | 게시주소·위치설명 | 입고확인` (엑셀 원본과 같은 흐름). 헤더 `<th class="loc-date-th" style="width:150px">게시기간</th>` 가 `게시장소` 바로 다음, 그 뒤에 `게시주소 · 위치설명`·`입고확인`. 각 행도 `<td class="loc-place">` → `<td class="mono loc-date"><b>12/28~01/03</b></td>` → `<td class="loc-addr">` → 입고확인 순서.
- `style.css` — `.loc-table td.loc-date b{font-weight:800;letter-spacing:-.01em;color:var(--ink,#0f1b2d)}` (인쇄 CSS 의 `9.5px` 글자에도 굵기 유지). 화면 표(`#locDetail`)와 인쇄(`printLoc()` → `body.print-loc`, 같은 표)에 함께 적용.

## 4) 게시위치 기본 회차 — 다음 주 준비 페이지 (`assets/app.js` · `admin-loc.html`) — `#56737`

- `locDefaultWeek()` = `addDays(weekStartOf(getNowISO()), 7)` — 지금(실제 오늘 또는 시연 기준일 `getNowISO`)이 속한 월~일 주의 월요일 + 7일, 즉 **다음 게첨 주**.
  - **월~토**: 다음 주가 기본. 예) 2026-12-26(토) → **2026-12-28 주차**(12월 5주차, 다음 주 게시).
  - **일요일**: 내일(월) 시작하는 주가 기본. 이 앱의 `CUR.start` 은 오늘이 속한 월~일 주의 월요일이라(2026-12-27 일 → `CUR.start` 2026-12-21) `CUR.start + 7` = **2026-12-28 주차**. 즉 토 12/26·일 12/27 모두 2026-12-28 주차가 기본으로 열립니다.
  - 다른 날: 월 2026-12-28 → 2027-01-04 · 수 2026-12-30 → 2027-01-04 · 토 2027-01-02 → 2027-01-04 · 일 2027-01-03 → 2027-01-04 · 월 2027-01-04 → 2027-01-11.
- `realignCalendar()` — `ui.locWeek = locDefaultWeek()` (기존 `CUR.start`), `locWeekStart()` 폴백도 `locDefaultWeek()`. 시연 기준일을 바꾸면(`setDemoNow`) `if (PAGE === 'admin-loc') renderLoc()` 로 화면도 새 기본 회차로 다시 그립니다.
- `#btnLocWeekNow` — 문구 「이번 회차로」 → **「기본 회차로」**(title `게시위치 기본 회차(다음 주 준비)로`), 누르면 `ui.locWeek = locDefaultWeek()`. `syncWeekSelectEl(selEl, badgeEl, nowBtnEl, curWk, homeWk)` 에 `homeWk` 인자를 더해 게시위치 페이지에서는 기본 회차를 보고 있을 때 버튼을 숨깁니다(다른 회차를 볼 때만 표시).

## 5) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261226r173` → **`20261226r174`**.

## 6) 검증

### 로컬 `verify_r174.py` — 55/55 PASS (Chromium · 로컬 서버 · 공용 DB는 읽기 전용 주입 · version 203)
- 정적 19: 캐시 버스터 33개/97곳 `20261226r174` · 구버전 0 · `.loc-float{position:fixed;left:50%;top:8px;bottom:auto;…;z-index:65}` · admin-loc 에서만 머리말 `relative` · `body[data-page="admin-loc"]{padding-top:var(--loc-float-space,0px)}` · r173 하단 여백(128/110/96/200/212/180/190/152) 제거 · 인쇄 숨김 + `padding-top:0 !important` + 머리말 static · `.loc-table td.loc-date b{font-weight:800}` · `#locRevChips` CSS 제거 · `locFloatSpaceSync()`(h+14 · 0px · resize 80ms) · `app.js` 에 `locRevChips` 문자열 없음 · 플로팅 바 `locFloatRevBtns` 유지 · `<td class="mono loc-date"><b>기간</b></td>` + 헤더·행 열 순서(게시장소 다음 게시기간) · `locDefaultWeek()`(`addDays(weekStartOf(getNowISO()), 7)` · `realignCalendar` · `locWeekStart` 폴백 · `#btnLocWeekNow` · `syncWeekSelectEl homeWk` · `setDemoNow` renderLoc) · `admin-loc.html` 「기본 회차로」 · `WORK_ORDER_SEQ 108` · `EXCEL_SEED_REV 9` · `admin-loc.html` 에만 `#locFloatBar` · 전 페이지 `#locRevChips` 없음 · README/릴리스 문서.
- 동작 36 (데스크톱 1440 · 모바일 390 · 시연 기준일 7종):
  - **기본 회차** — 오늘(2026-12-26 토) `admin-loc` 진입만으로 2026-12-28 주차(12월 5주차 · 다음 주 게시)가 기본으로 열림(CUR 2026-12-21 + 7). `#locInfo` 67건 · 게첨 완료 96/423매 (22.7%). 「기본 회차로」 버튼은 기본 회차일 때 숨김 → ◀ 이전(2026-12-21) → 버튼 표시 → 클릭 → 2026-12-28 복귀·버튼 숨김. 모바일 390px 도 별도 조작 없이 2026-12-28 주차.
  - **요일 시나리오(시연 기준일)** — 토 12/26→12/28 · 일 12/27→12/28 · 월 12/28→01/04 · 수 12/30→01/04 · 토 01/02→01/04 · 일 01/03→01/04 · 월 01/04→01/11. (일요일은 내일 시작하는 주, 월~토는 다음 주.)
  - **스크롤 0px** — `position: fixed` · `top 8px`(0~24) · `z-index 65` · 가운데 정렬 · viewport 안 · 화면 가운데 `elementFromPoint` = 바 자체. 머리말 top 59.0 ≥ 바 bottom 52.9 · 탭 top ≥ 바 bottom → 겹침 없음. `body padding-top 59.0 = 바 높이 44.9 + 14` · `--loc-float-space 59px` · 머리말 top = padding-top. 바 버튼 4개 모두 `elementFromPoint` 로 닿음. 문구 `사전준비 22.7% (96/423매)` · `입고 38.5% (163/423매)` · `⏱️ 종료 예정`.
  - **스크롤 1100px** (1440×600) — 바는 그대로 `top 8px` · `fixed` · 화면 가운데 = 바 자체. 머리말은 스크롤되어 화면 밖(bottom −905.8) → 겹침 없음. 「맨 위로」(`#btnTop`)와도 겹치지 않음. 바 버튼 4개 클릭 가능.
  - **r173 하단 여백 원복** — `main.main padding-bottom 56px` · `.to-top bottom 92px` · `.toast bottom 26px`.
  - **중복 버튼 제거** — `#locRevChips` DOM 없음 · `[data-locapprev]`/`[data-locrowrev]` 는 `#locFloatBar` 안 4개뿐(밖 0개) · `.loc-tools` 글자에 정순/역순 없음.
  - **최상단 바 토글** — `[광고건 ↕ 역순]` → 목록 역순 · `lfb-btn on`·`aria-pressed=true` · `[설치지역 ↕ 역순]` → 상세 표 행 역순(광고건과 독립) · `[광고건 ↕ 정순]` → 목록 원복 · `[설치지역 ↕ 정순]` → 표 원복.
  - **게시기간 굵은 글씨** — `BM-261224-138` 5행 모두 `<b>` · `font-weight 800` · `12/28~01/03`, `12/29~01/04` … · `BM-261224-198` 30행 모두 굵게.
  - **열 순서** — 헤더 `순번 | 설치요일 | 게시장소 | 게시기간 | 게시주소 · 위치설명 | 입고확인` · 모든 행에서 3칸(게시장소 `잠홍삼거리B3`) 바로 다음 4칸이 게시기간(`loc-date` · `12/28~01/03` · 800) · 5칸 주소 · 6칸 입고확인.
  - **인쇄(@media print + body.print-loc)** — 바 `display:none` · `body padding-top 0px` · 머리말 `display:none`·`static` · 인쇄 표 열 순서 같고 주소 칸 `table-cell` · 게시기간 날짜 `12/28~01/03` `font-weight 800` 유지 · 해제 시 바 `fixed top 8px`·여백 복귀.
  - **다른 페이지** — `status.html` 머리말 `sticky` 유지 · `body padding-top 0`.
  - **모바일 390×844** — 바 `top 8px` · 좌우 viewport 안 · `scrollWidth 390`(가로 넘침 0) · 머리말 top 113.0 ≥ 바 bottom 107.1 · `padding-top 113.0 = 99.1 + 14` · 바 높이 12% · 버튼 4개 클릭 가능 · `#locRevChips` 없음 · 스크롤 1100px 뒤에도 `top 8px` · `[광고건 ↕ 역순]`·`[설치지역 ↕ 역순]` 클릭 동작.
  - 콘솔 오류 0 · 공용 DB 쓰기 요청 차단 6건(POST·PATCH) · 검증 중 version 203·state 해시 그대로.
- 증적: `seosan-banner-lottery/evidence/r174/` — `local_admin-loc_r174_top.png` · `local_admin-loc_r174_scrolled.png` · `local_admin-loc_r174_print.png` · `local_admin-loc_r174_mobile.png`.

### 라이브 `verify_live_r174.py` — 28/28 PASS (GitHub Pages · version 206 · 감사 로그 최신 id 135 그대로)
- 배포 `app.js` r174 내용(locFloatSpaceSync · resize 80ms · `locRevChips` 문자열 없음 · `td.loc-date > b` · 열 순서 · `locDefaultWeek()`) · `admin-loc.html` `#locFloatBar`·`#locRevChips` 없음·「기본 회차로」·`app.js?v=20261226r174` · `style.css` `.loc-float top:8px`·print 숨김·날짜 굵은 글씨.
- **라이브 기본 회차** — 오늘(2026-12-26 토) `admin-loc.html` 진입만으로 2026-12-28 주차(12월 5주차) · `#btnLocWeekNow` 「기본 회차로」(◀ 이전 2026-12-21 → 버튼 표시 → 클릭 → 2026-12-28 복귀·숨김).
- 라이브 요일 시나리오(`?demo=1` · `setNow`) — 토 12/26→12/28 · 일 12/27→12/28 · 월 12/28→01/04 · 일 01/03→01/04 · 월 01/04→01/11.
- 라이브 스크롤 0px·1100px — `position: fixed` · `top 8px`(0~24) · `z-index 65` · 화면 가운데가 바 자체 · 머리말 top 59.0 ≥ 바 bottom 52.9 · `padding-top 59.0 = 44.9 + 14` · 스크롤 1100px 뒤에도 `top 8px` · 머리말 화면 밖(bottom −905.8) · 「맨 위로」와도 겹침 없음 · 버튼 4개 클릭 가능.
- 라이브 `#locRevChips` 없음 · 토글은 바 안 4개뿐 · `[광고건 ↕ 역순]`/`[설치지역 ↕ 역순]`/`[정순]` 동작 · r173 하단 여백 원복(main 56px · to-top 92px · toast 26px).
- 라이브 설치코스 표(BM-261224-138) — 열 순서 `순번 | 설치요일 | 게시장소 | 게시기간 | 게시주소 · 위치설명 | 입고확인` · 게시기간 `12/28~01/03` font-weight 800 · 게시장소 바로 다음이 게시기간 · 주소 칸 숨김 상태에서도 열 일치.
- 라이브 인쇄(@media print · body.print-loc) — 바 `display:none` · `padding-top 0px` · 머리말 `static`·숨김 · 게시장소 다음 게시기간 `12/28~01/03` 800 · 주소 칸 `table-cell` · 해제 시 복귀.
- 라이브 모바일 390px — 바 `top 8px` · viewport 안 · `scrollWidth 390` · 머리말 top 113.0 ≥ 바 bottom 107.1 · `padding-top 113.0 = 99.1 + 14` · 스크롤 1100px 뒤에도 `top 8px`.
- 콘솔 오류 0 · 비GET 요청 차단 2건 · 공용 DB version 206·state 해시·감사 로그 최신 id 135 그대로.
- 증적: `seosan-banner-lottery/evidence/r174/` — `live_admin-loc_r174_top.png` · `live_admin-loc_r174_scrolled.png` · `live_admin-loc_r174_mobile.png`.
- 참고 — 작업 중 공용 DB 상태는 version 202 → 206 으로 늘어났습니다(12-28 주차 사전준비 체크 추가분 · 다른 화면/세션의 사용). 검증은 로컬에서 주입한 읽기 전용 상태(version 203 · 사전준비 96/423매 22.7%)와 라이브 실제 상태(version 206 · 111/423매 26.2%) 양쪽에서 기대값을 상태에서 계산해 통과했고, 우리 검증은 비GET 요청을 차단해 쓰기를 하지 않았습니다.
