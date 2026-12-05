create table if not exists profile_photos (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references users(id) on delete cascade not null,
    file_path text not null, 
    is_primary boolean default false,
    created_at timestamptz default now()
);

alter table profile_photos enable row level security;
drop policy if exists "Users can view their own photos" on profile_photos;
create policy "Users can view their own photos" on profile_photos for select using (auth.uid() = user_id);
drop policy if exists "Users can insert their own photos" on profile_photos;
create policy "Users can insert their own photos" on profile_photos for insert with check (auth.uid() = user_id);