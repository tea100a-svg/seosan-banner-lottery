# r180 — 작업지시서 설치(게시) 요약 · 묶음(박스) 분할표 · 게시위치 부분미입고 행 흐리게

2026-12-26. 김재봉 님 지시 —
- `#57220` (엑셀 `2026-현수막게시현황` `작업지시서` 시트 사진) → `#57238` "철거는 안해도 되고"
- `#57260` "부분미입고는 해당 장수  글씨 흐리게 / 요일색깔 지우고"

> ① 작업지시서(`admin-docs.html`) 상단에 설치(게시)만 요약한 한 줄과, 협회설치 요일별 매수를 5·4·3등분 한 **묶음(박스) 분할표**를 넣었습니다.
> ② 게시위치(`admin-loc.html`) 부분미입고 행은 요일 배경색을 지우고 글씨를 흐리게, 마지막 `⚠️ 미입고(부족)` 버튼만 선명하게 바꿨습니다.

## 1) 작업지시서 설치(게시) 요약 — `#woSum` · `#woSumLine`

- 실제 작업지시서 화면은 **`admin-docs.html`**(📋 작업지시서)·`renderWorkOrder()` 입니다(`admin-course.html` 은 테마 코스·금지 페이지).
- `woInstallSummary(d)` — `woData(week)` 의 `post` 맵(게시대 pid → 배정 건 목록)을 게시대 요일(월·화·수)별로 돌며 **`installModeOf(a)`** 기준으로 집계:
  - `m.k === 'direct'`(직접 설치) → **직접설치**
  - 그 외(`assoc` 협회 설치 · `pending` 입고 전) → **협회설치** (입고 전은 `sm.pending` 으로 따로 세어 안내줄에 표시)
  - 공문(`officialAsApp`)은 `installModeOf` 가 협회 설치로 봅니다.
- `woInstallSumLine(sm)` — 엑셀 시트 문구 그대로:
  **`총 N매 설치 / 협회설치 : A매 ( 월 X매, 화 Y매, 수 Z매 ) / 직접설치 : B매 ( 월 a매, 화 b매, 수 c매 )`**
  (예: `총 424매 설치 / 협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 ) / 직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )`)
- `woInstallSumHTML(d)` — `#woLines` 안, 기존 `철거(회수)`·`설치(게시)` 줄 아래에 요약 카드(`.wo-sum`)를 끼워 넣습니다. 철거(회수)는 새 요약·분할표에서 뺐습니다.
- 입고 전(`pending`)이 있으면 카드 안에 `※ 입고 전 N매는 협회설치로 셌습니다 — 목요일 18:00까지 입고하면 협회 설치.` 한 줄이 붙습니다.
- 요일 필터(월/화/수 칩)는 표만 거르고 요약·분할표는 **주간 합계 그대로**입니다(기존 `설치(게시) : 총 N매` 줄과 같은 기준).

## 2) 묶음(박스) 분할표 — `#woSplitTbl`

- 협회설치 요일별 매수(월·화·수)를 각각 **5등분(1~5단계: 20% · 40% · 60% · 80% · 100%)**, **4등분(1~4단계: 25% · 50% · 75% · 100%)**, **3등분(1~3단계: 33.3% · 66.7% · 100%)** 한 **누적 매수** 표 (12행).
  - `woSplitNum(total, n, k)` = `Math.round(total * k / n * 10) / 10` · `woSplitTxt(v)` = 정수면 정수, 아니면 첫째 자리까지 (`184 → 36.8 / 73.6 / 110.4 / 147.2 / 184` · `155 → 38.8`(4등분 1단계) · `91 → 22.8` · `91 → 30.3 / 60.7 / 91`(3등분))
  - `woSplitTableHTML(byDay)` — `table.wo-split-tbl#woSplitTbl`: 머리글 `박스 나누기 | 단계 | 월 177매 | 화 156매 | 수 91매`, 각 행 `data-wsdiv`(5/4/3) · `data-wsk`(단계) · 칸 `data-wsday`(월/화/수). 마지막 단계 칸은 `.ws-full`(그날 전체 = 100%).
  - 협회설치 매수가 0이면 표 대신 `협회설치 매수가 없어 나눌 분할표가 없습니다.` 문구.
