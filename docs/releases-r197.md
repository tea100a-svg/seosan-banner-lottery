# r197 — 성능 경량화: data-excel-seed.js 지연 로드 · 폴링 30초(숨김 탭 쉼) · 입금·입고 표 부분 렌더

2026-12-31 (r196 직후). 비용 0원 범위의 가벼운 개선만 — 동작·화면·r196 기능은 그대로.

## 1) `data-excel-seed.js`(1.45MB) 지연 로드

- **전**: 31개 HTML 이 `<script src="assets/data-excel-seed.js?v=…">` 를 app.js 앞에 미리 받았다. 이 파일은 `window.SEED_EXCEL`(회원 79곳·앱 1536건, 원본 엑셀 시드)을 담은 1,524,198바이트(전송 약 141KB gzip)짜리다.
- **후**: HTML 에서 그 `<script>` 태그를 모두 뺐다. `app.js` 의 `loadExcelSeed()` 가 **정말 필요할 때만** `<script data-lazy="excel-seed" src="assets/data-excel-seed.js?v=20261231r197">` 를 동적으로 넣어 읽는다.
  - 로드하는 경우: ① 공용 DB `main` 행이 아직 없을 때(첫 시드) ② 공용 DB 도 브라우저 저장값도 없을 때(첫 방문 오프라인) ③ 저장값이 옛 엑셀 개정이어서 다시 적재해야 할 때 ④ 시드 초기화 도구(`#btnResetGo`, `SEOSAN_VERIFY.seed()`).
  - 정상 방문(공용 DB 상태 또는 최신 저장값 있음): **요청 0회**, `EXCEL_SEED` 없이 원격/저장 상태로 바로 시작.
- **시드 파일이 없어도 '엑셀 실데이터 모드' 판별 유지** — `excelModeOn()` = `excelSeedReady() || db.excelSeedRev > 0`. 시연 회원(`SEED_MEMBERS`)·시연 행사 접수(`eventAppsSeed`, `ensureEventDemoApp`)를 실제 데이터에 섞지 않던 기존 가드를 이 기준으로 바꿨다. `EXCEL_SEED.drawArchive` 접근에는 null 가드를 더했다.
- `SEOSAN_VERIFY.perfState()` · `loadExcelSeed()` · `pollTry()` 검증 훅 추가.

## 2) 폴링 9초 → 30초 · 숨김 탭 쉼 · 바뀐 게 없으면 다시 그리지 않음

- `SB_POLL_MS = 30000` (9,000 → 30,000). `sbPollOnce()` 는 이미 `document.hidden && !force` 면 건너뛰고, 탭으로 돌아오면 `visibilitychange`·`focus`·`online` 에서 즉시(force) 확인한다. `version` 이 그대로면 전체 재적용(`sbFetchStateAndApply`)을 하지 않고 가벼운 `select=version,updated_at` 확인만 한다 — 이 세 동작은 유지·확인했고 간격만 30초로 늘렸다.
- 폴링 요청: 21초 창에서 전 2회 → 후 0회(간격 30초) · 시간당 약 400회 → 120회 · 숨김 탭 0회.

## 3) 핫패스 가벼운 수정 (안전한 것만)

- `admin-pay.html` 검색(`#paySearch` input/compositionend)·상태 필터(`#pdStatus`)·게첨 주(`#payRound`) 변경 시 `renderAdmin()`(모든 관리자 패널 다시 그리기) 대신 **`renderPayDeliver()` 만** 다시 그려 입금·입고 표만 갱신한다. 실측 라이브 검색 "바우광고" → 4.4ms · 6행.
- 그 밖의 무거운 계산(잔여석 `slotPlan` 캐시 등)은 손대지 않았다.

## 측정 (2026-12-31 · 공용 DB v356 읽기 전용 · 라이브 GitHub Pages)

| 항목 | r196 (전) | r197 (후) | 차이 |
|---|---:|---:|---:|
| 페이지 자산 전송량(gzip, 일반 페이지) | 788,072 B | 648,616 B | **−139,456 B (−17.7%)** |
| 페이지 자산 디코드량(일반 페이지) | 3,934,988 B | 2,415,892 B | **−1,519,096 B (−38.6%)** |
| admin-report 자산 전송량(신고서 배경 포함) | 1,091,972 B | 952,516 B | −139,456 B |
| data-excel-seed.js 요청 | 1회(141,154 B · 1,524,198 B 디코드) | **0회** | −141 KB |
| app.js | 575,042 B 전송 · 2,101,421 B 디코드 | 576,740 B · 2,106,523 B | +1.7 KB (지연 로더·가드) |
| style.css | 71,876 B · 309,369 B | 동일 | — |
| 21초 창 폴링 요청 | 2회 (9초 간격) | **0회** (30초 간격) | 시간당 400→120회 |
| 로컬 A/B DCL 중앙값(6쪽) | 85~102 ms | 76~85 ms | −6~21 ms |
| 로컬 A/B 준비완료(중앙값, admin-pay/admin-official/admin-docs) | 342 / 727 / 400 ms | 288 / 701 / 384 ms | −54 / −26 / −16 ms |
| 라이브 준비완료(싱글 샷, 아일랜드 DB 왕복 포함) | 1,334~2,338 ms | 1,303~2,345 ms | DB 왕복 변동이 커 차이 없음(네트워크 지배) |

- 라이브 `readyMs` 는 Supabase(아일랜드) 왕복이 지배해 싱글 샷은 노이즈가 크다. 확정적 효과는 **전송량 −17.7% · 디코드/파싱 −38.6% · 폴링 −70%**.
- 9개 페이지 정상 방문(`index · admin-official · admin-pay · admin-report · admin-loc · admin-docs · board-schedule · apply · remain`) 모두 data-excel-seed.js 요청 0회 · `excelLoaded=false` · `excelMode=true` · apps 1,623(공용 DB와 일치) · console/page 오류 0.
- 지연 로드 4경우 로컬 검증: ①seed(main 행 없음) 1회 로드 후 apps 1,778 ②원격 실패+저장값 없음 1회 로드 ③원격 실패+저장값 있음 0회(저장값 1,623) ④시드 초기화 도구 호출 때만 1회 로드(apps 1,623→1,536).

## 검증 · 커밋

- `python3 verify_r197.py` 로컬 **14/14 PASS** · `python3 verify_live_r197.py` 라이브 **8/8 PASS** (공용 DB v356 그대로 · 해시 동일 · 비GET 차단).
- 릴리스 커밋 `a78f0eb` (r197).
- 남는 큰 몫(무료 범위 밖 · 2027-03 서울 서버·DB 이전 때): ①Supabase 아일랜드 왕복(~1초) 단축 — 서울 리전 DB/서버로 이전 ②`lottery_state` 한 행(약 1.86MB JSON)을 주차별로 나눠 받기(현재 매 동기화마다 전체 상태) ③`app.js` 2.0MB(전송 563KB gzip) 코드 분할·압축 ④정적 자산 장기 캐싱(현재 `?v=` 캐시 버스터만).
