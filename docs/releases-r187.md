# r187 — 작업지시서 요일별 기본 주차 자동 선택 (일~수 이번 주 · 목~토 다음 주)

2026-12-28. 김재봉 님 지시
- `"작업지시서는 목,금,토 다음주 / 일,월,화,수 이번주 출력"` (계획서 r187 · `20261228r187`)

> ① 작업지시서(`admin-docs.html`)를 처음 열면 **오늘 요일 규칙**으로 게첨 주를 스스로 고릅니다 —
> **일·월·화·수 → 이번 주** (일요일은 내일 시작하는 주의 월요일) · **목·금·토 → 다음 주** 월요일.
> ⓪ (추가 지시 "빈게시대표시 체크 기본값") **「빈 게시대 포함(전체)」** 체크박스(`#woAllChk` · `ui.woAll`)의 **기본값을 체크됨(`true`)** 으로 바꿨습니다.
> 처음 열면 빈 게시대까지 함께 보이고(2026-12-28 기준 580줄 · 2320칸), 체크를 풀면 예전처럼 빈 자리를 뺍니다(453줄 · 1812칸 · "빈 자리 77면 자동 제외").
> ② 날짜 선택기(`#woDatePick`)나 주차 칩(`#woWeekChips`)으로 **직접 고른 주(`ui.woWeek`)가 있으면 그 주를 그대로** 씁니다.
> ③ 주차 칩 4개는 **'이번 주' 기준**(`woWeekRef()` — 월~토 오늘이 속한 주의 월요일 · 일요일은 내일 시작하는 주)으로
> `지난 주 · ` / `이번 주 · ` / `다음 주 · ` / 그다음 주 순서이고, 기본 주가 `active` 칩입니다.
> ④ 공용 DB(`lottery_state`)는 건드리지 않았습니다(v312 그대로 · 읽기 전용 검증).
> ⑤ 캐시 버스터 `20261228r187` (전 페이지 33개 · `?v=` 97곳).

## 1) 규칙 — `woDefaultWeek(baseIso)`

기준일 = 앱의 **오늘 날짜 기준**(`getNowISO()` — 실제 오늘이고, 시연 기준일을 바꾸면 그 날짜를 따른다).

| 오늘 요일 | `getDay()` | 오프셋 | 결과 (게첨 주 시작 월요일) | 안내 문구 |
|---|---|---|---|---|
| 일요일 | 0 | `addDays(d, 1)` | 내일(월) 시작하는 주 — **이번 주** | 12/27(일) → `2026-12-28` |
| 월요일 | 1 | `d` | 오늘이 속한 주 — **이번 주** | 12/28(월) → `2026-12-28` |
| 화요일 | 2 | `addDays(d, -1)` | 이번 주 월요일 | 12/29(화) → `2026-12-28` |
| 수요일 | 3 | `addDays(d, -2)` | 이번 주 월요일 | 12/30(수) → `2026-12-28` |
| 목요일 | 4 | `addDays(d, 4)` | 다음 주 월요일 — **다음 주** | 12/31(목) → `2027-01-04` |
| 금요일 | 5 | `addDays(d, 3)` | 다음 주 월요일 | 2027-01-01(금) → `2027-01-04` |
| 토요일 | 6 | `addDays(d, 2)` | 다음 주 월요일 | 2027-01-02(토) → `2027-01-04` |
| (다음 주 일요일) | 0 | `addDays(d, 1)` | | 2027-01-03(일) → `2027-01-04` |

```js
function woWeekdayOf(iso) {
  var p = String(iso || '').split('-');
  var d = new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
  return isNaN(d.getTime()) ? 1 : d.getDay();
}
var WO_DEFAULT_OFF = [1, 0, -1, -2, 4, 3, 2];   /* 일→토 */
function woDefaultWeek(baseIso) {
  var base = /^\d{4}-\d{2}-\d{2}$/.test(String(baseIso || '')) ? String(baseIso) : getNowISO();
  var off = WO_DEFAULT_OFF[woWeekdayOf(base)];
  if (off === undefined) return weekStartOf(base);
  return addDays(base, off);
}
function woWeekRef() {                            /* 칩의 '이번 주' 기준 월요일 */
  var today = getNowISO();
  return woWeekdayOf(today) === 0 ? addDays(today, 1) : weekStartOf(today);
}
function woWeekVal() { return weekStartOf(ui.woWeek || woDefaultWeek()); }
```

