USE ai_data_copilot;

DROP TABLE IF EXISTS question_bank;

CREATE TABLE question_bank (
    question_id VARCHAR(20) PRIMARY KEY,
    question_text VARCHAR(500),
    question_type VARCHAR(50),
    difficulty INT,
    gold_sql TEXT,
    expected_answer_desc VARCHAR(500)
);