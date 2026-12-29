# r190 — '🔁 이어 게시' 표시를 설치(게시) 칸으로 이동 + 게시위치(admin-loc)에 출력

2026-12-29. 김재봉 님 지시
- `"이어게시는 철거쪽이 아니라 설치쪽에 있어야는거 아니니?"`
- `"기왕 표시 하는거 게시위치 페이지에도 출력해줘"` (계획서 r190 · `20261229r190`)

> ① **작업지시서(admin-docs)** — 이어 게시 줄의 `🔁 이어 게시` 배지·글씨를 **회수(철거) 칸 → 게시(설치) 칸**으로 옮겼습니다.
>   · '회수 할 현수막' 두 칸(광고내용·업체)은 **빈 칸**(`td.wo-cont-blank`) — 이어 게시 현수막은 철거 대상이 아닙니다.
>   · '게시 할 현수막' 두 칸(광고내용·업체)에 `🔁 이어 게시` 배지(`.wo-cont-badge`) + 광고내용·업체 + 파란 글씨 `#1d4ed8` + `title="🔁 이어 게시 <원문>"` + 한 줄 말줄임(…) 유지.
> ② **게시위치(admin-loc)** — 왼쪽 목록에 `🔁 이어 게시 N매` 배지(`.li-cont`) · 상세 상단 요약에 `🔁 이어 게시 N매`(`.loc-cont-head`) · 설치코스 표의 해당 자리(행)에 `🔁 이어 게시` 배지(`.loc-cont-mark`) + 게시장소 파란 글씨 `#1d4ed8` + 행 배경 `#f4f7fd`.
> ③ 이어 게시 판정은 작업지시서 `woData` 와 **같은 기준**(`woSameBanner` — 직전 주차 같은 게시대·같은 단에 같은 광고내용·같은 업체, 게시중·입고완료·게시종료)입니다.
> ④ 화면·인쇄(`@media print` · `body.print-wo` · `body.print-loc`) 공통. r183 파란 글씨, r185 한 줄 말줄임, r186 `📦 회수요청` 보라, r188 `📷 게시완료`와 그대로 공존합니다.
> ⑤ 캐시 버스터 `20261229r190` (전 페이지 33개 · `?v=` 97곳). 공용 DB `lottery_state` 는 건드리지 않았습니다(읽기 전용 · v323 그대로).

## 1) 작업지시서 (`assets/app.js` · `renderWorkOrder()`)

```js
/* r190 — 이어 게시 현수막은 철거(회수) 대상이 아니다 → 회수 할 현수막 두 칸은 비우고,
   게시 할 현수막 두 칸에 🔁 이어 게시 배지 + 파란 글씨(#1d4ed8) */
var rmCells = ct
  ? '<td class="wo-cell blank wo-cont-blank"></td>' +
    '<td class="wo-cell blank wo-cont-blank"></td>'
  : ...(기존 회수 칸 그대로 — r186 📦 회수요청 보라 강조 포함)...
var psShow = pa || (ct && ct.app) || null;
var psCls = (psShow ? '' : ' blank') + (missPs ? ' wo-miss-cell' : '') + (phDone ? ' wo-photo-cell' : '') + (ct ? ' wo-cont-cell' : '');
var psTagTxt = (ct ? '🔁 이어 게시 ' : '') + (phDone ? '📷 게시완료 ' : '') + ...;
var psTitle = psShow ? (psTagTxt + (missPs ? '⚠️ 미입고 ' : '') + psTxt) : '';
var psCoTitle = psShow ? ((ct ? '🔁 이어 게시 ' : '') + psNmTxt) : '';
... 게시 칸:
  (ct ? '<span class="wo-cont-badge">🔁 이어 게시</span> ' : '') + (phDone ? '📷 게시완료' : '') + pmTag + (missPs ? '⚠️ 미입고' : '') + 광고내용
  <span class="co">업체</span>
```

