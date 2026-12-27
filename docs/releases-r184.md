# r184 — 작업지시서 플로팅 분할표 화면 최상단 우측 고정·우측→좌측 펼침/접힘 · 운산나들목 게시동 순서 A→B

2026-12-27. 김재봉 님 지시
- `"작업지시서 플로팅도 화면 최상단 우측에서 좌측으로 펼침 접힘"`
- `"운산 ab"` (`운산나들목` — `운산나들목A`, `운산나들목B`)

> ① 작업지시서(`admin-docs.html`)의 묶음(박스) 분할표 플로팅 `#woSplitFloat` 를 상단 중앙 전체폭(1180px)에서
> **화면 최상단 우측 고정**(`position:fixed` · `top:8px` · `right:12px` · `z-index:66`)으로 옮겼습니다.
> **접힘(처음 기본)**: 우측 최상단에 컴팩트한 토글 버튼 `◀ 📦 묶음 분할`(등분을 골랐으면 `◀ 📦 6등분`)만 작게 떠 있습니다.
> **펼침**: 토글을 누르면 **우측을 기준(`transform-origin:right top`)으로 좌측 방향으로 펼쳐지며** `[해제] [6등분] [5등분] [4등분] [3등분]` 칩과 고른 등분의 분할표가 나오고,
> `▶ 접기` 를 누르면 다시 우측으로 접힙니다. 펼침/접힘은 `localStorage seosan.woSplitOpen` 에 저장돼 새로고침해도 유지되고,
> 접힘 상태에서도 고른 등분(`seosan.woSplitSel`)과 표 안 `📦 N묶음 끝` 경계선은 그대로입니다.
> ② **운산나들목 = A → B** — `WO_DONG_ORDER` 에 `'운산나들목': ['A', 'B']` 를 추가해 작업지시서·게시위치에서
> `운산나들목A1~A5 → 운산나들목B1~B5` 순으로 나옵니다(사진 폴더 순서 `PHOTO_FOLDERS` 의 `운산나들목B · 운산나들목A` 는 그대로).
> ③ 캐시 버스터 `20261227r184`. 공용 DB `lottery_state` 는 읽기 전용(무변경).

## 1) 플로팅 분할표 `#woSplitFloat` — 화면 최상단 우측 · 우측→좌측 펼침/접힘

### 화면과 동작

| 상태 | 화면 |
|---|---|
| 접힘 (처음 기본 · `seosan.woSplitOpen` 없음/`'0'`) | 우측 최상단(`top 8px` · `right 12px`)에 컴팩트한 토글 버튼 `◀ 📦 묶음 분할` / `◀ 📦 6등분` (폭 115px·높이 30px)만 표시. 본문을 가리지 않는다. |
| 펼침 (`'1'`) | 토글을 누르면 우측을 기준으로 **좌측 방향으로 펼쳐진다** — 패널 폭 `min(560px, 100vw−24px)` · `transform-origin: right top` · `scaleX(0)→scaleX(1)` 전환. 머리글 줄(`📦 묶음(박스) 분할표` + 등분 칩 `[해제][6등분][5등분][4등분][3등분]` + `▶ 접기`) · 안내 줄(`협회설치 · 월 177매 · 화 156매 · 수 91매` + 선택 안내) · 고른 등분의 컴팩트 분할표(`#woSplitTblF`). |

- **우측 고정 · 좌측 확장**: 펼침 패널의 오른쪽 끝 = 접힘 토글의 오른쪽 끝(`화면폭 − 12px`), 왼쪽 끝은 그보다 왼쪽(`1428 → 868`, 폭 560px).
- **접힘 상태 유지**: 접힘은 패널을 `position:absolute; right:0; top:0; transform:scaleX(0); opacity:0; visibility:hidden` 으로 우측으로 접어 자리를 차지 않게만 한다 — 분할표 DOM(선택 등분 행 강조 `.ws-sel`) · `localStorage seosan.woSplitSel` · 작업지시서 표 안 `📦 N묶음 끝` 경계선은 그대로 남는다.
- **펼침/접힘 저장**: `localStorage seosan.woSplitOpen` (`'1'` 펼침 · `'0'` 접힘). 처음 방문(저장값 없음)은 접힘.

