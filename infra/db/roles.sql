-- One role per purpose. Safe to run again: it repairs the roles and applies the current password files.
-- Runs as the administrator, on an empty volume or by hand. See docs/data/database.md.
\set ON_ERROR_STOP on
-- A failed statement must not copy a password into the log of the server.
SET log_statement = 'none';
SET log_min_error_statement = 'panic';

\set admin_password `cat /run/secrets/postgres_admin_password`
\set owner_password `cat /run/secrets/postgres_owner_password`
\set app_password `cat /run/secrets/postgres_app_password`
\set worker_password `cat /run/secrets/postgres_worker_password`
\set identity_password `cat /run/secrets/postgres_identity_password`

SELECT format('CREATE ROLE %I', name)
FROM unnest(ARRAY['learniverse_owner', 'learniverse_app', 'learniverse_worker', 'learniverse_identity']) AS name
WHERE to_regrole(name) IS NULL
\gexec

-- learniverse_owner: owns the structure, used by the migrations only.
-- learniverse_app: runs the application. Receives each right from a migration, owns nothing.
-- learniverse_worker: does the long work that somebody asked for. Calls a few functions, reads no table.
-- learniverse_identity: the sign-in service, in its own database.
SELECT format('ALTER ROLE %I LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB NOREPLICATION', name)
FROM unnest(ARRAY['learniverse_owner', 'learniverse_app', 'learniverse_worker', 'learniverse_identity']) AS name
\gexec
ALTER ROLE postgres PASSWORD :'admin_password';
ALTER ROLE learniverse_owner PASSWORD :'owner_password';
ALTER ROLE learniverse_app PASSWORD :'app_password';
ALTER ROLE learniverse_worker PASSWORD :'worker_password';
ALTER ROLE learniverse_identity PASSWORD :'identity_password';

SELECT format('CREATE DATABASE %I OWNER %I', name, owner)
FROM (VALUES ('learniverse', 'learniverse_owner'), ('identity', 'learniverse_identity')) AS wanted (name, owner)
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = name)
\gexec

-- By default PostgreSQL lets every role open every database and create temporary tables in it.
REVOKE ALL ON DATABASE learniverse, identity, postgres, template1 FROM PUBLIC;
GRANT CONNECT ON DATABASE learniverse TO learniverse_app, learniverse_worker;

\connect learniverse
CREATE EXTENSION IF NOT EXISTS vector;
