# r178 — 게시위치 자리별 미입고(부족) 체크 · 부분입고 표시

2026-12-26. 김재봉 님 지시 —
- `#57136` "현수막 입고 확인 했는데 실수로 한장 덜가지고 온건 어뜨케할까?"
- `#57141` "내가 체크해줘야 나 없을때 사무실 직원들이 챙겨주잖아." → `#57155` 승인("이경영")

> 현장에서 입고확인(`delivered: true`)을 누른 뒤 실수로 1장 덜 가져온 경우, 김재봉 님이 자리별로 **⚠️ 미입고** 를 표시해 두면
> 사무실 직원들이 홈페이지(**게시위치**·**현수막 입고** 화면)에서 어느 건의 어느 자리가 덜 왔는지 바로 보고 챙길 수 있습니다.

## 1) 데이터 모델 (`assets/app.js`)

- 각 신청 건 `a.missingSlots` — 선택 배열. 값은 설치코스 행의 키 **`pid + ':' + slot(단수)`** (예: `['P03:1', 'P41:D5']` — 게시대 P03 의 1단, 게시대 P41 의 D동 5단).
  - r174 열 순서의 `입고확인` 행이 곧 이 자리입니다. (단일 동 게시대는 `P06:5`, 여러 동 게시대는 `P17:A4`처럼 붙습니다.)
- 헬퍼: `locSlotKeyOf(r)` · `locMissingKeysOf(a)` · `locMissingRowsOf(a)` · `locMissingN(a)` · `locMissingPlaceTxt(a)`.
  - `locMissingRowsOf(a)` 는 `a.delivered === true` 일 때만 `locRowsOf(a)` 행 중 `missingSlots` 에 있는 행을 돌려줍니다(입고 전에는 미입고 없음).
- **`toggleLocSlotMissing(appId, slotKey)`** — 새 함수
  - `a.missingSlots` 에 `slotKey` 가 있으면 제거(해제), 없으면 추가(미입고 표시). 0개가 되면 `delete a.missingSlots`.
  - `audit('입고', a.id + ' ' + a.company + ' ' + slotLabel + ' 자리 미입고 ' + (on ? '표시' : '해제'))` 기록(`slotLabel = locPlaceTxt(row)` — 예: `국립농산물품질관리원5단`) 후 `save(); renderLoc();`.
  - 권한: **게시위치 화면 권한** `canSeePage('loc')` (마스터는 항상 허용 · 협회직원 등 게시위치 탭이 보이는 사용자면 체크 가능). 권한이 없으면 토스트 안내 후 변경 없음. 입고 확인 전(`!a.delivered`)이면 먼저 입고확인을 하라는 안내 후 변경 없음.
- **`toggleLocDelivered(id)`** — 입고 확인 해제(`a.delivered = false`) 시 `delete a.missingSlots` 로 깔끔히 정리. `confirmDeliver()` 도 새 입고확인 때 `delete a.missingSlots`.

## 2) 게시위치 오른쪽 설치코스 표 (`#locDetail` · `renderLocDetail()`)

- `a.delivered === true` 인 건의 각 행(자리) 마지막 칸(`입고확인`, 폭 `122px → 176px` · 모바일 600px 이하 `112px`):
  - 미입고가 아닌 자리: `입고완료` 초록 배지 옆에 작고 누르기 쉬운 **`⚠️ 미입고`** 토글 버튼
    `<button class="btn xs loc-miss-btn" type="button" data-locmissing="appId|slotKey" aria-pressed="false">⚠️ 미입고</button>`
  - 미입고 자리: 그 행 전체에 연한 주황빛 경고 배경 **`.loc-row-missing td{background:#fff0e4}`** + 왼쪽 3px `#d97706` 경계선,
    게시장소 옆 `⚠️ 미입고` 글자(`.loc-miss-mark`), 마지막 칸에 **`⚠️ 미입고(부족)`** 빨간 배지 버튼(클릭 시 해제 · `.loc-miss-btn.on` · `aria-pressed="true"`).
    (`입고완료` 배지·토글 대신 배지가 표시됩니다.)
  - 상세 머리말: `⚠️ 미입고 N매` 표시.
