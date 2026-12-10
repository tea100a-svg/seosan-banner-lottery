-- ============================================================================
--  서산시 현수막 지정게시대 추첨 홈페이지 — 실서버(2단계) 스키마 초안 r1
--  작성: 2026-12-11 (r149 보안 대비 패치와 함께) · 설계 설명: docs/server-security-plan.md
--
--  ⚠️ 이 파일은 초안입니다. 실제 적용 전 반드시 별도 테스트 프로젝트에서 먼저 실행해 보고,
--     협회·개발 담당 검토를 거친 뒤 운영 프로젝트에 적용하세요.
--
--  핵심 원칙
--   1) 접수·추첨·권한의 최종 판단은 서버(DB·Edge Function)에서만.
--   2) 추첨은 한 회차에 한 번 (draws.round_id UNIQUE).
--   3) 감사 로그는 추가만 가능 (UPDATE/DELETE 금지 + 해시 체인).
--   4) 개인정보는 본인과 업무상 필요한 역할만 (RLS).
-- ============================================================================

create extension if not exists pgcrypto;

-- ── 역할 ─────────────────────────────────────────────────────────────────────
do $$ begin
  create type member_role as enum ('master', 'staff', 'team', 'member');
exception when duplicate_object then null; end $$;

-- ── 회원 (관리자·협회직원·승인팀·일반회원) ────────────────────────────────────
create table if not exists members (
  id            uuid primary key default gen_random_uuid(),
  auth_uid      uuid unique,                       -- Supabase Auth 사용자와 연결
  login_id      text unique not null,
  name          text not null,
  company       text,
  role          member_role not null default 'member',
  team          text,                              -- 공문심사팀·정치심사팀·행사심사팀 등
  assoc         boolean not null default false,     -- 협회 등록 회원사 여부
  phone         text,                              -- 화면에는 마스킹해서 표시
  email         text,
  status        text not null default 'active' check (status in ('pending','active','blocked','deleted')),
  consented_at  timestamptz,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now()
);

-- ── 게시대 ───────────────────────────────────────────────────────────────────
create table if not exists placements (
  id          text primary key,                    -- 예: A-108
  name        text not null,
  base_name   text,
  dong        text not null,
  day         char(1) not null check (day in ('월','화','수')),
  cap         int  not null default 1,
  kind        text not null default 'normal' check (kind in ('normal','official','political')),
  broken      boolean not null default false,
  memo        text
);

-- ── 회차(주) ─────────────────────────────────────────────────────────────────
create table if not exists rounds (
  id          text primary key,                    -- 예: 2026-W51
  label       text not null,                       -- 예: 2026년 12월 4주차 주간 추첨
  open_at     date not null,
  close_at    date not null,
  draw_at     timestamptz not null,
  post_start  date not null,
  post_end    date not null
);

-- ── 접수 ─────────────────────────────────────────────────────────────────────
create table if not exists applications (
  id           uuid primary key default gen_random_uuid(),
  round_id     text not null references rounds(id),
  member_id    uuid references members(id),
  wait_no      text,                               -- 추첨 전 대기번호 W-2026-W51-01
  official_no  text,                               -- 당첨 확정 공식번호 2026-W51-01
  company      text not null,
  advertiser   text,
  owner        text,                               -- 신청인(대표)
  phone        text,
  email        text,
  text_copy    text,                               -- 현수막 문구 (text 는 예약어라 이름 변경)
  qty          int  not null default 1 check (qty between 1 and 10),
  priority     jsonb not null default '{}'::jsonb, -- {"1":[..],"2":[..],"3":[..]}
  slot_assign  text,
  weight       numeric(6,3) not null default 1.000,-- 추첨 가중치(가산점 반영)
  status       text not null default '접수' ,
  design_file  text,
  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now(),
  unique (round_id, wait_no)
);
create index if not exists applications_round_idx on applications(round_id, status);
create index if not exists applications_member_idx on applications(member_id);

-- ── 추첨 기록 (한 회차 한 번 · 불변) ─────────────────────────────────────────
create table if not exists draws (
  id           uuid primary key default gen_random_uuid(),
  round_id     text not null references rounds(id),
  executed_by  uuid not null references members(id),
  executed_at  timestamptz not null default now(),
  seed         text not null,                      -- 128비트 난수(16진수)
  engine       text not null default 'sha256-sfc32-r1',
  pool_seal    text not null,                      -- 명단 확인 도장 (SHA-256, 64자)
  result_seal  text not null,                      -- 결과 확인 도장
  pool_count   int  not null,
  result       jsonb not null,                     -- {접수id: [게시대...]}
  awarded      int  not null default 0,
  losers       int  not null default 0,
  seats        int  not null default 0,
  seq          int  not null default 1,            -- 정정 시 증가(원본은 보존)
  constraint draws_one_per_round unique (round_id)   -- ★ 같은 회차 두 번 추첨 불가
);

-- ── 회차별 배정 결과 ─────────────────────────────────────────────────────────
create table if not exists draw_entries (
  draw_id        uuid not null references draws(id),
  application_id uuid not null references applications(id),
  placement_id   text not null references placements(id),
  slot           text,
  stage          int,
  qty            int not null default 1,
  primary key (draw_id, application_id, placement_id)
);

-- ── 감사 로그 (추가 전용 + 해시 체인) ────────────────────────────────────────
create table if not exists audit_log (
  id         bigserial primary key,
  at         timestamptz not null default now(),
  actor_id   uuid references members(id),
  actor_role text,
  action     text not null,                        -- '추첨', '권한변경', '가산점', '개인정보열람' …
  target     text,
  before     jsonb,
  after      jsonb,
  ip         inet,
  ua         text,
  prev_hash  text,
  hash       text not null
);

