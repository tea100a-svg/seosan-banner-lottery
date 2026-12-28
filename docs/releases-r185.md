# r185 — 작업지시서 업체명·광고내용 한 줄 잘림(…) 처리

2026-12-28. 김재봉 님 지시
- `"작업지시서 업체명·광고내용 긴 경우 두 줄로 줄바꿈되지 않고 한 줄 잘림 처리"` (계획서 r185 · `2026-12-28r185`)

> ① 작업지시서(`admin-docs.html`) 표의 **업체명·광고내용 칸**(회수 할 현수막 · 게시 할 현수막 모두 — 긴 광고내용·업체명이 들어가는 네 칸 전부)을
> **한 줄 말줄임(`white-space: nowrap; overflow: hidden; text-overflow: ellipsis`)** 으로 바꿨습니다.
> 표는 `table-layout: fixed` + `<colgroup>` 폭(**게시대·단 156px · 업체 120px · 광고내용 나머지 균등**)으로 고정해
> 셀이 실제로 칸 폭만큼 잘리고 줄 끝에 `…` 가 붙습니다. 두 줄로 넘어가 행 높이가 커지던 25줄(2026-12-28 기준 · 행 높이 40~41px ·
> 원인은 회수 업체 칸의 `오스카55플란트치과의원` 12자 25칸)이 모두 한 줄(24~25px)로 정리됐습니다.
> ② 배지(`🔁 이어 게시` · `직접설치` · `입고시 협회` · `⚠️ 미입고`)는 셀 맨 앞에 그대로 남고 글자만 뒤에서 잘립니다.
> ③ 모든 업체명·광고내용 칸에 `title`(전체 원문)을 넣어 마우스 호버 시 원문을 볼 수 있습니다(빈 칸은 title 없음).
> ④ **화면과 인쇄(`@media print` · `body.print-wo`) 모두** 같은 한 줄 말줄임이 적용됩니다.
> ⑤ 캐시 버스터 `20261228r185`. 공용 DB `lottery_state` 는 읽기 전용(무변경).

## 1) 바뀐 표 구조 (`multipage/assets/app.js` · `renderWorkOrder()`)

### 칸 폭 — `table-layout: fixed` + `<colgroup>`

| 순서 | 칸 | 폭 | 내용 |
|---|---|---|---|
| 1 | `<col class="wo-c-slot">` | 156px | 게시대 · 단 (가장 긴 `서령건축사사무소삼거리1` 138px + 좌우 여백 14px = 152px 가 그대로 들어가게 4px 여유) |
| 2 | `<col class="wo-c-ad">` | 나머지 균등 | 회수 할 현수막 — 광고내용 |
| 3 | `<col class="wo-c-firm">` | 120px | 회수 할 현수막 — 업체 |
| 4 | `<col class="wo-c-ad">` | 나머지 균등 | 게시 할 현수막 — 광고내용 |
| 5 | `<col class="wo-c-firm">` | 120px | 게시 할 현수막 — 업체 |

- 1440px 화면(표 폭 1150px): `[156, 377, 120, 377, 120]` — 이전에는 자동 레이아웃이라 `[152, 404, 120, 354, 120]` 이었다.
- A4 가로 인쇄(297mm − 좌우 8mm = 281mm ≈ 1062px): `[156, 333, 120, 333, 120]`.
- 헤더 `게시대 · 단` th 폭도 132px → **156px** 로 맞췄고, `업체` th 두 곳은 120px 그대로입니다.
- 묶음 경계 행 `<td colspan="5">` 는 고정 레이아웃에서도 표 폭 전체(1150px)를 그대로 차지합니다.

### 셀 (`td.wo-cell`) — 한 줄 말줄임 + `title`

- 회수 광고내용 : `<td class="wo-cell" title="<광고내용 원문>">` / 이어 게시면 `class="wo-cell wo-cont-cell" title="🔁 이어 게시 <광고내용 원문>"`
- 회수 업체 : `<td class="wo-cell" title="<업체명>">` / 이어 게시면 `wo-cont-cell`
- 게시 광고내용 : `<td class="wo-cell" title="[직접설치 | 입고시 협회] [⚠️ 미입고 ]<광고내용 원문>">`
- 게시 업체 : `<td class="wo-cell" title="<업체명>">`
- 빈 칸(`blank`)에는 `title` 을 넣지 않습니다.
- `title` 값은 모두 기존 `esc()` 로 이스케이프합니다(`"` `'` `<` `>` `&`).

