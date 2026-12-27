# r183 — 작업지시서·게시위치 게시동 순서(테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B) · 본문 큰 분할표 제거·플로팅 상시 노출 · 2주 연속 파란 글씨·일부 미입고 빨간 글씨 · 사진 폴더 표시 삭제

2026-12-27. 김재봉 님 지시
- `"테크노밸리 C.A.B 순으로 변경"` · `"오사 ABC순으로 바꿔조"` · `"캐슬 AB순으로"` · `"세무서 cdba"` · `"석지 양대 cab"`
- `"요거는 노출 안해도 되 / 플로팅만 있으면 되"`(본문 상단 큰 묶음(박스) 분할표 박스 사진 첨부)
- `"작업지시서 2주 연속 공문은 파란글씨 / 일부 미입고 현수막 빨간 글씨"`
- `"작업지시서에 사진폴더표시 삭제"`
- `"6묶음 구현 / 우선 업무"` → 묶음 등분 **6등분(16.7%씩 · 1~6단계)** 추가

> ① 작업지시서(`admin-docs.html`)와 게시위치(`admin-loc.html`)의 게시동 순서가
> **테크노밸리 = C → A → B**(주거지역 C1~C5 → 주거지역 A1~A5 → 상업지역 B1~B5),
> **오사삼거리 = A → B → C**, **캐슬아파트 입구 = A → B**, **세무서사거리 = C → D → B → A**(석남 C1~C5 → 석남 D1~D5 → 수석 B1~B5 → 수석 A1~A5),
> **석지제사거리 양대 = C → A → B**(C1~C5 → A1~A5 → B1~B5) 로 바뀝니다. 다른 게시대는 그대로입니다.
> ② 작업지시서 본문 상단의 큰 `📦 묶음(박스) 분할표` 박스(접기 버튼·등분 칩·설명 4줄·표)를 없애고 **설치 요약 한 줄만** 남겼습니다.
> 대신 `#woSplitFloat` 플로팅 바가 **스크롤과 상관없이 처음부터 항상** 떠 있습니다(인쇄에선 숨김).
> ③ **2주 연속(🔁 이어 게시) 줄은 파란 글씨 `#1d4ed8`**, **일부 미입고(`missingSlots`) 현수막의 게시 할 현수막 칸은 빨간 글씨 `#dc2626`** + `⚠️ 미입고` 태그.
> ④ 작업지시서 각 게시대 첫 줄에 붙던 **`📁 _폴더명` 사진 폴더 표시를 삭제**했습니다.
> ⑤ 캐시 버스터 `20261227r183`. 공용 DB `lottery_state` 는 읽기 전용(무변경).

## 1) 게시동 정렬 순서 — 테크노밸리 C→A→B · 오사삼거리 A→B→C · 캐슬아파트 입구 A→B · 세무서사거리 C→D→B→A · 석지제사거리 양대 C→A→B

### 바뀐 화면과 결과 (2026-12-28 주차)

| 화면 | 전 | 후 |
|---|---|---|
| 테크노밸리 (15줄) | 상업지역 B1~B5 → 주거지역 A1~A5 → C1~C5 | **주거지역 C1~C5 → 주거지역 A1~A5 → 상업지역 B1~B5 (C→A→B)** |
| 오사삼거리 (15줄) | B1~B5 → C1~C5 → A1~A5 | **A1~A5 → B1~B5 → C1~C5 (A→B→C)** |
| 캐슬아파트 입구 (10줄) | B1~B5 → A1~A5 | **A1~A5 → B1~B5 (A→B)** |
| 세무서사거리 (20줄) | 석남 C·D → 수석 A1~A5 → B1~B5 | **석남 C1~C5 → 석남 D1~D5 → 수석 B1~B5 → 수석 A1~A5 (C→D→B→A)** |
| 석지제사거리 양대 (15줄) | A1~A5 → B1~B5 → C1~C5 | **C1~C5 → A1~A5 → B1~B5 (C→A→B)** |

