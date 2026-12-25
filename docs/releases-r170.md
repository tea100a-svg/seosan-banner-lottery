# r170 — 게시위치: 월·화·수 요일별 게시 시작일 · 해당 주 설치 진행률(%) · 역순 출력

2026-12-25. 김재봉 님 지시(`#56403`) — "게시위치에서 월화수 게시 시작일이 다른데도 모두 월요일 날짜로 출럭되고 있슴.. 게시위치보면서 내가 헌수막에 위치, 날짜 기록해야됨 / 해당주 설치분의 몇퍼센트인지 확인이 필요함. / 역순 출력도 필요함".

## 1) 원인

- `locRowsOf(a)` 가 게시 시작일을 `(weekMeta(a.round).start) || a.postStart || boardPostStart(p)` 로 계산했습니다. 앞의 두 값은 그 주의 **월요일**이라, 설치요일이 화·수인 게시대까지 전부 월요일 시작일과 `2026-12-21 ~ 2026-12-27` 로 나왔습니다.
- 게시위치 화면에 해당 주 설치분이 얼마나 됐는지 보여 주는 진행률이 없었고, 목록·코스 표를 정순(월→화→수 · 작업지시서 동선) 밖에 출력할 수 없었습니다.

## 2) 수정 — `seosan-banner-lottery/multipage/assets/app.js`

### ① 요일별 게시 시작일·기간

- `locRowsOf(a)` — 행마다 게시대 설치요일 기준 `boardPostStart(p, wkA)` 로 시작일을 계산합니다: **월 +0일 · 화 +1일 · 수 +2일**, 게시기간은 시작일~시작일+6일(7일).
  - 예) 2026-12-21 주차 → 월요일 게시대 `12/21~12/27` · 화요일 `12/22~12/28` · 수요일 `12/23~12/29`
  - 예) 2026-12-28 주차 → 월 `12/28~01/03` · 화 `12/29~01/04` · 수 `12/30~01/05`
  - 표기 `locPeriodTxt()` = `MM/DD~MM/DD` · 기간 셀 `title` 에 `YYYY-MM-DD ~ YYYY-MM-DD (요일~요일)` 전체 표시.
- **공문 예외 기간** — `locExplicitPeriodOf(a)`: 공문(`official:true`)으로 1주(7일)가 아닌 기간(`days`)이거나 월요일이 아닌 시작일이 명시된 건은 그 기간(`officialStartISOOf ~ officialEndISOOf`)을 모든 행에 그대로 표시합니다. 1주 공문(엑셀 공문 포함)은 일반과 같이 요일별 날짜.
- `locFirstDayOf(rows)` — 목록의 "○요일 시작" 라벨은 역순에서도 그 건의 첫 설치요일(월→화→수) 그대로.

### ② 해당 주 설치 진행률(%)

- `locProgress()` — 그 회차 게시위치 대상(`locBaseApps()`, 반려·낙첨·취소 제외) 전체를 **건수·매수(게시대 행 수)** 와 **요일별(월/화/수)** 로 집계:
  - `prep` — **게첨 사전준비 완료**(`locPrep`) 체크 상태
  - `deliv` — **입고확인**(`delivered`) 상태
- `renderLocProgress()` → `#locProgress` (`admin-loc.html`, 2열 위쪽 전체 폭):
  - 진행률 바 + `완료 / 전체 (XX.X%)` — 예: `0 / 67건 (0.0%) · 0 / 423매 (0.0%)` / `23 / 67건 (34.3%) · 163 / 423매 (38.5%)`
  - 요일별 칩(누르면 그 요일만 보기) — `월요일 0/176매 (0.0%)` …
  - `#locInfo`·`#locCount` 에 `게첨 완료 N/M건 (XX.X%)` 요약.
- `locPrep` 체크·입고확인을 누르면 `renderLoc()` 가 진행률을 바로 다시 계산합니다.
- 검증 훅: `SEOSAN_VERIFY.locProgress()` · `locBaseIds()`.

### ③ 역순 출력

- `ui.locRev` + `#locRevChips` `[↕ 정순] [↕ 역순]` (목록 도구줄).
- `locRowsOf()` — 정순 정렬(설치요일 월→화→수 → `routeIdxOf` 작업지시서 동선(r168) → 장소)을 정확히 뒤집습니다: 수→화→월 + 같은 요일 안 동선 역방향.
- `locApps()` — 왼쪽 목록 순서도 정확히 역순.
- `printLoc()`(인쇄 A4)은 같은 `locRowsOf()` 를 쓰므로 인쇄 표도 역순으로 나오고, 상세 머리에 `↕ 역순 출력` 표시. 인쇄에서 `#locProgress`·왼쪽 목록은 숨김.
- 검증 훅: `SEOSAN_VERIFY.locRev(on)` · `locWeek(wk)`.

### ④ HTML · CSS

| 파일 | 변경 |
|---|---|
| `admin-loc.html` | `#locProgress`(진행률 칸) · `#locRevChips`(정순/역순 칩) 추가 · `?v=20261225r170` |
| `assets/style.css` | `.loc-progress` · `.lp-head` · `.lp-row` · `.lp-bar/.lp-prep/.lp-deliv` · `.lp-num` · `.lp-sub` · `.lp-days` · `.lp-day` · `.loc-rev-chips` · 인쇄에서 `.loc-progress` 숨김 · 게시위치 인쇄 표 장나눔(`page-break-inside:auto` · `thead` 장마다 반복 · `tr` 장 경계에서 안 나뉨 · 머리글 `page-break-after:avoid`) |
| 전 HTML 33개 | 캐시 버스터 `?v=20261225r169` → `?v=20261225r170` (97곳) |

