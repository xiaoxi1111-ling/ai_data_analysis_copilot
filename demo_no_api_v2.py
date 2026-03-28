"""
demo_no_api_v2.py

Enhanced no-API prototype for the AI Data Analysis Copilot project.

Compared with V1, this version adds:
1. Question normalization.
2. Lightweight similarity scoring.
3. Candidate ranking and user selection.
4. Match logging into the `match_log` table.

This script is useful for demonstrating how the Copilot can evolve from
exact benchmark retrieval toward a more flexible question-matching workflow.
"""

from __future__ import annotations

import difflib
import os
import re
from typing import List, Optional, Sequence, Set, Tuple

import pymysql


QuestionRow = Tuple[str, str, str, int, str, str]
CandidateRow = Tuple[float, QuestionRow]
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


def normalize_question(text: str) -> str:
    """
    Normalize user questions to improve fuzzy matching quality.

    Rules:
    - lowercase
    - strip whitespace
    - remove common punctuation
    - normalize a few common business expressions
    """
    if not text:
        return ""

    text = text.strip().lower()
    text = re.sub(r"[？?！!。，,、；;：:\s]+", "", text)

    replacements = [
        ("最近30天", "近30天"),
        ("最近三十天", "近30天"),
        ("近一个月", "近30天"),
        ("最近一个月", "近30天"),
        ("近1个月", "近30天"),
        ("近30日", "近30天"),
        ("订单总量", "订单量"),
        ("总订单数", "订单量"),
        ("总订单量", "订单量"),
        ("gmv总额", "gmv"),
        ("总gmv", "gmv"),
        ("支付方式订单数", "不同支付方式的订单数"),
        ("平均评分最低", "评分最低"),
        ("商品类目评分最低", "商品评分最低"),
    ]
    for old, new in replacements:
        text = text.replace(old, new)

    return text


def extract_business_keywords(text: str) -> Set[str]:
    """Extract coarse business keywords for similarity scoring."""
    normalized = normalize_question(text)
    keyword_dict = [
        "近30天", "订单量", "gmv", "城市", "支付方式", "订单数",
        "商品", "评分", "最低", "类目", "最高", "总",
    ]
    return {keyword for keyword in keyword_dict if keyword in normalized}


def calc_similarity(user_question: str, bank_question: str) -> float:
    """
    Compute a weighted similarity score using:
    1. overall sequence similarity
    2. business keyword overlap
    """
    user_normalized = normalize_question(user_question)
    bank_normalized = normalize_question(bank_question)

    seq_ratio = difflib.SequenceMatcher(None, user_normalized, bank_normalized).ratio()

    user_keywords = extract_business_keywords(user_normalized)
    bank_keywords = extract_business_keywords(bank_normalized)

    if not user_keywords and not bank_keywords:
        keyword_ratio = 0.0
    else:
        intersection = len(user_keywords & bank_keywords)
        union = len(user_keywords | bank_keywords) or 1
        keyword_ratio = intersection / union

    return round(0.65 * seq_ratio + 0.35 * keyword_ratio, 4)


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
            return cursor.fetchone()
    finally:
        conn.close()


def get_all_questions() -> List[QuestionRow]:
    """Fetch all benchmark questions for similarity search."""
    sql = """
    SELECT question_id, question_text, question_type, difficulty, gold_sql, expected_answer_desc
    FROM question_bank
    ORDER BY question_id
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            return list(cursor.fetchall())
    finally:
        conn.close()


def find_best_candidates(user_question: str, top_n: int = 3) -> List[CandidateRow]:
    """Return the top-N most similar benchmark questions."""
    scored_candidates: List[CandidateRow] = []
    for row in get_all_questions():
        score = calc_similarity(user_question, row[1])
        scored_candidates.append((score, row))

    scored_candidates.sort(key=lambda item: item[0], reverse=True)
    return scored_candidates[:top_n]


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


def insert_match_log(
    user_question: str,
    matched_question_id: str,
    matched_question_text: str,
    match_mode: str,
    similarity_score: Optional[float],
    executed_sql: str,
    summary_text: Optional[str],
    is_success: int,
    error_message: Optional[str],
) -> None:
    """Write one interaction record into the match log table."""
    sql = """
    INSERT INTO match_log (
        user_question,
        matched_question_id,
        matched_question_text,
        match_mode,
        similarity_score,
        executed_sql,
        summary_text,
        is_success,
        error_message
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                sql,
                (
                    user_question,
                    matched_question_id,
                    matched_question_text,
                    match_mode,
                    similarity_score,
                    executed_sql,
                    summary_text,
                    is_success,
                    error_message,
                ),
            )
        conn.commit()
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
    return "查询已完成，请查看明细结果。"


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


