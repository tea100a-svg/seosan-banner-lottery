# r189 — 게첨사진 등록자 '마스터' → '현장실무자 김재봉'

2026-12-29. 김재봉 님 지시
- `"홈페이지 사진 내려 받을 때 올린사람 마스터로 표기 되잖아. 그럼 홈페이지에 마스터가 관여하는것 처럼 보임.."`
- `"내가 너랑 올린건 현장실무자 김재봉으로"` (계획서 r189 · `20261229r189`)

> ① 게첨사진을 최고권한(super)으로 올렸을 때 등록자 표기가 **`'현장실무자 김재봉'`** 으로 남습니다. (예전 `'마스터'`)
> ② 공용 DB에 이미 `'마스터'`(105장)·`'AI 쪼코파이'`(42장)로 저장된 사진 147장의 등록자 표기도 **`'현장실무자 김재봉'`** 으로 정리했습니다(다른 데이터는 그대로).
> ③ 예전 값이 남아 있는 사진(브라우저 캐시 포함)도 화면에서는 `photoByDisplay()` 가 `'현장실무자 김재봉'`으로 보여 줍니다.
> ④ 권한 안내 문구·관리자 메뉴의 역할 이름(`마스터`)은 그대로입니다 — 게첨사진 **등록자 표기**만 바꿨습니다.
> ⑤ 캐시 버스터 `20261229r189` (전 페이지 33개 · `?v=` 97곳).

## 1) 코드 변경 (`assets/app.js`)

```js
/* r189 — 게첨사진 등록자 표기. 최고권한(super)으로 올린 사진도 화면에는 '마스터' 대신 '현장실무자 김재봉'으로 남긴다 */
var PHOTO_BY_FIELD = '현장실무자 김재봉';
var PHOTO_BY_LEGACY = ['마스터', 'AI 쪼코파이'];
function photoByLabel() { return currentAccessRole() === 'super' ? PHOTO_BY_FIELD : (accessRoleLabel() + ' · ' + ((accessOfficer() || {}).name || '팀원')); }
function photoByDisplay(ph) { var b = String((ph && ph.by) || ''); return PHOTO_BY_LEGACY.indexOf(b) >= 0 ? PHOTO_BY_FIELD : b; }
```

- `addPhotoRecord()` — 저장할 때 `by: photoByDisplay({ by: o.by }) || photoByLabel()`
  — super 계정이 올리면 `'현장실무자 김재봉'` · `o.by` 로 `'마스터'`·`'AI 쪼코파이'` 가 들어와도 `'현장실무자 김재봉'` 으로 정규화 · 다른 직책이 올리면 기존처럼 `직책 · 이름`.
- `photoByDisplay(ph)` 를 등록자 표기가 나오는 곳 전부에 적용:
  | 위치 | 표시 |
  |---|---|
  | `photoMeta(ph)` (검증 훅 `photosOf`·`photosFor` 등) | `by` |
  | `previewPhoto(id)` 확대 보기 모달 | `등록일 · <등록자>` |
  | `photoProofPageHTML(a, ph)` 게첨 확인서(A4) | `사진 등록 · <등록일> · <등록자>` |
  | `photoCardHTML(ph, …)` 사진 카드 (관리자·보관함·마이페이지) | `<등록일> · <등록자>` |
  | `photoArchiveFiltered()` 검색어 | 등록자 표시값으로 검색 |
- `downloadPhoto` · `photoFileName` · `photoZipEntryName` · `photoZipFileName` — 파일명에는 등록자가 들어가지 않아 변경 없음(원본 JPEG/ZIP 다운로드는 그대로).
- `admin-photos.html` 의 안내 문구(`협회직원 · 마스터`), 좌측 메뉴 `마스터 관리`, 권한 토스트·역할 배지 등 **역할 이름은 그대로** (지시: 게첨사진 등록자 표기만).

## 2) 공용 DB 정리 (`lottery_state`, id='main')

- 패치 전: **version 319** · photos 251장 — `'마스터'` 105 · `'AI 쪼코파이'` 42 · `'이현장 (협회직원)'` 78 · `'김현장 (협회직원)'` 26
- 패치: `state.photos` 중 `by ∈ {'마스터', 'AI 쪼코파이'}` 인 항목만 `by = '현장실무자 김재봉'` (147건)
- 패치 후: **version 320** — `'현장실무자 김재봉'` 147 · `'이현장 (협회직원)'` 78 · `'김현장 (협회직원)'` 26 (시연 샘플 그대로, 합계 251장)
- CAS(`PATCH /rest/v1/lottery_state?id=eq.main&version=eq.319` → `version=320`) · `state.apps`·`audit` 등 다른 키와 photos의 다른 필드는 바꾸지 않음.

## 3) 검증

- 로컬: `python3 verify_r189.py` — 결과는 아래 「4) 검증 결과」.
- 라이브: `python3 verify_live_r189.py` — 결과는 아래 「4) 검증 결과」.

## 4) 검증 결과

- 로컬: `python3 verify_r189.py` — **25/25 PASS** (`evidence/r189/r189_local_verify.log`)
  — 캐시 버스터 33페이지 97곳 `20261229r189` · 공용 DB v320 · photos 251장 `{'현장실무자 김재봉': 147, '이현장 (협회직원)': 78, '김현장 (협회직원)': 26}` ·
  `admin-photos.html`(super · 2026-12-28 P04 A동) 사진 카드 2장 모두 '현장실무자 김재봉' · 확대 모달 `등록일 · 현장실무자 김재봉` ·
  게첨 확인서(`photoProof` BM-261224-162 · 11장) '사진 등록 · 현장실무자 김재봉' · 새 사진 등록(super) `by` '현장실무자 김재봉'(예전 값도 정규화) ·
  예전 값 주입 상태에서도 카드·확인서 '현장실무자 김재봉' · `mypage-detail.html`(회원 G-2026-W50-01 · 25장) 모두 '현장실무자 김재봉' ·
  콘솔 오류 0 · 브라우저 비GET 9건 차단(공용 DB v320·해시 그대로).
- 라이브: `python3 verify_live_r189.py` — **12/12 PASS** (`evidence/r189/r189_live_verify.log`)
  — 라이브 `admin-photos.html?v=20261229r189` · 2026-12-28 P04 A동 사진 카드 2장 · 2026-12-21 P04 A동 2장 모두 '현장실무자 김재봉' ·
  확대 모달 · 게첨 확인서 BM-261224-162 · `mypage-detail.html` G-2026-W50-01 25장 모두 '현장실무자 김재봉' ·
  '마스터'·'AI 쪼코파이' 0 · 콘솔 오류 0 · 공용 DB v320 그대로.
- 증적 스크린샷: `evidence/r189/` (`local_*` · `live_*` · `pre_state_v319.json`).
