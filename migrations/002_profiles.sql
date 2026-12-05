create table if not exists profiles (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references users(id) on delete cascade unique not null,
    full_name text,
    date_of_birth date,
    gender text,
    marital_status text,
    height_cm integer,
    religion text,
    caste text,
    sub_caste text,
    mother_tongue text,
    location_city text,
    location_state text,
    about_me text,
    profile_completion_percentage integer default 0,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

create table if not exists family_details (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references users(id) on delete cascade unique not null,
    father_occupation text,
    mother_occupation text,
    siblings_count integer,
    family_type text,
    family_values text
);

create table if not exists education_career (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references users(id) on delete cascade unique not null,
    highest_education text,
    college_name text,
    occupation text,
    company_name text,
    annual_income_inr integer
);

create table if not exists horoscope (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references users(id) on delete cascade unique not null,
    manglik_status text,
    rasi text,
    nakshatra text,
    birth_time time,
    birth_place text
);

create table if not exists partner_preferences (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references users(id) on delete cascade unique not null,
    age_min integer,
    age_max integer,
    height_min_cm integer,
    height_max_cm integer,
    religion_preference text,
    caste_preference text,
    sub_caste_preference text,
    education_preference text,
    location_preference text
);

alter table profiles enable row level security;
drop policy if exists "Users can update own profile" on profiles;
drop policy if exists "Public profiles viewable" on profiles;
create policy "Users can update own profile" on profiles for update using (auth.uid() = user_id);
create policy "Public profiles viewable" on profiles for select using (true);