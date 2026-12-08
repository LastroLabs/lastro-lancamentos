-- Create Alembic and API logins as the managed administrator (not a superuser).
-- Existing roles are checked by create_homologation_worker.sql before granting access.
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'lastro_owner') THEN
        CREATE ROLE lastro_owner WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
            NOBYPASSRLS NOREPLICATION;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'lastro_app') THEN
        CREATE ROLE lastro_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
            NOBYPASSRLS NOREPLICATION;
    END IF;
END;
$$;
