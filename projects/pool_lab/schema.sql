CREATE ROLE learner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD 'local-training';
REVOKE ALL ON DATABASE lab FROM PUBLIC;
REVOKE CONNECT ON DATABASE postgres, template1 FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE lab TO learner;
CREATE TABLE values_received (number integer PRIMARY KEY);
GRANT SELECT, INSERT ON values_received TO learner;

-- nextval survives rollback. Only an actual insert of 3 fires this probe.
CREATE SEQUENCE rejected_insert;
GRANT USAGE, SELECT ON SEQUENCE rejected_insert TO learner;
CREATE FUNCTION record_rejected_insert() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM nextval('public.rejected_insert');
    RETURN NULL;
END;
$$;
CREATE TRIGGER observe_rejected_insert AFTER INSERT ON values_received
    FOR EACH ROW WHEN (NEW.number = 3) EXECUTE FUNCTION record_rejected_insert();
