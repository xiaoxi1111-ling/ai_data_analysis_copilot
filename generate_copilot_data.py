"""
generate_copilot_data.py

Generate simulated e-commerce data for the AI Data Analysis Copilot project.

Output tables:
- users.csv
- products.csv
- orders.csv
- payments.csv
- reviews.csv

Usage:
    python generate_copilot_data.py

Optional environment variable:
    COPILOT_DATA_DIR=/path/to/output
"""

from __future__ import annotations

import csv
import os
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable, List

RANDOM_SEED = 42
random.seed(RANDOM_SEED)

OUTPUT_DIR = Path(os.getenv("COPILOT_DATA_DIR", "./data")).resolve()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

N_USERS = 4000
N_PRODUCTS = 600
N_ORDERS = 18000

START_DATE = datetime(2025, 10, 1)
END_DATE = datetime(2026, 5, 31)

CITIES = [
    "Beijing", "Shanghai", "Guangzhou", "Shenzhen", "Hangzhou",
    "Nanjing", "Chengdu", "Wuhan", "Suzhou", "Xi'an",
    "Changsha", "Zhengzhou", "Tianjin", "Chongqing", "Qingdao",
]
CITY_WEIGHTS = [10, 12, 8, 9, 7, 6, 6, 5, 5, 4, 4, 4, 4, 5, 3]

CHANNELS = ["App", "Web", "MiniProgram"]
CHANNEL_WEIGHTS = [0.58, 0.22, 0.20]
GENDERS = ["Male", "Female"]

CATEGORIES = {
    "Electronics": {
        "brands": ["Xiaomi", "Huawei", "Apple", "Lenovo", "Dell"],
        "price_range": (399, 6999),
    },
    "HomeAppliance": {
        "brands": ["Midea", "Haier", "Xiaomi", "Gree", "Joyoung"],
        "price_range": (99, 4999),
    },
    "Beauty": {
        "brands": ["L'Oreal", "EsteeLauder", "Lancome", "Proya", "PerfectDiary"],
        "price_range": (39, 899),
    },
    "Food": {
        "brands": ["Bestore", "ThreeSquirrels", "Lay's", "WantWant", "Yili"],
        "price_range": (9, 199),
    },
    "Sports": {
        "brands": ["Nike", "Adidas", "LiNing", "Anta", "Decathlon"],
        "price_range": (49, 1999),
    },
    "Fashion": {
        "brands": ["Uniqlo", "Zara", "HLA", "Peacebird", "Nike"],
        "price_range": (59, 1299),
    },
    "Books": {
        "brands": ["CITIC", "Pearson", "TsinghuaPress", "PHEI", "OReilly"],
        "price_range": (19, 299),
    },
}

PAYMENT_METHODS = ["Alipay", "WeChatPay", "BankCard", "MiPay"]
PAYMENT_WEIGHTS = [0.42, 0.38, 0.17, 0.03]

REVIEW_TEXT_POOL = {
    5: ["Very satisfied", "Great product and fast delivery", "Excellent experience", "Highly recommended"],
    4: ["Good overall", "Worth buying", "Pretty good", "Satisfied"],
    3: ["Average experience", "Okay but can improve", "So-so", "Not bad"],
    2: ["Below expectation", "Slow delivery", "Product was average", "Service needs improvement"],
    1: ["Very disappointed", "Terrible experience", "Will not buy again", "Bad quality or service"],
}


def random_date(start: datetime, end: datetime) -> datetime:
    """Return a random datetime between start and end."""
    return start + timedelta(days=random.randint(0, (end - start).days))


def weighted_choice(options: List[str], weights: List[float]) -> str:
    """Return one weighted random choice."""
    return random.choices(options, weights=weights, k=1)[0]


def clamp(value: float, low: float, high: float) -> float:
    """Clamp a float into [low, high]."""
    return max(low, min(high, value))


def choose_order_status(channel: str, user_type: str, category: str) -> str:
    """
    Make order status distribution look closer to a realistic e-commerce pattern:
    - delivered dominates
    - refunded is slightly higher for fashion / beauty / appliances
    - cancelled is slightly higher on web
    """
    status_weights = {
        "delivered": 0.82,
        "cancelled": 0.06,
        "refunded": 0.08,
        "pending": 0.04,
    }

    if channel == "Web":
        status_weights["cancelled"] += 0.02
        status_weights["delivered"] -= 0.02

    if category in {"Fashion", "Beauty", "HomeAppliance"}:
        status_weights["refunded"] += 0.03
        status_weights["delivered"] -= 0.02
        status_weights["pending"] -= 0.01

    if user_type == "New":
        status_weights["cancelled"] += 0.01
        status_weights["delivered"] -= 0.01

    total_weight = sum(status_weights.values())
    keys = list(status_weights.keys())
    weights = [status_weights[key] / total_weight for key in keys]
    return random.choices(keys, weights=weights, k=1)[0]


def write_csv(filename: str, header: List[str], rows: Iterable[List[object]]) -> None:
    """Write rows into a UTF-8-SIG CSV file."""
    path = OUTPUT_DIR / filename
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"Saved: {path} ({filename})")


