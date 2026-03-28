"""
demo_pure_ai.py

Production-style Gemini-powered demo for the AI Data Analysis Copilot project.

End-to-end workflow:
1. Accept a natural-language business question.
2. Generate SQL with Gemini.
3. Execute the SQL in MySQL.
4. Summarize the result with Gemini.
5. Record runtime telemetry into `ai_agent_eval_log`.

Key improvements for GitHub-ready version:
- No hard-coded API key or database password.
- Clear module structure and function docstrings.
- Read-only SQL safety check.
- Better separation of concerns for logging, prompting, and execution.

Required environment variables:
- GEMINI_API_KEY
- MYSQL_HOST
- MYSQL_USER
- MYSQL_PASSWORD
- MYSQL_DATABASE
"""

from __future__ import annotations

import os
import re
import time
from typing import List, Optional, Sequence, Tuple

import pymysql
from google import genai


QueryResult = Tuple[Optional[List[str]], Optional[Sequence[Tuple]], Optional[str]]


def build_db_config() -> dict:
    """Build MySQL connection settings from environment variables."""
    return {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "database": os.getenv("MYSQL_DATABASE", "ai_data_copilot"),
        "charset": "utf8mb4",
        "cursorclass": pymysql.cursors.Cursor,
    }


DB_CONFIG = build_db_config()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def get_gemini_client() -> genai.Client:
    """
    Create a Gemini client from the environment.

    Raises:
        RuntimeError: if GEMINI_API_KEY is not configured.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Missing GEMINI_API_KEY. Please set it as an environment variable "
            "before running the Gemini-powered demo."
        )
    return genai.Client(api_key=api_key)


def get_conn() -> pymysql.connections.Connection:
    """Create a MySQL connection."""
    return pymysql.connect(**DB_CONFIG)


def run_sql(sql_text: str) -> QueryResult:
    """Execute SQL and return columns, rows, and an optional error string."""
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql_text)
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = cursor.fetchall()
        return columns, rows, None
    except Exception as exc:  # pragma: no cover - runtime DB path
        return None, None, str(exc)
    finally:
        conn.close()


def log_ai_execution(
    user_question: str,
    intent_domain: str,
    generated_sql: str,
    sql_complexity: str,
    ai_latency_sec: float,
    sql_exec_time_ms: int,
    token_usage: int,
    is_sql_valid: int,
    error_msg: Optional[str],
    returned_rows: int,
    ai_summary: str,
) -> None:
    """Write one LLMOps monitoring record into `ai_agent_eval_log`."""
    sql = """
    INSERT INTO ai_agent_eval_log (
        user_question,
        intent_domain,
        generated_sql,
        sql_complexity,
        ai_latency_sec,
        sql_exec_time_ms,
        token_usage,
        is_sql_valid,
        error_msg,
        returned_rows,
        ai_summary
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                sql,
                (
                    user_question,
                    intent_domain,
                    generated_sql,
                    sql_complexity,
                    ai_latency_sec,
                    sql_exec_time_ms,
                    token_usage,
                    is_sql_valid,
                    error_msg,
                    returned_rows,
                    ai_summary,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def analyze_sql_complexity(sql_text: str) -> str:
    """Tag SQL complexity for downstream monitoring and BI analysis."""
    if not sql_text:
        return "未知"

    sql_upper = sql_text.upper()
    if "OVER" in sql_upper or "WITH" in sql_upper:
        return "复杂 (窗口/CTE)"
    if "JOIN" in sql_upper or "GROUP BY" in sql_upper:
        return "中等 (聚合/关联)"
    return "简单 (单表)"


def guess_intent_domain(question: str) -> str:
    """Infer a coarse business domain from the user question."""
    normalized = question.lower()
    if any(keyword in normalized for keyword in ["用户", "注册", "年龄", "性别", "城市"]):
        return "用户洞察"
    if any(keyword in normalized for keyword in ["商品", "类目", "品牌", "价格", "评分", "评价"]):
        return "商品与口碑"
    if any(keyword in normalized for keyword in ["支付", "退款", "微信", "支付宝", "方式"]):
        return "交易支付"
    return "销售业绩"


def clean_sql_text(text: str) -> str:
    """Remove Markdown fences and trim surrounding whitespace."""
    if not text:
        return ""
    cleaned = text.strip()
    cleaned = cleaned.replace("```sql", "").replace("```", "").strip()
    return cleaned


def is_safe_read_only_sql(sql_text: str) -> bool:
    """
    Validate that generated SQL is read-only.

    This demo only allows SELECT / WITH queries to protect the database from:
    - INSERT / UPDATE / DELETE / DROP / ALTER
    - multi-statement execution
    """
    if not sql_text:
        return False

    stripped = sql_text.strip().rstrip(";").strip()
    upper_sql = stripped.upper()

    if ";" in stripped:
        return False
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        return False

    blocked_keywords = [
        "INSERT ",
        "UPDATE ",
        "DELETE ",
        "DROP ",
        "ALTER ",
        "TRUNCATE ",
        "CREATE ",
        "REPLACE ",
        "GRANT ",
        "REVOKE ",
    ]
    return not any(keyword in upper_sql for keyword in blocked_keywords)


def build_text_to_sql_prompt(user_question: str) -> str:
    """Construct the prompt for natural-language-to-SQL generation."""
    db_schema = """
表名: orders (订单事实表)
字段: order_id, user_id, product_id, order_date, channel, city, order_amount, order_status, is_refund

表名: payments (支付流水事实表)
字段: payment_id, order_id, payment_date, payment_method, payment_amount, payment_status

表名: products (商品维度表)
字段: product_id, product_name, category, brand, price

表名: users (用户维度表)
字段: user_id, register_date, city, user_type, gender, age

表名: reviews (用户评价事实表)
字段: review_id, order_id, review_date, review_score, review_text
"""
    return f"""
你是一个资深的大数据分析师，精通 MySQL 8.0。
请根据以下表结构，将用户的业务问题转化为可执行、只读、精确的 SQL。

【表结构】
{db_schema}

【用户问题】
{user_question}

【要求】
1. 只输出 SQL 语句本身，不要 Markdown，不要注释。
2. 只允许生成 SELECT 或 WITH 查询，不允许任何写入或删改操作。
3. 涉及多表请使用明确 JOIN。
4. 如果涉及排名，可以使用窗口函数。
5. 数据值对齐策略：
   - 如果用户用中文询问城市（如“上海”“北京”），请映射成英文城市名（如 'Shanghai', 'Beijing'）。
   - payment_method 可能包含 'Alipay', 'WeChatPay', 'BankCard', 'MiPay' 等。
"""


def build_summary_prompt(user_question: str, columns: List[str], rows: Sequence[Tuple]) -> str:
    """Construct the prompt for business-style data summarization."""
    preview = rows[:10]
    return f"""
你是一个专业的数据分析助手。
请根据以下【用户问题】和【数据结果】，直接输出简洁、专业、适合业务同学阅读的结论。

【用户问题】
{user_question}

【字段名】
{columns}

【数据结果（前10行预览）】
{preview}

【输出要求】
1. 不要解释 SQL。
2. 直接给业务结论。
3. 金额使用千分位格式。
4. 如果是 Top 1、最低值、最高值等，请明确指出对象和数值。
"""


def get_total_tokens(response: object) -> int:
    """Safely extract total token usage from Gemini response metadata."""
    usage = getattr(response, "usage_metadata", None)
    return int(getattr(usage, "total_token_count", 0) or 0)


def generate_sql_with_gemini(client: genai.Client, user_question: str) -> Tuple[str, int]:
    """Generate SQL for a natural-language business question."""
    prompt = build_text_to_sql_prompt(user_question)
    try:
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        sql_text = clean_sql_text(getattr(response, "text", ""))
        token_usage = get_total_tokens(response)
        return sql_text, token_usage
    except Exception as exc:  # pragma: no cover - network/runtime path
        print(f"[错误] Text-to-SQL 生成失败: {exc}")
        return "", 0


def generate_summary_with_gemini(
    client: genai.Client,
    user_question: str,
    columns: List[str],
    rows: Sequence[Tuple],
) -> Tuple[str, int]:
    """Generate a concise business conclusion from SQL results."""
    if not rows:
        return "数据库中没有找到符合条件的数据记录。", 0

    prompt = build_summary_prompt(user_question, columns, rows)
    try:
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        summary = getattr(response, "text", "").strip()
        token_usage = get_total_tokens(response)
        return summary, token_usage
    except Exception as exc:  # pragma: no cover - network/runtime path
        return f"[错误] Data-to-Text 生成失败: {exc}", 0


def print_result(columns: Optional[List[str]], rows: Optional[Sequence[Tuple]], max_rows: int = 10) -> None:
    """Print a preview of query results."""
    if not columns:
        return

    rows = rows or []
    print("返回字段：", columns)
    print(f"数据预览 (前 {min(len(rows), max_rows)} 行)：")
    for row in rows[:max_rows]:
        print(row)


def main() -> None:
    """CLI entry point."""
    client = get_gemini_client()

    print("=" * 70)
    print("AI 数据 Copilot v3.1（GitHub 展示版）")
    print("链路：自然语言 -> Gemini Text-to-SQL -> MySQL -> Gemini Summary -> LLMOps日志")
    print("=" * 70)

    while True:
        print("\n请输入业务问题（输入 q 退出）：")
        question = input(">>> ").strip()

        if question.lower() == "q":
            print("已退出。")
            break
        if not question:
            print("问题不能为空，请重新输入。")
            continue

        total_tokens = 0
        intent_domain = guess_intent_domain(question)
        print(f"\n[系统] 识别业务域：[{intent_domain}]，正在生成 SQL...")

        ai_start_time = time.time()
        generated_sql, sql_tokens = generate_sql_with_gemini(client, question)
        ai_latency_sec = round(time.time() - ai_start_time, 2)
        total_tokens += sql_tokens

        if not generated_sql:
            print("[系统] AI 未能生成 SQL，本次流程终止。")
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
            continue

        if not is_safe_read_only_sql(generated_sql):
            print("\n❌ 生成的 SQL 未通过只读安全检查，已拒绝执行。")
            print(generated_sql)
            log_ai_execution(
                user_question=question,
                intent_domain=intent_domain,
                generated_sql=generated_sql,
                sql_complexity="未知",
                ai_latency_sec=ai_latency_sec,
                sql_exec_time_ms=0,
                token_usage=total_tokens,
                is_sql_valid=0,
                error_msg="Unsafe or non-read-only SQL generated",
                returned_rows=0,
                ai_summary="SQL 安全检查未通过",
            )
            continue

        sql_complexity = analyze_sql_complexity(generated_sql)
        print(
            f"\n========== AI 生成的 SQL "
            f"(复杂度: {sql_complexity} | 耗时: {ai_latency_sec}s) =========="
        )
        print(generated_sql)

        db_start_time = time.time()
        columns, rows, error = run_sql(generated_sql)
        sql_exec_time_ms = int((time.time() - db_start_time) * 1000)

        if error:
            print(f"\n❌ SQL 执行失败（耗时: {sql_exec_time_ms}ms）")
            print(f"报错信息: {error}")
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
                ai_summary="SQL执行报错",
            )
            continue

        row_count = len(rows or [])
        print(f"\n✅ SQL 执行成功（耗时: {sql_exec_time_ms}ms），返回 {row_count} 行数据。")
        print("[系统] 正在生成业务结论...")

        summary_text, summary_tokens = generate_summary_with_gemini(
            client,
            question,
            columns or [],
            rows or [],
        )
        total_tokens += summary_tokens

        print("\n========== 业务结论 ==========")
        print(summary_text)

        if row_count > 0:
            print("\n========== 明细数据 ==========")
            print_result(columns, rows)

        print(f"\n本次交互总 Token 消耗：{total_tokens}")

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


if __name__ == "__main__":
    main()