## 2) CSS (`multipage/assets/style.css` 맨 아래 r185 절)

```css
#woTable table.wo-main-tbl{table-layout:fixed;width:100%}
#woTable col.wo-c-slot{width:156px}
#woTable col.wo-c-firm{width:120px}
#woTable table.wo-main-tbl td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}
@media print{
  body.print-wo #woTable table.wo-main-tbl{table-layout:fixed;width:100%}
  body.print-wo #woTable col.wo-c-slot{width:156px}
  body.print-wo #woTable col.wo-c-firm{width:120px}
  body.print-wo #woTable table.wo-main-tbl td.wo-cell{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:0}
}
```

- `max-width:0` 은 고정 레이아웃 표에서 칸 폭을 넘는 내용을 접어 주는 값이고, 실제 칸 폭은 `<colgroup>` 이 정합니다.
- `.wo-cont-badge` · `.wo-inst` · `.wo-miss-tag` 는 `display:inline-block; white-space:nowrap` 그대로라 배지는 셀 맨 앞에서 줄지 않고, 뒤의 광고내용만 `…` 로 잘립니다.
- r184 의 플로팅(`.wo-float` 등) · 파란 글씨 `#1d4ed8` · 빨간 글씨 `#dc2626` · 묶음 경계선 규칙은 그대로입니다.

## 3) 결과 (2026-12-28 라이브 데이터 · 453줄 · 셀 1812칸)

| 항목 | r184 (이전) | r185 (이후) |
|---|---|---|
| 두 줄로 넘어간 행 | 25줄(행 높이 40~41px) — 회수 업체 칸 `오스카55플란트치과의원`(12자) 25칸 | **0줄** (모든 453줄 24~25px) |
| 긴 업체명 `오스카55플란트치과의원` (12자) | 두 줄로 줄바꿈(40~41px) | 한 줄 `…` 말줄임(25칸 · scrollWidth 141 > clientWidth 120) · title 전체 원문 |
| 긴 광고내용(예: `2027년1분기수석동주민자치센터프로그램수강생모집` 26자) | 한 줄(폭 354px에 들어감) | 한 줄 그대로 표시(폭 377px) · 더 길면 `…` 말줄임(합성 검증 · 60자) |
| `🔁 이어 게시` 9행 | 배지 + 한 줄 | 배지 셀 안 유지 · 한 줄 · title `🔁 이어 게시 <원문>` |
| `⚠️ 미입고` 1행 | 배지 + 빨간 글씨 | 배지 셀 안 유지 · 한 줄 · title `⚠️ 미입고 <원문>` |
| 게시대·단 칸 | 자동 폭 152px | 156px 고정 · 453줄 글자 잘림 0칸 |
| 인쇄 | 자동(고정 레이아웃) · 긴 글 두 줄 가능 | 고정 `[156, 333, 120, 333, 120]` · 두 줄 0칸 · 말줄임 유지 |

- 합성(메모리 복사본만 — 공용 DB 무변경): 60자 긴 광고내용(회수 · 게시 · 이어 게시)과 20자 긴 업체명을 넣어도
  화면(377px) · 인쇄 A4 가로(333px)에서 모두 한 줄 · `scrollWidth > clientWidth` · `title` 전체 원문 ·
  `직접설치`(폭 49px) · `🔁 이어 게시` 배지가 셀 안에 그대로 남았습니다.

## 4) 캐시 버스터 · 문서

- 전체 HTML 33개 · `?v=` 97곳 `20261227r184` → **`20261228r185`** (`_deploy/` 동기화).
- `README.md` r185 절 · 이 문서 · `verify_r185.py` · `verify_live_r185.py`.

## 검증

