CREATE DATABASE IF NOT EXISTS ai_data_copilot
CHARACTER SET utf8mb4
COLLATE utf8mb4_0900_ai_ci;

USE ai_data_copilot;

DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    user_id VARCHAR(20) PRIMARY KEY,
    register_date DATE,
    city VARCHAR(50),
    user_type VARCHAR(20),
    gender VARCHAR(10),
    age INT
);

CREATE TABLE products (
    product_id VARCHAR(20) PRIMARY KEY,
    product_name VARCHAR(100),
    category VARCHAR(50),
    brand VARCHAR(50),
    price DECIMAL(10,2)
);

CREATE TABLE orders (
    order_id VARCHAR(20) PRIMARY KEY,
    user_id VARCHAR(20),
    product_id VARCHAR(20),
    order_date DATE,
    channel VARCHAR(30),
    city VARCHAR(50),
    order_amount DECIMAL(10,2),
    order_status VARCHAR(20),
    is_refund INT
);

CREATE TABLE payments (
    payment_id VARCHAR(20) PRIMARY KEY,
    order_id VARCHAR(20),
    payment_date DATE,
    payment_method VARCHAR(30),
    payment_amount DECIMAL(10,2),
    payment_status VARCHAR(20)
);

CREATE TABLE reviews (
    review_id VARCHAR(20) PRIMARY KEY,
    order_id VARCHAR(20),
    review_date DATE,
    review_score INT,
    review_text VARCHAR(255)
);