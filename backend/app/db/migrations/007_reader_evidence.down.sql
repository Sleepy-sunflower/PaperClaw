ALTER TABLE agents DROP COLUMN question_templates;
DROP INDEX chunks_page_position;
ALTER TABLE chunks DROP COLUMN page_offset;