- **로컬 `verify_r185.py` — 41/41 PASS** (Chromium · 로컬 서버 · 공용 DB 읽기 전용 주입 · 비GET 전부 차단)
  - 정적: 캐시 버스터 33개/97곳 · `table.wo-main-tbl`/colgroup 5칸 · 셀 4곳 `title` · CSS r185(화면·인쇄) · r184 규칙 유지 ·
    `WORK_ORDER_SEQ` 109 · `WO_DONG_ORDER` 6개 · `README`/`releases-r185.md`
  - 동작(2026-12-28): 표 `table-layout: fixed` · 칸 폭 `[156, 377, 120, 377, 120]` · `td.wo-cell` 1812칸 전부
    computed `white-space:nowrap` · `overflow:hidden` · `text-overflow:ellipsis` · `max-width:0px`
  - 두 줄 행 0줄 · 행 높이 `{24: 450, 25: 3}` · 게시대·단 글자 잘림 0칸 · 빈 칸 title 0 · 비어 있지 않은 1676칸 title 전체 원문 일치
  - `오스카55플란트치과의원` 25칸 전부 `scrollWidth>clientWidth` 한 줄 말줄임 · `🔁 이어 게시` 9행 배지 셀 안 · `⚠️ 미입고` 1행 배지 셀 안
  - r184 회귀: 운산나들목 A→B(7줄 A1~A4→B1~B3) · 테크노밸리 C→A→B · 오사 A→B→C · 캐슬 A→B · 세무서 C→D→B→A · 양대 C→A→B ·
    철거 417(168·156·93) · 이어 게시 9 · 설치 424(177·156·91) · 표 453줄 · 전체 보기 580줄/82곳 ·
    플로팅 기본 접힘(최상단 우측 top 8 right 12 · 토글 115×30) → 펼침(폭 560 · 우측 기준 좌측 확장 · 칩 5개) →
    6등분 18경계 → ▶ 접기(18경계 유지) → 스크롤 보정(166px) → 새로고침 유지 → 인쇄 숨김
  - 인쇄: 플로팅 `display:none` · body padding-top 0 · `.main` 26px · 머리말 static · 📦 경계 18행(#fff7e6 · 점선 #b45309) ·
    파란 글씨 `rgb(29,78,216)` · 빨간 글씨 `rgb(220,38,38)` · `table-layout: fixed` · `td.wo-cell` nowrap/ellipsis/hidden · 두 줄 0칸 ·
    긴 업체명 25칸 말줄임 유지
  - 합성(메모리 복사본만): 60자 광고내용 3칸(회수 · 게시 · 이어 게시) + 20자 업체명 2칸 한 줄 말줄임 · 배지 안 밀림 · title 원문 ·
    인쇄 A4 가로 1062px `[156, 333, 120, 333, 120]`에서도 유지
  - 콘솔 오류 0 · 공용 DB version 309 그대로 · state 해시 그대로(읽기 전용 — 비GET 6건 차단: PATCH, POST)
- **라이브 `verify_live_r185.py` — 31/31 PASS** — GitHub Pages 배포 후 `https://tea100a-svg.github.io/seosan-banner-lottery/admin-docs.html`
  에서 배포 파일(`?v=20261228r185`)·DOM/스타일(`[156, 377, 120, 377, 120]` · 453줄 · `td.wo-cell` 1812칸 nowrap/ellipsis/hidden · 두 줄 0 · `오스카55플란트치과의원` 25칸 말줄임 · title 1676칸 일치 · 🔁 이어 게시 9행 · ⚠️ 미입고 1행 배지 유지)·
  인쇄(fixed · nowrap/ellipsis · 두 줄 0 · 📦 경계 18행 · 파란/빨간 글씨)·r184 회귀(운산나들목 A→B 7줄 · 다른 동 순서 5개 · 전체 580줄 · 플로팅 접힘→펼침(560px)→6등분 18경계→▶ 접기→스크롤 보정 166px→새로고침 유지)·
  게시위치 `admin-loc` 이번 주(2027-01-04 회차) 128건 설치코스 오름차순(역전 0건)·콘솔 오류 0·공용 DB **version 309 그대로 · state 해시 그대로 · audit 최신 220 그대로**를 확인했습니다.
  - 참고: 라이브 검증 시각(2026-12-28 10:45 월요일 10:00 이후)에 페이지가 `2027년 1월 1주차 시스템 자동 추첨(월 10:00)`을 시도했으나,
    검증 스크립트가 모든 비GET(POST·PATCH)을 차단해 공용 DB 에는 저장되지 않았습니다(version 309 · audit 220 그대로).
    실제 관리자 페이지를 열면 월 10:00 자동 추첨이 정상 실행되어 저장됩니다(기존 기능 — r185 와 무관).
  - 실행 로그·스크린샷: `/workspace/seosan-banner-lottery/evidence/r185/` (`local_verify_r185.log` · `live_verify_r185.log` · `local_admin-docs_r185_*.png` · `live_admin-docs_r185_*.png`)
