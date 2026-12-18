# r161 — 회원 비밀번호 초기화 · 이메일 확인 재설정 요청 (2026-12-18)

비밀번호를 잊은 회원 대응. 요청: 김재봉 님 2026-12-18 "이메일로 비번재설정 더하기 1".

## 1. 관리자 임시 비밀번호 초기화 — `admin-members.html`

- 패널 **🔑 회원 비밀번호 관리 · 임시 비밀번호 초기화** (`#pwAdminPanel`, `renderAdminPwPanel()`)
  - 회원 86명 목록 · 검색(업체명·대표자·아이디·이메일) · 임시 비밀번호 상태 배지 · 최근 발급/변경 시각
  - `data-pwreset` → 확인 모달(`confirmTempPassword`) → `issueTempPassword()`
- 발급: `pwTemp6()` = `crypto.getRandomValues(Uint32Array(6))` 로 **6자리** 난수(r149 난수 정책과 동일)
  - 회원 객체에 `pw`(임시번호) · `mustChangePw: true` · `tempPwAt` · `tempPwBy` · `pwResetCnt` 저장 → `save()` 로 공용 DB(`lottery_state` jsonb) 동기화
  - 감사 로그(`audit` → `lottery_audit`)에는 **발급 사실만** 남기고 비밀번호 자체는 기록하지 않음
  - 결과 모달: 큰 글씨 6자리 + `📋 임시 비밀번호 복사`(`copyToClipboard` = clipboard API → execCommand 폴백)
- 시연 계정 목록 프리셋은 임시 비밀번호 상태일 때 번호 대신 `임시 비밀번호 · 본인 변경 필요` 표시(발급한 관리자만 알아야 함)

## 2. 회원 본인 새 비밀번호 설정

- `loginMember()` — `m.mustChangePw` 이면 결재 팝업 대신 420ms 뒤 `openPwChangeModal(true)`
  - 새 비밀번호 · 확인, 4자 이상, 빈칸 금지, 현재(임시) 비밀번호와 동일 금지
  - 저장 시 `mustChangePw: false` · `pwUpdatedAt` · 감사 로그 `… · 임시 비밀번호 사용 후 본인 변경`
- `mypage.html` — **🔐 계정 관리** 접힘 패널(`mpAccountPanelHTML`)
  - 기본 접힘, `mustChangePw` 면 펼친 상태 + 경고 문구
  - 이메일 등록·변경(`saveMemberEmail`) — 비밀번호 찾기에 쓰는 등록 이메일
  - 비밀번호 변경(현재 비밀번호 확인) · 로그아웃

## 3. 로그인 모달 — 🔑 비밀번호 찾기 (이메일 확인)

- `data-auth-forgot` 버튼 → `openForgotPw()` → `submitForgotPw()`
- 아이디 + 등록 이메일 대조. 결과별 안내
  - 없는 아이디 → "등록되지 않은 아이디입니다 … 사무국(041-665-1216)"
  - 이메일 미등록 → "등록된 이메일이 없습니다 → 사무국 전화로 임시 비밀번호 발급"
  - 불일치 → "아이디와 등록 이메일이 일치하지 않습니다"
  - 일치 → `db.pwResetRequests` 에 요청(`status: '대기'`) 접수, 관리자 패널 요청함에 표시, 사무국 확인 후 임시 비밀번호를 전화·문자로 안내
- **이메일은 보내지 않는다.** Supabase 무료 기본 메일러 정책(2026-12 문서):
  - 발송 대상이 **프로젝트 조직 팀원 주소로만** 허용 → 다른 주소는 `email_address_not_authorized`
  - **시간당 2통**(`over_email_send_rate_limit`) — 플랜을 올려도 동일
  - 회원 79곳 중 등록 이메일 보유 7곳, 그리고 회원은 Supabase Auth 계정이 아님(`/auth/v1/recover` 대상 없음)
  - 따라서 `resetPasswordForEmail`·`/auth/v1/recover` 를 쓰지 않고, "메일을 보냈습니다" 같은 가짜 완료 표시도 하지 않음
- 관리자 요청함: `data-pwresetreq` 바로 발급(요청 상태 `발급완료`), `data-pwreqdrop` 요청 취소

## 4. 기타

- 캐시 버스터 `20261218r161` (33개 HTML)
- `style.css` — `.pw-temp-box` · `.mp-acct` · `.pw-link`
- `window.SEOSAN_VERIFY` 에 검증 훅 추가: `pwCan()` · `pwState()` · `pwIssue()`
- r158 Supabase 동기화 코드 무손상 · 비밀키 없음

## 검증 — `verify_r161.py` (로컬 51/51)

정적 12 · 동작 36 · 공용 DB 읽기 전용 회귀. 스크린샷 `evidence/r161/`.

회귀: `verify_r157.py` 55/55 · `verify_r158.py` 44/44 · `verify_r159.py` 33/33 · `verify_r160.py` 40/40
(각 스크립트의 캐시 버스터 상수만 r161 로 바꿔 실행. 원본 상수는 자기 릴리스 버전을 요구하는 검사이므로 그대로 실패한다.)
`verify_multipage.py` 는 r142~r143 상단 탭·권한 개편 이전 기준이라 r160 에서도 43건 실패 — 이번 변경과 무관(기준 스크립트 노후).

## 남은 위험 (다음 단계)

- 비밀번호가 공용 DB `lottery_state.state.members[].pw` 에 **평문**으로 있고 RLS 가 공개 읽기라, 브라우저에서 전체 회원 비밀번호를 볼 수 있다. 시연 단계의 한계 — 2027-03 서버 이관 때 **서버 측 인증(해시·세션)** 으로 옮겨야 한다.
- 관리자 페이지는 시연 기본 권한이 마스터라 로그인 없이도 열린다(기존 구조). 서버 이관 시 실제 인증으로 잠가야 한다.
