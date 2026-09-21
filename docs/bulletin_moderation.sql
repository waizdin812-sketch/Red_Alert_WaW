-- 留言审核字段。历史留言默认视为已通过，避免升级后消失。
alter table public.bulletin_messages
    add column if not exists approved boolean not null default true;

create index if not exists bulletin_messages_approved_created_at_idx
    on public.bulletin_messages (approved, created_at desc);