- 요약 카드 **오른쪽에 컴팩트하게** 붙습니다(`.wo-sum` flex). 카드 왼쪽에는 읽는 법 한 줄(`.wo-sum-help`).
- **접기/펴기** — 카드 안 `📦 묶음(박스) 분할표 접기 ▴ / 펴기 ▾` 버튼(`[data-wosplit]` · `aria-expanded` · `aria-controls="woSplit"`). `ui.woSplit`(기본 펼침). 접으면 `#woSplit` 자체가 빠지고 인쇄에도 나오지 않습니다.
- **인쇄(`body.print-wo`)** — 펼쳐진 분할표·요약 카드는 A4 가로 첫 장 머리에 그대로 찍히고, 접기 버튼·설명 문구만 숨깁니다(`break-inside:avoid`).
- `#woInfo`·`#woLines` 기존 문구, `직접설치` 표시(`.wo-inst`), 5·직접설치 범례는 그대로입니다.

## 3) 게시위치 부분미입고 행(`tr.loc-row-missing`) — 흰 바탕 · 앞쪽 글씨 흐리게 · 마지막 칸 선명 (`style.css`)

- r178의 주황 경고 배경 `#fff0e4` · 왼쪽 3px `#d97706` 선 · 요일가 `.loc-miss-mark` 는 그대로 두고, **행 스타일만** 바꿨습니다:
  - `.loc-table tr.loc-row-missing td` (+ `.d-mon`/`.d-tue`/`.d-wed` 조합) → `background:#ffffff !important` — 요일 배경(`#fbe9dc`·`#e7f2de`·`#e1eef9`)과 주황 배경을 지운 **흰 바탕**.
  - 왼쪽 첫 칸 → `border-left:1px dashed #cbd5e1 !important` (요일색 3px 선 대신 연회색 점선).
  - 앞쪽 내용 칸 `td:not(:last-child)` → `color:#94a3b8` · 안쪽 요소(장소 `b` · 요일표 · 순번 ▸ · 기간 · 주소) `opacity:.45` — **해당 장수 글씨 흐리게**.
  - `.loc-day-tag` → 투명 바탕 · 연회색 점선 · 회색 글씨(요일표 색 제거).
  - 마지막 칸 `td:last-child` → `opacity:1` — **`⚠️ 미입고(부족)` 버튼은 선명하게** 유지(직원이 다시 눌러 해제).
  - `td` 자체는 투명도 1을 유지하므로 **r177 5줄 구분선(`tr.loc-row-5 td` 3px `#0f172a`)이 흐려지지 않고 그대로** 보입니다(`tr.d-mon.loc-row-5.loc-row-missing` 공존).
- 인쇄(`body.print-loc`)도 같은 규칙을 다시 선언 — 요일색 없이 흰 바탕 · 글씨 흐리게 · 마지막 칸 선명 · 5줄 구분선 3px 유지 · 일반 행은 요일 배경 그대로.
- r178의 목록 배지(`부분입고 · N매 미입고`)·「⚠️ 미입고」 필터·진행률 차감·입고 화면(`admin-deliver.html`) 표시는 그대로입니다.

## 4) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261226r179` → **`20261226r180`**. `admin-docs.html` 안내 문구에 설치 요약·📦 묶음(박스) 분할표 한 줄 추가.

## 5) 검증

(로컬·라이브 검증 결과 — 아래에 기록)

## 6) 변경 파일

- `multipage/assets/app.js` — `WO_SPLIT_N` · `woSplitNum` · `woSplitTxt` · `woSplitPct` · `woInstallSummary` · `woInstallSumLine` · `woSplitTableHTML` · `woInstallSumHTML` · `renderWorkOrder`(두 갈래 모두에 요약 카드) · 클릭 위임(`[data-wosplit]`, `ui.woSplit`) · 검증 훅(`woSummary` · `woSplit` · `woSplitTxt` · `woSplitToggle`)
- `multipage/assets/style.css` — r180 절(작업지시서 `.wo-sum` · `.wo-sum-line` · `.wo-sum-note` · `.wo-split-btn` · `.wo-split-btn` · `.wo-sheet .wo-split-tbl` · 인쇄 규칙 / 부분미입고 행 r180 규칙 · r178 `#fff0e4` 규칙 제거)
- `multipage/admin-docs.html` — 안내 문구 · 캐시 버스터
- `multipage/*.html` (33개) — 캐시 버스터 `20261226r180`
- `multipage/README.md` · `multipage/docs/releases-r180.md` · `multipage/verify_r180.py` · `multipage/verify_live_r180.py` (+ `_deploy/` 동기화)
