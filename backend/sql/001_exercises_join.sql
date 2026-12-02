-- Run once in the Supabase SQL editor (Dashboard -> SQL Editor).
-- Turns "Exercises" into a join table so one day can have many exercises:
--   Workout (plan) -> day table row -> Exercises rows -> Upper/Lower/Core/Cardio
-- The "Exercises" table is empty, so nothing is lost. Day tables are not changed.

begin;

-- 1. Remove the contradictory foreign keys that tied Exercises.id to every day table.
alter table public."Exercises" drop constraint if exists "Exercises_id_fkey";
alter table public."Exercises" drop constraint if exists "Exercises_id_fkey1";
alter table public."Exercises" drop constraint if exists "Exercises_id_fkey2";
alter table public."Exercises" drop constraint if exists "Exercises_id_fkey3";
alter table public."Exercises" drop constraint if exists "Exercises_id_fkey4";
alter table public."Exercises" drop constraint if exists "Exercises_id_fkey5";
alter table public."Exercises" drop constraint if exists "Exercises_id_fkey6";

-- 2. Each row gets its own id; the category ids are optional (exactly one is filled per row).
alter table public."Exercises" alter column id set default gen_random_uuid();
alter table public."Exercises" alter column upper_id  drop default;
alter table public."Exercises" alter column lower_id  drop default;
alter table public."Exercises" alter column core_id   drop default;
alter table public."Exercises" alter column cardio_id drop default;

-- 3. Link to the plan and the day, plus the prescription for this plan.
alter table public."Exercises"
  add column if not exists plan_id    uuid references public."Workout"(wout_id) on delete cascade,
  add column if not exists day        text check (day in
        ('monday','tuesday','wednesday','thursday','friday','saturday','sunday')),
  add column if not exists day_wout_id uuid,      -- equals Workout.<day> and the day table's id / wout_id
  add column if not exists position   smallint,
  add column if not exists sets       smallint,
  add column if not exists reps       text;       -- e.g. '8-12' or '20-40 sec'

alter table public."Exercises"
  add constraint exercises_one_category check (
    (upper_id is not null)::int + (lower_id is not null)::int +
    (core_id  is not null)::int + (cardio_id is not null)::int = 1);

create index if not exists exercises_plan_idx on public."Exercises"(plan_id);
create index if not exists exercises_day_idx  on public."Exercises"(day_wout_id);

commit;
