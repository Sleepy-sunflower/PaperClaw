ALTER TABLE chunks ADD COLUMN page_offset integer CHECK (page_offset >= 0);
CREATE INDEX chunks_page_position ON chunks(user_id, paper_id, page, page_offset) WHERE page_offset IS NOT NULL;
ALTER TABLE agents ADD COLUMN question_templates text[] NOT NULL DEFAULT '{}' CHECK (cardinality(question_templates) <= 5);
