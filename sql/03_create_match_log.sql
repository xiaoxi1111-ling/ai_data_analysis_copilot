USE ai_data_copilot;

DROP TABLE IF EXISTS match_log;

CREATE TABLE match_log (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    user_question VARCHAR(500),
    matched_question_id VARCHAR(20),
    matched_question_text VARCHAR(500),
    match_mode VARCHAR(20),
    similarity_score DECIMAL(6,4),
    executed_sql TEXT,
    summary_text VARCHAR(1000),
    is_success TINYINT,
    error_message VARCHAR(1000),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);