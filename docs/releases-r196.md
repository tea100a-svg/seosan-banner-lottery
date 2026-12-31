# r196 — 공문 접수 목록 먼저 · 💰 입금·입고 한 화면/한 장 인쇄 · 별지1호서식 업체별 주간 합산

2026-12-31. 김재봉 님 지시
- `"고쳐줘."` → `admin-official.html`: 접수된 공문 목록을 먼저, 4단계 접수 폼은 `➕ 새 공문 접수` 로 전환
- `"그리고 입금확인이랑 현수막 입고확인은 한페이지에 출력해도 될꺼 같은데.."` → `admin-pay.html` 하나로 합친 표 + A4 가로 인쇄
- `"별지1호서식은 해당업체 그주에 있는건들 합산해줘야됨"` → `admin-report.html` 별지 제1호서식: (게첨 주, 업체) 합산 한 장

## 1) `admin-official.html` — 📋 접수된 공문 목록(기본) / ➕ 새 공문 접수

- 패널 머리 아래에 전환 탭 `#offModeTabs` — **`#offModeList`(📋 접수된 공문 목록 (N건), 기본 활성)** · **`#offModeForm`(➕ 새 공문 접수)**.
- 목록 보기 `#offListView` 안에 종전 `#offTable` · `#offAppBox` · `#offRejBox` 를 그대로 담았다. 열·결재/반려 버튼·필터·저장 로직 무변경. 페이지를 열면 **폼을 지나지 않고 바로 목록**이 보인다.
- 접수 폼 `#offIntake`(4단계 스테퍼·상시 고정 바 `#offFoot`)는 그대로 두고 `새 공문 접수` 를 누를 때만 보여 준다.
- 권한(`applyOffAccess` · `offAccessMode`):
  - `intake`/`all`(협회직원·마스터): 두 탭 모두 활성, `ui.offMode` 로 전환.
  - `approve`(2주공문승인팀): 목록만 · 결재/반려 버튼 표시 · `새 공문 접수` 잠금(누르면 안내).
  - `none`(official 권한 없음): 페이지 자체는 심사 권한(officialreview·political·event)이 있으면 열리고 **목록만 열람** — `#offBlocked` 안내, 폼·해제·지정서 버튼 숨김, `새 공문 접수` 잠금. 접수 권한이 없는 계정은 `ui.offMode` 를 항상 목록으로 되돌린다.
  - 숨은 폼을 여는 동작(`data-offstep`·`data-offnext`·`data-offprev`, `goOffStep`)은 `offEnsureFormMode()` 로 보기를 자동 전환. 등록을 마치면 목록으로 돌아간 새 건을 보여 준다.
  - `#offPanel.off-locked` CSS 는 패널 전체 숨김 → `#offIntake` 만 숨김으로 바꿨다.
- 페이지 접근 게이트(`enforcePagePermission`): `admin-official` 은 `official · officialreview · political · event` 중 하나라도 있으면 허용.

## 2) `admin-pay.html` — 💰 입금 · 입고 확인 (한 화면 · 한 표 · A4 가로 인쇄) · `admin-deliver.html` 리다이렉트

- 서브탭을 **`💰 입금 · 입고`** 하나로 합쳤다(15개 관리자 페이지, `data-adminsub="pay" data-perm="pay,deliver"`). `applySubtabPerms` 는 쉼표로 적은 권한 중 **하나라도 있으면** 탭을 보이고, `PERM_PAGES` 의 `pay`/`deliver` 권한 행은 따로 남겨 마스터가 각각 토글할 수 있다.
- **한 표** (`renderPayDeliver` · `#payTable`): 게첨 주 하나를 골라 접수 건마다 **한 줄**만 그린다(입금 표·입고 표를 따로 두지 않음).
  - 열: 선택 · 접수번호 · 업체(회원사) · 광고주/문구 · 매수/게시대 · 설치 구분 · 수수료/입금 금액 · **입금 상태·처리** · **입고 상태·처리**.
  - 기본 게첨 주 = 처리 대기(입금/입고)가 가장 많은 주차(현재 2027-01-04). 셀렉트에 `전체 회차` + 최근 작업 주차들(이번 작업 주차 `currentPostingWeek()-7` 이후만, 종전 입고 화면과 같은 범위). 상태 필터(입금 대기·입고 대기·입고 확인 완료·취소·반려)·검색(`ui.payq`)·정렬 칩·일괄 선택(`#pdAll`)·선택 건 입금/입고 확인·`수요일 미입고 일괄 취소`·`🖨️ 인쇄`.
  - **공문(`official:true`)**: 입금 칸에 `면제` 배지(시청 인지대 0원 면제 · 공문), 입금 확인/미입금 취소 버튼 없음. 금액은 공문 수수료 7,700원×매수. 입고 상태·버튼은 그대로.
  - 취소 상태 행은 회색 처리, 입금 칸 `—`, 상태 배지·지정서 없음.
- **권한 분리**: `pdCanPay()` = super 또는 `canSeePage('pay')`, `pdCanDeliver()` = super 또는 `canSeePage('deliver')`.
  - 페이지 접근은 **pay 또는 deliver 중 하나**만 있어도 열린다.
  - pay 만: 입금 버튼·`선택 건 입금 확인` 만, 입고 칸에 `🔒 입고 권한 없음` · `취소석 오픈 대기` 패널 숨김. deliver 만: 반대. 둘 다 없음: 페이지 차단(`#permLockBox`) · 합친 탭 숨김.
  - `refreshRoleDependentViews()` 에 `renderPayDeliver()` 를 더해 직책·권한을 바꾸면 표의 버튼이 바로 갱신된다.
