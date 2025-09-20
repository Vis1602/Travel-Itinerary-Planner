-- Enable pgcrypto for gen_random_uuid if needed
create extension if not exists pgcrypto;
create extension if not exists vector;

-- Users
create table if not exists app_users (
  id uuid primary key default gen_random_uuid(),
  email text unique not null,
  password_hash text not null,
  created_at timestamptz not null default now()
);

-- Itineraries
create table if not exists itineraries (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references app_users(id) on delete cascade,
  destination text not null,
  start_date date not null,
  end_date date not null,
  summary text,
  json_data jsonb not null,
  created_at timestamptz not null default now()
);

-- Search cache (with TTL)
create table if not exists search_cache (
  id bigserial primary key,
  query text not null,
  category text not null,
  response jsonb not null,
  source text not null default 'serpapi',
  created_at timestamptz not null default now(),
  ttl_seconds int not null default 86400
);
create index if not exists search_cache_query_idx on search_cache (query, category);

-- Embeddings table
create table if not exists place_embeddings (
  id bigserial primary key,
  place_id text,
  name text,
  description text,
  rating numeric,
  lat double precision,
  lon double precision,
  embedding vector(384),
  metadata jsonb,
  created_at timestamptz not null default now()
);
create index if not exists place_embeddings_place_idx on place_embeddings (place_id);


