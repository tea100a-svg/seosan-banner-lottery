# r186 — 작업지시서 회수 요청 현수막 강조 (📦 회수요청)

2026-12-28. 김재봉 님 지시
- `"광고 매니아 서산 포도 현수막 회수 요청. 회수 요청한 현수막은 작업 지시서에서 글씨 강조 부탁해."` (계획서 r186 · `20261228r186`)

> ① 신청 객체에 **`returnRequested`(boolean)** 필드를 지원합니다. `a.returnRequested === true` 인 회수(철거) 건은
> 작업지시서(`admin-docs.html`)의 **회수 할 현수막 두 칸(광고내용 · 업체)** 이 **짙은 보라 굵은 글씨 `#5b21b6` · `font-weight:800` ·
> 연한 보라 배경 `#f3e8ff` · `📦 회수요청` 태그**로 강조됩니다. 게시대·단 칸 왼쪽에는 보라 띠(`inset 3px #7c3aed`)가 붙습니다.
> 기존 이어 게시 **파랑 `#1d4ed8`** · 미입고 **빨강 `#dc2626`** 과 구별되는 색입니다.
> ② **화면과 인쇄(`@media print` · `body.print-wo`) 모두** 같은 강조가 적용되고, r185 의 한 줄 말줄임(`nowrap` · `hidden` · `ellipsis`)과
> `title` 전체 원문 툴팁은 그대로입니다(회수 광고내용 `title` = `📦 회수요청 <원문>`, 업체 `title` = 업체명).
> ③ 공용 DB `lottery_state` 의 `2026-W50-56`(광고매니아 · `서산포도5년연속수출달성28톤` · 2026-12-21 주 · 게시중 · 6매)에
> `returnRequested: true` 를 반영했습니다(version **311 → 312** · `version=eq.311` CAS PATCH · 다른 앱·다른 필드 무변경).
> ④ 📍 게시위치(`admin-loc.html`) 상세의 **`📦 회수 요청` / `📦 회수 요청 해제`** 버튼(`data-locreturn`)으로 표시·해제합니다.
> ⑤ 캐시 버스터 `20261228r186` (전 페이지 33개 · `?v=` 97곳).

## 1) 데이터 필드 — `a.returnRequested`

| 필드 | 형식 | 뜻 |
|---|---|---|
| `returnRequested` | boolean | `true` 이면 회수(철거) 요청 현수막 — 작업지시서 회수 칸 강조. 해제하면 필드를 지운다(`delete a.returnRequested`) |

- 공용 DB 반영 대상: `state.apps` 중 `id === '2026-W50-56'`

| 항목 | 값 |
|---|---|
| id | `2026-W50-56` |
| company / advertiser | `광고매니아` (memberId `M-3048`, owner `김재규`) |
| text | `서산포도5년연속수출달성28톤` |
| week / start / end | `2026-12-21` / `2026-12-21` / `2026-12-27` |
| status · qty | `게시중` · 6매 |
| assignedPlaces | `P15:B4` · `P19:4` · `P21:A4` · `P30:B1` · `P50:4` · `P52:1` |

- 2026-12-28 작업지시서의 회수 6자리(강조 표시):

| 게시대 · 단 | 관리번호 | 게시대 | 단 | 요일 |
|---|---|---|---|---|
| 운산나들목B1 | P30 | 운산나들목 | B1 | 월 |
| 코아루삼거리(후문)B4 | P15 | 코아루삼거리(후문) | B4 | 월 |
| 고북농협창고4 | P19 | 고북농협창고 | 4 | 월 |
| 옥거리교차로A4 | P21 | 옥거리교차로 | A4 | 월 |
| 희망공원입구4 | P50 | 희망공원입구 | 4 | 화 |
| 부석정류소앞1 | P52 | 부석정류소앞 | 1 | 화 |

- DB 반영: `PATCH /rest/v1/lottery_state?id=eq.main&version=eq.311` → HTTP 200 · `version: 312` · `updated_by: AI 쪼코파이` ·
  `state.apps` 에서 바뀐 값은 위 건의 `returnRequested: true` 하나뿐(전체 1623건 중 `returnRequested === true` 는 1건).

## 2) 작업지시서 강조 (`multipage/assets/app.js` · `renderWorkOrder()`)

```js
var rmReq = !!(ra && ra.returnRequested === true);
var rmRetCls = rmReq ? ' wo-ret-cell' : '';
var rmReqTag = rmReq ? '<span class="wo-ret-tag">📦 회수요청</span>' : '';
// 회수 광고내용 : <td class="wo-cell wo-ret-cell" title="📦 회수요청 <원문>"><span class="wo-ret-tag">📦 회수요청</span><원문></td>
// 회수 업체     : <td class="wo-cell wo-ret-cell" title="<업체명>"><span class="co"><업체명></span></td>
// <tr class="wo-row-ret" data-wo-ret="1"> — 행 집계용 플래그
```

- 강조 대상은 **회수 할 현수막** 칸(광고내용 · 업체) 두 칸만입니다. 게시 할 현수막 칸 · 이어 게시(🔁) 칸 · 미입고(⚠️) 칸은 그대로입니다.
- `returnRequested` 는 특정 id 하드코딩이 아니라 신청 객체의 필드이므로 다른 현수막에 켜도 똑같이 강조됩니다.
- 한 줄 말줄임(r185): `td.wo-cell` 의 `white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:0` 유지 —
  `📦 회수요청` 태그는 셀 맨 앞에 남고 뒤의 긴 광고내용만 `…` 로 잘립니다.