### 겹침 없는 배치 (r174 `admin-loc` 사례)

- `body[data-page="admin-docs"] .site-header{position:relative;top:auto}` — 작업지시서 화면에서만 머리말의 `sticky` 를 푼다. 스크롤해도 플로팅이 머리말 로고·탭·로그인 버튼을 덮지 않는다.
- `body[data-page="admin-docs"]{padding-top:var(--wof-space,0px)}` · `body[data-page="admin-docs"] .main{padding-top:26px}` —
  본문 상단에 크게 잡던 여백(`calc(26px + var(--wof-space))`)을 없애고, `--wof-space = 플로팅 높이 + 14px`(top 8 + 아래 여백 6)만 `body` 위쪽에 둔다.
  - 접힘: `--wof-space = 44px` (토글 30 + 14) → 머리말 top 44px
  - 펼침(선택 없음): `106px` (패널 92 + 14) · 펼침(6등분): `210px` (패널 196 + 14) → 머리말 top = 패널 bottom + 6 (겹침 0)
- **스크롤한 본문에서 펼침/접힘**: 펼치면 `body` 여백이 늘어난 만큼 `window.scrollTo(0, pageYOffset + dy)` 로 스크롤을 보정해 보던 자리(예: `운산나들목A1` 행)가 그대로 남는다(맨 위 `scrollY 0` 에서는 머리말이 자연스럽게 아래로 밀린다). 접을 때도 같은 보정으로 제자리로 돌아온다.
- **인쇄**(`@media print` · `body.print-wo`): `#woSplitFloat` 숨김 유지 · `body` padding-top 0 · `.main` 26px · 머리말 static. 표 안 `📦` 경계선(#fff7e6 · 점선 #b45309) · 파란 글씨 `#1d4ed8` · 빨간 글씨 `#dc2626` 유지.

### 구현 (`multipage/assets/app.js` · `multipage/assets/style.css`)

- `ui.woSplitOpen` 기본 `false` · 초기화에서 `woSplitOpenRead()` (`localStorage 'seosan.woSplitOpen' === '1'`).
- `woSplitOpenRead()` · `woSplitOpenSave(on)` · `WO_SPLIT_OPEN_KEY = 'seosan.woSplitOpen'` · `woFloatToggleLabel(sel)` → `'◀ 📦 ' + (sel ? sel + '등분' : '묶음 분할')`.
- `renderWoFloat(d)` — `#woSplitFloat` 안에 접힘 토글(`.wof-toggle` · `data-woftoggle`)과 펼침 패널(`.wof-panel#wofPanel` — `.wof-top`(제목 · `woSplitChipsHTML()` · `.wof-close ▶ 접기`) · `.wof-sub`(협회설치 매수 · 안내/선택 문구) · `.wof-body`(고른 등분 표 `woSplitTableHTML(..., 'woSplitTblF')`))을 그린다.
- `woFloatApplyOpen()` — `open`/`collapsed` 클래스와 `aria-expanded` · `aria-hidden` · 토글 글자만 바꾼다(안쪽 DOM 유지 → 펼침/접힘 전환이 그대로 보인다).
- `setWoFloatOpen(on)` — 상태 저장 → `woFloatApplyOpen()` → 높이 차이 `dy` 만큼 스크롤 보정(본문을 보고 있을 때만).
- `woFloatSync()` — `--wof-space = 박스 높이 + 14px`(접힘 = 토글 높이 · 펼침 = 패널 높이) · 인쇄(`print-wo`)에서만 숨김. r183 의 `top = 머리말 bottom + 6` 계산과 스크롤 리스너는 없앴다(최상단 우측 고정).
- 클릭 위임에 `[data-woftoggle]` 추가 → `setWoFloatOpen(!(ui.woSplitOpen === true))`. 기존 `[data-wosplit]`(r180 본문 접기) 위임은 제거.
- 검증 훅: `woSplitToggle(on)` → `setWoFloatOpen(...)` · `woFloatOpen()` 추가.
- CSS: `.wo-float{position:fixed;left:auto;right:12px;top:8px;transform:none;z-index:66;display:flex;flex-direction:column;align-items:flex-end}` · `.wo-float .wof-panel{width:min(560px,calc(100vw - 24px));transform-origin:right top;transform:scaleX(1);opacity:1;visibility:visible;transition:transform .24s ease,opacity .18s ease}` · `.wo-float.collapsed .wof-panel{position:absolute;right:0;top:0;transform:scaleX(0);opacity:0;visibility:hidden;pointer-events:none}` · `.wo-float.open .wof-toggle{display:none}`.
- `admin-docs.html` 안내 문구 갱신(화면 최상단 우측 · 우측에서 좌측으로 펼쳐지고 · ▶ 접기).

## 2) 운산나들목 게시동 순서 A → B

- `WO_DONG_ORDER` 에 **`'운산나들목': ['A', 'B']`** 추가(작업지시서 `renderWorkOrder()` 줄 정렬 · 게시위치 `locRowsOf()` 가 같은 `woDongRank(name, letter)` 를 쓴다).
- 사진 폴더 순서 `PHOTO_FOLDERS` 의 `'운산나들목B','운산나들목A'` 는 **그대로**(게첨사진 업로드 폴더 순서는 실제 현장 폴더 그대로) — 작업순서만 A → B 로 바뀝니다.
- 2026-12-28 작업지시서: 운산나들목 7줄 `A1 → A2 → A3 → A4 → B1 → B2 → B3` (동선 자리 그대로 — 앞 `음암교차로4·5`, 뒤 `개나리@입구1`).
  '빈 게시대 포함(전체)': 운산나들목 10줄 `A1~A5 → B1~B5`.
- 게시위치(설치코스): 합성 검증(메모리 복사본) — 한 건에 `B2·B1·A4·A1` 로 뒤섞어 배정해도 `운산나들목A1 → A4 → B1 → B2` 순.
- r183 의 다른 게시동 순서(테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B)와 `WORK_ORDER_SEQ` 109개(r181) · `DONG_PRIORITY` 는 그대로입니다.

## 3) 캐시 버스터 · 문서

- 전체 HTML 33개 · `?v=` 97곳 `20261227r183` → **`20261227r184`** (`_deploy/` 동기화).
- `admin-docs.html` 안내 문구 갱신 · `README.md` r184 절 · 이 문서 · `verify_r184.py` · `verify_live_r184.py`.

## 검증

- **로컬 `verify_r184.py` — 55/55 PASS** (Chromium · 로컬 서버 · 공용 DB 읽기 전용 주입 · 비GET 차단)
  - 정적: 캐시 버스터 33개/97곳 · `WO_DONG_ORDER` 운산나들목 A→B(+r183 5개 그대로) · r184 플로팅 코드/클릭 위임/API · CSS(`right:12px` · `transform-origin:right top` · collapsed scaleX0 · body padding-top = --wof-space · header relative · print 0) · admin-docs 안내 문구 · WORK_ORDER_SEQ 109 · PHOTO_FOLDERS · DONG_PRIORITY · README/릴리스 문서
  - 동작: 2026-12-28 작업지시서 — 운산나들목 7줄 A1~A4→B1~B3 · 앞 음암교차로5/뒤 개나리@입구1 · 전체 580줄/82곳 운산나들목 A1~A5→B1~B5 + 테크노밸리·오사·캐슬·세무서·양대 순서 회귀 · 블록 WORK_ORDER_SEQ 오름차순
  - r182 회귀: 철거 417(168·156·93) · 이어 게시 9 · 설치 424(177·156·91) · 표 453줄 · 2026-12-21 주차(철거 420·이어 게시 14·설치 426) · 본문 분할표 제거(#woSum 35px · 요약 한 줄)
  - 플로팅 접힘(기본): top 8 · right 12 · box.right 1428 · 토글 115×30 `◀ 📦 묶음 분할` · 패널 hidden/scaleX0/absolute · 머리말 relative top 44 = box.bottom 38 + 6 · body padding-top 44 = --wof-space = 30 + 14 · .main 26px · 토글 가운데 elementFromPoint = 토글 · 로그인 버튼·탭 안 가림 · localStorage 비어 있음
  - 펼침: 패널 표시(visible·opacity 1·scaleX 1) · 폭 560 · top 8 · right 1428(우측 고정) · left 868 < 토글 left 1313(좌측 확장) · origin `560px 0px` · 토글 숨김 · `▶ 접기` 표시 · 칩 5개 · 협회설치 월 177·화 156·수 91 · 안내문 · localStorage `seosan.woSplitOpen='1'` · 머리말 top 106 ≥ 패널 bottom 100 · body padding-top 106 = 패널 92 + 14
  - 등분: 6/5/4/3등분 → 플로팅 표 6/5/4/3행 강조 · 경계 18/15/12/9행 · 누적 일치 · 칩 active · `seosan.woSplitSel` · 접힘 토글 글자 `◀ 📦 N등분` · 켜진 칩 다시 누름 해제 · 해제 칩
  - 접힘(`▶ 접기`): 컴팩트 토글 93×30 `◀ 📦 6등분` · 패널 scaleX0/hidden · `seosan.woSplitOpen='0'` · 6등분 선택과 경계 18행 유지 · 머리말 top 44 · body padding-top 44
  - 스크롤 보정: 보던 자리(운산나들목A2) 그대로 · scrollY 2146 → 2312 (차이 166 = 펼침 196 − 접힘 30) · 패널 top 8 고정 · 머리말 화면 밖 · 접으면 scrollY 2146 으로 복귀(같은 자리)
  - 새로고침: 펼침 유지(open·폭 560·6행·경계 18행) · 접힘 유지(토글 `◀ 📦 6등분`·경계 18행)
  - 인쇄: 플로팅 display:none · body padding-top 0 · .main 26px · 머리말 static · 경계 18행(#fff7e6·점선 #b45309) · 이어 게시 파란 글씨 rgb(29,78,216) · 미입고 빨간 글씨 rgb(220,38,38) 유지
  - 합성(메모리 복사본만 — 공용 DB 무변경): 게시위치 운산나들목 B2·B1·A4·A1 → A1→A4→B1→B2 (locRows · DOM 동일) · 이번 주 67건 설치코스 WORK_ORDER_SEQ 오름차순
  - 콘솔 오류 0 · 공용 DB version 307 그대로 · state 해시 그대로(비GET 11건 전부 차단)
- **라이브 `verify_live_r184.py` — 35/35 PASS** (GitHub Pages 배포 후)
  - 배포 app.js·style.css·admin-docs.html r184 · 라이브 2026-12-28 운산나들목 7줄 A1~A4→B1~B3 · 전체 580줄 운산나들목 A1~A5→B1~B5 · 메인 플로팅 기본 접힘(115×30 ◀ 📦 묶음 분할 · top 8 right 12 · 머리말 top 44 · --wof-space 44px) → 펼침(폭 560 · left 868 · origin 560px 0px · 머리말 top 106) → 6/5/4/3등분 경계 18/15/12/9행 → ▶ 접기(93×30 ◀ 📦 6등분 · 경계 18행 유지) → 스크롤 보정(scrollY 2146→2312, 운산나들목A2 유지) → 새로고침 유지 → 인쇄 숨김 · 게시위치 67건 순서 회귀 없음 · 합성 운산나들목 A1→A4→B1→B2 · 콘솔 오류 0 · 공용 DB version 307·audit 218 그대로
- 증적: `seosan-banner-lottery/evidence/r184/` — `local_admin-docs_r184_collapsed_top.png` · `local_admin-docs_r184_expanded_top.png` · `local_admin-docs_r184_expanded_sel6.png` · `local_admin-docs_r184_collapsed_sel6.png` · `local_admin-docs_r184_scrolled_expanded.png` · `local_admin-docs_r184_print6.png` · `local_admin-docs_r184_all.png` · `local_admin-loc_r184_syn_unsan.png` · `live_*.png` · `local_verify_r184.log` · `live_verify_r184.log`
