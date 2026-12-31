# r198 — 별지 제1호서식 「서식 포함 출력」이 기본 · 신청일 오늘(KST) 자동 표시

2026-12-31 (r197 직후). 김재봉 님 지시 —
`"홈페이지 별지1호서식 서식포함 출력"` · `"홈페이지 가동전까지 접수날짜는 현재일로 표시"`.

## 1) 인쇄 방식 토글 — 📄 서식 포함 (기본) / ⬜ 빈칸 전용 (글씨만)

- **`admin-report.html` 별지 제1호서식 패널** — 인쇄 버튼(`🖨️ 선택 건 A4 인쇄` · `🖨️ 이번 회차 전체 일괄 인쇄`) 바로 옆에 두 칸 토글(`#byeoljiModeTabs` · `#byeoljiModeForm` · `#byeoljiModeBlank`)을 붙였습니다. 종전 체크박스 「서식 배경도 함께 인쇄」(`#byeoljiWithBg`, 기본 꺼짐)를 없애고 대체했습니다.
- **기본값 = 서식 포함** — 저장 키를 새로 `sbl_byeolji_mode_v1` 로 (기본 `'form'`, 사용자가 `⬜ 빈칸 전용`을 고른 경우에만 `'blank'` 저장). 예전 `sbl_byeolji_offset_v1` 에 `withBg:false` 가 저장돼 있던 사용자도 페이지를 열면 **바로 서식 포함**으로 나옵니다. 위치 보정 좌우·상하(x·y)는 예전 키 `sbl_byeolji_offset_v1` 그대로입니다.
- **「배경 그래픽」 꺼져 있어도 서식이 찍힌다** — 서식 배경은 CSS `background-image` 가 아니라 시트 안의 실제 `<img class="byeolji-bg" src="assets/form-byeolji1.jpg">` 이고, 인쇄(`body.printing-byeolji` / `body.printing-byeolji-batch`)에서 서식 포함이면 `display:block · visibility:visible · opacity:1`, 빈칸 전용이면 `display:none` 입니다. 인쇄 시 `-webkit-print-color-adjust:exact; print-color-adjust:exact` 도 추가했습니다. → 브라우저 인쇄 대화상자의 「배경 그래픽」을 끈 상태(`print_background=False`)로 뽑은 PDF에서도 서식 선·표·제목이 그대로 나옵니다(아래 검증).
- **미리보기** — 서식 포함: 서식 배경 `opacity:1`(인쇄와 동일하게 보임). 빈칸 전용: 화면에서는 `opacity:.35` 흐린 안내로만 남기고 인쇄에서는 완전히 뺍니다.
- **단건 인쇄 버튼**은 누를 때 미리보기를 한 번 다시 그려(`renderByeoljiForm()`) 그 시점의 날짜(오늘 KST)·인쇄 방식·보정을 반영합니다. `인쇄 위치 보정 초기화`는 x·y 만 0으로 되돌립니다(인쇄 방식은 유지).
- 31개 필드 좌표·인쇄 위치 보정·r196 (게첨 주, 업체) 주간 합산은 손대지 않았습니다.

## 2) 신청일(접수 날짜) — 오늘(KST) 자동 표시 (홈페이지 가동 전까지)

- `app.js` 에 상수 **`var BYEOLJI_USE_TODAY_UNTIL_LAUNCH = true;`** — 서식 아래 「년 월 일」 3칸(76.8% · 64.3/72.3/76.5%)을 `byeoljiReceiptISO()` → `kstTodayISO()` 로 채웁니다. `Intl.DateTimeFormat(..., { timeZone: 'Asia/Seoul' })` (불가 시 UTC+9 고정)이라 기기·브라우저 시간대가 UTC·미국이어도 한국 날짜가 찍힙니다. 자정이 지나면 자동으로 `2027 / 01 / 01`.
- **미리보기 · 단건 인쇄 · 회차 전체 일괄 인쇄** 모두 같은 `byeoljiSheetHTML()` 을 거치므로 세 곳 모두 오늘(KST) 날짜입니다. 일괄 인쇄는 시트를 그릴 때, 단건 인쇄는 버튼을 누를 때 날짜를 다시 계산합니다.
- 패널에 작은 안내 「🖊️ 신청일(년·월·일) 2026. 12. 31 — 오늘 날짜 자동」(`#byeoljiDateHint`).
- 2027년 3월 정식 가동 뒤 원래대로(그날 기준일 = 시연 기준일 포함 `getNowISO()`) 돌리려면 **이 상수만 `false`** 로 바꾸면 됩니다.
- 다른 보고서(시청 신고 표지의 표지 날짜 · 게시 지정서) 날짜는 건드리지 않았습니다. 화면에 신청일 수정 입력칸은 원래 없어서 새로 만들지 않았습니다.