- 이어 게시 줄(`tr.wo-row-cont`)은 그대로 파란 글씨 행 — 이제 회수 칸은 빈 칸, 게시 칸만 내용이 있습니다.
- `psShow = pa || (ct && ct.app) || null` — 이어 게시인데 이번 주 게시분(`pa`)이 없을 때도 이어 게시된 전주 현수막을 게시 칸에 보여 줍니다.
- `⚠️ 미입고`(r183)가 겹치면 `td.wo-miss-cell` 규칙이 더 높은 우선순위라 **빨간 글씨**가 되고, `🔁 이어 게시` 배지·`⚠️ 미입고` 태그는 함께 남습니다. `직접설치`(r183)가 겹치면 배지 두 개가 나란히 붙습니다.
- 상단 요약 줄 `· 철거(회수) : 총 417매 ... · 🔁 이어 게시 9매는 회수 제외 (전주 게시 426매 중)` 은 그대로 유지합니다.

## 2) 게시위치 (`assets/app.js` · `locPrevWeekPostList()` · `locContinueKeysOf()` · `locContinuePlaceTxt()`)

- 작업지시서 `woData` 와 같은 기준:
  - 직전 주차(`wk - 7일`)에 게시된 접수 건 — 상태 `게시중 · 입고완료 · 게시종료` — 의 배정 자리 중,
  - 이번 주 접수 건 `a` 와 **같은 게시대(`pid`)·같은 단(`slot`)** 이고 `woSameBanner(a, b)`(광고내용·업체가 같음) 이면 그 자리는 **이어 게시**.
  - 한쪽 단이 비어 있으면 게시대 전체와 맞추고, 작업지시서처럼 고장 게시대는 제외합니다. 배정된 접수 건(`awardedPlacesOf`)의 자리만 봅니다.
- **왼쪽 목록** — 이어 게시 자리가 있는 건에 `· 🔁 이어 게시 N매`(`b.li-cont` · `#1d4ed8` · `data-loccont="N"` · `.is-cont`) 배지. 기존 `⚠️ 미입고`·`📦 회수요청`·`📷 게시완료` 배지(`li-*`)와 같은 줄·같은 모양입니다. `title` 에 이어 게시 자리 이름을 나열합니다.
- **상세 상단 요약** — `수량 : … · 상태 · 🔁 이어 게시 N매`(`b.loc-cont-head` · `#1d4ed8`).
- **설치코스 표(오른쪽) · 인쇄(A4)** — 해당 행에 `tr.loc-row-cont` · `data-loccont="1"` · 게시장소 칸에 `🔁 이어 게시` 배지(`span.loc-cont-mark`) + 게시장소 파란 글씨 `#1d4ed8` + 행 배경 `#f4f7fd` + 왼쪽 파란 띠.
- 검증 훅 — `locContinue(id, wk)`(자리별 이어 게시 키) · `locPrevPostN(wk)`.

## 3) CSS (`assets/style.css` 맨 아래 r190 절)

- 작업지시서: `#woTable tbody tr.wo-row-cont > td.wo-cont-blank{background:#ffffff !important}` · `td.wo-cont-cell{background:#f4f7fd !important}` · `.wo-cont-badge`(파랑 #1d4ed8 · 테두리 #93b4f5 · 배경 #e8efff) — `@media print` `body.print-wo` 에도 같은 규칙(`-webkit-print-color-adjust:exact`).
- 게시위치: `.loc-item .li-sub b.li-cont{color:#1d4ed8;font-weight:900}` · `.loc-cont-head{color:#1d4ed8;font-weight:900}` · `.loc-table tr.loc-row-cont td{background:#f4f7fd}` · `.loc-table tr.loc-row-cont td.loc-place b{color:#1d4ed8}` · `tr.loc-row-cont > td:first-child{box-shadow:inset 3px 0 0 #1d4ed8}` · `.loc-cont-mark{…border-radius:999px;border:1px solid #93b4f5;background:#e8efff;color:#1d4ed8;font-size:10px;font-weight:900}` — `@media print` `body.print-loc` 에도 같은 규칙.

## 4) 안내 문구

- `admin-docs.html` 상단 설명 — `2주 연속(🔁 이어 게시)은 게시 할 현수막 칸에 🔁 이어 게시 배지 + 파란 글씨로 표시되고(회수 할 현수막 칸은 비웁니다)`.
- `admin-loc.html` 안내 상자 — `직전 주차와 같은 자리에 같은 현수막이 이어 게시되는 자리는 왼쪽 목록의 🔁 이어 게시 N매 · 설치코스 표의 🔁 이어 게시 배지 + 파란 글씨로 표시됩니다(철거 대상 아님 · 인쇄에도 그대로)`.

## 5) 실데이터 확인 (2026-12-29 · 공용 DB v323)

| 주차 | 작업지시서 이어 게시 | 게시위치 이어 게시 |
|---|---|---|
| 2026-12-21 | 14매 | 4건 14매 — G-2026-W50-01 9매 · 2026-W50-05 3매 · 2026-W50-03 1매 · 2026-W50-23 1매 |
| 2026-12-28 | 9매 (광고랜드 7 · 이십일세기 2) | BM-261224-247 광고랜드 7매(전체) · BM-261224-216 이십일세기 2매(7매 중 부분) |
| 2027-01-04 | 1매 | G-2026-W52-04 돌체디자인 1매 — 맛이나가든앞A1 |

- 2026-12-28 작업지시서 자리 9곳: 잠홍삼거리C1 · 먹거리골입구1 · 석지제사거리 증흥E1 · 영진크로바@B1 · 맛이나가든앞B1 · 예천사거리C1 · 테크노밸리 상업지역B1 (광고랜드 2027년해맞이행사개최 7) · 석지제사거리 양대B5 · 세무서사거리 수석B2 (이십일세기 트리븐서산특별분양 2).

## 6) 검증

- 로컬: `python3 verify_r190.py` — 결과는 아래 「7) 검증 결과」.
- 라이브: `python3 verify_live_r190.py` — 결과는 아래 「7) 검증 결과」.

