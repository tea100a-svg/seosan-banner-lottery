# r179 — 게시위치 플로팅 바 근무 모드 토글 (🌙 야근 · 🛠️ 특근 · 🔥 특야)

2026-12-26. 김재봉 님 지시 —
- `#57197` "게시위치 / 야근모드,특근모드,특야모드 / 플로팅 창에 추가"

> 게시위치(`admin-loc.html`) 최상단 플로팅 바(`#locFloatBar`)에 **`🌙 야근` · `🛠️ 특근` · `🔥 특야`** 모드 토글 3개를 넣고,
> 작업 종료 예정시간(E.T.A.) 계산이 선택한 근무 모드의 근무시간 규칙을 따르도록 했습니다.

## 1) 근무 모드 상태 (`ui.locWorkMode`)

- 값: `''`(기본 · 근무시간) · `'ot'`(야근모드) · `'hol'`(특근모드) · `'hol_ot'`(특야모드).
- `ui` 객체에 `locWorkMode: ''` 를 두고, 바꿀 때마다 브라우저 `localStorage` 키 **`seosan.locWorkMode`** 에 저장합니다(`locWorkModeSave`). 새로고침해도 그대로 유지되고, 기본(`''`)으로 돌리면 키를 지웁니다.
- 헬퍼: `locWorkModeNorm(m)`(허용 값 밖이면 `''`) · `locWorkModeLabel(m)` → `근무시간` / `야근모드` / `특근모드` / `특야모드` · `locWorkModeRead()` · `locWorkModeSave(m)`.
- **토글 동작** — `toggleLocWorkMode(m)`: 이미 켜진 버튼을 다시 누르면 `''`(기본 근무시간)로 해제, 다른 버튼을 누르면 그 모드로 전환(`setLocWorkMode`). 바뀌면 `refreshLocEta()` 가 `#locFloatEta` · `#locProgEta` 와 버튼 `.on` · `aria-pressed` 를 바로 갱신합니다.
- 플로팅 바 안 `span.lfb-grp.lfb-modes` 그룹: `근무 [🌙 야근][🛠️ 특근][🔥 특야]` — `<button class="lfb-btn lfb-mode" data-locworkmode="ot|hol|hol_ot" aria-pressed>`. 툴팁(title)에 각 모드 규칙과 "다시 누르면 기본 근무시간"을 적었습니다.

## 2) 모드별 근무시간 규칙 (`locAddWorkMs` · `locWorkMsBetween`)

| 모드 | 값 | 규칙 |
|---|---|---|
| 기본 | `''` | r177 그대로 — 평일 09:00~12:00 · 13:00~18:00(점심 12~13시 제외, 하루 8시간). 주말(토·일)은 계산 시점(첫날)이 09:00 이후 작업 중일 때만 그날 18:00까지 인정, 아니면 다음 평일 09:00부터 |
| **🌙 야근** | `'ot'` | 평일 창을 09:00~12:00 · **13:00~24:00** 로 — **점심 12~13시만 빼고 18:00 이후 야간도 자정까지 연속 작업**(자정을 넘은 잔여는 다음 날 09:00부터). 토·일은 기본과 같이 휴무(첫날 09~18시 예외만). 주말 야간은 안 함 |
| **🛠️ 특근** | `'hol'` | **토요일·일요일도 평일처럼 09:00~12:00 · 13:00~18:00** (점심 12~13시 제외) 근무일로 계산. 주말 18:00가 넘으면 다음 날(일/월) 09:00로 이월 |
| **🔥 특야** | `'hol_ot'` | 특근 + 야근 — **주말·야간·점심 구분 없이 24시간 연속**. 종료 예정 = `지금 + 남은 작업시간`(`now + needMs`, 점심도 쉬지 않음) |

- `locWorkMsBetween(a, b, inclWeekend, mode)` — 실측 페이스(span)도 같은 모드 규칙으로 합산: 기본/야근은 창 안의 시간만, 특근은 토·일 포함 09~18시 창, **특야는 `b - a` 그대로**.
- `locAddWorkMs(startMs, needMs, mode)` — 위 표 규칙으로 `needMs` 를 쌓아 도달하는 시각. 특야는 `startMs + needMs`.
- `locEtaInfo(pg, nowMs)` — `ui.locWorkMode` 를 읽어 `span` · `at` 계산에 넘기고, 결과에 `workMode` · `workModeLabel` 을 담습니다.

### 종료 예정시간 예시 (독립 계산 일치)
- **토요일 17:00 · 약 4.5시간 분량** — 기본 → 월요일 오후(12/28) · 야근 → 월요일 오후(주말은 휴무라 기본과 같음) · **특근 → 일요일 오후(12/27)** · **특야 → 토요일 저녁(오늘 안)**.
- **평일(월) 17:50 · 약 15분 분량** — 기본 → 익일 09시대(12/29) · **야근 → 오늘 밤(18시대)** · 특근 → 익일 09시대 · **특야 → 오늘 밤**.

