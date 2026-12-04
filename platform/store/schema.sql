-- The count store's tables (platform design, "Data" and "The count store
-- Worker"; ADR-0006). The one definition of the tables: the `cloudflare-*`
-- jobs apply this file to each environment's D1 database with
-- `wrangler d1 execute`, the Worker's tests apply it to a local D1, and the
-- Python fake applies it to SQLite. The Worker never creates a table.
--
-- Every statement is idempotent, so applying the file again changes nothing.
-- There is no migration tool and no bookkeeping table (R-056, fourth
-- criterion): a later change of a column is a new, reviewed SQL file in
-- migrations/, which the deploy script applies after this file, and only
-- when the database lacks the column that file adds (README.md, "Schema
-- versions").
--
-- This file is the whole definition for an empty database. A database made
-- from an earlier version gets the new tables from this file and the new
-- columns from migrations/; the tests check that both end in the same shape.
-- No statement here may name a column that a migration adds (an index on
-- it, say): on an earlier database this file runs before that column
-- exists.
--
-- The schema version below is kept equal to SCHEMA_VERSION in
-- worker/src/index.ts; `health` returns it, and a test of each layer checks
-- that the two agree. Version 2 (T-25, S-8): the table `questions` and the
-- column `reservations.question`; `visitor_counts.n` counts questions.
--
-- schema_version: 2
--
-- What is stored (R-056, fourth criterion): counts, the salted hashes and
-- salts of R-053, the random identifiers of the day's questions, the limits
-- in force, and the monthly records of R-030 with the figures collected for
-- them. Never a visitor's network address (R-053).

-- Per-visitor counter (R-022): HMAC-SHA256 of the address with the day's
-- salt, per UTC day; `n` is the number of the visitor's questions that day
-- holding a call (S-8; at version 1 it counted calls). Production only;
-- deleted by the first call of the next day and by the daily purge.
create table if not exists visitor_counts (
    day text not null,
    visitor_hmac text not null,
    n integer not null,
    primary key (day, visitor_hmac)
);

-- The day's random salt (R-053). Production only; deleted with the
-- visitor rows.
create table if not exists salts (
    day text not null primary key,
    salt text not null
);

-- Usage per UTC day and provider (R-023, R-025, R-048): `workers-ai` in
-- units, `openrouter` in requests.
create table if not exists usage (
    day text not null,
    provider text not null,
    reserved integer not null default 0,
    used integer not null default 0,
    primary key (day, provider)
);

-- A visitor's questions of the day (R-022, S-8): the question's random
-- identifier, made by the client library, and `calls`, the calls of it
-- answered or still reserved. A row exists only while it holds a call:
-- `settle` deletes it when its last call is given back. Production only;
-- deleted with the visitor rows of its day (R-053, R-056).
create table if not exists questions (
    day text not null,
    visitor_hmac text not null,
    question text not null,
    calls integer not null,
    primary key (day, visitor_hmac, question)
);

-- Open reservations, from `reserve` until `settle` (or the next day's purge).
-- `applied` is 0 only inside the batch that inserted the row; it makes a
-- repeated `reserve` with the same id change nothing. `question` is the
-- question the call belongs to, or null (development, NOT_A_VISITOR,
-- embeddings, and rows written at version 1). On a version 1 database the
-- column is added by migrations/0002-questions.sql.
create table if not exists reservations (
    id text not null primary key,
    day text not null,
    visitor_hmac text,
    wai_units integer not null,
    or_requests integer not null,
    applied integer not null default 0,
    question text
);

create index if not exists reservations_by_day on reservations (day);

-- The limits in force (R-018), written from config/models.yaml through the
-- Worker's `limits` call. Numbers are stored as their decimal text.
create table if not exists limits (
    name text not null primary key,
    value text not null
);

-- Figures collected each week for the month's record (R-030). `value` has
-- no declared type, so a number stays a number and a text stays a text.
create table if not exists record_figures (
    month text not null,
    key text not null,
    value,
    collected_on text not null,
    primary key (month, key)
);

-- The monthly cost record (R-030): one row per provider and month. A
-- provider whose figure could not be read has `usd` null and says so in
-- `source` ("not measured"), never zero.
create table if not exists monthly (
    month text not null,
    provider text not null,
    usd real,
    usage,
    source text not null,
    primary key (month, provider)
);

-- Memory budget and highest measured use per service and month (R-049),
-- part of the monthly record.
create table if not exists service_memory (
    month text not null,
    service text not null,
    budget_mb integer not null,
    peak_mb real,
    primary key (month, service)
);
