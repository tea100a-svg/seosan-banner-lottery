# r192 — 작업지시서 게시 완료 숨김 기본 + '게시 완료 보기' 체크박스 · 이어 게시 회수 칸 복원

2026-12-30. 김재봉 님 지시
- `"쪼코야, 작업 지시서에서 개시 완료된 목록, 숨김 기본으로 하고 개시 완료 보여줄지 체크박스 만들어 줘."` (음성 받아쓰기 — '개시'는 '게시'의 오타 · 계획서 r192 · `20261230r192`)
- `"그래도 있어야지, 내가 때든지 이어붙이든지 판단을 하지."` (09:32 — r190 에서 비운 이어 게시 줄의 회수 칸을 되살려 달라는 뜻)

> ① **게시 완료 숨김 기본** — 작업지시서(`admin-docs.html`)를 열면 계첨사진이 올라온 **`📷 게시완료` 자리(`phDone`)는 표에서 기본으로 숨김**입니다(`#woShowPhotoDoneChk` 「게시 완료 보기」 체크박스 기본 미체크 · `ui.woShowPhotoDone = false`).
>   숨긴 행은 아예 그리지 않으므로 **화면·인쇄(`body.print-wo` · `@media print`) 공통**입니다.
> ② **「게시 완료 보기」 체크박스** — `.bulkbar` 의 `#woAllChk`(빈 게시대 포함(전체)) 옆에 추가. 체크하면 게시 완료 자리까지 전부 보이고, 끄면 다시 숨깁니다. 상단 안내 문구에 한 줄 반영.
> ③ **숨기지 않는 예외** — ⚠️ **미입고**(`miss` · 이번 주 게시분이 아직 입고되지 않은 자리 — 게시대 전체 사진 매칭으로 `📷 게시완료` 가 붙었더라도 실제 설치는 안 된 자리)와 📦 **회수요청**(`returnRequested` · 별도 회수 요청이 걸린 철거 대상 현수막) 자리는 게시완료여도 숨기지 않습니다.
>   같은 자리에 **일반 철거(회수) 대상**이 남아 있어도(303행) 현장에서 전주 철거 + 금주 설치가 함께 끝나 게첨사진이 올라온 것이므로 숨깁니다.
> ④ **요약·묶음 분할·구분선 유지** — 상단 `철거(회수)`·`설치`·`설치 요약` 집계와 📦 묶음 분할 목표(전체 협회설치 매수)는 **전체 행 기준 그대로**입니다(숨긴 행도 누적 계산에 포함 · 경계가 숨긴 행에 닿으면 그 경계선은 표시하지 않음 — 보이는 행에 닿는 경계선만).
>   **게시동 굵은 구분선(`wo-dong-end`)은 보이는 행 기준으로 다시 계산**해 숨긴 행 때문에 선이 빠지거나 엉키지 않습니다. `#woInfo` 에 ` · 게시 완료 N건 숨김` 을 표시합니다.
> ⑤ **이어 게시(🔁) 회수 칸 복원** — r190 에서 빈 칸(`wo-cont-blank`)으로 비웠던 이어 게시 줄의 `회수 할 현수막` 두 칸에 **전주 현수막(`ct.app` — 광고내용·업체)** 을 다시 보여 주고, **`🔁 이어 게시(유지)` 배지 + 파란 글씨 `#1d4ed8` + 배경 `#f4f7fd` + `title="🔁 이어 게시(유지) <원문>"` + 한 줄 말줄임**을 붙입니다. 게시 칸의 `🔁 이어 게시` 표시(r190)와 `이어 게시 N매는 회수 제외` 요약은 그대로입니다.
>   전주 현수막에 📦 회수요청(`returnRequested`)이 겹치면 r186 보라 강조를 우선하고 `📦 회수요청` + `🔁 이어 게시(유지)` 태그를 함께 남깁니다.
> ⑥ 공용 DB `lottery_state` 는 건드리지 않았습니다(읽기 전용 검증). 캐시 버스터 `20261230r192` (전 페이지 33개 · `?v=` 97곳).
> ⑦ 검증은 실행 시점의 공용 DB 상태로 기대값을 계산합니다(현장 게첨사진 업로드로 게시완료 건수가 바뀌어도 따라감).

