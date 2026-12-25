# r166 — 게첨사진 Supabase Storage 분리 (`posting-photos` 버킷)

2026-12-25. 애플파이 요청 — `12.21~12.27` 주차 현장 게첨사진 99곳(82장)을 `admin-photos.html` 에 올리기 전 `P03`(석림주공사거리 · 전체 1면) 1장(213KB)을 테스트 업로드했더니, base64 JPEG DataURL 이 `db.photos` → `lottery_state` JSONB 에 들어가 약 2MB+ 행 PATCH 가 밀리며 `#syncBadge` 가 `🔄 공용 서버 동기화 중… · v72` 에서 멈추는 문제가 있었다.

## 변경 요약
| 항목 | 내용 |
|---|---|
| 저장소 | Supabase Storage 버킷 **`posting-photos`** (공개 읽기 · 256KB · image/jpeg·png·webp) |
| 업로드 | Canvas 장변 1280px · JPEG 0.82→0.50 (≤240KB) → `POST /storage/v1/object/posting-photos/<게첨주>/<게시대-동>/<시각-랜덤>.jpg` |
| `db.photos` | `{ id, week, pid, dong, url, path, bytes, w, h, quality, name, at, uploadedAt, by, expiresAt }` 메타데이터만 — `data`(base64) 없음 |
| 조회 | `photoDataOf()` → `url`(Storage 공개 URL) → `data`(옛 base64 레코드) → `svg`(시연 샘플) |
| 다운로드·ZIP | Storage 사진은 fetch 한 **원본 JPEG 바이트 그대로** (.jpg) · ZIP 에도 그대로 |
| 삭제 | `deletePhoto()` → `DELETE /storage/v1/object/posting-photos/<path>` 후 레코드 제거 |
| 일괄 업로드 | 3장씩 병렬 · 10장마다·마지막에 한 번만 `save()` · 진행 표시 `⏳ Storage 업로드 중… N / M장` |
| 버킷 설정 SQL | [`supabase-storage-setup-r166.sql`](supabase-storage-setup-r166.sql) — 버킷 + storage.objects read/insert/update/delete 정책 |

## 상세 (`assets/app.js`)
- **상수** — `SB_PHOTO_BUCKET = 'posting-photos'` · `PHOTO_UPLOAD_CONCURRENCY = 3` · `PHOTO_UPLOAD_SAVE_EVERY = 10`.
- **URL 헬퍼** — `photoStorageUrl(path)` = `SB_URL + '/storage/v1/object/public/posting-photos/' + path` · `photoStorageUploadUrl`/`photoStorageDeleteUrl` = `SB_URL + '/storage/v1/object/posting-photos/' + path` · `photoUrlOf(ph)` · `photoIsStorage(ph)`.
- **`photoStoragePathFor(week, pid, dong)`** — `2026-12-21/P03/1798165…-ab12cd.jpg`. 한글 없이 폴더(게첨주/게시대-동) 단위로 정리한다.
- **`photoStorageUpload(path, dataUrl)`** — `photoDataUrlBytes()` 로 DataURL → `Uint8Array` → `Blob(image/jpeg)` → `fetch(POST, headers: sbHeaders({ 'Content-Type': 'image/jpeg', 'x-upsert': 'true', 'cache-control': '3600' }))`. 응답 `{ ok, status, data }`.
- **`photoStorageDelete(path)`** — `fetch(DELETE, headers: sbHeaders({}))`.
- **`addPhotoRecord(o)`** — `path`·`url` 가 있으면 `data` 를 저장하지 않는다 (`if (o.data && !path && !url) ph.data = o.data;` 로 옛 호출 호환). `o.deferSave` 면 `save()` 를 건너뛴다(일괄 업로드용).
- **`handlePhotoFiles(files, pid, dong)`** — 장수와 무관하게 3장씩 병렬로 Canvas 압축→Storage 업로드→`addPhotoRecord(deferSave:true)`. 10장마다 `save()`, 마지막 `finish()` 에서 `save(); renderPhotoPanel();`. 실패한 사진은 레코드에 넣지 않고 오류 토스트(`게첨사진 업로드 실패 — …`)로 알린다. 진행률은 `#photoMsg` 에 표시하고 끝나면 비운다.
- **`deletePhoto(id)`** — Storage 사진은 `photoStorageDelete(ph.path)` 성공 시 `게첨사진을 삭제했습니다 (Storage 파일 포함).` / 실패 시 기록만 지우고 오류 토스트. base64·시연 샘플은 종전처럼 기록만 삭제.
- **`downloadPhoto(a, phId)`** — `photoIsStorage(ph)` 면 `photoFetchArrayBuffer(photoUrlOf(ph))` → Blob → `.jpg` 로 저장. 옛 base64·샘플은 기존 `photoPngOf` 경로.
- **ZIP (`runPhotoZipDownload`)** — `photoIsStorage(ph)` 면 Storage 원본 JPEG 바이트를 그대로 `entries.push({ name: photoZipEntryName(ph, used, 'jpg'), bytes })`. 샘플·base64 는 기존 `photoJpegDataUrlOf`.
- **`photoDataOf(ph)`** — `ph.data` → `photoUrlOf(ph)` → `samplePhotoSvg(...)`. 미리보기·보관함·마이페이지·게첨 확인서 인쇄·폴더 카드 썸네일이 모두 이 함수를 쓴다.
- **`photoMeta(ph)`** — `url`·`path`·`storage` 추가.
- **검증 훅** — `SEOSAN_VERIFY.photoStorage()` (bucket·publicBase·uploadBase·concurrency).