- **인쇄** (`pdPrintHTML` · `pdPrint`): 지금 표에 보이는 목록을 `#pdPrintWrap` 에 **A4 가로**(`@page{size:A4 landscape;margin:8mm}`) 전용 표로 만들고 `body.print-pd` 로 인쇄. 열: 접수번호·업체·광고주/문구·매수/게시대·설치·수수료/금액·**입금 상태**·**입고 상태** — `thead{display:table-header-group}` 로 쪽마다 머리행 반복, `tr{break-inside:avoid}`. `fonts ~8.6px`, `@media print` 에서 `body.print-pd > *{display:none}` 로 인쇄 영역 외 화면은 자리까지 없앤다(빈 쪽 방지).
- **`admin-deliver.html`**: `location.replace('admin-pay.html' + location.search + location.hash)` 즉시 리다이렉트(+`meta refresh`, 대체 링크). 예전 즐겨찾기·링크 유지.
- `confirmPay` 는 `잔여석확정` 도 입금 확인 대상으로 받는다.

## 3) `admin-report.html` — 별지 제1호서식: (게첨 주, 업체) 합산 한 장

- **묶음 키** `byeoljiGroupKeyOf(a)`: `'c:' + 공백 제거 업체명`(없으면 `'m:' + memberId|id`). 라이브 데이터는 업체명↔회원 ID 1:1, 같은 업체의 여러 접수 건이 한 장으로 합산된다.
- `byeoljiGroupsOfWeek(wk)` → `byeoljiSheetHTML(group, wk, off, idAttr)`:
  - **수량**: 그 주 그 업체 모든 건의 `awardedOf(a)` 합계.
  - **표시위치**: `지정게시대  {대표 게시대} 외 {서로 다른 게시대 수 − 1} 개소`.
  - **광고내용**: 문구가 1개면 그대로(기존 형식의 `외 N건` 붙임 없음), 여러 개면 `대표문구… 외 N건` — 대표문구를 칸 폭(28% · 약 222px)에 맞게 전각 18자 기준으로 줄여 넘침 없음(`byeoljiContentTxtOf`).
  - **표시기간**: 그 주 그 업체 건들의 가장 이른 시작 ~ 가장 늦은 끝(보통 월~일, 예 `12/28 ~ 1/3`).
  - **업체·대표자·사업자등록번호·등록번호·주소·전화**: 회원(옥외광고사업자) 정보. r195 까지 회원 필드명이 옛 이름(`rep`·`bizNo`·`outdoorReg`)이라 실제 대신 `광고랜드`·`316-01-00000`·플레이스홀더가 찍혔고, 이번에 실제 필드(`owner`·`biz`·`oade`·`addr`·`tel`·`phone`)로 연결했다. 광고주 칸은 기존 매핑대로 접수 업체(회원사) 정보 — 라이브 1,623건 모두 `advertiser == company` 라 다광고주 표기(`외 N곳`)는 생기지 않으며, 문구 수로 `외 N건` 이 표시된다.
- **좌표·인쇄 보정 불변**: 31개 필드의 `top/left/width/font-size` 와 `sbl_byeolji_offset_v1`(기본 0/0), 기본 인쇄(빈칸 글씨만 · 배경 숨김) 그대로.
- 선택 셀렉트: `업체명 · N매 (K건 합산)` · 정보줄 `… (전체 N업체 · 총 M매)` · 일괄 인쇄 `🖨️ 이번 회차 전체 일괄 인쇄 (N업체 · 총 M매)` · 일괄 인쇄 HTML 은 업체 수만큼 1장씩.

## 실데이터 확인 (공용 DB 읽기 전용 · 2026-12-29~2027-01-03 주차)

- **2026-12-28**: 원본 67건 → **28업체 28장**, 합산 매수 **424 == 원본 424** (다건 업체 14곳 — 바우광고 7건→66매 · 서산광고기획 6건→40매 · 유박사 5건→33매 등).
  - 바우광고: 66매 · 지정게시대 의료원사거리 외 35개소(36곳) · 12/28~1/3 · 한경섭축산농협감사새해인사 외 6건 · 대표자 문천식 · 310-00-49669 · 제 1991-4530155-08-2-00024 호.
- **2026-12-21**: 원본 76건 → **30업체**, 합산 **426 == 원본 426**.
- **입금·입고(현재 12-31)**: 기본 게첨 주 **2027-01-04** 115건/457매 — 입금 대기 111건 4,697,300원 · 입고 대기 111건 · 입고 확인 4건 · 공문 면제 4건. `전체 회차` 121건.
- 공용 DB `lottery_state` 는 건드리지 않았습니다(읽기 전용 · 검증 중 비GET 전부 차단).

검증: `python3 verify_r196.py` 로컬 **45/45 PASS** — `docs/releases-r196.md`(이 문서).
- 라이브 검증: `python3 verify_live_r196.py` **19/19 PASS** (2026-12-31, 공용 DB v356 읽기 전용 — version/hash 그대로, 비GET 차단). 배포 커밋 `8e6bcde`.
- 스크린샷: `local_official_list.png` · `local_official_form.png` · `local_pay_deliver_unified.png` · `local_pay_deliver_print.png` · `local_report_byeolji_merged.png` · `live_official_list.png` · `live_pay_deliver_unified.png` · `live_report_byeolji_merged.png` (`work/r196/shots/`).
