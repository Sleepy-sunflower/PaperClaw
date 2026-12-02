ALTER TABLE skills
    ADD COLUMN user_id uuid REFERENCES users (id),
    ADD COLUMN name text,
    ADD CONSTRAINT skills_owner_id_key UNIQUE (user_id, id),
    ADD CONSTRAINT skills_personal_name CHECK (user_id IS NULL OR name IS NOT NULL);

ALTER TABLE agents
    ADD COLUMN user_id uuid REFERENCES users (id),
    ADD COLUMN name text,
    ADD COLUMN scope_mode text NOT NULL DEFAULT 'library' CHECK (scope_mode IN ('library', 'selected')),
    ADD COLUMN is_default boolean NOT NULL DEFAULT false,
    ADD CONSTRAINT agents_owner_id_key UNIQUE (user_id, id),
    ADD CONSTRAINT agents_personal_name CHECK (user_id IS NULL OR name IS NOT NULL),
    ADD CONSTRAINT agents_owned_primary_skill FOREIGN KEY (user_id, skill_id) REFERENCES skills (user_id, id);

CREATE UNIQUE INDEX agents_personal_default ON agents (user_id) WHERE is_default;
CREATE INDEX agents_primary_skill ON agents (skill_id);
ALTER TABLE papers ADD CONSTRAINT papers_owner_id_key UNIQUE (user_id, id);

CREATE TABLE agent_skills (
    user_id uuid NOT NULL,
    agent_id text NOT NULL,
    skill_id text NOT NULL,
    position integer NOT NULL CHECK (position > 1),
    PRIMARY KEY (agent_id, skill_id),
    UNIQUE (agent_id, position),
    FOREIGN KEY (user_id, agent_id) REFERENCES agents (user_id, id) ON DELETE CASCADE,
    FOREIGN KEY (user_id, skill_id) REFERENCES skills (user_id, id)
);

CREATE INDEX agent_skills_skill ON agent_skills (user_id, skill_id);

CREATE TABLE agent_papers (
    user_id uuid NOT NULL,
    agent_id text NOT NULL,
    paper_id uuid NOT NULL,
    PRIMARY KEY (agent_id, paper_id),
    FOREIGN KEY (user_id, agent_id) REFERENCES agents (user_id, id) ON DELETE CASCADE,
    FOREIGN KEY (user_id, paper_id) REFERENCES papers (user_id, id) ON DELETE CASCADE
);

CREATE INDEX agent_papers_paper ON agent_papers (user_id, paper_id);

-- 迁移回填与注册使用同一份初始配置。只在这两个入口调用。
CREATE FUNCTION create_reader_defaults(owner_id uuid) RETURNS void
LANGUAGE sql AS $$
    WITH new_skill AS (
        INSERT INTO skills (id, user_id, name, instructions)
        SELECT gen_random_uuid()::text, owner_id, '阅读引导', instructions
        FROM skills
        WHERE id = 'reading-guidance'
          AND NOT EXISTS (SELECT 1 FROM agents WHERE user_id = owner_id AND is_default)
        RETURNING id
    )
    INSERT INTO agents (id, user_id, name, role_prompt, skill_id, is_default)
    SELECT gen_random_uuid()::text, owner_id, '阅读助手', template.role_prompt, new_skill.id, true
    FROM agents AS template CROSS JOIN new_skill
    WHERE template.id = 'local-reader';
$$;

SELECT create_reader_defaults(id) FROM users;