## 건드리지 않은 것
- `lottery_state` 의 접수·추첨·배치·회원·정책 데이터 · `EXCEL_SEED_REV 9` · `DRAW_BACKFILL_REV 3` · 기존 base64·시연 샘플 레코드 호환 · `sb_secret_` 없음(공개키만).

## 테스트 P03 1장 확인
- 라이브 `lottery_state`(version 72, 2026-12-25 10:50 KST)의 `db.photos` 는 **104장 전부 시연 샘플**(`PH-S0001`~`PH-S0104`, `sample:true`)이고, 업로드 테스트한 `P03`(석림주공사거리 · 전체 1면) 사진은 **서버에 남아 있지 않았다** (비샘플·base64 사진 0장 · photos 용량 44KB). 정리(삭제)할 테스트 사진 없음.

## 검증
### 로컬 (`verify_r166.py`, 37/37 PASS)
- 정적: 캐시 버스터 33개 `20261225r166` · Storage 상수·URL·경로 · `photoDataOf` 우선순위 · `addPhotoRecord` 메타데이터만 · `handlePhotoFiles` 병렬·진행·실패 처리 · `deletePhoto` Storage DELETE · 다운로드·ZIP 원본 JPEG · SQL 정책 4종 · README r166 · 비밀키 없음.
- Chromium(로컬 서버 + Storage 응답 목(Mock), 공용 서버 동기화 OFF):
  - 1장 업로드 → Storage POST 1회 · JPEG(FFD8) 240KB 이하 · 레코드에 `data` 없음(`url`·`path`·`bytes`·`w:1280`·`h:853`·`quality`) · 카드·미리보기·마이페이지 상세가 공개 URL 사용.
  - 원본 다운로드 `.jpg` 바이트 = 업로드본 · ZIP 주차 내 Storage 사진이 원본 JPEG 바이트 그대로(CRC 정상).
  - 삭제 → Storage DELETE 1회 · 저장소에서 제거 · 레코드 원복.
  - 5장 일괄 → POST 5회 · 전부 메타데이터만(localStorage 저장본 포함) · 재로딩 뒤 유지 · 5장 모두 삭제 후 원복.
  - 업로드 403 실패 → 레코드 등록 안 함 · 오류 토스트 표시.
  - 옛 base64 레코드 호환(표시·삭제 시 Storage DELETE 없음).
- 공용 DB 읽기 전용 회귀 — version 변경 없음.

### 라이브 (`verify_live_r166.py`, 17/17 PASS · 2026-12-25 · GitHub Pages 배포 뒤)
- `https://tea100a-svg.github.io/seosan-banner-lottery/admin-photos.html?v=20261225r166` — app.js 캐시 버스터 `20261225r166` · `SEOSAN_VERIFY.photoStorage()` 버킷 `posting-photos` · 공용 서버 연결 · 콘솔 오류 0.
- **Storage 직접 확인** — 공개키로 임시 JPEG 업로드 200 → 공개 URL 200(`image/jpeg`, 바이트 동일) → 목록에 표시 → 삭제 200 → 목록에서 사라짐. `_verify/` 목록 비어 있음(임시 객체 정리 완료).
- **P03 테스트 1장 실제 업로드→정리** (2026-12-21 주차 · `P03` 석림주공사거리 · 전체 1면):
  - 업로드 → `posting-photos/2026-12-21/P03/1798165592872-xuez33.jpg` (장변 1280px · 854px · JPEG 0.82 · 35,126 bytes) · 레코드 `PH-0001` 에 `data` 없음 · `url`·`path`·`bytes`·`w`·`h`·`quality` 만.
  - 공용 DB `lottery_state` version 74→75 · photos 104→105장 · **state 용량 +450 bytes** (압축 후 35KB 사진이 base64 로 들어가면 +47KB 였음) · 업로드→공용 DB 저장 **2.9초** · `🔄 동기화 중…` 멈춤 없음.
  - Storage 공개 URL 조회 HTTP 200 · `image/jpeg` · 레코드 `bytes` 와 일치 · JPEG(FFD8) · 관리자 카드 `img src` = 공개 URL.
  - 삭제 → Storage DELETE · 공용 DB version 75→76 · photos 104장 원복 · `2026-12-21/P03` Storage 목록 비어 있음.
  - **원상복구 확인** — 테스트 전후 `lottery_state` 구조 비교 결과 바뀐 키 없음(접수·추첨·배치·회원·시연 샘플 사진 104장 그대로). 최종 version 76 · 비샘플 사진 0장 · `data` 사진 0장.
- 라이브 `status.html?v=20261225r166` 콘솔 오류 0 · 공용 서버 연결.
- 참고: Supabase Storage 공개 URL 은 CDN 캐시(`cache-control: 3600`)가 있어 파일 삭제 직후에도 최대 1시간가량 캐시된 그림이 보일 수 있음(목록·DB 에서는 즉시 사라짐 — 테스트에서도 `list` 로 확인).
