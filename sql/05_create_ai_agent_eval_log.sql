USE ai_data_copilot;

DROP TABLE IF EXISTS ai_agent_eval_log;

CREATE TABLE ai_agent_eval_log (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    
    -- 1. 用户输入维度
    user_question VARCHAR(500) NOT NULL COMMENT '用户输入的自然语言问题',
    intent_domain VARCHAR(50) COMMENT '业务主题 (如: 用户洞察, 商品分析, 交易支付)',
    
    -- 2. AI 生成维度
    generated_sql TEXT COMMENT 'AI 生成的 SQL 语句',
    sql_complexity VARCHAR(20) COMMENT 'SQL复杂度 (简单, 中等, 复杂)',
    ai_summary TEXT COMMENT 'AI 生成的最终自然语言结论',
    
    -- 3. 性能与成本维度 (核心 BI 指标)
    ai_latency_sec DECIMAL(5,2) COMMENT 'AI生成SQL的耗时(秒)',
    sql_exec_time_ms INT COMMENT 'MySQL执行SQL的耗时(毫秒)',
    token_usage INT COMMENT '本次交互消耗的总Token数',
    
    -- 4. 结果与质量维度
    is_sql_valid TINYINT(1) COMMENT 'SQL是否执行成功 (1:成功, 0:失败)',
    error_msg TEXT COMMENT '报错信息',
    returned_rows INT COMMENT 'SQL返回的数据行数',
    
    -- 5. 用户反馈预留
    user_rating TINYINT DEFAULT 0 COMMENT '用户反馈 (1:赞, -1:踩, 0:未评价)',
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);