### 그대로 둔 것

`WORK_ORDER_SEQ`(r168, 108개) · `routeIdxOf` 이름 우선 조회 · `EXCEL_SEED_REV 9` · 공문 우선배정·행사 우선·친환경·세부 위치·인접 택1·외곽 후순위 · 추첨(같은 확률 shuffle, r169) · 공용 DB `lottery_state` (읽기 전용 · 변경 없음).

## 3) 검증 결과

### 로컬 `verify_r170.py` — 42/42 PASS (Chromium · 로컬 서버 · 공용 DB는 읽기 전용 주입 · version 191)
- 정적 10: 캐시 버스터 전 페이지 33개 `20261225r170` · `?v=` 97곳 · 구버전(r169) 0 · `locRowsOf` 요일별 `boardPostStart(p, wkA)` · `locPeriodTxt` · `locExplicitPeriodOf` · `locProgress`/`renderLocProgress` · `locRev`(정확한 역순)·`locFirstDayOf` · `admin-loc.html` `#locProgress`·`#locRevChips` · `style.css` 진행률·인쇄 규칙 · `WORK_ORDER_SEQ` 108개(r168)·`EXCEL_SEED_REV 9` 유지 · README/릴리스 문서.
- 동작 32: admin-loc 로드(app.js r170 · 공용 상태 version 191) · 12월 4주차 76건 426매(월 170·화 162·수 94매) · **요일별 게시 시작일 — 월 `12/21~12/27` · 화 `12/22~12/28` · 수 `12/23~12/29`, 모든 행 시작일의 요일=설치요일(월요일 고정 버그 수정)** · 12월 5주차(12/28) 월 `12/28~01/03`·화 `12/29~01/04`·수 `12/30~01/05` · 정순 정렬(요일→`WORK_ORDER_SEQ`) · 12월 5주차 진행률 67건 423매 — 입고 `23/67건 (34.3%)` · `163/423매 (38.5%)` · 요일별 176/156/91매 · 진행률 칸·바 · `locPrep` 2건 체크 → `2/67건 (3.0%)` · 입고확인 클릭 → `24/67건 (35.8%)` → 해제 → `23/67건 (34.3%)` · 요일별 칩 반영 · 역순 목록 67건 정확한 역순 · 상세 코스 정확한 역순(수→화→월) · 화면 표·`↕ 역순 출력`·칩 활성 · 역순에서도 목록 "요일 시작" 라벨 유지 · 역순 인쇄(`@page A4 세로` · 표 역순 · 진행률·목록 숨김 · PDF A4 세로 3쪽 · **첫 장에 머리글+표 시작(빈 첫 장 없음)·다음 장 머리글 반복**) · 인쇄 뒤 정리 · 정순 복귀·정순 인쇄 · 가상 14일 공문 `12/21~01/03` 그대로(예외 flag) · 7일 공문은 요일별 날짜 · 콘솔 오류 0 · 공용 DB 쓰기 요청 차단 11건(POST·PATCH) · 검증 중 version 191·state 해시 그대로.

### 라이브 `verify_live_r170.py` — 18/18 PASS (GitHub Pages · version 191 · 감사 로그 최신 id 119 그대로)
- 배포 `app.js`·`admin-loc.html`·`style.css` r170 내용 확인 — `?v=20261225r170`.
- 라이브 `admin-loc.html?v=20261225r170` — app.js r170 · 공용 서버 연결(v191) · 저장 중 아님.
- 2026-12-21 주차 — 76건 426매 · 입고 76/76건(100%) · `G-2026-W50-01` 월 `12/21~12/27`·화 `12/22~12/28`·수 `12/23~12/29` · 화면 표 24줄 요일별 기간 3종.
- 2026-12-28 주차 — 67건 423매 · 입고 `23/67건 (34.3%)` · `163/423매 (38.5%)` · 게첨 사전준비 0% · 진행률 바 `0%`/`34.3%` · 요일별 매수 176/156/91매.
- 역순 — 목록 67건 정확한 역순 · 상세 코스 정확한 역순(첫 행 수요일 · 마지막 행 월요일) · 인쇄 표 역순 · 진행률·목록 숨김 · PDF A4 세로 3쪽 · 첫 장에 머리글+표 시작·다음 장 머리글 반복 · 인쇄 뒤 정리 · 정순 복귀.
- 콘솔 오류 0 · 공용 DB version 191·감사 로그 최신 id 119·state 해시 그대로(비GET 차단, 읽기 전용).
- 증적: `seosan-banner-lottery/evidence/r170/` — `live_admin-loc_w50.png` · `live_admin-loc_w51.png` · `live_admin-loc_rev.png` · `live_print_rev_p1.png` · `live_r170_loc_rev.pdf` · `local_admin-loc_w50.png` · `local_admin-loc_w51.png` · `local_admin-loc_rev.png` · `local_print_rev_p1.png` · `r170_loc_rev.pdf`.

### 참고
- 검증을 시작한 시점의 공용 DB `lottery_state` 는 **version 191**(2026-12-25 15:40, 협회직원 `BM-261224-247 광고랜드 입고확인`)이었습니다. r170 작업 전부터 그 상태였고, 로컬·라이브 검증 중 version·state 해시·감사 로그가 그대로임을 확인했습니다(읽기 전용, 비GET 차단).
- 같은 `?v=20261225r170` 주소로 인쇄 CSS 를 한 번 더 올렸을 때 GitHub Pages CDN 캐시(`max-age=600`)가 이전 파일을 잠시 내려보내, 캐시가 풀린 뒤 라이브 검증을 다시 돌렸습니다.