- 예전 `woWeekVal()` 은 `ui.woWeek || ROUND.postStart` 였습니다 — `ROUND.postStart` 는 접수·추첨 대상 회차(오늘 기준 2027-01-11)라
  작업지시서를 열면 늘 몇 주 뒤 주차가 기본으로 떴습니다. 이제 `ui.woWeek`(직접 고른 주)가 없으면 `woDefaultWeek()` 가 기본 주가 됩니다.
- `ui.woWeek` 는 저장되지 않는 화면 상태라 새로고침하면 다시 오늘 요일 규칙으로 열립니다.

## 1-1) 빈 게시대 표시 기본값 (`#woAllChk` · `ui.woAll`)

- 사용자 추가 지시 — `"빈게시대표시 체크 기본값"`.
- `app.js` 화면 상태 초기값을 `woAll: false` → **`woAll: true`** 로 바꿨습니다. 작업지시서의 **`☐ 빈 게시대 포함(전체)`**(`#woAllChk`)이 처음부터 **체크됨**으로 열립니다.
- 토글 동작은 그대로입니다 — 체크를 풀면(`change` 핸들러 → `ui.woAll = false`) 철거·설치가 모두 없는 빈 자리를 빼고(2026-12-28 기준 **453줄 · 1812칸** · 안내 줄 `빈 자리(철거·설치 모두 없음) 77면 자동 제외`), 다시 체크하면 전체(**580줄 · 2320칸**)를 보여 줍니다.
- `SEOSAN_VERIFY.woSetAll(false/true)` 훅도 그대로입니다.

## 2) 주차 칩 (`#woWeekChips`)

```js
var wRef = woWeekRef();   /* 월~토: 오늘이 속한 주의 월요일 · 일요일: 내일 시작하는 주 */
var wOpts = [
  { v: addDays(wRef, -7), t: weekKpiLabel(addDays(wRef, -7)), tag: '지난 주 · ' },
  { v: wRef,              t: weekKpiLabel(wRef),              tag: '이번 주 · ' },
  { v: addDays(wRef, 7),  t: weekKpiLabel(addDays(wRef, 7)),  tag: '다음 주 · ' },
  { v: addDays(wRef, 14), t: weekKpiLabel(addDays(wRef, 14)), tag: '' }
];
```

- **2026-12-28(월) 기준 칩**: `지난 주 · 12월 4주차 12.21 ~ 12.27` · **`이번 주 · 12월 5주차 12.28 ~ 01.03` (active)** · `다음 주 · 1월 1주차 01.04 ~ 01.10` · `1월 2주차 01.11 ~ 01.17`
- **목~토 기준**(예: 12-31 목): `지난 주 12-21` · `이번 주 12-28` · **`다음 주 · 1월 1주차 01.04 ~ 01.10` (active)** · `01-11`
- **일요일 기준**(12-27 일 · 01-03 일): `woWeekRef()` 가 내일 시작하는 주라서 그 주가 `이번 주` active 칩입니다.
- 칩을 누르거나 날짜 선택기에서 고르면 `ui.woWeek` 에 저장되어 그 주를 그대로 봅니다. 빈 값(`woSetWeek('')`)으로 지우면 다시 기본 주로 돌아옵니다.
- 시연 기준일을 바꾸면(`setDemoNow`) `admin-docs` 화면도 다시 그려 기본 주차가 함께 바뀝니다(수동 선택 `ui.woWeek` 가 있으면 유지).

## 3) 검증 훅 (`SEOSAN_VERIFY`)

- `woDefaultWeek(iso)` — 주어진 날짜의 요일 규칙 기본 주(인자 없으면 오늘)
- `woWeekRef()` — 칩 '이번 주' 기준 월요일
- `woChips()` — 칩 4개 `{ v, t, active }`
- `woSetWeek(s)` — 주 수동 설정, 빈 값이면 해제(기본 주 복귀)

## 4) 검증 결과

