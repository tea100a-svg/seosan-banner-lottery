# r201 — 이어 게시는 설치(게시) 매수에서 제외 · 저단(L01~L32)은 항상 집계에 포함

2026-12-31. 김재봉 님 지시 — 라이브 `admin-docs.html` 작업지시서 `2027-01-04` 주차를 보며
`"이어게시공문은 카운트 하면 안되지.. 이미 걸려 있잖아 그리고 저단도 수량에 포함 해야지.. 나중에 금액이 안 맞잖아"` (#66880) → `"ㅇㅋ"` (#66891).

## 무엇이 바뀌었나 (한 줄)

- 작업지시서의 **설치(게시)** 매수에서 **🔁 이어 게시(전주에 걸린 그대로 유지)** 를 뺀 **실제 새로 설치할 매수** 를 셉니다.
  저단(L01~L32)은 `#woLowChk`(저단 게시대 포함)가 꺼져 있어도 **수량·금액 집계에 항상 포함**됩니다(체크박스는 표에 줄을 보여 줄지만 고릅니다).

## 변경

1. **`assets/app.js` `woData(week)`**
   - 전주 게시분과 이번 주 `post[pid]` 항목을 1:1 매칭(같은 현수막 `woSameBanner` · 같은 자리)해 `postMatched[pid][j]` 로 표시하고, 이미 매칭된 항목은 다시 매칭하지 않습니다(중복 매칭 방지).
   - 반환에 **`postNew`**(매칭 안 된 = 실제 새로 걸 현수막) · **`postCont`**(이어 게시된 `post` 항목들) · **`postContTotal`** 추가 — `continuing` == `postContTotal` (1:1).
   - `d.post` 자체는 표 렌더링(`slotPlan` · 🔁 이어 게시 배지 · 유지 표시)과 호환을 위해 그대로 둡니다.
   - 고장 게시대(`p.broken`) 제외 시 `postNew` · `postCont` · `postMatched` 도 같이 지우고 `contN`/`postContTotal` 을 그만큼 줄입니다.
2. **`renderWorkOrder()` · `woInstallSummary(d)`**
   - `pc = woCounts(d.postNew)` → `#woInfo`(이번 회차 배정 N매) · `#woLines` `· 설치(게시) : 총 N매 ( 월 .., 화 .., 수 .. )` · 고장·제외 안내가 모두 이어 게시 제외 기준.
   - **`woPostContNote(d, pc)`** 추가 — 설치(게시) 줄 뒤 `· 🔁 이어 게시 N매는 설치 제외 (전체 배정 M매 중)` (`M = pc.total + d.postContTotal`) — 회수 줄의 `woContNote` 와 대칭.
   - `woInstallSummary(d)` 가 `d.postNew` 를 집계(참고 필드 `cont` · `allTotal` 추가) → `#woSumLine`(`총 N매 설치 / 협회설치 : ... / 직접설치 : ...`) · `#woSplitFloat`(6·5·4·3등분 묶음 분할표) · `woBundleTargets` 가 모두 실제 신규 설치 매수 기준(저단 포함 · 이어 게시 제외).
   - `bCum` 누적 루프의 `r.assoc` = `!!(pa && pm && pm.k !== 'direct' && !ct)` — 이어 게시 자리는 누적에서 제외 → 표 안 `📦 묶음 경계선` 과 `#woSplitFloat` 목표 매수가 100% 일치.
   - `directItems` · `pendItems` 를 `plist` 루프가 아니라 `woInstallSummary(d)`(`sm.direct.total` · `sm.pending`)에서 읽어 `#woLowChk` 가 꺼져 있어도 저단의 직접설치·입고전 건수가 빠지지 않음.
   - 작업지시서 표 본문 행의 이어 게시 표시(회수 칸 `🔁 이어 게시(유지)` · 게시 칸 `🔁 이어 게시` 파란 배지, r190/r192)는 그대로.
3. **`locProgress()` (`assets/app.js`) · `admin-loc.html`**
   - `contRows`(이어 게시 매수 — `locContinueKeysOf` 기준, 요일별 `byDay[d].cont` 포함) · `newRows = rows − contRows` 추가.
   - `contRows > 0` 이면 `#locInfo` · `#locProgress` 머리줄 · `#locFloatBar` 에 `· 실제 설치 N매 (이어 게시 K매 제외)` 병기. 기존 퍼센트·입고·E.T.A. 계산(r172/r178/r177)은 그대로(분모 `pg.rows` 유지).
4. **저단 누락 점검 — `drawResultSheetHTML` (약 20700행)**
   - 추첨결과 A4 ① 게시대별 당첨 배정의 `placementById(pl.pid)` → **`boardById(pl.pid)`** — 저단 배정이 `L31` 같은 PID 대신 게시대 이름(`저)테크노밸리`)으로 나옵니다.
   - 그 밖에 저단이 수량·금액 계산에서 빠지는 곳은 없었습니다 — `woData` · `woCounts` · `woInstallSummary` · `locRowsOf` · `locProgress` 는 `boardById`, `sheetFeeOf` · `awardedOf` 는 `awardedPlaces`(L 포함), `weekStatsOf` 는 공문 매수에 `awardedOf` 를 더해 저단 포함(일반 배정 `weekAwardedOnPlaces` 는 주석대로 일반 게시대 575면 기준).
   - **표시 한정으로 남긴 것**: `ledgerSheetHTML`(접수대장 A4)의 1·2·3지망 칸과 `placeNamesTxt` 는 `placementById` 라 저단 지망이 `—` 로 보입니다(공개 화면과 공용이라 이번 범위에서 바꾸지 않았습니다).
5. **안내 문구**
   - `admin-docs.html` — `설치 요약 한 줄(🔁 이어 게시 제외 = 실제 설치 매수 · 저단 항상 포함)` · `설치 매수에서도 제외` · `설치(게시)·설치 요약·📦 묶음 분할표도 이어 게시를 뺀 실제 새로 설치할 매수 기준` · `#woLowChk` 라벨 `저단 게시대 포함 (표시만 · 집계 항상 포함)`.
   - `admin-loc.html` — `진행률 요약에는 이어 게시를 뺀 실제 설치 N매 (이어 게시 K매 제외)를 함께 보여 줍니다.`

## 바꾸지 않은 것

- 공용 DB `lottery_state` — 읽기만 했습니다(전후 version 404 · state hash 동일).
- 이어 게시 판정 기준(`woSameBanner` · 전주 게시분 · 같은 자리) · 회수 규칙 · 게시 완료 숨김(r192~r195) · 회수요청 보라(r186) · 원클릭 완료(r195) · 별지1호서식(r198/r199) · 게시위치 `단` 제거(r200).
- r192~r195 검증 스크립트의 옛 기대값(예: `2026-12-28` 424매·417매)은 r201 이전 기준입니다(이번 릴리스는 415매·417매).

## 캐시 버스터

- **`20261231r200 → 20261231r201`** — 32개 HTML(`style.css?v=` · `app.js?v=`) · `assets/app.js` `EXCEL_SEED_SRC` · 배경 이미지 URL `assets/form-byeolji1.jpg?v=20261231r201`.

## 검증 (2026-12-31 · 공용 DB 읽기 전용)

- `python3 verify_r201.py` 로컬 **43/43 PASS** · `python3 verify_live_r201.py` 라이브 **16/16 PASS** — 릴리스 커밋 `ee2e4df` · Pages 배포 런 `52954037374` success.

| 게첨 주 | 전체 배정 | 이어 게시(설치 제외) | 실제 설치 | 회수 |
|---|---|---|---|---|
| 2027-01-04 | 365 (월 154 · 화 135 · 수 76) | 19 (월 14 · 화 5 · 수 0) — 군소음 14 · 민방위 5 | **346 (월 140 · 화 130 · 수 76)** | 405 (월 163 · 화 151 · 수 91) = 424 − 19 |
| 2026-12-28 | 424 (월 177 · 화 156 · 수 91) | 9 (월 2 · 화 6 · 수 1) — 해맞이행사 7 · 트리븐 2 | **415 (월 175 · 화 150 · 수 90)** | 417 (월 168 · 화 156 · 수 93) |
| 2026-12-21 | 426 (월 170 · 화 162 · 수 94) — 저단 11 포함 | 14 (월 12 · 화 1 · 수 1) | **412 (월 158 · 화 161 · 수 93)** — 저단 11 그대로 | 420 (월 156 · 화 155 · 수 109) — 저단 회수 16 포함 |

- **2027-01-04** — `#woInfo` `이번 회차 배정 346매 · 회수 405매` · `#woLines` `설치(게시) : 총 346매 ( 월 140매, 화 130매, 수 76매 ) · 🔁 이어 게시 19매는 설치 제외 (전체 배정 365매 중)` · `회수 제외 (전주 게시 424매 중)` · `#woSumLine` `총 346매 설치 / 협회설치 : 346매 ( 월 140매, 화 130매, 수 76매 ) / 직접설치 : 0매 ( 월 0매, 화 0매, 수 0매 )` · `#woSplitFloat` `협회설치 · 월 140매 · 화 130매 · 수 76매`.
- 표 안 `🔁 이어 게시` 19행 유지(회수 칸 `🔁 이어 게시(유지)` · 게시 칸 `🔁 이어 게시` · 파랑 rgb(29, 78, 216)) · `data-wo-assoc` 346행(월 140 · 화 130 · 수 76) · **📦 묶음 경계 6·5·4·3등분 모두 요일별 최종 누적 == 목표 == `sm.assoc.byDay`, `#woSplitFloat` 표 최종행 140/130/76** · 인쇄(`body.print-wo`) 🔁 19행·협회 346행 유지.
- **2026-12-28** — `#woInfo` `이번 회차 배정 415매 · 회수 417매` · `#woSumLine` `총 415매 설치 / 협회설치 : 415매 ( 월 175매, 화 150매, 수 90매 )` · `🔁 이어 게시 9매는 설치 제외 (전체 배정 424매 중)` · 표 🔁 9행 · 협회 415행 · 저단 회수 11매(L05·L16·L17·L19·L21·L22·L23·L24·L25·L30·L31) 포함, `#woLowChk` OFF/ON 요약·행 수 불변(저단 줄만 +11).
- **2026-12-21 (저단 11매)** — `#woInfo` `이번 회차 배정 412매 · 회수 420매` · `설치(게시) : 총 412매 ( 월 158매, 화 161매, 수 93매 )` · 저단 11매(L05·L16·L17·L19·L21·L22·L23·L24·L25·L30·L31)가 `post`·`postNew` 에 그대로 · `#woLowChk` OFF/ON 요약·줄 안내·`#woSumLine` 불변(표 행만 +). 「게시 완료 보기」 ON: 저단 OFF 450행·협회 401행 → 저단 ON 470행(저단 20줄)·협회 412행 == `sm.assoc.total` · 저단 ON 5등분 최종 누적 158/161/93.
- **합성** — 저단 `L31`(2026-12-21) `directInstall` → `#woLowChk=false` 여도 `sm.direct 1 (수 1)` · 협회 411 · `#woLines 직접 설치 1매` · `#woSumLine 직접설치 : 1매 ( 월 0매, 화 0매, 수 1매 )` · 표에 저단 줄 없음(450행 그대로). `remainRule`(시연 기준일 2026-12-17 10:00) → `sm.pending 1` · `#woLines 입고 전 1매` · `#woSumLine ※ 입고 전 1매는 협회설치로 셌습니다`.
- **추첨결과 A4(2026-12-21)** — 저단 배정 9건이 `저)테크노밸리` 등 게시대 이름으로 표시, `<td>L31</td>` 0건.
- **게시위치(admin-loc) 2027-01-04** — 65건 · 365매 중 이어 게시 19매(월 14 · 화 5 · 수 0) → `locProgress()` `contRows 19` · `newRows 346` · `#locInfo`·`#locProgress`·`#locFloatBar` 에 `· 실제 설치 346매 (이어 게시 19매 제외)` 병기(퍼센트 0/365 · 입고 N/365 그대로).
- console/page 오류 0 · 페이지가 보낸 비-GET 요청 전부 가로채 서버 미전달 · DB version 404·state hash 전후 동일.

증거: `/workspace/evidence/r201/` — `r201_local_docs_20270104.png` · `r201_local_docs_split5_20270104.png` · `r201_local_docs_low_on_20261221.png` · `r201_live_docs_20270104.png` · `r201_live_loc_20270104.png` · `r201_local_verify.json` · `r201_live_verify.json`.