create or replace function audit_log_chain() returns trigger
language plpgsql as $$
declare prev text;
begin
  -- 동시 입력을 한 줄로 세워 체인이 갈라지지 않게 한다
  perform pg_advisory_xact_lock(734991);
  select hash into prev from audit_log order by id desc limit 1;
  new.prev_hash := prev;
  new.hash := encode(digest(
      coalesce(prev,'') || '|' || new.at::text || '|' || coalesce(new.actor_id::text,'') ||
      '|' || new.action || '|' || coalesce(new.target,'') ||
      '|' || coalesce(new.before::text,'') || '|' || coalesce(new.after::text,''), 'sha256'), 'hex');
  return new;
end $$;

drop trigger if exists trg_audit_chain on audit_log;
create trigger trg_audit_chain before insert on audit_log
for each row execute function audit_log_chain();

create or replace function audit_log_immutable() returns trigger
language plpgsql as $$
begin
  raise exception '감사 로그는 수정·삭제할 수 없습니다 (r1 스키마)';
end $$;

drop trigger if exists trg_audit_immutable on audit_log;
create trigger trg_audit_immutable before update or delete on audit_log
for each row execute function audit_log_immutable();

-- ── 서버 추첨 실행 골격 (실제 계산은 Edge Function 권장) ────────────────────
--  · 아래 함수는 '명단 도장'을 서버에서 같은 규칙으로 다시 계산하는 예시입니다.
--    JS 의 drawRosterText() 와 같은 글자가 나오도록 맞춰 두었습니다(순서: 대기번호).
create or replace function roster_seal(p_round text) returns text
language sql stable as $$
  select encode(digest(
    'SBL-ROSTER-v1' || E'\n' ||
    coalesce(string_agg(
      coalesce(wait_no, id::text) || E'\t' || company || E'\t' || qty::text || E'\t' ||
      to_char(weight, 'FM990.000') || E'\t' ||
      coalesce(array_to_string(priority->'1', '+'), '') || E'\t' ||
      coalesce(array_to_string(priority->'2', '+'), '') || E'\t' ||
      coalesce(array_to_string(priority->'3', '+'), ''),
      E'\n' order by coalesce(wait_no, id::text)), ''), 'sha256'), 'hex')
  from applications
  where round_id = p_round and status = '추첨대기';
$$;

-- ── 개인정보 파기 기록 ───────────────────────────────────────────────────────
create table if not exists purge_log (
  id      bigserial primary key,
  at      timestamptz not null default now(),
  kind    text not null,        -- '접수 1년 경과', '게첨사진 3개월 경과'
  cnt     int  not null,
  by_user uuid references members(id)
);

-- ── 동의 이력 ────────────────────────────────────────────────────────────────
create table if not exists consents (
  id         bigserial primary key,
  member_id  uuid references members(id),
  kind       text not null,     -- '수집이용', '제3자제공', '마케팅'
  version    text not null,
  agreed     boolean not null,
  agreed_at  timestamptz not null default now(),
  ip         inet
);

-- ============================================================================
--  행 단위 보안(RLS)
-- ============================================================================
alter table members      enable row level security;
alter table applications enable row level security;
alter table draws        enable row level security;
alter table draw_entries enable row level security;
alter table audit_log    enable row level security;
alter table consents     enable row level security;

-- 내 정보
drop policy if exists members_self on members;
create policy members_self on members
  for select using (auth_uid = auth.uid());

-- 접수: 본인 것만 (관리자·직원은 서버 함수/서비스 키로만)
drop policy if exists apps_self_select on applications;
create policy apps_self_select on applications
  for select using (member_id in (select id from members where auth_uid = auth.uid()));

drop policy if exists apps_self_insert on applications;
create policy apps_self_insert on applications
  for insert with check (
    member_id in (select id from members where auth_uid = auth.uid() and status = 'active')
  );

-- 추첨 결과: 공개 화면에서도 볼 수 있게 읽기 허용(개인정보 없는 값만), 쓰기는 서버만
drop policy if exists draws_public_read on draws;
create policy draws_public_read on draws for select using (true);

-- 감사 로그: 아무도 직접 읽지 못한다(서버 함수로만 조회). 쓰기 정책 없음 = 서비스 키만.
-- （필요하면 마스터 전용 읽기 정책을 별도로 만들어 조회 화면에 연결)
drop policy if exists audit_master_read on audit_log;
create policy audit_master_read on audit_log
  for select using (
    exists (select 1 from members m where m.auth_uid = auth.uid() and m.role = 'master')
  );

drop policy if exists consents_self on consents;
create policy consents_self on consents
  for select using (member_id in (select id from members where auth_uid = auth.uid()));

-- ============================================================================
--  확인용 질의 (적용 후 손으로 돌려 보세요)
-- ============================================================================
-- 1) 같은 회차 두 번 추첨이 막히는지
--    insert into draws (round_id, executed_by, seed, pool_seal, result_seal, pool_count, result)
--    values ('2026-W51', '<마스터 id>', 'AB..', 'CD..', 'EF..', 100, '{}'::jsonb);
--    → 같은 회차로 한 번 더 실행하면 unique 위반으로 실패해야 정상
-- 2) 감사 로그 수정이 막히는지
--    update audit_log set action = '조작' where id = 1;   → 예외 발생해야 정상
-- 3) 명단 도장
--    select roster_seal('2026-W51');
