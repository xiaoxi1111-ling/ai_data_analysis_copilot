USE ai_data_copilot;

-- 1. Overall runtime metrics
SELECT
    COUNT(*) AS total_queries,
    ROUND(AVG(is_sql_valid) * 100, 2) AS sql_success_rate_pct,
    ROUND(AVG(ai_latency_sec), 2) AS avg_ai_latency_sec,
    ROUND(AVG(sql_exec_time_ms), 2) AS avg_sql_exec_time_ms,
    ROUND(AVG(token_usage), 2) AS avg_token_usage,
    ROUND(AVG(CASE WHEN returned_rows = 0 THEN 1 ELSE 0 END) * 100, 2) AS zero_row_ratio_pct
FROM ai_agent_eval_log;

-- 2. Intent domain distribution
SELECT
    intent_domain,
    COUNT(*) AS query_cnt
FROM ai_agent_eval_log
GROUP BY intent_domain
ORDER BY query_cnt DESC;

-- 3. SQL complexity distribution
SELECT
    sql_complexity,
    COUNT(*) AS query_cnt
FROM ai_agent_eval_log
GROUP BY sql_complexity
ORDER BY query_cnt DESC;

-- 4. Average latency by intent domain
SELECT
    intent_domain,
    ROUND(AVG(ai_latency_sec), 2) AS avg_ai_latency_sec
FROM ai_agent_eval_log
GROUP BY intent_domain
ORDER BY avg_ai_latency_sec DESC;

-- 5. Average token usage by intent domain
SELECT
    intent_domain,
    ROUND(AVG(token_usage), 2) AS avg_token_usage
FROM ai_agent_eval_log
GROUP BY intent_domain
ORDER BY avg_token_usage DESC;

-- 6. Failed cases by SQL complexity
SELECT
    sql_complexity,
    COUNT(*) AS failed_cnt
FROM ai_agent_eval_log
WHERE is_sql_valid = 0
GROUP BY sql_complexity
ORDER BY failed_cnt DESC;

-- 7. Top high latency queries
SELECT
    created_at,
    user_question,
    intent_domain,
    sql_complexity,
    ai_latency_sec,
    token_usage
FROM ai_agent_eval_log
ORDER BY ai_latency_sec DESC
LIMIT 10;

-- 8. Top high token usage queries
SELECT
    created_at,
    user_question,
    intent_domain,
    sql_complexity,
    token_usage,
    ai_latency_sec
FROM ai_agent_eval_log
ORDER BY token_usage DESC
LIMIT 10;