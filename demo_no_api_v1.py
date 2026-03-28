"""
demo_no_api_v1.py

Exact-match prototype for the AI Data Analysis Copilot project.

What this script does:
1. Reads a user question from the command line.
2. Looks up an exact match in the `question_bank` table.
3. Executes the corresponding gold SQL in MySQL.
4. Prints both a natural-language summary and raw query results.

This version is useful for validating the core data pipeline before
introducing LLM-based Text-to-SQL generation.
"""

from __future__ import annotations

import os
from typing import List, Optional, Sequence, Tuple

import pymysql


QuestionRow = Tuple[str, str, str, int, str, str]
SimpleQuestionRow = Tuple[str, str, str, int]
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


def get_conn() -> pymysql.connections.Connection:
    """Create a MySQL connection."""
    return pymysql.connect(**DB_CONFIG)


def find_question_exact(question_text: str) -> Optional[QuestionRow]:
    """Find an exact question match from the benchmark question bank."""
    sql = """
    SELECT question_id, question_text, question_type, difficulty, gold_sql, expected_answer_desc
    FROM question_bank
    WHERE question_text = %s
    LIMIT 1
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, (question_text,))
            row = cursor.fetchone()
        return row
    finally:
        conn.close()


def find_similar_questions(keyword: str) -> List[SimpleQuestionRow]:
    """
    Retrieve potentially relevant questions using a simple LIKE search.
    This is only a fallback helper for the exact-match prototype.
    """
    sql = """
    SELECT question_id, question_text, question_type, difficulty
    FROM question_bank
    WHERE question_text LIKE %s
    ORDER BY difficulty ASC, question_id ASC
    LIMIT 10
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, (f"%{keyword}%",))
            rows = cursor.fetchall()
        return list(rows)
    finally:
        conn.close()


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


def show_all_questions() -> None:
    """Display all benchmark questions available in the question bank."""
    sql = """
    SELECT question_id, question_text, question_type, difficulty
    FROM question_bank
    ORDER BY question_id
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            rows = cursor.fetchall()

        print("\n当前题库：")
        for question_id, question_text, question_type, difficulty in rows:
            print(f"{question_id} | {question_text} | {question_type} | 难度{difficulty}")
    finally:
        conn.close()


def format_number(value: object) -> str:
    """Format numeric values for natural-language summaries."""
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, int):
        return f"{value:,}"
    return str(value)


def generate_summary(question_id: str, rows: Sequence[Tuple]) -> str:
    """Convert the SQL result of a benchmark question into a readable conclusion."""
    if not rows:
        return "本次查询没有返回结果。"

    if question_id == "Q001":
        return f"近30天总订单量为 {format_number(rows[0][0])} 单。"
    if question_id == "Q002":
        return f"近30天总GMV为 {format_number(rows[0][0])} 元。"
    if question_id == "Q003":
        city, gmv = rows[0][0], rows[0][1]
        return f"当前GMV最高的城市是 {city}，对应GMV为 {format_number(gmv)} 元。"
    if question_id == "Q004":
        payment_method, order_cnt = rows[0][0], rows[0][1]
        return f"当前订单数最多的支付方式是 {payment_method}，共 {format_number(order_cnt)} 单。"
    if question_id == "Q005":
        category, avg_score = rows[0][0], rows[0][1]
        return f"当前平均评分最低的商品类目是 {category}，平均评分为 {format_number(avg_score)} 分。"

    if len(rows) == 1 and len(rows[0]) == 1:
        return f"查询结果为：{format_number(rows[0][0])}。"
    return "查询已完成，请查看下方结果表。"


def print_result(columns: Optional[List[str]], rows: Optional[Sequence[Tuple]], max_rows: int = 10) -> None:
    """Print a compact preview of query results."""
    if not columns:
        print("没有返回字段。")
        return

    rows = rows or []
    print("字段：")
    print(columns)
    print(f"\n前 {min(len(rows), max_rows)} 行结果：")
    for row in rows[:max_rows]:
        print(row)
    print(f"\n总返回行数：{len(rows)}")


def execute_question(question_text: str, matched: QuestionRow) -> None:
    """Run the gold SQL for a matched question and display the result."""
    question_id, bank_question, question_type, difficulty, gold_sql, expected_desc = matched

    print("\n========== 命中题库 ==========")
    print(f"question_id      : {question_id}")
    print(f"question_text    : {bank_question}")
    print(f"question_type    : {question_type}")
    print(f"difficulty       : {difficulty}")
    print(f"expected_desc    : {expected_desc}")

    print("\n========== 使用的 SQL ==========")
    print(gold_sql)

    columns, rows, error = run_sql(gold_sql)

    print("\n========== 查询结果 ==========")
    if error:
        print("SQL 执行失败：")
        print(error)
        return

    summary = generate_summary(question_id, rows or [])
    print("\n========== 分析结论 ==========")
    print(summary)

    print("\n========== 明细结果 ==========")
    print_result(columns, rows)


def main() -> None:
    """CLI entry point."""
    print("=" * 60)
    print("无 API 版 AI 数据分析助手 V1")
    print("逻辑：问题 -> question_bank -> gold_sql -> MySQL结果 -> 自动结论")
    print("=" * 60)

    show_all_questions()

    while True:
        print("\n请输入业务问题（输入 q 退出）：")
        question = input(">>> ").strip()

        if question.lower() == "q":
            print("已退出。")
            break

        if not question:
            print("问题不能为空，请重新输入。")
            continue

        matched = find_question_exact(question)
        if matched:
            execute_question(question, matched)
            continue

        print("\n没有精确匹配到题库问题。")
        print("你可以：")
        print("1. 按题库里的原句重新输入")
        print("2. 看一下可能相近的问题")

        similar = find_similar_questions(question)
        if similar:
            print("\n可能相关的问题：")
            for question_id, question_text, question_type, difficulty in similar:
                print(f"{question_id} | {question_text} | {question_type} | 难度{difficulty}")
        else:
            print("没有找到相关问题。")


if __name__ == "__main__":
    main()
