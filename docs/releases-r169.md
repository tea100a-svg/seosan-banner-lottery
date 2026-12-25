# r169 — 홈페이지 가산점(추첨 가중치) 코드·UI 전부 제거

2026-12-25. 김재봉 님 지시(`#56358`) — "우리 홈페이지에서 가산정 관련 소스 및 코드제거".

## 1) 제거한 것 — 가산점 부여 · 계산 · 표시 · 추첨 가중치

### `seosan-banner-lottery/multipage/assets/app.js` (약 860줄 삭제, 30,276줄 → 29,415줄)

| 구역 | 지운 코드 |
|---|---|
| 가산점 핵심 블록 | `GRANT_LIMIT`·`grantLimitMeta`·`BONUS_CAP_MIN/MAX/KEYS/DEFAULT`·`bonusCaps()`·`bonusCapTotal()`·`bonusCapOf()`·`grantLimitOf()`·`canEditBonusCaps()`·`setBonusCap()`·`saveBonusCaps()`·`saveBonusCapsFromForm()`·`resetBonusCaps()`·`renderBonusCapPanel()` — 부여 한도(직책별 0~10%) 설정 |
| | `isBonusManagerNow()`·`canGrantBonus()`·`myGrantLimit()`·`myGrantLimitLabel()`·`myGrantWho()`·`checkGrantPct()` — 부여 권한 |
| | `grantBadgeHTML()`·`grantRecOf()`·`grantOptionsHTML()`·`grantListOf()`·`grantIndexOf()`·`grantSumPct()`·`grantChipsHTML()`·`grantSumHTML()`·`grantSummaryOf()`·`grantWhoTxt()`·`grantSumChipHTML()` — 부여자별 몫 합산·배지 |
| | `urgentGrantsOf()`·`urgentGrantPctOf()`·`urgentGrantOf()`·`setUrgentGrant()`·`urgentCandidateList()`·`renderUrgentGrantPanel()` — 시한임박 현수막 가산점(차차주까지 20일) 부여/해제 패널 |
| | `ASSOC_FIXED_DEFAULT`·`assocFixedPct()`·`setAssocFixedPct()`·`renderAssocFixedPanel()`·`assocRawGrantsOf()`·`assocGrantsOf()`·`assocGrantOf()`·`assocGrantPctOfMember()`·`assocRateOfMember()`·`assocRateOfApp()`·`assocMemberList()` — 회원 추천(협회 등록 회원사) 고정 가산점 |
| | `URGENT`·`urgentDateInText()`·`urgentStateOf()`·`urgentWeightOf()`·`drawWeightOf()`·`drawWeightNoteOf()`·`grantSummary()`·`renderUrgentHint()` — 시한임박 감지·추첨 가중치(1.00 + 부여 % 합) 계산·접수 화면 배지 |
| | `grantEntryList()`·`grantLimitRows()`·`renderGrantLimitPanel()`·`renderGrantPanel()` — 관리자 부여 내역·한도표 |
| | `applyGrantPermLock()` (빈 껍데기) 및 호출부 |
| 추첨 엔진 `drawEngine()` | `weightedShuffle()`(Efraimidis–Spirakis 가중치 추첨) 삭제 → 1지망·2지망·3지망 배정 모두 **같은 확률의 `shuffle()`**. `stat` 의 `urgent·urgentWins·urgentGranted·urgentGrantWins·urgentGrantSeats·assocGranted·assocGrantWins·assocGrantSeats` 집계 삭제 |
| 추첨 실행 `runDraw()` | `grantStat` 계산, 추첨 로그 `[01.75] 시한임박 가산점`·`[01.78] 협회 등록 회원사 가산점` 줄, `audit('가산점', …)` 기록, `db.draws[].grants` 저장, `ui.lastUrgentCount` 삭제. 새 추첨 기록에 `rosterVer: 2` 추가 |
| 명단 확인 도장 | `drawRosterText()` — 4번째 칸(가산점 가중치 `w.toFixed(3)`) 삭제, 도장 머리 `SBL-ROSTER-v1` → `SBL-ROSTER-v2`. `checkRosterSeal()` — `rosterVer !== 2` 인 옛 도장은 "이전 형식으로 찍은 도장이라 다시 대조할 수 없습니다"로 안내(명단 변조로 오해하지 않게) |
| 시안 심사 화면 | 목록 정렬의 시한임박 우선순위, `⏰ 임박 … 가산 0%` 배지, 시안 확대 팝업의 `임박 행사` 줄 삭제 (행사 우선접수 우선 정렬은 유지) |
| 권한·조직 | `APPROVAL_TEAMS` 의 `{ k:'bonus', label:'가산점관리팀' }` 삭제(승인팀 3개 + 협회직원), `PERM_ROLES` 의 `🎖 가산점관리팀` 열 삭제, `PERM_PAGES` 라벨 `회원·가산점` → `회원관리`, 권한 매트릭스 안내의 `가산점부여` 문장 삭제, 회원 목록 필터의 `🎖 가산점관리팀` 탭 삭제 |
| 버튼·이벤트 | `#btnBonusCapSave`·`#btnBonusCapReset`·`#btnAssocFixedSave`·`#btnAssocFixedReset`·`[data-urgentgrant]`·`.grant-chip` 핸들러 삭제 |
| 시연 데이터·기본 상태 | `bonusCaps` 기본값(2곳), 시연 데이터 v10 의 `bonus` 팀 정원·임명 추가, `SEED_MEMBERS` 의 `grantCap` 필드 13개, `adminMembers` 훅의 `grantCap` 삭제 |
| 저장 데이터 호환 | 옛 `bonusCaps`·`urgentGrants`·`assocGrants`·`assocRate`·`roleBonusType`·`urgentAck` 정리 코드 삭제 — 남아 있는 필드는 읽지 않아 오류 없음(공용 DB는 읽기 전용 유지) |
| `SEOSAN_VERIFY` 훅 | `urgentDate`·`urgentOf`·`urgentWeightOf`·`urgentHint`·`setUrgent`·`grantLimits`·`bonusCaps`·`bonusCapTotal`·`bonusCapOf`·`canEditBonusCaps`·`setBonusCap`·`saveBonusCaps`·`resetBonusCaps`·`bonusCapPanel`·`grantLimitOf`·`canGrant`·`myGrantLimit`·`grantWho`·`urgentGrant`·`urgentGrants`·`urgentGrantTotal`·`assocGrants`·`assocGrantTotal`·`urgentCandidates`·`urgentGrantPanel`·`urgentLimitLabel`·`assocRate`·`drawWeight`·`drawWeightOf`·`drawWeightNote`·`grantPanel` 삭제 |