- 게시위치(설치코스)도 같은 순서입니다 — 예: 한 건에 석지제사거리 양대 C1·A1·B1 · 세무서사거리 C1·D1·B1·A1 · 오사삼거리 A1·B1·C1 · 테크노밸리 C1·A1·B1 이 있으면
  `석지제사거리C1 → A1 → B1 → 세무서사거리C1 → D1 → B1 → A1 → 오사삼거리A1 → B1 → C1 → 테크노밸리C1 → A1 → B1`.
- 동선 자리(`WORK_ORDER_SEQ`)는 그대로입니다 — 예: `… 석지제사거리 증흥 → 서령건축 → 성우가든앞 → 석지제사거리 양대 → 세무서사거리(석남·수석) → 영진크로바@ …`, `평리교삼거리 → 오사삼거리 → 경인유치원 → 테크노밸리 → 오스카빌후문`, `호수공원사거리 → 캐슬아파트 입구 → 부영아파트삼거리`.

### 구현 (`multipage/assets/app.js`)

- **`WO_DONG_ORDER`** (`routeIdxOf` 아래, r183):
  ```js
  var WO_DONG_ORDER = {
    '테크노밸리': ['C', 'A', 'B'],
    '오사삼거리': ['A', 'B', 'C'],
    '캐슬아파트 입구': ['A', 'B'],
    '세무서사거리': ['C', 'D', 'B', 'A'],
    '석지제사거리 양대': ['C', 'A', 'B']
  };
  ```
  `woDongOrderOf(name)`(게시대명 → 없으면 `locGroupName` 묶음 이름 — 세무서사거리 석남·수석 → `세무서사거리`, 테크노밸리 주거지역·상업지역 → `테크노밸리`; `석지제사거리 양대` 는 이름 그대로) · `woDongRank(name, letter)`(동 글자 → 작업순서 번호, 없으면 -1) ·
  `woBoardRankOf(p)`(한 게시대에 여러 동이 있으면 그중 가장 앞 동 기준 — 테크노밸리 주거지역 0(C) < 상업지역 2(B) → 주거지역이 먼저 · 세무서사거리 석남 0(C) < 수석 2(B) → 석남이 먼저).
- **작업지시서 `renderWorkOrder()`**
  - 게시대 정렬(`plist.sort`) — 요일 → `routeIdxOf` → **`woBoardRankOf`**(같은 동선 자리의 분리 게시대 순서: 테크노밸리 주거지역 → 상업지역, 세무서사거리 석남 → 수석) → 이름 → ID.
  - 줄(단) 정렬(`plan.codes.sort`) — **`woDongRank`** 을 `folderIndexOf`(사진 폴더 순서)보다 먼저 본다 → 테크노밸리 C·A / 오사삼거리 A·B·C / 캐슬아파트 입구 A·B / 세무서사거리 C·D·B·A. 그 뒤 기존 사진 폴더 순서·코드 문자열 순서.
- **게시위치 `locRowsOf()`** — 요일 → `routeIdxOf` → **`woDongRank(x.name, x.letter)`** → 게시장소 문자열 순.
- 사진 폴더 순서(`PHOTO_FOLDERS`: `테크노밸리C,A` · `테크노밸리B` · `오사삼거리B,C` · `오사삼거리A` · `캐슬아파트B` · `캐슬아파트A`)와 접수·배정 우선순위(`DONG_PRIORITY`: 테크노밸리 주거지역 `['C','A']`)는 **건드리지 않았습니다**(게첨사진 업로드 폴더 순서는 실제 현장 폴더 그대로).

## 2) 본문 큰 묶음(박스) 분할표 제거 · 플로팅 바 상시 노출