def main() -> None:
    """Generate all simulated source tables."""
    users = []
    user_city_map = {}

    for index in range(1, N_USERS + 1):
        user_id = f"U{index:05d}"
        register_date = random_date(datetime(2025, 6, 1), END_DATE).date()
        city = weighted_choice(CITIES, CITY_WEIGHTS)
        user_type = weighted_choice(["New", "Existing"], [0.35, 0.65])
        gender = random.choice(GENDERS)
        age = random.randint(18, 55)

        users.append([user_id, register_date.isoformat(), city, user_type, gender, age])
        user_city_map[user_id] = {
            "city": city,
            "user_type": user_type,
            "register_date": register_date,
        }

    products = []
    product_info_map = {}
    category_names = list(CATEGORIES.keys())

    for index in range(1, N_PRODUCTS + 1):
        product_id = f"P{index:05d}"
        category = random.choice(category_names)
        brand = random.choice(CATEGORIES[category]["brands"])
        low, high = CATEGORIES[category]["price_range"]
        price = round(random.uniform(low, high), 2)
        product_name = f"{brand}_{category}_{index:05d}"

        products.append([product_id, product_name, category, brand, price])
        product_info_map[product_id] = {
            "category": category,
            "brand": brand,
            "price": price,
        }

    orders = []
    payments = []
    reviews = []

    for index in range(1, N_ORDERS + 1):
        order_id = f"O{index:06d}"
        user_id = f"U{random.randint(1, N_USERS):05d}"
        product_id = f"P{random.randint(1, N_PRODUCTS):05d}"

        user_info = user_city_map[user_id]
        product_info = product_info_map[product_id]

        order_datetime = random_date(START_DATE, END_DATE)
        order_date = order_datetime.date()

        channel = weighted_choice(CHANNELS, CHANNEL_WEIGHTS)
        city = user_info["city"]

        quantity = random.choices([1, 2, 3], weights=[0.78, 0.18, 0.04], k=1)[0]
        unit_price = product_info["price"]

        amount_multiplier = 1.0
        if channel == "App":
            amount_multiplier += 0.02
        if user_info["user_type"] == "Existing":
            amount_multiplier += 0.04

        order_amount = round(unit_price * quantity * amount_multiplier, 2)
        order_status = choose_order_status(channel, user_info["user_type"], product_info["category"])
        is_refund = 1 if order_status == "refunded" else 0

        orders.append([
            order_id,
            user_id,
            product_id,
            order_date.isoformat(),
            channel,
            city,
            order_amount,
            order_status,
            is_refund,
        ])

        payment_id = f"PAY{index:06d}"
        payment_date = (order_datetime + timedelta(days=random.randint(0, 2))).date()
        payment_method = weighted_choice(PAYMENT_METHODS, PAYMENT_WEIGHTS)

        if order_status == "cancelled":
            payment_status = weighted_choice(["FAILED", "CANCELLED"], [0.7, 0.3])
            payment_amount = 0.00
        elif order_status == "pending":
            payment_status = "PENDING"
            payment_amount = order_amount
        elif order_status == "refunded":
            payment_status = "REFUNDED"
            payment_amount = order_amount
        else:
            payment_status = "PAID"
            payment_amount = order_amount

        payments.append([
            payment_id,
            order_id,
            payment_date.isoformat(),
            payment_method,
            round(payment_amount, 2),
            payment_status,
        ])

        if order_status in {"delivered", "refunded"} and random.random() < 0.74:
            review_id = f"R{index:06d}"
            review_date = (order_datetime + timedelta(days=random.randint(3, 18))).date()

            if order_status == "refunded":
                base_score = 2.2
            else:
                base_score = 4.2

            if product_info["category"] in {"Fashion", "HomeAppliance"}:
                base_score -= 0.2
            if channel == "Web":
                base_score -= 0.05
            if user_info["user_type"] == "Existing":
                base_score -= 0.05

            review_score = int(round(clamp(random.gauss(base_score, 0.8), 1, 5)))
            review_text = random.choice(REVIEW_TEXT_POOL[review_score])

            reviews.append([
                review_id,
                order_id,
                review_date.isoformat(),
                review_score,
                review_text,
            ])

    write_csv(
        "users.csv",
        ["user_id", "register_date", "city", "user_type", "gender", "age"],
        users,
    )
    write_csv(
        "products.csv",
        ["product_id", "product_name", "category", "brand", "price"],
        products,
    )
    write_csv(
        "orders.csv",
        ["order_id", "user_id", "product_id", "order_date", "channel", "city", "order_amount", "order_status", "is_refund"],
        orders,
    )
    write_csv(
        "payments.csv",
        ["payment_id", "order_id", "payment_date", "payment_method", "payment_amount", "payment_status"],
        payments,
    )
    write_csv(
        "reviews.csv",
        ["review_id", "order_id", "review_date", "review_score", "review_text"],
        reviews,
    )

    print("\nDone.")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