## 1) 숨김 로직 (`assets/app.js` · `renderWorkOrder()`)

```js
/* r192 — 게시 완료된 자리(📷 게시완료 · phDone)는 기본으로 숨긴다.
   · 체크하면(ui.woShowPhotoDone) 숨기지 않고 모두 표시한다.
   · ⚠️ 미입고(miss) · 📦 회수요청(ret · returnRequested) 자리는 게시완료여도 숨기지 않는다.
   · 같은 자리에 일반 철거(회수) 대상이 남아 있어도 게첨사진이 올라왔으면(전주 철거 + 금주 설치 완료) 숨긴다.
   · 요약(철거·회수 · 설치 · 설치 요약)과 묶음 분할 목표(전체 협회설치 매수 · 누적)는 전체 행 기준 그대로 —
     숨긴 행도 누적 계산에 포함하고, 경계가 숨긴 행에 닿으면 그 경계선은 그리지 않는다.
   · 게시동 굵은 구분선(wo-dong-end)은 보이는 행 기준으로 다시 계산. */
var showPhotoDone = !!ui.woShowPhotoDone;
var photoHiddenN = 0;
rows.forEach(function (r) {
  r.hide = !showPhotoDone && !!r.photo && !r.miss && !r.ret;
  if (r.hide) photoHiddenN += 1;
});
var vrows = rows.filter(function (r) { return !r.hide; });
if (photoHiddenN) $('#woInfo').textContent += ' · 게시 완료 ' + photoHiddenN + '건 숨김';
/* 게시동 구분선 — 보이는 행(vrows) 기준으로 lastOfDong 재계산 */
vrows.forEach(function (r, i) {
  var lastOfDong = (i === vrows.length - 1) || (vrows[i + 1].dong !== r.dong) || (vrows[i + 1].pid !== r.pid);
  ...
});
```

- 묶음 경계선(`r.marks`)은 **전체 `rows`** 의 협회설치 누적(`bCum · bTg` = `woInstallSummary().assoc.byDay` 의 등분 목표)으로 계산해 두고, 렌더링은 `vrows` 만 하므로 **숨긴 행에 닿는 경계선은 자연히 빠지고 보이는 행에 닿는 경계선은 전체 누적 자리 그대로** 남습니다.
- 보이는 행이 하나도 없으면 `tr.wo-empty-row` 안내 한 줄(`표시할 자리가 없습니다 — 게시 완료 N건은 숨김 상태입니다(게시 완료 보기를 체크하면 함께 보입니다).`)을 그립니다.
- 상태 — `ui.woShowPhotoDone: false`(기본값 · 새로고침하면 다시 게시 완료 숨김) · `#woShowPhotoDoneChk` change → `ui.woShowPhotoDone = !!this.checked; renderWorkOrder();` · 렌더 때 `$('#woShowPhotoDoneChk').checked = !!ui.woShowPhotoDone`.
- 검증 훅 — `SEOSAN_VERIFY.woSetShowPhotoDone(on)` · `woShowPhotoDoneChecked()` · `woRowPlan()`(마지막 렌더의 행 계획 — `pid · dong · code · day · assoc · photo · hide · ret · miss · cont · marks`).

## 2) 이어 게시 회수 칸 복원 (`assets/app.js` · `renderWorkOrder()`)