- **`woInstallSumHTML(d)`** — r182 의 접기 버튼(`data-wosplit`)·등분 칩(본문)·설명 4줄(`.wo-sum-help`)·분할표(`#woSplit`·`#woSplitTbl`)를 없애고
  **`#woSumLine` 설치 요약 한 줄**(`총 424매 설치 / 협회설치 : 424매 ( 월 177매, 화 156매, 수 91매 ) / 직접설치 : 0매 …`)과 입고 전 안내만 남깁니다.
- **`renderWoFloat(d)` · `woFloatSync()`**
  - `#woSplitFloat` 는 이제 **스크롤 여부와 상관없이 항상 표시**(`hidden=false`). r182 의 "`#woSplit` 가 사라지면 표시" 조건을 삭제했습니다.
  - `position:fixed` · `top = .site-header 아래 + 6px` · 폭 `min(1180px, 100vw-24px)` · 칩 4개(해제·5등분·4등분·3등분) · 협회설치 월/화/수 매수 · 고른 등분만의 컴팩트 분할표(`#woSplitTblF`).
  - 바 높이를 재어 `--wof-space`(= 높이 + 14px)에 넣고, `body[data-page="admin-docs"] .main{padding-top:calc(26px + var(--wof-space,0px))}` 로 맨 위에서도 머리말·제목을 가리지 않게 했습니다.
  - 인쇄(`@media print` · `body.print-wo`)에서는 `display:none` — `main` padding-top 은 26px 로 되돌립니다.
- **등분 체크 → 표 안 📦 묶음 경계**(r182)는 플로팅 바의 칩(해제 · 6등분 · 5등분 · 4등분 · 3등분)으로 그대로 동작합니다 — 2026-12-28 주차 **6등분 18행**(월 30·59·89·118·148·177 / 화 26·52·78·104·130·156 / 수 15·30·46·61·76·91), 5등분 15행(월 35·71·106·142·177 / 화 31·62·94·125·156 / 수 18·36·55·73·91), 4등분 12행, 3등분 9행, 누적 일치(어긋남 0), `localStorage seosan.woSplitSel` 유지, 인쇄에서도 경계선 표시. (줄 순서가 바뀐 만큼 수요일 구간 경계 행 위치는 달라졌고, 매수·행 수는 그대로입니다.)

## 3) 강조 색 — 2주 연속(이어 게시) 파란 글씨 · 일부 미입고 빨간 글씨

- **2주 연속(🔁 이어 게시)** — `tr.wo-row-cont`(r182 `data-cont="1"`, 공문 포함) 줄 전체를 파란 글씨 **`#1d4ed8`** 로:
  `#woTable tbody tr.wo-row-cont > td{color:#1d4ed8 !important}` + `.co` · `.wo-cont-t` · `.wo-cont-badge`(배경 `#e8efff`) · `.wo-folder`.
  2026-12-28 주차 9행(광고랜드 7 · 이십일세기 2). 합성 공문 이어 게시(다이모스삼거리1 · 게시 칸 `(공문)`)도 파란 글씨 확인.
- **일부 미입고(부족) 현수막** — `woMissingAt(a, pid, code)` (`a.missingSlots` 에 `pid:code` 또는 `awardedPlacesOf` 지정 단 기준 키) → 게시 할 현수막 두 칸에 `.wo-miss-cell` + `data-wo-miss="1"` · `⚠️ 미입고` 태그(`.wo-miss-tag`), 빨간 글씨 **`#dc2626`**.
  2026-12-28 라이브: **BM-261224-197(명함천국 · 석림주공사거리2)** — 광고내용 `박광규충서원예농협새해인사` · 업체 `명함천국` 빨간 글씨 · 회수 칸은 그대로.
- 둘 다 `-webkit-print-color-adjust:exact; print-color-adjust:exact` 와 `body.print-wo` 규칙으로 인쇄에서도 색이 유지됩니다.

## 4) 작업지시서 사진 폴더 표시 삭제

