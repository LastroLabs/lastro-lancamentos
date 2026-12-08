-- Run after create_homologation_roles.sql as the managed administrator, in one transaction.
-- Passwords are provisioned separately. This script never changes database ownership.
DO $$
DECLARE
    login_role text;
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'lastro_worker') THEN
        CREATE ROLE lastro_worker WITH LOGIN NOINHERIT NOSUPERUSER NOCREATEDB
            NOCREATEROLE NOBYPASSRLS NOREPLICATION;
    END IF;

    FOREACH login_role IN ARRAY ARRAY['lastro_owner', 'lastro_app', 'lastro_worker'] LOOP
        IF NOT EXISTS (
            SELECT FROM pg_roles WHERE rolname = login_role AND rolcanlogin
                AND NOT (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolreplication)
        ) OR EXISTS (
            SELECT FROM pg_auth_members AS membership
            JOIN pg_roles AS member ON member.oid = membership.member
            WHERE member.rolname = login_role
        ) THEN
            RAISE EXCEPTION 'Unexpected privileges for %', login_role;
        END IF;

        IF NOT has_database_privilege(login_role, current_database(), 'CONNECT') THEN
            EXECUTE format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), login_role);
            IF NOT has_database_privilege(login_role, current_database(), 'CONNECT') THEN
                RAISE EXCEPTION 'CONNECT could not be granted to %', login_role;
            END IF;
        END IF;
    END LOOP;

    IF has_schema_privilege('lastro_app', 'public', 'CREATE')
        OR has_schema_privilege('lastro_worker', 'public', 'CREATE') THEN
        RAISE EXCEPTION 'Unexpected CREATE privilege for a runtime role';
    END IF;

    GRANT USAGE, CREATE ON SCHEMA public TO lastro_owner;
    IF NOT has_schema_privilege('lastro_owner', 'public', 'USAGE')
        OR NOT has_schema_privilege('lastro_owner', 'public', 'CREATE') THEN
        RAISE EXCEPTION 'Migration owner cannot manage objects in public';
    END IF;
END;
$$;