- 이벤트 위임: `[data-locmissing]` 을 클릭 선택자에 추가 — `appId|slotKey` 를 나눠 `toggleLocSlotMissing` 호출.
- 인쇄(`body.print-loc`): 미입고 행 경고 배경 · `⚠️ 미입고(부족)` 배지 · `⚠️ 미입고` 글자 유지, 일반 행의 `⚠️ 미입고` 토글(`.loc-miss-btn:not(.on)`)만 숨김.
- r176/r177 5줄 구분선(`tr.loc-row-5` · `3px solid #0f172a`)은 미입고 행에서도 그대로 공존(`loc-row-5 loc-row-missing`).
- 버튼은 작은 공용 크기 `.btn.xs`(padding 3px 7px · font-size 10.5px).

## 3) 왼쪽 광고건 목록(`#locList`) · 「미입고」 필터 · 진행률(`locProgress()`)

- **왼쪽 목록 카드** — `a.delivered && missingN > 0` 이면 초록 `입고` 배지 대신 주황 **`부분입고 · N매 미입고`** 배지(`.tag.partial` · `.loc-item.is-partial` · `data-locmissingn="N"`),
  보조 줄에 `⚠️ 자리명`(미입고 자리가 여러 개면 쉼표로).
- **`⚠️ 미입고 N` 필터 칩** — `#locDayChips` (전체·월요일·화요일·수요일) 옆에 추가(`data-locmissfilter="1"` · `ui.locMissOnly`).
  - 켜면 **아직 입고하지 않은 건(`!a.delivered`, 배정 완료 · `SEAT_STATUS`)** + **부분입고(`missingN > 0`) 건**을 함께 보여 줍니다.
  - `#locCount` 에 `· ⚠️ 미입고만` 표시. 완전히 입고된 건은 빠집니다.
  - `locMissedCount()`(상단 `미입고 N건` · 칩 숫자)도 부분입고 건을 미입고로 함께 셉니다.
- **`locProgress()` 입고 매수 차감**
  - `a.delivered === true` 인 건은 `rows.length - 미입고 매수` 만큼만 `out.deliv.rows` 에 더합니다 (10매 중 1매 미입고 → 9매 입고).
  - 완전히 입고된 건만 `out.deliv.apps` 에 세고, 부분입고는 **`out.partial = {apps, rows}`** 로 따로 집계. 요일별 `byDay[요일].deliv` 도 미입고 행을 뺍니다.
  - `delivRowPct = deliv.rows / rows`, `delivPct = deliv.apps / apps` 그대로.
  - 표시: `#locProgress` 입고 줄 `입고 확인 247 / 424매 (58.3%) · 41 / 67건 · ⚠️ 부분입고 1건 (1매 미입고)`,
    플로팅 바 `#locFloatBar` `입고 58.3% (247/424매) ⚠️ 부분입고 1건`,
    `#locInfo` `… · 미입고 26건 (부분입고 1건 · 1매 미입고) · …`, `#locCount` `미입고 현수막 26건 (부분입고 1건) · …`.

## 4) 입고 화면 (`admin-deliver.html` · `renderDeliver()`)

> 과제 문서에 `admin-receive.html` / `renderReceive()` 로 적혀 있었으나, 실제 입고 화면 파일은 **`admin-deliver.html`**, 렌더 함수는 **`renderDeliver()`** 입니다(현수막 입고 화면).

- `missingN > 0` 인 입고완료 건은 `입고` 칸에 빨간 **`부분입고`** 배지 + **`(N매 미입고: 자리명…)`** 글씨 (예: `부분입고 (1매 미입고: 국립농산물품질관리원5단)`).
- `#deliverInfo` 안내 줄: `입고 확인 N건 · 부분입고 1건 (1매 미입고) · …` — 완전히 입고된 건만 `입고 확인` 건수에 셉니다.