## 3) CSS (`multipage/assets/style.css` 맨 아래 r186 절)

```css
#woTable tbody tr td.wo-ret-cell{background:#f3e8ff !important;color:#5b21b6 !important;font-weight:800 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
#woTable tbody tr td.wo-ret-cell .co{color:#5b21b6 !important;font-weight:800 !important}
#woTable tbody tr td.wo-ret-cell .wo-ret-tag{display:inline-block;margin-right:4px;padding:0 5px;border:1px solid #7c3aed;border-radius:4px;
  background:#ede9fe;color:#5b21b6;font-size:10px;font-weight:900;white-space:nowrap}
#woTable tbody tr.wo-row-ret > td.wo-slot{box-shadow:inset 3px 0 0 #7c3aed}
@media print{ /* body.print-wo 에서도 같은 색·굵기·태그·띠 유지 (-webkit-print-color-adjust:exact) */ }
```

| 구분 | 색 |
|---|---|
| 회수 요청 강조 (r186) | 글씨 `#5b21b6` (rgb 91,33,182) · 굵기 800 · 배경 `#f3e8ff` (rgb 243,232,255) · 태그 테두리 `#7c3aed` · 태그 배경 `#ede9fe` · 왼쪽 띠 `#7c3aed` |
| 🔁 이어 게시 (r183) | 글씨 `#1d4ed8` (파랑) |
| ⚠️ 미입고 (r183) | 글씨 `#dc2626` (빨강) · 태그 배경 `#fff1f1` |

## 4) 켜고 끄기 — 게시위치(`admin-loc.html`) 상세

- `renderLocDetail()` 의 버튼 줄에 **`📦 회수 요청` / `📦 회수 요청 해제`** 버튼(`data-locreturn="<신청 id>"`, `aria-pressed`)을 추가했습니다.
  켜져 있으면 보라 바탕(`#7c3aed` · 흰 글씨) · 상세 머리에 `📦 회수 요청` 표시 · 왼쪽 목록에 `📦 회수요청` 배지(`li-ret` · `is-ret` 보라 왼쪽 띠).
- `toggleReturnRequested(appId, on)` — 게시위치 권한 `canSeePage('loc')`(마스터는 항상) 확인 →
  `a.returnRequested = true` / `delete a.returnRequested` → `audit('회수', ...)` → `save()`(공용 DB 동기화) → `renderLoc()` · `renderAdmin()` · `renderWorkOrder()` → 토스트.
- 2026-12-21 회차 → 광고매니아 `서산포도5년연속수출달성28톤` 선택 → `📦 회수 요청 해제` 표시.
- 검증 훅: `SEOSAN_VERIFY.returnRequestedOf(id)` · `SEOSAN_VERIFY.toggleReturn(id, on)`.

## 5) 검증 결과

- 로컬: `python3 seosan-banner-lottery/multipage/verify_r186.py` — **__LOCAL__ PASS**
  - 정적: 캐시 버스터 33개 · 97곳 `20261228r186` · 구버전 0 · app.js/style.css/html/README/docs 규칙 확인
  - 공용 DB: v312 · `2026-W50-56` 만 `returnRequested: true` · 6자리 그대로
  - 동작(2026-12-28 작업지시서 · 라이브 상태 주입): 453줄 · 1812칸 · 두 줄 0 · title 불일치 0 ·
    **회수 요청 6행 12칸 강조**(보라 rgb(91,33,182) · 800 · 배경 rgb(243,232,255) · 태그 67px 셀 안) · 이어 게시 9행 파랑 · 미입고 빨강 · 인쇄(A4 가로 1062px) 동일
  - 합성(메모리 복사본): 다른 회수 건 2개에 `returnRequested` 를 켜면 6행 → 8행 강조 · 60자 광고내용·20자 업체명 한 줄 말줄임 ·
    `toggleReturn(id,false)` → 2행(강조 사라짐) → 다시 true → 8행
  - 게시위치: 2026-12-21 회차 → 버튼 on/off · 필드 삭제/저장 · 목록 배지 · 권한 없는 역할 거부
  - 콘솔 오류 0 · 공용 DB version 312 · 해시 그대로(읽기 전용)
- 라이브: `python3 seosan-banner-lottery/_deploy/verify_live_r186.py` — **__LIVE__ PASS** (GitHub Pages `admin-docs.html` · 2026-12-28 작업지시서 회수 6자리 강조 · 인쇄 스타일 · 콘솔 오류 0)

## 6) 캐시 버스터 · 문서

- 전체 HTML 33개 · `?v=` 97곳 `20261228r185` → **`20261228r186`** (`_deploy/` 동기화).
- `admin-docs.html` 안내 문구에 회수 요청 강조 한 줄 · `admin-loc.html` 안내 문구에 `📦 회수 요청` 버튼 설명 추가.
- `README.md` r186 절 · 이 문서 · `verify_r186.py` · `verify_live_r186.py`.