## 3) 서브 문구 (`#locFloatEta` · `#locProgEta`)

- `실측 매당 1.8분 · 야근모드` / `예상(매당 2분 · 특근모드)` 처럼 **모드 라벨**이 붙습니다 — 기본은 지금처럼 `근무시간`.
- 100% 완료(`⏱️ 완료!`)는 r177 그대로 `100% 완료`.

## 4) 플로팅 바 레이아웃 (`style.css`)

- 바 최대 폭 `1200px → 1420px`(1440px 화면에서 양옆 12px) · 안쪽 간격·버튼 패딩·종료 예정 글씨를 조금씩 조여, 데스크톱 1440px 에서 `[광고건 정순/역순][설치지역 정순/역순][근무 🌙 야근/🛠️ 특근/🔥 특야][사전준비·입고 %][종료 예정]` 이 **한 줄**(높이 약 45px)에 들어갑니다.
- `.lfb-mode` — `.lfb-btn` 보다 더 작게(`padding:3px 6px · font-size:11px`), 켜진 버튼은 `.on`(노란색).
- 1280px 등 좁은 데스크톱에서는 자연스럽게 두 줄(높이 약 75px)로 접힙니다. 760px 이하(모바일 390px)는 간격을 줄이고 줄바꿈 — **가로 넘침 0**.

## 5) 캐시 버스터

전 HTML 33개 · `?v=` 97곳 `20261226r178` → **`20261226r179`**. `admin-loc.html` 플로팅 바 `aria-label` 에 `근무 모드(야근·특근·특야)` 추가.

## 6) 검증

### 로컬 `verify_r179.py` — 34/34 PASS (Chromium · 로컬 서버 · 공용 DB 읽기 전용 주입 · 비GET 차단 · 2026-12-26 version 279 · 이번 회차 67건 424매 · 사전준비 233매 · 남은 191매 · 실측 매당 1.8분)
- 정적 9: 캐시 버스터 33개/97곳 `20261226r179` · 구버전 0 · app.js 모드 상수/함수(`locWorkModeNorm` · `locWorkModeLabel` · `locWorkModeRead/Save` · `LOC_WORK_WINDOWS_OT` · `locWorkMsBetween(...,mode)` · `locAddWorkMs(...,mode)` · `locEtaInfo` 의 `wm` · `locFloatModeBtns` · `toggleLocWorkMode` · `data-locworkmode` · `refreshLocEta` 버튼 `.on` · 검증 훅) · style.css r179 규칙 · r177/r178 유지 · admin-loc aria-label · README · `docs/releases-r179.md`.
- 동작 25:
  - 초기 기본(`''`) — 3버튼 `['ot','hol','hol_ot']` · 라벨 `['🌙 야근','🛠️ 특근','🔥 특야']` · 모두 aria-pressed=false · title(18:00 이후 · 12~13 · 토요일·일요일 09:00~18:00 · 24시간 연속 · 다시 누르면 기본) · 서브 문구 `근무시간`.
  - 클릭 전환 — 🌙 야근(야근모드) → 🛠️ 특근(특근모드) → 🔥 특야(특야모드): 한 개만 `.on`/aria-pressed=true · `#locFloatEta`·`#locProgEta` 서브 문구 · localStorage `seosan.locWorkMode` 저장.
  - 🔥 특야 재클릭 → `''` 기본 해제 · 버튼 모두 꺼짐 · localStorage 삭제 · 야근 → 특근 바로 전환.
  - **새로고침 유지** — 특야로 두고 reload → `ui.locWorkMode "hol_ot"` · 🔥 특야 `.on` · `#locFloatEta` 「특야모드」.
  - `locAddWorkMs` 모드별 **35건** — 기본 8 · 야근 13(월 17:50+15분=18:05 · +6시간10분=화 00:00 · +6시간11분=화 09:01 · 금 17:50+8시간=월 10:50 · 토 20:00+1시간=월 10:00 등) · 특근 9(토 17:00+2시간=일 10:00 · 토 17:50+15분=일 09:05 · 일 17:00+2시간=월 10:00 등) · 특야 5(토 17:00+2시간=토 19:00 · 토 17:00+10시간=일 03:00 · 월 12:30+30분=13:00 등) — 독립 계산 일치.
  - `locWorkMsBetween` 모드별 **16건** — 기본(월 17:50→화 09:10=20분) · 야근(월 17:50→화 09:10=380분 · 금 17:50→토 10:10=440분 · 토 19:00→23:00=0) · 특근(금 17:50→토 10:10(주말 미포함)=80분 · 토 16:00→일 11:00=4시간) · 특야(월 17:50→화 09:10=920분 그대로) — 독립 계산 일치.
  - **토요일 17:00** (잔여 146매 · 약 4.8시간 분량) — 기본 `12/28(월) 13:49` · 야근 `12/28(월) 13:49`(주말은 휴무라 기본과 같음) · 특근 `12/27(일) 13:49`(익일) · 특야 `22:17`(토요일 저녁).
  - **평일(월) 17:50** (잔여 8매 · 약 15분 분량) — 기본 `익일 09:04` · 야근 `18:04`(오늘 밤) · 특근 `익일 09:04` · 특야 `18:06`(오늘 밤).
  - `#locFloatEta` · `#locProgEta` 실제 문구 — 모드별 `근무시간 · 야근모드 · 특근모드 · 특야모드` 표시 · 종료 예정 문구와 같은 행.
  - 레이아웃 — **데스크톱 1440px 한 줄(높이 45px · 폭 1416px)** · 모드 버튼 높이 20px·글자 11px 컴팩트 · 본문 위 여백 59px · **1280px 두 줄(높이 75px · 폭 1256px)** · **모바일 390px 가로 넘침 390 · 플로팅 바 366px 안에서 줄바꿈** · 390px에서 🔥 특야 클릭 → 특야모드 · 가로 넘침 0.
  - 콘솔 오류 0(1440 · 1280 · 390) · 비GET 요청 차단 8건(PATCH·POST) · **공용 DB version 279 그대로 · state 해시 그대로**.