## 5) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261226r177` → **`20261226r178`**. `admin-loc.html` 안내 문구에 자리별 `⚠️ 미입고` 토글 설명 한 줄 추가.

## 6) 검증

### 로컬 `verify_r178.py` — 52/52 PASS (Chromium · 로컬 서버 · 공용 DB 읽기 전용 주입 · 2026-12-28 주차 67건 424매 · 비GET 차단 메모리 상태 테스트)
- 아래 수치는 **version 260**(입고 49/67건 · 304/424매 · 부분입고 0 · 미입고 18건) 기준 — 대상 **한도광고(BM-261224-229) 22행** · 완전 입고 건 서산광고기획 · 입고 전 건 명함천국. 기대값을 상태에서 계산하므로 사용자가 현장에서 입고확인을 계속 저장해 상태가 바뀌어도 그대로 통과합니다.
- **재실행 — version 277**(이번 회차 67건 424매 모두 입고완료 · 입고 424/424매 · 미입고 0건)에서도 **52/52 PASS**: 대상 바우광고(BM-261224-198) 30행 · 완전 입고 건 한도광고 · 입고 전 건 없음(건너뜀) · 입고 424→423매 · 67→66건 · 부분입고 1건 1매 · 「미입고」 필터 1건 · 입고 화면 77→76건 + `부분입고 1건 (1매 미입고)` · **version 277 그대로 · state 해시 그대로**. (증적 `local_*.png`·`local_verify_r178.log` 는 이 재실행 기준)
- 정적 14: 캐시 버스터 33개/97곳 `20261226r178` · 구버전 0 · app.js 헬퍼(`locSlotKeyOf`·`locMissingKeysOf`·`locMissingRowsOf`·`locMissingN`) · `toggleLocSlotMissing`(audit · `canSeePage('loc')` · 입고 전 가드) · `toggleLocDelivered`/`confirmDeliver` missingSlots 정리 · `data-locmissing`·`⚠️ 미입고`·`⚠️ 미입고(부족)`·`loc-row-missing` · `locProgress` partial 차감 · 목록 배지(`부분입고 · N매 미입고`)·「미입고」 필터(`data-locmissfilter`·`ui.locMissOnly`) · 진행률/플로팅 바/요약 문구 · `admin-deliver` 부분입고 · 검증 훅 · `style.css` r178 규칙(`#fff0e4` 경고 행 · `.loc-miss-btn(.on)` · `.btn.xs` · `.tag.partial` · `.loc-miss-mark` · `.lp-partial` · `.lfb-p-miss` · `.dlv-miss`)·입고확인 열 176px(모바일 112px)·인쇄 규칙·r177 5줄 구분선/요일 배경 유지 · README r178 절 · `docs/releases-r178.md`.
- 동작 38:
  - **기준** — `locProgress` 독립 계산 일치(67건 · 424매 · 입고 304/424매 71.7% · 49/67건 · 부분입고 0/0 · 미입고 18건) · 「⚠️ 미입고 18」 필터 칩 · 목록 67건 · 완전 입고 건 「입고」 태그.
  - **입고완료 건(한도광고 · 22행)** — 모든 행 `입고완료` 배지 + `⚠️ 미입고` 토글 · 키 22개 모두 `pid:slot` · `data-locmissing="appId|slotKey"` · 버튼·배지가 칸(176px) 안에 한 줄 · 5번째 행 loc-row-5 3px `#0f172a` · 일반 행 1px `#e2e8f2` · 요일 배경 유지.
  - **첫 자리 클릭** — `a.missingSlots=[P01:B5]` · audit `BM-261224-229 한도광고 의료원사거리B5 자리 미입고 표시` · 1번 행 **loc-row-missing**(요일 클래스 유지) · 모든 칸 배경 `rgb(255, 240, 228)` `#fff0e4` · 왼쪽 3px `#d97706` · `⚠️ 미입고(부족)` 빨간 배지(`aria-pressed=true`) · 게시장소 옆 ⚠️ 미입고 글자 · 입고완료 배지·토글 없음 · 다른 행은 그대로 · 머리말 `⚠️ 미입고 1매`.
  - **진행률 차감** — 입고 매수 **304 → 303매**(-1) · 입고 건수 **49 → 48건**(-1) · 부분입고 **1건 1매** · 월요일 입고 -1 · 퍼센트 71.5% / 71.6% 독립 계산 일치.
  - **표시** — `#locProgress` `입고 303 / 424매 (71.5%)` · `48 / 67건 · ⚠️ 부분입고 1건 (1매 미입고)` · `#locFloatBar` `입고 71.5% (303/424매)` + `⚠️ 부분입고 1건` · `#locInfo` `미입고 19건 (부분입고 1건 · 1매 미입고)` · `#locCount` `미입고 현수막 19건 (부분입고 1건)` · 칩 `⚠️ 미입고 19` · 왼쪽 카드 `부분입고 · 1매 미입고`(`.tag.partial` · `.is-partial` · `data-locmissingn=1`) + `⚠️ 의료원사거리B5`.
  - **5번째 행 추가 미입고** — `loc-row-5 loc-row-missing` 공존(구분선 3px `#0f172a` 유지 · 경고 배경) · 입고 매수 302매(-2) · `부분입고 1건 (2매 미입고)` · 카드 `부분입고 · 2매 미입고` + 두 자리명 → 재클릭 해제 시 303매 · 1개 복귀.
  - **「미입고」 필터** — 켜면 목록 19건(독립 계산 19건) · 부분입고 건 한도광고 포함 · 입고 전 건 포함 · 완전 입고 건 서산광고기획 제외 · 칩 active · `#locCount` `⚠️ 미입고만` → 끄면 67건 복귀.
  - **인쇄 상태** — 미입고 행 경고 배경 `rgb(255, 240, 228)` 유지 · `⚠️ 미입고(부족)` 배지 · ⚠️ 미입고 글자 보임 · 일반 행 토글 숨김(입고완료 배지 유지).
  - **다시 불러온 화면(메모리 상태 주입)** — 상태의 `missingSlots` 로 부분입고 재현(입고 303매 · 부분입고 1건 1매 · 1번 행 경고·배지 · 목록 배지 · 칩 `⚠️ 미입고 19`).
  - **입고 화면(admin-deliver.html)** — 안내 `입고 대기 18건 · 입고 확인 58건 · 부분입고 1건 (1매 미입고) · 미입고 반려 0건`(기준 59건 → 58건) · 대상 행 `부분입고 (1매 미입고: 의료원사거리B5)` 빨간 배지(`b-red`) · 다른 입고 건은 `입고 확인` 그대로.
  - **재클릭 해제** — `missingSlots` 삭제(has False) · audit `… 의료원사거리B5 자리 미입고 해제` · 입고 304매 · 49건 · 부분 0 원복 · 목록 배지 `입고` · 부분입고 문구 사라짐 · 칩 `⚠️ 미입고 18`.
  - **입고 확인 해제** — delivered=false · `missingSlots` 정리 · 진행률에서 그 건 22매 통째로 빠짐(282매 · 48건 · 부분 0) · 행은 `📦 입고확인`만 · 입고 전 건 미입고 표시 거부(null) → 다시 입고확인 시 304매 · 49건 · 부분 0 복귀.
  - **권한** — 게시위치 권한 없는 협회직원(`rolePermissions.proxy_staff.loc=false`)은 미입고 표시 거부(null · 변경 없음) · 마스터 복귀 후 허용(True) → 원복.
  - **입고 전 건(명함천국 · 21행)** — `📦 입고확인` 버튼만 · ⚠️ 미입고 토글·경고 행 없음.
  - **모바일 390px** — 22행 · 미입고 1번 행 경고 배경 · `⚠️ 미입고(부족)` 배지 · 버튼이 칸 안에 들어감 · 가로 넘침 390.
  - 콘솔 오류 0(데스크톱·다시 불러온 화면·입고 화면·모바일) · 비GET 요청 차단 32건(PATCH·POST) · **version 260 → 270 은 사용자 쪽 저장**(브라우저 비GET 전부 차단해 우리 쓰기 0 · state 해시 8cc2e95dbe10→ce929d0a8b8f).
