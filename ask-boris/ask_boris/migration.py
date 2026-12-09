"""The index's tables in Postgres, and what the serving role may do with them.

Design task T-05 (docs/design.md, "Data": the table of tables, S-40, S-41;
"Two database roles", S-42). Contract C-011, rules C011-4 to C011-6,
C011-17 and C011-18.

Run as the writer role, which owns the schema `ask_boris` and everything
in it; never by the serving process. The schema and both roles are
platform's (C011-4). Every statement may run again on a database it was
already applied to, and nothing here takes away what a version still
serving uses (C011-18): a later change only adds.

The day's numbers (`daily_numbers` and its view) are design task T-11
(docs/design.md, "The day's numbers"; S-41). The serving role adds to
the table; the view is read by whatever publishes the numbers (OQ-027),
never by the service.

The question log (`question_log` and `purge_question_log()`) is design
task T-22 (docs/design.md, "Data"; S-71, S-72; SPEC.md R-048). The serving
role may add an entry and run the purge, and nothing else: it cannot read,
change or delete an entry. The purge runs with the writer role's rights
(`security definer`) and removes every entry whose hour is 12 days old or
more (S-73).
"""

from ask_boris.day_numbers import RANGES, WRITTEN_KINDS
from ask_boris.question_log import PURGE_AFTER

SCHEMA = "ask_boris"
SERVING_ROLE = "ask_boris_serving"
PURGE_DAYS = PURGE_AFTER.days

STATEMENTS = (
    # Tables go into this project's schema only (C011-5): it is first on the
    # writer role's search path, and this refuses to run anywhere else.
    f"""
    do $$
    begin
        if current_schema() is distinct from '{SCHEMA}' then
            raise exception 'the migration runs in the schema {SCHEMA} only';
        end if;
    end
    $$
    """,
    # One row per text and model; never changed, removed with the last
    # version that uses it. Search is exact, so no vector index (S-40).
    """
    create table if not exists embeddings (
        model text not null,
        text_hash text not null,
        vector vector not null,
        primary key (model, text_hash)
    )
    """,
    # One row per passage hash. The text is published material, never a
    # visitor's. `search` is the text-search vector of the embedded text.
    """
    create table if not exists passages (
        passage_hash text primary key,
        text_hash text not null,
        kind text not null,
        repository text not null,
        source_commit text not null,
        path text not null,
        title text not null,
        trail text[] not null,
        section text,
        url text not null,
        text text not null,
        status text,
        synthetic boolean not null,
        search tsvector not null
    )
    """,
    "create index if not exists passages_text_hash on passages (text_hash)",
    # One row per version: its embedding model, when it was completed, the
    # units it used, and the last day a question was answered from it.
    """
    create table if not exists index_state (
        version text primary key,
        model text not null,
        completed_at timestamptz,
        units double precision,
        last_used date
    )
    """,
    # The list of passages of each version.
    """
    create table if not exists index_versions (
        version text not null references index_state on delete cascade,
        passage_hash text not null references passages,
        synthetic boolean not null,
        primary key (version, passage_hash)
    )
    """,
    # T-11: one row per day and kind of result, holding counts, units and
    # the number of questions in each time range; no text, no address,
    # nothing about one visitor (R-034).
    """
    create table if not exists daily_numbers (
        day date not null,
        kind text not null,
        count integer not null,
        counted_calls integer not null,
        units double precision not null,
        fallback_answers integer not null,
        time_ranges integer[] not null,
        start_ranges integer[] not null,
        primary key (day, kind)
    )
    """,
    # S-41: every day from the day of the first row to today (UTC), every
    # kind, with zeros where nothing was written. A lost table therefore
    # shows as numbers starting later, never as days of zeros.
    f"""
    create or replace view daily_numbers_by_day as
    select
        span.day,
        kinds.kind,
        coalesce(n.count, 0) as count,
        coalesce(n.counted_calls, 0) as counted_calls,
        coalesce(n.units, 0) as units,
        coalesce(n.fallback_answers, 0) as fallback_answers,
        coalesce(n.time_ranges, array_fill(0, array[{RANGES}])) as time_ranges,
        coalesce(n.start_ranges, array_fill(0, array[{RANGES}])) as start_ranges
    from (
        select generate_series(
            min(day), (now() at time zone 'utc')::date, interval '1 day'
        )::date as day
        from daily_numbers
    ) as span
    cross join (values {", ".join(f"('{kind}')" for kind in WRITTEN_KINDS)}) as kinds (kind)
    left join daily_numbers as n on n.day = span.day and n.kind = kinds.kind
    """,
    # S-42: what the serving role may do, and nothing more (C011-6).
    f"grant select on embeddings, passages, index_versions, index_state to {SERVING_ROLE}",
    f"grant update (last_used) on index_state to {SERVING_ROLE}",
    # T-11: add one question's counts to the day's row; adding reads the row
    # it adds to. Nothing on the view.
    f"grant select, insert, update on daily_numbers to {SERVING_ROLE}",
    # T-22: one row per question logged, exactly R-048's fields. No
    # address, no hash of one, no earlier turn's text, no identifier.
    """
    create table if not exists question_log (
        id uuid primary key default gen_random_uuid(),
        asked_hour timestamptz not null,
        question text not null,
        rewritten text,
        result_kind text not null,
        result_text text not null,
        cited_links text[] not null,
        earlier_turns integer not null,
        index_version text not null
    )
    """,
    "create index if not exists question_log_asked_hour on question_log (asked_hour)",
    # S-72, S-73: an entry whose hour is 12 days old or more is removed; the
    # hour is cut down, so a daily purge, even a day late, keeps every entry
    # under 14 days.
    f"""
    create or replace function purge_question_log() returns integer
    language sql security definer
    set search_path = {SCHEMA}, pg_temp
    as $$
        with removed as (
            delete from {SCHEMA}.question_log
            where asked_hour <= now() - interval '{PURGE_DAYS} days'
            returning 1
        )
        select count(*)::integer from removed
    $$
    """,
    # A function may be run by anyone unless that is taken away.
    "revoke all on function purge_question_log() from public",
    f"grant execute on function purge_question_log() to {SERVING_ROLE}",
    f"grant insert on question_log to {SERVING_ROLE}",
)