## 7) 검증 결과

- 로컬: `python3 verify_r190.py` — **31/31 PASS** (`evidence/r190/r190_local_verify.log`)
  — 캐시 버스터 33페이지 97곳 `20261229r190` · 공용 DB v323(읽기 전용 · version·해시 그대로) ·
  `admin-docs.html`(기본 2026-12-28 · 580줄) 이어 게시 9행(oracle 9) 회수 두 칸 빈 칸 · 게시 두 칸 `🔁 이어 게시` 배지+원문+업체+파란 글씨 `rgb(29,78,216)`·배경 `#f4f7fd`·title `🔁 이어 게시 …`·한 줄 말줄임 · 요약 줄 `철거 417매 · 🔁 이어 게시 9매는 회수 제외 (전주 게시 426매 중) · 설치 424매` ·
  「빈 게시대 포함(전체)」 해제 453줄·이어 게시 9행 그대로 · r186 회수요청 보라 6행(`#5b21b6`·`#f3e8ff`) · r183 미입고 빨강 1행(`#dc2626`) ·
  합성 `이어 게시 + ⚠️ 미입고` → 빨간 글씨 + 배지·태그 함께 · `이어 게시 + 직접설치` → 배지 두 개 함께 · 인쇄(`@media print`·`body.print-wo`) 파랑·배경 유지 ·
  `admin-loc.html` 기본 회차 2027-01-04 → G-2026-W52-04 1매(목록 배지·요약 `🔁 이어 게시 1매`·표 1행 배지+파란 글씨) · 2026-12-28 → BM-261224-247 7매 전체·BM-261224-216 2매(7행 중 석지제사거리B5·세무서사거리B2) · 2026-12-21 → 4건 14매(G-2026-W50-01 9매 등) · 인쇄(`body.print-loc`) 배지·파란 글씨·행 배경 유지 · 콘솔 오류 0.
- 라이브: `python3 verify_live_r190.py` — **17/17 PASS** (`evidence/r190/r190_live_verify.log`)
  — 라이브 `admin-docs.html?v=20261229r190`·`admin-loc.html?v=20261229r190`(구버전 없음) · 라이브 2026-12-28 작업지시서 580줄·이어 게시 9행(회수 칸 빈 칸·게시 칸 배지+파란 글씨·title) · 요약 줄 그대로 ·
  라이브 2027-01-04 게시위치 목록 1매(G-2026-W52-04) · 상세 요약·표 배지 · 2026-12-28 BM-261224-247 7매 · BM-261224-216 2매(7행 중 2행) · 인쇄 유지 · 콘솔 오류 0 · 공용 DB v323·해시 그대로(읽기 전용 · 비GET 0건).
- 증적 스크린샷: `evidence/r190/` (`local_*` · `live_*` — admin-docs 이어 게시 행·인쇄, admin-loc 2027-01-04·2026-12-28·인쇄).

