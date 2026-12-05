create table if not exists interests (
    id uuid primary key default gen_random_uuid(),
    sender_id uuid references users(id) on delete cascade not null,
    receiver_id uuid references users(id) on delete cascade not null,
    status text default 'pending',
    created_at timestamptz default now(),
    updated_at timestamptz default now(),
    unique(sender_id, receiver_id)
);

create table if not exists matches (
    id uuid primary key default gen_random_uuid(),
    user1_id uuid references users(id) on delete cascade not null,
    user2_id uuid references users(id) on delete cascade not null,
    created_at timestamptz default now(),
    unique(user1_id, user2_id)
);

alter table interests enable row level security;
drop policy if exists "Users can see their own interests" on interests;
create policy "Users can see their own interests" on interests for select using (auth.uid() = sender_id or auth.uid() = receiver_id);
drop policy if exists "Users can send interests" on interests;
create policy "Users can send interests" on interests for insert with check (auth.uid() = sender_id);
drop policy if exists "Users can update their received interests" on interests;
create policy "Users can update their received interests" on interests for update using (auth.uid() = receiver_id or auth.uid() = sender_id);