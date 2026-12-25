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
| `assets/style.css` | `.loc-progress` · `.lp-head` · `.lp-row` · `.lp-bar/.lp-prep/.lp-deliv` · `.lp-num` · `.lp-sub` · `.lp-days` · `.lp-day` · `.loc-rev-chips` · 인쇄에서 `.loc-progress` 숨김 |
| 전 HTML 33개 | 캐시 버스터 `?v=20261225r169` → `?v=20261225r170` (97곳) |

### 그대로 둔 것

`WORK_ORDER_SEQ`(r168, 108개) · `routeIdxOf` 이름 우선 조회 · `EXCEL_SEED_REV 9` · 공문 우선배정·행사 우선·친환경·세부 위치·인접 택1·외곽 후순위 · 추첨(같은 확률 shuffle, r169) · 공용 DB `lottery_state` (읽기 전용 · 변경 없음).

## 3) 검증 결과

(아래는 `verify_r170.py` · `verify_live_r170.py` 실행 결과로 채웁니다)