## 검증 (2026-12-31 · 공용 DB 읽기 전용 · 라이브 GitHub Pages)

- `python3 verify_r198.py` 로컬 **25/25 PASS** · `python3 verify_live_r198.py` 라이브 **9/9 PASS**.
- **서식 포함 인쇄 PDF** (`print_background=False` — 「배경 그래픽」 꺼진 상태):

| 항목 | 단건 (`가람디자인`) | 일괄 (`2026-12-28`) |
|---|---|---|
| 페이지 | 1장 (595.0×841.9pt = A4) | **28장 == 28업체** · 빈 장 0 |
| 페이지마다 서식 이미지 | 1개 (`form-byeolji1.jpg`) | 28쪽 모두 1개 |
| `print_background=True` 와 픽셀 차이 | 평균 0.00/255 (사실상 동일) | — |
| 신청일 글자 | `2026` `12` `31` | 28쪽 모두 오늘(KST) |
| 글자 위치 = 미리보기 % 좌표 | ±3~4pt 안 | 1쪽 == 단건 PDF |

- **빈칸 전용 PDF** — 서식 이미지 0개(머리 영역 잉크 0.0000 vs 서식 포함 0.1373) · 글자 조각(text·x·아랫변 y) 위치가 서식 포함 PDF와 100% 동일. 단건 1장 · 일괄 28장.
- **날짜** — 오늘 KST `2026-12-31` 이 미리보기 필드·단건 PDF·일괄 PDF 에 모두 `2026 / 12 / 31`. 브라우저 시간대 `America/Los_Angeles`(로컬 날짜 2026-12-30)에서도 `2026-12-31`. 시계를 `2026-12-31 15:30 UTC`(2027-01-01 00:30 KST)로 두면 `2027-01-01` 로 자동 전환.
- **기본값·저장** — 새 방문자: `mode=form · withBg=true · opacity=1` · `localStorage` 비어 있음. 예전 `sbl_byeolji_offset_v1={x:1.5,y:-1,withBg:false}` 사용자: `mode=form` 으로 열리고 보정 x=1.5 y=-1 유지. `⬜ 빈칸 전용` 클릭 → 저장 `'blank'` · 인쇄 `display:none` · 새로고침해도 빈칸 전용.
- **그대로** — 31개 필드 좌표 100% 동일 · 28업체/424매 == 원본 424매 · 칸 넘침 0 · 시청 신고 표지 미리보기·게시 지정서 패널 유지 · 가로 넘침 없음(1440·1280) · console/page 오류 0 · 토글 287×35px 한 줄.
- 캐시 버스터 `20261231r198` (32개 HTML · `app.js` `EXCEL_SEED_SRC` 포함). 릴리스 커밋 `f71d537` — 공용 DB `lottery_state` 는 건드리지 않았습니다(읽기 전용).

증거: `/workspace/evidence/r198/` — `r198_single_form_pbOFF_p1.png` · `r198_single_blank_pbOFF_p1.png` · `r198_batch_form_pbOFF_p1.png` · `..._p2.png` · `..._plast.png` · `r198_single_form_pbOFF.pdf` · `r198_batch_form_pbOFF_28firms.pdf` · `r198_single_blank_pbOFF.pdf` · `r198_batch_blank_pbOFF_28firms.pdf` · `r198_report_byeolji_form_1440.png` · `r198_report_byeolji_blank_1440.png` · `r198_report_byeolji_form_1280.png` · 라이브 `r198_live_*`.
