-- 피드백을 한 건씩 저장하고 비로그인 사용자에게는 추가 권한만 부여합니다.
create table public.tarot_feedback (
    id bigint generated always as identity primary key,
    created_at timestamptz not null default now(),
    rating smallint not null check (rating between 1 and 5),
    improvements text[] not null default '{}'
        check (improvements <@ array['카드 해석', '고민과의 관련성', '조언의 실용성', '말투', '답변 길이', '기타']::text[]),
    comment text check (char_length(comment) <= 300),
    persona text not null check (char_length(persona) between 1 and 50),
    category text not null check (char_length(category) between 1 and 50)
);

alter table public.tarot_feedback enable row level security;
revoke all on public.tarot_feedback from anon, authenticated;
grant insert (rating, improvements, comment, persona, category) on public.tarot_feedback to anon;
create policy "비로그인 피드백 제출" on public.tarot_feedback
    for insert to anon with check (true);