- 로컬: `python3 seosan-banner-lottery/multipage/verify_r187.py` — **30/30 PASS**
  - 정적: 캐시 버스터 33개 · 97곳 `20261228r187` · 구버전 0 · app.js/html/README/docs 규칙 확인 · r186/r185/r184 코드 회귀 확인
  - 공용 DB: v312 · `2026-W50-56` 만 `returnRequested: true` 그대로
  - 유닛: `woDefaultWeek` 2026-12-01 ~ 2027-03-31 **121일 전수** 파이썬 독립 규칙 대조 불일치 0 · 지정 8일치(12/27 일~01/03 일) 전부 일치
  - 오늘(2026-12-28 월) 선택 없이 기본 로드: `woWeek` **2026-12-28** · `#woDatePick` 2026-12-28 · 제목 `12월 28일 / 12월 29일 / 12월 30일 작업지시서` · 칩 4개(지난 주 12-21 · **이번 주 12-28 active** · 다음 주 01-04 · 01-11)
  - 빈 게시대 기본 체크: `#woAllChk` 체크됨(true) · 2026-12-28 표 **580줄 · 2320칸**(비어있지 않은 칸 1676) · 두 줄 0 · title 불일치 0 · 회수 요청 6행 12칸 보라 · 이어 게시 9행 파랑 · 미입고 1행 빨강
  - 빈 게시대 토글: 체크 해제 클릭 → 453줄 · 1812칸 · `빈 자리(철거·설치 모두 없음) 77면 자동 제외` / 다시 체크 클릭 → 580줄 · 2320칸 / `woSetAll(false)` → 453줄 · `woSetAll(true)` → 580줄
  - 수동 선택: 칩 01-04 클릭 → 2027-01-04(제목 1월 4/5/6일) · `#woDatePick` 2026-12-21 → 2026-12-21 · 다시 렌더해도 유지 · `woSetWeek('')` → 기본 2026-12-28 복귀
  - 시연 기준일 요일 시나리오(새 페이지 로드): 12-27(일)·12-28(월)·12-29(화)·12-30(수) → **2026-12-28**(이번 주 칩 active) / 12-31(목)·2027-01-01(금)·01-02(토) → **2027-01-04**(다음 주 칩 active) / 01-03(일) → **2027-01-04**(이번 주 칩 active) · 콘솔 오류 0
  - 읽기 전용: 검증 중 공용 DB 쓰기 차단 · version 312 · state 해시 그대로
- 라이브(GitHub Pages · 2026-12-28): `python3 seosan-banner-lottery/_deploy/verify_live_r187.py` — **19/19 PASS**
  - 배포 파일: `admin-docs.html` · `assets/app.js` · `style.css` 모두 `?v=20261228r187` · 구버전(`20261228r186`) 없음 · r187 안내 문구 · r187 코드
  - 라이브 `admin-docs.html` 오늘(2026-12-28 월): 선택 없이 **2026-12-28** 주차 · `#woDatePick` 2026-12-28 · 제목 `12월 28일 / 12월 29일 / 12월 30일 작업지시서` · 칩 `지난 주 12-21 · 이번 주 12-28(active) · 다음 주 01-04 · 01-11`
  - 「빈 게시대 포함(전체)」 기본 체크: `#woAllChk` true · **580줄 · 2320칸** · 비어있지 않은 칸 1676 · 두 줄 0 · title 불일치 0 · 회수 요청 6행 12칸 보라 · 이어 게시 9 파랑 · 미입고 빨강
  - 빈 게시대 토글: 체크 해제 클릭 → 453줄 · 1812칸 · `빈 자리 77면 자동 제외` / 다시 체크 → 580줄 · 2320칸
  - 수동 선택: 칩 01-04 → 2027-01-04 · `#woDatePick` 2026-12-21 → 2026-12-21 · `woSetWeek('')` → 2026-12-28 복귀 · 580줄
  - `woDefaultWeek` 유닛 8일치 일치 · 인쇄(A4 가로 1062px `[156, 333, 120, 333, 120]` · 두 줄 0 · 회수 요청 12칸 보라 · 플로팅 숨김) · 콘솔 오류 0
  - 읽기 전용: 검증 중 공용 DB 쓰기 2건 차단 · version 312 · state 해시 그대로
- 증거 스크린샷: `seosan-banner-lottery/evidence/r187/` — `live_admin-docs_r187_default_20261228.png` · `live_admin-docs_r187_default_allchk.png` · `live_admin-docs_r187_allchk_off.png` · `live_admin-docs_r187_print.png` · `local_*` · `r187_local_verify.log` · `r187_live_verify.log`

## 5) 캐시 버스터 · 문서

- 전체 HTML 33개 · `?v=` 97곳 `20261228r186` → **`20261228r187`** (`_deploy/` 동기화).
- `admin-docs.html` 안내 문구에 요일별 기본 주차 · 빈 게시대 포함(전체) 기본 체크 한 줄 추가.
- `README.md` r187 절 · 이 문서 · `verify_r187.py` · `verify_live_r187.py`.
- 공용 DB `lottery_state` 는 건드리지 않았습니다(version 312 그대로).
