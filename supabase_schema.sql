-- ================================================================
-- Lumiforge v3 — Supabase Schema
-- Run this in: Supabase Dashboard → SQL Editor → New Query → Run
-- ================================================================

-- Enable UUID extension
create extension if not exists "uuid-ossp";

-- ── Documents ────────────────────────────────────────────────────
create table if not exists documents (
  id            uuid primary key default uuid_generate_v4(),
  user_id       uuid references auth.users(id) on delete cascade,
  filename      text not null,
  hash          text,
  chunk_count   int default 0,
  text_preview  text,
  created_at    timestamptz default now()
);

-- ── Analysis Results ─────────────────────────────────────────────
create table if not exists analysis_results (
  id                uuid primary key default uuid_generate_v4(),
  user_id           uuid references auth.users(id) on delete cascade,
  document_id       uuid references documents(id) on delete set null,
  query             text,
  overall_status    text,
  compliance_score  int,
  risk_level        text,
  summary           text,
  blockchain_tx     text,
  framework_results jsonb,
  recommendations   jsonb,
  created_at        timestamptz default now()
);

-- ── Risks ────────────────────────────────────────────────────────
create table if not exists risks (
  id            uuid primary key default uuid_generate_v4(),
  user_id       uuid references auth.users(id) on delete cascade,
  title         text not null,
  description   text,
  category      text,
  likelihood    int default 3,
  impact        int default 3,
  risk_score    int,
  severity      text,
  status        text default 'open',
  owner         text,
  frameworks    jsonb default '[]',
  linked_controls jsonb default '[]',
  created_at    timestamptz default now()
);

-- ── Incidents ────────────────────────────────────────────────────
create table if not exists incidents (
  id                uuid primary key default uuid_generate_v4(),
  user_id           uuid references auth.users(id) on delete cascade,
  title             text not null,
  description       text,
  severity          text default 'P3',
  severity_label    text,
  category          text,
  status            text default 'open',
  affected_systems  jsonb default '[]',
  reported_by       text,
  frameworks_impacted jsonb default '[]',
  response_actions  jsonb default '[]',
  timeline          jsonb default '[]',
  created_at        timestamptz default now()
);

-- ── Controls ─────────────────────────────────────────────────────
create table if not exists controls (
  id            uuid primary key default uuid_generate_v4(),
  user_id       uuid references auth.users(id) on delete cascade,
  name          text not null,
  description   text,
  framework     text default 'SOC2',
  control_id    text,
  category      text,
  status        text default 'not_implemented',
  owner         text,
  notes         text,
  linked_risks  jsonb default '[]',
  updated_at    timestamptz,
  created_at    timestamptz default now()
);

-- ── Evidence ─────────────────────────────────────────────────────
create table if not exists evidence (
  id            uuid primary key default uuid_generate_v4(),
  user_id       uuid references auth.users(id) on delete cascade,
  control_id    uuid references controls(id) on delete cascade,
  title         text not null,
  description   text,
  evidence_type text,
  created_at    timestamptz default now()
);

-- ── Vendors ──────────────────────────────────────────────────────
create table if not exists vendors (
  id                    uuid primary key default uuid_generate_v4(),
  user_id               uuid references auth.users(id) on delete cascade,
  name                  text not null,
  category              text,
  risk_tier             text,
  data_access           jsonb default '[]',
  contact_email         text,
  review_frequency_days int default 365,
  status                text default 'active',
  next_review_date      timestamptz,
  created_at            timestamptz default now()
);

-- ── Employees ────────────────────────────────────────────────────
create table if not exists employees (
  id                  uuid primary key default uuid_generate_v4(),
  user_id             uuid references auth.users(id) on delete cascade,
  name                text not null,
  email               text not null,
  department          text,
  role                text,
  manager             text,
  start_date          text,
  onboarding_tasks    jsonb default '[]',
  onboarding_complete boolean default false,
  created_at          timestamptz default now()
);

-- ── Policies ─────────────────────────────────────────────────────
create table if not exists policies (
  id                      uuid primary key default uuid_generate_v4(),
  user_id                 uuid references auth.users(id) on delete cascade,
  title                   text not null,
  category                text,
  content                 text,
  version                 text default '1.0',
  frameworks              jsonb default '[]',
  status                  text default 'draft',
  approval_status         text default 'pending',
  requires_acknowledgment boolean default true,
  approvers               jsonb default '[]',
  next_review_date        timestamptz,
  created_at              timestamptz default now()
);

-- ── Agent Runs (MCP history) ─────────────────────────────────────
create table if not exists agent_runs (
  id          uuid primary key default uuid_generate_v4(),
  user_id     uuid references auth.users(id) on delete cascade,
  agent       text not null,
  input       jsonb,
  output      jsonb,
  model_used  text,
  created_at  timestamptz default now()
);

-- ================================================================
-- Row Level Security — users can only see their own data
-- ================================================================
do $$ 
declare t text;
begin
  foreach t in array array['documents','analysis_results','risks','incidents','controls','evidence','vendors','employees','policies','agent_runs'] loop
    execute format('alter table %I enable row level security', t);
    execute format('
      create policy if not exists "%s_user_isolation" on %I
      for all using (auth.uid() = user_id)
      with check (auth.uid() = user_id)
    ', t, t);
  end loop;
end $$;

-- ================================================================
-- Indexes for common queries
-- ================================================================
create index if not exists idx_risks_user_status      on risks(user_id, status);
create index if not exists idx_incidents_user_status  on incidents(user_id, status);
create index if not exists idx_controls_user_framework on controls(user_id, framework);
create index if not exists idx_agent_runs_user_agent  on agent_runs(user_id, agent);
create index if not exists idx_analysis_user_doc      on analysis_results(user_id, document_id);

select 'Lumiforge schema installed successfully ✓' as result;