- `renderWorkOrder()` — 게시대 첫 줄에 붙던 `<span class="wo-folder">📁 _…</span>`(사진 폴더명)을 출력하지 않습니다(`folderLb = ''`).
- 게첨사진 화면(`admin-photos.html`)의 폴더 이름·순서(`photoFolderName` · `PHOTO_FOLDERS`)는 그대로입니다.

## 5) 캐시 버스터 · 문서

- 전체 HTML 33개 · `?v=` 97곳 `20261226r182` → **`20261227r183`** (`_deploy/` 동기화).
- `admin-docs.html` 안내 문구 갱신(항상 떠 있는 플로팅 바 · 파란 글씨 · 빨간 글씨 · 사진 폴더 표시 없음).
- `README.md` r183 절 · 이 문서 · `verify_r183.py` · `verify_live_r183.py`.

## 검증

- **로컬 `verify_r183.py` — 57/57 PASS** (Chromium · 로컬 서버 · 공용 DB 읽기 전용 주입 · 비GET 차단)
  - 정적: 캐시 버스터 33개/97곳 · WO_DONG_ORDER·woDongRank·woBoardRankOf·woMissingAt · renderWorkOrder/locRowsOf 정렬 · woInstallSumHTML 분할표 제거 · woFloatSync 상시 표시 · CSS r183 · WORK_ORDER_SEQ 109(r181) 그대로 · PHOTO_FOLDERS 그대로 · README/릴리스 문서
  - 동작: 2026-12-28 작업지시서 테크노밸리 C→A→B 15줄 · 오사삼거리 A→B→C 15줄 · 캐슬아파트 입구 A→B 10줄 · 세무서사거리 C→D→B→A 20줄 · 석지제사거리 양대 C→A→B 15줄 · 전체 580줄/82곳 같은 순서·블록 순서 오름차순 · 📁 폴더 표시 0
  - r182 회귀: 철거 417(168·156·93) · 이어 게시 9 · 설치 424(177·156·91) · 표 453줄 · 2026-12-21 철거 420(156·155·109)·이어 게시 14·설치 426
  - 본문 분할표 제거(#woSplit·wo-split-bar·wo-sum-help·woSplitTbl 없음 · #woSum 35px) · 설치 요약 한 줄 유지
  - 플로팅: scroll 0 에서 표시(fixed · top=머리말 아래+6 · 폭 1180) · `--wof-space` 50px · main padding-top 76px · 스크롤 후에도 표시
  - 등분: 플로팅 칩 5/4/3 → 표 5/4/3행 강조 · 경계 15/12/9행 · 누적 일치 · localStorage · 새로고침 유지 · 해제
  - 색: 이어 게시 9행 rgb(29,78,216) · 미입고 1행 rgb(220,38,38) + ⚠️ 미입고 · 인쇄에서도 색·경계 유지 · 플로팅 숨김
  - 합성: 공문 이어 게시(다이모스삼거리1) 파란 글씨 · 게시위치 석지제사거리 양대 C1→A1→B1 → 세무서사거리 C1→D1→B1→A1 → 오사삼거리 A1→B1→C1 → 테크노밸리 C1→A1→B1 (DOM 동일) · 이번 주 67건 행 순서 오름차순
  - 콘솔 오류 0 · 공용 DB version·state 해시 그대로
- **라이브 `verify_live_r183.py` — 30/30 PASS** (GitHub Pages 배포 후)
  - 배포 `app.js`·`admin-docs.html`·`admin-loc.html` r183 · 라이브 2026-12-28 순서·색·플로팅·인쇄·콘솔 오류 0 · 공용 DB 무변경(version 307)
- 증적: `seosan-banner-lottery/evidence/r183/` — `local_admin-docs_r183_top.png` · `local_admin-docs_r183_techno.png` · `local_admin-docs_r183_sel5.png` · `local_admin-docs_r183_print5.png` · `local_admin-docs_r183_all.png` · `local_admin-loc_r183_syn.png` · `live_*.png` · `local_verify_r183.log` · `live_verify_r183.log`
