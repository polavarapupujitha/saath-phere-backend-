create table if not exists chats (
    id uuid primary key default gen_random_uuid(),
    participant1_id uuid references users(id) on delete cascade not null,
    participant2_id uuid references users(id) on delete cascade not null,
    last_message_at timestamptz default now(),
    is_archived boolean default false,
    created_at timestamptz default now(),
    unique(participant1_id, participant2_id)
);

create table if not exists messages (
    id uuid primary key default gen_random_uuid(),
    chat_id uuid references chats(id) on delete cascade not null,
    sender_id uuid references users(id) on delete cascade not null,
    content text,
    message_type text default 'text',
    file_url text,
    is_read boolean default false,
    is_deleted boolean default false,
    created_at timestamptz default now()
);

alter table chats enable row level security;
alter table messages enable row level security;
drop policy if exists "Users can view their chats" on chats;
create policy "Users can view their chats" on chats for select using (auth.uid() = participant1_id or auth.uid() = participant2_id);
drop policy if exists "Users can view messages in their chats" on messages;
create policy "Users can view messages in their chats" on messages for select using (exists (select 1 from chats where chats.id = messages.chat_id and (chats.participant1_id = auth.uid() or chats.participant2_id = auth.uid())));