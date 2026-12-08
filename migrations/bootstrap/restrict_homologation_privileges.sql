-- Run as lastro_owner before and after Alembic, in a transaction. Confine changes to
-- lastro_owner's default privileges and its own objects in public.
DO $$
DECLARE
    grantees text;
    object record;
BEGIN
    IF current_user <> 'lastro_owner' THEN
        RAISE EXCEPTION 'Run the hosted privilege setup as lastro_owner';
    END IF;

    SELECT 'PUBLIC, ' || string_agg(quote_ident(rolname), ', ' ORDER BY rolname)
      INTO grantees
      FROM pg_roles
     WHERE rolname IN ('anon', 'authenticated', 'service_role', 'lastro_worker');

    IF grantees IS NULL OR NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'lastro_worker') THEN
        RAISE EXCEPTION 'Provision lastro_worker first';
    END IF;

    -- The default PUBLIC EXECUTE on routines must be revoked at database scope.
    EXECUTE 'ALTER DEFAULT PRIVILEGES REVOKE ALL ON ROUTINES FROM ' || grantees;
    EXECUTE 'ALTER DEFAULT PRIVILEGES REVOKE ALL ON TABLES FROM ' || grantees;
    EXECUTE 'ALTER DEFAULT PRIVILEGES REVOKE ALL ON SEQUENCES FROM ' || grantees;
    EXECUTE 'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON ROUTINES FROM ' || grantees;
    EXECUTE 'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM ' || grantees;
    EXECUTE 'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM ' || grantees;

    FOR object IN
        SELECT format('%I.%I', 'public', relname) AS name,
               CASE WHEN relkind = 'S' THEN 'SEQUENCE' ELSE 'TABLE' END AS kind
          FROM pg_class
         WHERE relnamespace = 'public'::regnamespace
           AND relowner = 'lastro_owner'::regrole AND relkind IN ('r', 'p', 'v', 'm', 'f', 'S')
    LOOP
        EXECUTE format('REVOKE ALL ON %s %s FROM %s', object.kind, object.name, grantees);
        IF object.name = 'public.alembic_version' THEN
            EXECUTE 'REVOKE ALL ON TABLE public.alembic_version FROM lastro_app';
        END IF;
    END LOOP;

    FOR object IN
        SELECT format('%I.%I(%s)', 'public', proname,
                      pg_get_function_identity_arguments(oid)) AS name
          FROM pg_proc
         WHERE pronamespace = 'public'::regnamespace AND proowner = 'lastro_owner'::regrole
    LOOP
        EXECUTE format('REVOKE ALL ON ROUTINE %s FROM %s', object.name, grantees);
    END LOOP;
END;
$$;