**그대로 둔 것** — 공문 우선배정 · 행사 우선접수 승인 · 친환경 30% 우선 · 세부 위치(게시동·단) 지정 · 인접 게시대 택1 · 외곽·원거리 후순위 · 위치지정 1지망 · 고장 게시대 제외 · 회원 등급(일반광고주·광고대행사·협회직원) · 협회 등록 회원사 표시 · 제재(페널티) · 행사 승인팀 투표 · `WORK_ORDER_SEQ`(r168, 108개) · `EXCEL_SEED_REV 9`.

### HTML · CSS

| 파일 | 변경 |
|---|---|
| `admin-members.html` | 제목·서브탭 `👥 회원 · 가산점` → `👥 회원 관리`, H2 `회원 · 회원사 관리`. **`가산점 부여 한도 (부여자별)` 패널**·**`기한임박 현수막 가산점 관리 (가산점관리팀)` 패널** 삭제. **`🏢 협회 등록 회원사`** 패널은 "추천 가산점(고정)·추첨 가중치" 칸을 빼고 등록 여부만 표시 |
| `admin-roles.html` | 제목·안내 `4개 팀` → `3개 팀`, **`🎖 회원 추천 가산점 고정 설정` 패널** 삭제, 권한 매트릭스 안내 `다섯 열` → `네 열`, 정원 표시 `5` → `4` |
| `admin-grades.html` | 서브탭 라벨, 등급 안내 `협회 등록 회원사는 추천 가산점 대상` → `협회 등록 회원사 포함` |
| `admin-system.html` | 서브탭 라벨 |
| `admin-draw.html` | 추첨 안내문의 "가산점은 부여자별 몫을 최종 합산해 가중치에 반영…" 문장 삭제 |
| `apply.html` | `#urgentHint` "📅 시한임박 감지 — 기본 가산 0%…" 배지 삭제 |
| `guide.html` | 주간 운영 안내의 "추첨 가산점은 시한임박 현수막·협회 등록 회원사에…" 문장 삭제 |
| `assets/style.css` | `.grant-chips` · `.urgent-badge` · `.urgent-row` · `.grant-chip` / `.gtip` 규칙 삭제 |
| 전 HTML 33개 | 캐시 버스터 `?v=20261225r168` → `?v=20261225r169` (97곳) |

### 유지 보완

- `setAssocMember()` — 협회 등록 회원사 지정을 **마스터 전용**의 단순 등록/해제로 축소(등급 `assoc`/`agency` 연동은 그대로).
- `renderAssocPanel()` — 협회 등록 회원사 목록 5칸(업체·대표/구분·협회 등록·등록 상태·처리).
- `drawSealOf` · `executeDraw` · `runAutoDraw` — 명단 도장 v2로 새 추첨 실행. r169 이전에 찍힌 추첨 기록(라이브 `D-2026-W51-2317`)은 그대로 보존되며, 다시 대조하면 "이전 형식" 안내가 나옵니다.

