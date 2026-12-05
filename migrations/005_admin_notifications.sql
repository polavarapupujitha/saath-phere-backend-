create table if not exists notifications (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references users(id) on delete cascade not null,
    title text not null,
    message text not null,
    type text default 'general',
    is_read boolean default false,
    created_at timestamptz default now()
);

create table if not exists subscriptions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references users(id) on delete cascade not null,
    plan_name text not null,
    amount_paid numeric not null,
    status text default 'active',
    valid_until timestamptz not null,
    razorpay_plan_id text,
    created_at timestamptz default now()
);

alter table notifications enable row level security;
alter table subscriptions enable row level security;
drop policy if exists "Users can view own notifications" on notifications;
create policy "Users can view own notifications" on notifications for select using (auth.uid() = user_id);
drop policy if exists "Users can view own subscriptions" on subscriptions;
create policy "Users can view own subscriptions" on subscriptions for select using (auth.uid() = user_id);