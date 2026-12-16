-- ============================================================================
--  서산시 현수막 지정게시대 추첨 홈페이지 — Supabase 공용 실서버 DB 동기화 (r158)
--  프로젝트: https://bnkxjvetecaumnqotijw.supabase.co
--  · 브라우저에는 publishable(공개) 키만 쓴다. 관리자 전용 비밀키는
--    코드·저장소 어디에도 넣지 않는다.
--  · 핵심 업무 데이터(접수·추첨·회수시각·정책·회원·감사 로그)는 lottery_state 의
--    id='main' 한 행(state jsonb)으로 공유한다.
--  · lottery_audit 는 주요 변경(접수·취소·추첨·입고·정책 등)의 감사 기록이다.
--    INSERT·SELECT 만 허용하고 UPDATE·DELETE 정책은 만들지 않는다(추가 전용).
-- ============================================================================

-- 1) 상태 테이블 --------------------------------------------------------------
create table if not exists public.lottery_state (
  id          text primary key,
  state       jsonb not null default '{}'::jsonb,
  version     bigint not null default 1,
  updated_at  timestamptz not null default now(),
  updated_by  text
);

-- 2) 감사 기록 테이블 ---------------------------------------------------------
create table if not exists public.lottery_audit (
  id          bigserial primary key,
  actor       text,
  action      text,
  detail      jsonb,
  created_at  timestamptz not null default now()
);

create index if not exists lottery_audit_created_idx on public.lottery_audit (created_at desc);

-- 3) 행 단위 보안(RLS) --------------------------------------------------------
alter table public.lottery_state enable row level security;
alter table public.lottery_audit enable row level security;

-- lottery_state — 누구나 읽고(공개 현황), main 행만 만들고·고칠 수 있다.
-- (UPDATE 는 version=eq.N 조건과 함께 PATCH 하도록 클라이언트가 맞춘다.)
drop policy if exists lottery_state_read   on public.lottery_state;
create policy lottery_state_read   on public.lottery_state for select to anon, authenticated using (true);

drop policy if exists lottery_state_insert on public.lottery_state;
create policy lottery_state_insert on public.lottery_state for insert to anon, authenticated with check (id = 'main');

drop policy if exists lottery_state_update on public.lottery_state;
create policy lottery_state_update on public.lottery_state for update to anon, authenticated using (id = 'main') with check (id = 'main');

-- DELETE 정책 없음 = 삭제 불가

-- lottery_audit — 읽기·추가만 허용. 수정·삭제 정책 없음(추가 전용 감사 로그).
drop policy if exists lottery_audit_read   on public.lottery_audit;
create policy lottery_audit_read   on public.lottery_audit for select to anon, authenticated using (true);

drop policy if exists lottery_audit_insert on public.lottery_audit;
create policy lottery_audit_insert on public.lottery_audit for insert to anon, authenticated with check (true);

-- 4) 권한 ---------------------------------------------------------------------
grant usage on schema public to anon, authenticated;
grant select, insert, update on public.lottery_state to anon, authenticated;
grant select, insert on public.lottery_audit to anon, authenticated;
grant usage, select on sequence public.lottery_audit_id_seq to anon, authenticated;

-- 5) Realtime (선택 — 현재 앱은 9초 폴링을 쓰고, Realtime 구독도 켜 둘 수 있게 공개)
do $$ begin
  alter publication supabase_realtime add table public.lottery_state;
exception when duplicate_object then null; when undefined_object then null; end $$;
alter table public.lottery_state replica identity full;

-- 6) 초기 확인용 질의 ---------------------------------------------------------
-- select id, version, updated_at, updated_by from public.lottery_state;
-- select id, actor, action, detail, created_at from public.lottery_audit order by id desc limit 20;
