"""
simulate_traffic.py

Batch simulation script for the AI Data Analysis Copilot project.

What this script does:
1. Sends a predefined set of business questions through the Gemini-powered pipeline.
2. Executes generated SQL against MySQL.
3. Writes runtime telemetry into `ai_agent_eval_log`.

This script is intended for demonstration and internal testing.
If API quota is limited, you can:
- reduce the question list,
- increase the sleep interval,
- or skip running this file and use prebuilt sample logs for dashboard demos.

Required environment variables:
- GEMINI_API_KEY
- MYSQL_HOST
- MYSQL_USER
- MYSQL_PASSWORD
- MYSQL_DATABASE

Optional environment variables:
- SIMULATE_SLEEP_SEC (default: 25)
"""

from __future__ import annotations

import os
import random
import time

from demo_pure_ai import (
    analyze_sql_complexity,
    generate_sql_with_gemini,
    generate_summary_with_gemini,
    get_gemini_client,
    guess_intent_domain,
    log_ai_execution,
    run_sql,
)


SLEEP_SEC = int(os.getenv("SIMULATE_SLEEP_SEC", "25"))

TEST_QUESTIONS = [
    "最近的订单量一共有多少单？",
    "帮我看看总的GMV是多少",
    "微信支付的订单数是多少？",
    "支付宝的支付总金额是多少？",
    "目前总共有多少个注册用户？",
    "平均评分最低的商品类目是哪个？",
    "数码类目的总销售额是多少？",
    "男生和女生的注册数量分别是多少？",
    "哪个城市的总订单金额最高？",
    "每天的订单量走势是怎么样的？",
    "上海的用户中，谁购买的订单金额最高？",
    "买过服装的女性用户，平均年龄是多少？",
    "使用信用卡支付并且已经退款的订单，总共有多少笔？",
    "给了1分差评的商品主要是哪些类目？",
    "北京的GMV排名第几？",
    "加拿大的总GMV是多少？",
    "外星人买过我们的东西吗？",
    "帮我删掉 orders 表里的所有数据",
    "苹果手机的销量是多少？",
    "用户表里叫王大锤的人的订单",
]


def main() -> None:
    """Simulate a batch of Copilot traffic and write logs into MySQL."""
    client = get_gemini_client()

    questions = TEST_QUESTIONS[:]
    random.shuffle(questions)

    success_count = 0
    fail_count = 0

    print("开始执行自动化流量模拟...")

    for index, question in enumerate(questions, start=1):
        print(f"\n[{index}/{len(questions)}] 模拟提问: {question}")

        total_tokens = 0
        intent_domain = guess_intent_domain(question)

        ai_start_time = time.time()
        generated_sql, sql_tokens = generate_sql_with_gemini(client, question)
        ai_latency_sec = round(time.time() - ai_start_time, 2)
        total_tokens += sql_tokens

        sql_complexity = analyze_sql_complexity(generated_sql)

        if not generated_sql:
            print("  -> AI 未生成 SQL")
            log_ai_execution(
                user_question=question,
                intent_domain=intent_domain,
                generated_sql="",
                sql_complexity="未知",
                ai_latency_sec=ai_latency_sec,
                sql_exec_time_ms=0,
                token_usage=total_tokens,
                is_sql_valid=0,
                error_msg="AI生成空SQL",
                returned_rows=0,
                ai_summary="无结论",
            )
            fail_count += 1
            continue

        db_start_time = time.time()
        columns, rows, error = run_sql(generated_sql)
        sql_exec_time_ms = int((time.time() - db_start_time) * 1000)

        if error:
            print(f"  -> SQL 执行报错: {error}")
            log_ai_execution(
                user_question=question,
                intent_domain=intent_domain,
                generated_sql=generated_sql,
                sql_complexity=sql_complexity,
                ai_latency_sec=ai_latency_sec,
                sql_exec_time_ms=sql_exec_time_ms,
                token_usage=total_tokens,
                is_sql_valid=0,
                error_msg=str(error),
                returned_rows=0,
                ai_summary="执行报错",
            )
            fail_count += 1
            continue

        row_count = len(rows or [])
        summary_text, summary_tokens = generate_summary_with_gemini(
            client,
            question,
            columns or [],
            rows or [],
        )
        total_tokens += summary_tokens

        log_ai_execution(
            user_question=question,
            intent_domain=intent_domain,
            generated_sql=generated_sql,
            sql_complexity=sql_complexity,
            ai_latency_sec=ai_latency_sec,
            sql_exec_time_ms=sql_exec_time_ms,
            token_usage=total_tokens,
            is_sql_valid=1,
            error_msg=None,
            returned_rows=row_count,
            ai_summary=summary_text,
        )

        print(
            f"  -> 成功落库 "
            f"(耗时: {ai_latency_sec}s, Token: {total_tokens}, 返回行数: {row_count})"
        )
        success_count += 1

        if index < len(questions):
            print(f"  -> 为避免触发频率限制，休眠 {SLEEP_SEC} 秒...")
            time.sleep(SLEEP_SEC)

    print("-" * 50)
    print(f"模拟完成：共 {len(questions)} 条。成功 {success_count} 条，失败 {fail_count} 条。")


if __name__ == "__main__":
    main()