```js
var ctApp = ct ? (ct.app || null) : null;                    /* 전주 현수막 */
var ctRet = !!(ctApp && ctApp.returnRequested === true);     /* r186 회수요청 겹침 */
var ctTxt = ctApp ? (ctApp.text || '') : '';
var ctAdv = ctApp ? advOfApp(ctApp) : null;
var ctNmTxt = ctAdv ? (ctAdv.name || '') : '';
var ctCellCls = 'wo-cell' + (ctApp ? ' wo-cont-cell' : ' blank') + (ctRet ? ' wo-ret-cell' : '');
var ctRmTag = (ctRet ? '<span class="wo-ret-tag">📦 회수요청</span>' : '') + (ctApp ? '<span class="wo-cont-badge">🔁 이어 게시(유지)</span>' : '');
var rmCells = ct
  ? '<td class="' + ctCellCls + '" title="' + esc('🔁 이어 게시(유지) ' + ctTxt) + '">' + (ctApp ? ctRmTag + esc(ctTxt) : '') + '</td>' +
    '<td class="' + ctCellCls + '" title="' + esc('🔁 이어 게시(유지) ' + ctNmTxt) + '">' + (ctApp ? '<span class="co">' + esc(ctNmTxt) + '</span>' : '') + '</td>'
  : ...(일반 회수 칸 그대로 — r186 📦 회수요청 보라 강조 포함)...
rows.push({ ..., cont: !!ct, ret: (rmReq || ctRet), ... });
```

- r190 의 `wo-cont-blank`(빈 칸) 마크업은 폐기 — 회수 두 칸에 전주 현수막이 들어가고 `tr.wo-row-cont` 행 규칙으로 **파란 글씨 `#1d4ed8`**, `td.wo-cont-cell` 로 **배경 `#f4f7fd`**.
- 게시 칸(광고내용·업체)의 `🔁 이어 게시` 배지·파란 글씨(r190)는 그대로. `📷 게시완료`(r188) · `⚠️ 미입고`(r183) · `직접설치` 배지와 공존합니다.
- r186 `📦 회수요청` 이 겹치면(`ctRet`) `td.wo-ret-cell` 을 함께 붙여 r192 CSS 의 `td.wo-cont-cell.wo-ret-cell` 규칙(보라 `#5b21b6` · 배경 `#f3e8ff`)이 우선하고 두 태그가 함께 남습니다. `ret` 도 참이 되어 기본 숨김에서 빠지지 않습니다.

## 3) CSS (`assets/style.css` 맨 아래 r192 절)

- `#woTable tbody tr.wo-row-cont > td.wo-cont-cell.wo-ret-cell` — 이어 게시 + 회수요청 겹침: 배경 `#f3e8ff` · 글씨 `#5b21b6` · 굵기 800 · `.wo-cont-badge` 보라 테두리/배경(`#c4b5fd` / `#ede9fe`) · 인쇄(`body.print-wo`)에도 같은 규칙.
- `#woTable tbody tr.wo-empty-row > td` — 보이는 행이 없을 때 안내 한 줄(가운데 · `#5b7291`).
- r190 규칙(`td.wo-cont-cell` 배경 `#f4f7fd` · `.wo-cont-badge` 파랑 · 인쇄)과 r186·r183·r185·r188 규칙은 그대로.

## 4) HTML (`admin-docs.html`)

- `.bulkbar` — `#woAllChk` 라벨 바로 뒤에
  `<label class="check" style="margin:0;padding:5px 9px;border:0;background:transparent;font-size:12px"><input type="checkbox" id="woShowPhotoDoneChk"> <span>게시 완료 보기</span></label>`
- 상단 안내 문구 — 이어 게시 설명을 `회수 할 현수막 칸에 전주 현수막이 🔁 이어 게시(유지) 배지 + 파란 글씨로, 게시 할 현수막 칸에 🔁 이어 게시 배지 + 파란 글씨로 표시되고(철거 대상 아님)` 로 고치고, 끝에
  `게시 완료 보기는 기본으로 꺼져 있어 계첨사진이 올라온 📷 게시완료 자리를 표에서 숨기고, 체크하면 함께 보여 줍니다(📦 회수요청·⚠️ 미입고 자리는 그대로 표시).` 한 줄을 더했습니다.

## 5) 검증 결과

- (아래 「6) 검증」 결과로 채움)

## 6) 검증

- 로컬: `python3 seosan-banner-lottery/multipage/verify_r192.py`
- 라이브: `python3 seosan-banner-lottery/_deploy/verify_live_r192.py`