def choose_candidate(candidates: List[CandidateRow]) -> Optional[CandidateRow]:
    """Let the user choose from top candidate matches."""
    if not candidates:
        return None

    print("\n没有精确命中，下面是最相近的候选问题：")
    for index, (score, row) in enumerate(candidates, start=1):
        question_id, question_text, question_type, difficulty, _, _ = row
        print(f"{index}. [{question_id}] {question_text} | {question_type} | 难度{difficulty} | 相似度={score:.2f}")

    while True:
        choice = input("\n请输入要执行的候选编号（1/2/3），输入 0 取消：").strip()
        if choice == "0":
            return None
        if choice in {"1", "2", "3"}:
            chosen_index = int(choice) - 1
            if chosen_index < len(candidates):
                return candidates[chosen_index]
        print("输入无效，请重新输入。")


def execute_question_row(
    user_question: str,
    matched: QuestionRow,
    match_mode: str,
    similarity_score: Optional[float] = None,
) -> None:
    """Execute the matched benchmark SQL and log the result."""
    question_id, question_text, question_type, difficulty, gold_sql, expected_desc = matched

    print("\n========== 命中题库 ==========")
    print(f"question_id      : {question_id}")
    print(f"question_text    : {question_text}")
    print(f"question_type    : {question_type}")
    print(f"difficulty       : {difficulty}")
    print(f"expected_desc    : {expected_desc}")
    print(f"match_mode       : {match_mode}")
    if similarity_score is not None:
        print(f"similarity_score : {similarity_score:.4f}")

    print("\n========== 使用的 SQL ==========")
    print(gold_sql)

    columns, rows, error = run_sql(gold_sql)

    print("\n========== 查询结果 ==========")
    if error:
        print("SQL 执行失败：")
        print(error)
        insert_match_log(
            user_question=user_question,
            matched_question_id=question_id,
            matched_question_text=question_text,
            match_mode=match_mode,
            similarity_score=similarity_score,
            executed_sql=gold_sql,
            summary_text=None,
            is_success=0,
            error_message=str(error),
        )
        return

    summary_text = generate_summary(question_id, rows or [])
    print("\n========== 分析结论 ==========")
    print(summary_text)

    print("\n========== 明细结果 ==========")
    print_result(columns, rows)

    insert_match_log(
        user_question=user_question,
        matched_question_id=question_id,
        matched_question_text=question_text,
        match_mode=match_mode,
        similarity_score=similarity_score,
        executed_sql=gold_sql,
        summary_text=summary_text,
        is_success=1,
        error_message=None,
    )


def main() -> None:
    """CLI entry point."""
    print("=" * 60)
    print("无 API 版 AI 数据分析助手 V2")
    print("逻辑：问题 -> 精确匹配 / 相似匹配 -> gold_sql -> MySQL结果 -> 自动结论")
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
            execute_question_row(
                user_question=question,
                matched=matched,
                match_mode="exact",
                similarity_score=1.0,
            )
            continue

        candidates = find_best_candidates(question, top_n=3)
        chosen = choose_candidate(candidates)
        if chosen is None:
            print("本次未执行查询。")
            continue

        chosen_score, chosen_row = chosen
        execute_question_row(
            user_question=question,
            matched=chosen_row,
            match_mode="similar",
            similarity_score=chosen_score,
        )


if __name__ == "__main__":
    main()
