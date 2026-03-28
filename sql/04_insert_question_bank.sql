USE ai_data_copilot;

INSERT INTO question_bank (
    question_id,
    question_text,
    question_type,
    difficulty,
    gold_sql,
    expected_answer_desc
)
VALUES
(
    'Q001',
    '近30天总订单量是多少？',
    '基础查询',
    1,
    'SELECT COUNT(*) AS order_cnt FROM orders WHERE order_date >= DATE_SUB((SELECT MAX(order_date) FROM orders), INTERVAL 30 DAY);',
    '返回近30天订单总数'
),
(
    'Q002',
    '近30天总GMV是多少？',
    '基础查询',
    1,
    'SELECT ROUND(SUM(order_amount), 2) AS total_gmv FROM orders WHERE order_date >= DATE_SUB((SELECT MAX(order_date) FROM orders), INTERVAL 30 DAY);',
    '返回近30天GMV总额'
),
(
    'Q003',
    '哪个城市的GMV最高？',
    '分组统计',
    1,
    'SELECT city, ROUND(SUM(order_amount), 2) AS total_gmv FROM orders GROUP BY city ORDER BY total_gmv DESC LIMIT 1;',
    '返回GMV最高的城市及金额'
),
(
    'Q004',
    '不同支付方式的订单数分别是多少？',
    '分组统计',
    1,
    'SELECT payment_method, COUNT(*) AS payment_cnt FROM payments GROUP BY payment_method ORDER BY payment_cnt DESC;',
    '返回各支付方式对应订单数'
),
(
    'Q005',
    '哪类商品评分最低？',
    '异常定位',
    2,
    'SELECT p.category, ROUND(AVG(r.review_score), 2) AS avg_score FROM reviews r JOIN orders o ON r.order_id = o.order_id JOIN products p ON o.product_id = p.product_id GROUP BY p.category ORDER BY avg_score ASC LIMIT 1;',
    '返回平均评分最低的商品类目'
);