-- ============================================================================
--  서산시 현수막 지정게시대 추첨 홈페이지 — 게첨사진 Storage 버킷 (r166)
--  프로젝트: https://bnkxjvetecaumnqotijw.supabase.co
--  · 게첨사진을 lottery_state(JSONB) 에서 빼고 Storage 버킷 posting-photos 에 보관한다.
--  · 브라우저에는 publishable(공개) 키만 쓴다. 관리자 전용 비밀키는 쓰지 않는다.
--  · Supabase 대시보드 → SQL Editor 에 이 파일을 그대로 붙여넣고 Run 한 번.
--  · 실행하면 버킷 posting-photos(공개 읽기) + anon 업로드·수정·삭제 정책이 생긴다.
--    (공개 읽기 = 버킷을 public 으로 두어 /storage/v1/object/public/posting-photos/... 로 조회)
-- ============================================================================

-- 1) 버킷 posting-photos — 공개 읽기 · 파일 1개 최대 256KB · 이미지(jpeg/png/webp)
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('posting-photos', 'posting-photos', true, 262144,
        array['image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do update
   set public             = true,
       file_size_limit    = excluded.file_size_limit,
       allowed_mime_types = excluded.allowed_mime_types;

-- 2) storage.objects 행 단위 보안(RLS) — posting-photos 버킷만 허용
drop policy if exists posting_photos_read   on storage.objects;
create policy posting_photos_read   on storage.objects
  for select to anon, authenticated
  using (bucket_id = 'posting-photos');

drop policy if exists posting_photos_insert on storage.objects;
create policy posting_photos_insert on storage.objects
  for insert to anon, authenticated
  with check (bucket_id = 'posting-photos');

drop policy if exists posting_photos_update on storage.objects;
create policy posting_photos_update on storage.objects
  for update to anon, authenticated
  using (bucket_id = 'posting-photos')
  with check (bucket_id = 'posting-photos');

drop policy if exists posting_photos_delete on storage.objects;
create policy posting_photos_delete on storage.objects
  for delete to anon, authenticated
  using (bucket_id = 'posting-photos');

-- 3) 확인용 질의 (필요할 때만 실행)
-- select id, name, public, file_size_limit, allowed_mime_types from storage.buckets where id = 'posting-photos';
-- select policyname, cmd from pg_policies where schemaname = 'storage' and tablename = 'objects' and policyname like 'posting_photos_%';
