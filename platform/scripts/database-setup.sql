-- What one project gets in one database (platform SPEC R-057, R-058;
-- contract C-011, rules C011-3 to C011-7; design-databases.md, task T-27).
--
-- Run with psql as the database's administrator, by database-setup.sh or
-- by a project's tests against the throwaway Postgres (C011-21). It reads
-- its parameters from the environment, never from the command line, so a
-- password is in no process list:
--
--   DB_SCHEMA             the project's schema, for example ask_boris
--   DB_WRITER             the writer role's name
--   DB_SERVING            the serving role's name
--   DB_WRITER_PASSWORD    used when the role is created, or when rotating
--   DB_SERVING_PASSWORD   the same for the serving role
--   DB_ROTATE             `yes` sets both passwords anew; anything else
--                         leaves the passwords of existing roles alone
--
-- Safe to run again: a second run with the same parameters changes nothing.

\set ON_ERROR_STOP on
\set QUIET on
\getenv schema DB_SCHEMA
\getenv writer DB_WRITER
\getenv serving DB_SERVING
\getenv writer_password DB_WRITER_PASSWORD
\getenv serving_password DB_SERVING_PASSWORD
\getenv rotate DB_ROTATE

-- Vector search (C011-3). It lives in `public`, which both roles have on
-- their search path, so the type needs no schema name.
create extension if not exists vector;

-- Since Postgres 15 nobody but the owner may create in `public`; said
-- again here so an older or altered database is brought to the same state.
revoke create on schema public from public;

-- The two roles (C011-4, C011-7). Neither administers anything.
select format(
    'create role %I login nosuperuser nocreatedb nocreaterole noreplication nobypassrls password %L',
    :'writer', :'writer_password')
where not exists (select from pg_roles where rolname = :'writer') \gexec

select format(
    'create role %I login nosuperuser nocreatedb nocreaterole noreplication nobypassrls password %L',
    :'serving', :'serving_password')
where not exists (select from pg_roles where rolname = :'serving') \gexec

select format('alter role %I password %L', :'writer', :'writer_password')
where :'rotate' = 'yes' \gexec

select format('alter role %I password %L', :'serving', :'serving_password')
where :'rotate' = 'yes' \gexec

-- An administrator that is not a superuser may make a schema for another
-- role only as a member of it.
select format('grant %I to current_user', :'writer')
where not pg_has_role(current_user, :'writer', 'member') \gexec

-- The schema, owned by the writer role (C011-4).
select format('create schema if not exists %I authorization %I', :'schema', :'writer') \gexec
select format('alter schema %I owner to %I', :'schema', :'writer') \gexec

-- Nobody else may enter it. The serving role may use it and has no right
-- on any table until the writer role grants one (C011-6).
select format('revoke all on schema %I from public', :'schema') \gexec
select format('revoke all on schema %I from %I', :'schema', :'serving') \gexec
select format('grant usage on schema %I to %I', :'schema', :'serving') \gexec

-- The project's schema first on both roles' search path (C011-5). Set on
-- the role, because the pooled address accepts no session setting.
select format('alter role %I set search_path = %I, public', :'writer', :'schema') \gexec
select format('alter role %I set search_path = %I, public', :'serving', :'schema') \gexec