- 증적: `seosan-banner-lottery/evidence/r179/` — `local_admin-loc_r179_bar.png` · `local_admin-loc_r179_bar_mobile.png` · `local_admin-loc_r179_full.png` · `local_admin-loc_r179_mobile.png` · `local_verify_r179.log`.

### 라이브 `verify_live_r179.py` — 25/25 PASS (GitHub Pages · version 279 그대로 · state 해시 그대로 · audit 최신 191 그대로)
- 배포 `app.js` — r179 모드 함수·토큰 · r177/r178 기능 유지. 배포 `style.css` — r179 규칙. 배포 `admin-loc.html` — `?v=20261226r179` · `aria-label(근무 모드)`.
- 라이브에서 기본 → 야근 → 특근 → 특야(`야근모드`·`특근모드`·`특야모드` 서브 문구 · 한 개만 `.on` · localStorage) → 🔥 특야 재클릭 해제 → 야근→특근 전환 → **새로고침 유지(특야)**.
- 라이브 `locAddWorkMs` 모드별 20건 · `locWorkMsBetween` 모드별 8건 — 독립 계산 일치.
- 라이브 시나리오(version 279 · 실측 매당 1.8분 · 잔여 191매): **토요일 17:00** 기본 `12/28(월) 13:49` · 야근 `12/28(월) 13:49` · 특근 `12/27(일) 13:49` · 특야 `22:17` / **평일 17:50**(잔여 8매) 기본 `익일 09:04` · 야근 `18:04` · 특근 `익일 09:04` · 특야 `18:06`.
- 라이브 레이아웃 — 1440px 한 줄(45px · 1416px · 여백 59px) · 1280px 두 줄(75px · 1256px) · 모바일 390px 넘침 390(플로팅 바 366px) · 🔥 특야 클릭 · 콘솔 오류 0 · 비GET 차단 8건 · **공용 DB 무변경**.
- 증적: `seosan-banner-lottery/evidence/r179/` — `live_admin-loc_r179_bar.png` · `live_admin-loc_r179_bar_mobile.png` · `live_admin-loc_r179_full.png` · `live_admin-loc_r179_mobile.png` · `live_verify_r179.log`.

## 7) 변경 파일

- `multipage/assets/app.js` — `LOC_WORK_MODE_KEY` · `LOC_WORK_WINDOWS_OT` · `locWorkModeNorm/Label/Read/Save` · `locWorkMsBetween(...,mode)` · `locAddWorkMs(...,mode)` · `locEtaInfo`(workMode·workModeLabel·서브 라벨) · `refreshLocEta`(버튼 .on) · `setLocWorkMode` · `toggleLocWorkMode` · `locFloatModeBtns` · `renderLocFloat`(근무 모드 그룹) · 클릭 위임(`[data-locworkmode]`) · `ui.locWorkMode` + 초기 복원 · 검증 훅(`locWorkMode` · `locWorkModeLabel` · `locWorkModeToggle` · `locAddWork(…,mode)` · `locWorkMs(…,mode)`)
- `multipage/assets/style.css` — r179 절(`.loc-float` 최대 폭 1420px · `.lfb-in`/`.lfb-rev`/`.lfb-btn`/`.lfb-eta` 컴팩트 · `.lfb-modes` · `.lfb-mode(.on)` · 760px 이하 모바일 규칙)
- `multipage/admin-loc.html` — 플로팅 바 `aria-label` · 캐시 버스터
- `multipage/*.html` (33개) — 캐시 버스터 `20261226r179`
- `multipage/README.md` · `multipage/docs/releases-r179.md` · `multipage/verify_r179.py` · `multipage/verify_live_r179.py` (+ `_deploy/` 동기화)