## 2) 캐시 버스터 `20261225r169` (전 페이지 33개 · `?v=` 97곳)

## 검증 결과

### 로컬 `verify_r169.py` — 42/42 PASS (Chromium · 로컬 서버 · 공용 DB는 읽기 전용 주입 · version 190)
- 정적 17: 캐시 버스터 전 페이지 33개 `20261225r169` · 구버전 0 · app.js 가산점 토큰 59개 0건 · `weightedShuffle` 없음·`shuffle()` 4곳·`stat` 가산점 필드 없음 · 추첨 로그 가산점 줄·`grants` 없음 · 명단 도장 v2(`SBL-ROSTER-v2` · 한 줄 6칸 · `rosterVer: 2` · 이전 도장 대조 안내) · `APPROVAL_TEAMS` 3개(행사·2주공문·정치행정) · `PERM_ROLES` 4열 · `PERM_PAGES` 회원관리 · 유지 규칙(공문·행사 우선·친환경·세부위치·인접 택1·외곽 후순위·위치지정) · HTML 33개 가산/가중치 0건·삭제 패널 id 0건 · admin-members/roles/grades 구성 · style.css 정리 · `WORK_ORDER_SEQ` 108개(r168 의료원사거리→석림육교→의료원담장→애향삼거리) · `EXCEL_SEED_REV 9` · README/릴리스 문서.
- 동작 25: 주요 9페이지(`index`·`guide`·`apply`·`mypage`·`admin-draw`·`admin-members`·`admin-grades`·`admin-roles`·`admin-system`) 가산·가중치 텍스트 0건 · 삭제 패널 0개 · 콘솔 오류 0 · admin-members "회원 관리" 서브탭·협회 등록 회원사 86줄·제재 현황·가산점 패널 없음 · admin-roles 권한 매트릭스 4열(행사·2주공문·정치행정·협회직원)·17행 · 같은 조건 두 접수 60시드 승률 27:33(기준 12~48) · 옛 가산점 필드(`urgentGrants`·`assocGrants`·`roleBonusType`·`assocMember`·`grantCap`)가 붙어도 추첨 결과 10/10 시드 동일 · `stat` 가산점 필드 없음·명단 도장 v2·6칸 · 추첨 실행 `D-2026-W52-2520` — 당첨 113건 / 낙첨 3건(합 116건=풀 116건) · 배정 441매 · `rosterVer: 2` · `grants` 없음 · 로그 가산점 0건 · 같은 시드 재계산 "검증 일치" · 명단 도장 대조 "명단 그대로" · 추첨 중 콘솔 오류 0 · 전체 33페이지 가산/가중치 0건·콘솔 오류 0건 · 공용 DB 쓰기 요청 차단(PATCH·POST 10건) · 검증 중 공용 DB version 190 그대로.

### 라이브 `verify_live_r169.py` — 18/18 PASS (GitHub Pages, version 190 · 감사 로그 최신 id 118 그대로)
- 배포 `app.js` r169 — 가산점 코드/문구 0건 · `weightedShuffle` 없음 · `SBL-ROSTER-v2` · `rosterVer: 2` · r168 `WORK_ORDER_SEQ`(석림육교 다음 의료원담장) 유지.
- 배포 HTML — admin-members 가산점 패널 없음·"회원 관리" 서브탭 · admin-roles 3개 팀 · apply `urgentHint` 없음 · `?v=20261225r169`.
- 라이브 9페이지(`index`·`guide`·`apply`·`mypage`·`admin-draw`·`admin-members`·`admin-grades`·`admin-roles`·`admin-system`) — 가산/가중치 텍스트 0건 · 삭제 패널 0개 · app.js r169 · 콘솔 오류 0.
- 라이브 화면 — admin-members "회원 관리" 서브탭·협회 등록 회원사 86줄·제재 현황 · admin-roles 권한 매트릭스 4열·17행.
- 라이브 추첨 probe — 같은 조건 두 접수 60시드 승률 27:33(추첨 대기 116건) · 옛 가산점 필드 10/10 동일 · `stat` 가산점 필드 없음 · 명단 도장 v2·6칸.
- 읽기 전용 — 공용 DB version 190·감사 로그 최신 id 118 그대로(비GET 요청 차단 6건).
- 증적: `seosan-banner-lottery/evidence/r169/` — `live_admin-members.png` · `live_admin-roles.png` · `live_admin-draw.png` · `local_admin-members.png` · `local_admin-roles.png` · `local_admin-draw.png` · `local_apply.png` · `local_guide.png` · `local_draw_done.png`.