- 증적: `seosan-banner-lottery/evidence/r178/` — `local_admin-loc_r178_miss1.png` · `local_admin-loc_r178_reload.png` · `local_admin-deliver_r178_partial.png` · `local_admin-loc_r178_mobile.png` · `local_verify_r178.log`.

### 라이브 `verify_live_r178.py` — 39/39 PASS (GitHub Pages · version 277 그대로 · state 해시 그대로)
- 실행 시점 상태: **version 277** — 이번 회차 67건 424매 모두 입고완료(입고 424/424매 · 67/67건 · 미입고 0건) · 대상 **바우광고(BM-261224-198) 30행** · 완전 입고 건 한도광고 · 입고 전 건 없음(모두 입고완료 → 그 항목은 '건너뜀'으로 통과, 입고 전 미입고 표시 가드는 입고 확인 해제 단계에서 확인).
- 배포 `app.js` — r178 자리별 미입고 함수·토큰(`locSlotKeyOf` · `locMissingRowsOf` · `toggleLocSlotMissing` · `canSeePage('loc')` · audit · `data-locmissing` · `loc-row-missing` · `partial` 차감 · `data-locmissfilter` · admin-deliver 부분입고) · r177 기능 유지.
- 배포 `admin-loc.html` · `admin-deliver.html` · `style.css` — `?v=20261226r178` · 안내 문구(⚠️ 미입고) · `tr.loc-row-missing` 경고 배경 `#fff0e4` · `.loc-miss-btn(.on)` · `.btn.xs` · `.tag.partial` · 입고확인 열 176px · 인쇄 규칙 · r177 5줄 구분선 유지.
- 라이브 기준 진행률 독립 계산 일치(67건 · 424매 · 입고 424/424매 100.0% · 67/67건 · 부분 0) · 「⚠️ 미입고 0」 칩 · 목록 67건 · 완전 입고 건 한도광고 「입고」 태그.
- 라이브 입고완료 건(바우광고 · 30행) — 모든 행 `입고완료` + `⚠️ 미입고` 토글(키 30개 모두 `pid:slot`) · 5번째 행 loc-row-5 3px `#0f172a` · 일반 행 1px `#e2e8f2` · 요일 배경 유지.
- 클릭 — `missingSlots=[P01:C1]` · audit `BM-261224-198 바우광고 의료원사거리C1 자리 미입고 표시` · 1번 행 **loc-row-missing** 경고 배경 `rgb(255,240,228)` · 왼쪽 3px `#d97706` · `⚠️ 미입고(부족)` 배지 · **입고 424 → 423매(-1) · 67 → 66건(-1) · 부분입고 1건 1매** · 99.8% / 98.5%.
- `#locProgress` `입고 423 / 424매 (99.8%)` · `66 / 67건 · ⚠️ 부분입고 1건 (1매 미입고)` · `#locFloatBar` `입고 99.8% (423/424매)` + `⚠️ 부분입고 1건` · `#locInfo` `미입고 1건 (부분입고 1건 · 1매 미입고)` · `#locCount` `미입고 현수막 1건 (부분입고 1건)` · 칩 `⚠️ 미입고 1` · 카드 `부분입고 · 1매 미입고` + `⚠️ 의료원사거리C1`.
- 5번째 행 추가 미입고 — `loc-row-5 loc-row-missing` 공존 · 입고 422매(-2) · `부분입고 1건 (2매 미입고)` → 재클릭 해제 423매 · 1개 복귀.
- 「미입고」 필터 켜기 — 목록 1건(부분입고 바우광고만) · 완전 입고 건 한도광고 제외 · 칩 active · `⚠️ 미입고만` → 끄면 67건 복귀.
- 인쇄 상태 — 미입고 행 경고 배경 · `⚠️ 미입고(부족)` 배지 · ⚠️ 미입고 글자 유지 · 일반 행 토글 숨김(입고완료 배지 유지).
- 다시 불러온 화면(메모리 상태 주입) — 상태의 `missingSlots` 로 부분입고 재현(입고 423매 · 부분입고 1건 1매 · 1번 행 경고·배지).
- 입고 화면(`admin-deliver.html`) — `입고 대기 0건 · 입고 확인 76건 · 부분입고 1건 (1매 미입고) · 미입고 반려 0건`(기준 77건 → 76건) · 바우광고 행 `부분입고 (1매 미입고: 의료원사거리C1)` 빨간 배지 · 한도광고는 `입고 확인`.
- 재클릭 해제 — `missingSlots` 삭제 · audit `… 의료원사거리C1 자리 미입고 해제` · 424매 · 67건 · 부분 0 원복 · 목록 배지 `입고`.
- 입고 확인 해제 — delivered=false · `missingSlots` 정리 · 그 건 30매 통째로 빠짐(394매 · 66건) · 입고 전 미입고 표시 거부(null) → 다시 입고확인 시 424매 · 67건 복귀.
- 권한 — 게시위치 권한 없는 협회직원은 미입고 표시 거부(null · 변경 없음) · 마스터 복귀 후 허용(True) → 원복.
- 모바일 390px — 30행 · 미입고 1번 행 경고 배경 · `⚠️ 미입고(부족)` 배지 · 버튼 칸 안 · 가로 넘침 390.
- 콘솔 오류 0(데스크톱 · 다시 불러온 화면 · 입고 화면 · 모바일) · 비GET 요청 차단 32건(PATCH·POST) · **공용 DB version 277 그대로 · state 해시 그대로** (우리 쓰기 0).
- 증적: `seosan-banner-lottery/evidence/r178/` — `live_admin-loc_r178_miss1.png` · `live_admin-loc_r178_reload.png` · `live_admin-deliver_r178_partial.png` · `live_admin-loc_r178_mobile.png` · `live_verify_r178.log`.



