DROP FUNCTION create_reader_defaults(uuid);
DROP TABLE agent_papers;
DROP TABLE agent_skills;
DELETE FROM agents WHERE user_id IS NOT NULL;
DELETE FROM skills WHERE user_id IS NOT NULL;
DROP INDEX agents_primary_skill;
DROP INDEX agents_personal_default;
ALTER TABLE papers DROP CONSTRAINT papers_owner_id_key;
ALTER TABLE agents
    DROP CONSTRAINT agents_owned_primary_skill,
    DROP COLUMN is_default,
    DROP COLUMN scope_mode,
    DROP COLUMN name,
    DROP COLUMN user_id;
ALTER TABLE skills DROP COLUMN name, DROP COLUMN user_id;