## 7) 변경 파일

- `multipage/assets/app.js` — `locSlotKeyOf` · `locMissingKeysOf` · `locMissingRowsOf` · `locMissingN` · `locMissingPlaceTxt` · `toggleLocSlotMissing` · `toggleLocDelivered`(해제 시 정리) · `confirmDeliver`(정리) · `locApps`(미입고 필터) · `locProgress`(partial · 차감) · `renderLocProgress` · `renderLocFloat` · `locMissedCount` · `renderLoc`(칩·요약·목록 배지) · `renderLocDetail`(자리별 토글·경고 행) · `renderDeliver`(부분입고 표시) · 클릭 위임(`[data-locmissing]` · `[data-locmissfilter]`) · 검증 훅(`locSlotKeyOf` · `locDeliverToggle` · `locMissingToggle` · `locMissingState` · `locMissFilter` · `locMissedCount` · `locPartialOf`)
- `multipage/assets/style.css` — `.btn.xs` · `.loc-miss-btn(.on)` · `tr.loc-row-missing td` · `.loc-miss-mark` · `.loc-miss-head` · `.tag.partial` · `.loc-item.is-partial` · `.li-miss` · `.lp-partial` · `.lfb-p-miss` · `.dlv-miss` · 입고확인 열 176px(모바일 112px) · 인쇄 규칙
- `multipage/admin-loc.html` — 안내 문구 한 줄 · 캐시 버스터
- `multipage/*.html` (33개) — 캐시 버스터 `20261226r178`
- `multipage/README.md` · `multipage/docs/releases-r178.md` · `multipage/verify_r178.py` · `multipage/verify_live_r178.py` (+ `_deploy/` 동기화)
