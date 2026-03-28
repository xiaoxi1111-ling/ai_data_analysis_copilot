# AI Data Analysis Copilot

An **AI-powered data analysis copilot** for business and product scenarios.

This project explores whether an LLM can help non-SQL users turn natural language questions into SQL, execute queries on MySQL, generate readable business conclusions, and support continuous monitoring and optimization through structured logs and BI dashboards.

---

## 1. Project Background

In real business teams, operators and product managers often ask questions such as:

- How many orders were placed in the last 30 days?
- Which city has the highest GMV?
- How many orders were paid with different payment methods?
- Which product category has the lowest review score?

These questions usually require SQL, but many business users do not write SQL directly.  
This project attempts to build an **AI Data Analysis Copilot** that can bridge this gap.

The full workflow is:

**Natural language → Text-to-SQL → MySQL query execution → Data-to-Text summary → Logging → Power BI monitoring**

---

## 2. Project Goals

This project focuses on four main questions:

1. Can AI generate executable SQL for common business questions?
2. Can AI return business-friendly conclusions instead of raw SQL output?
3. How does performance differ across business domains and SQL complexity levels?
4. Can we build a monitoring and diagnosis system to evaluate and improve the copilot continuously?

---

## 3. Core Features

### 3.1 No-API Prototype

A rule-based prototype using a `question_bank` and `gold_sql` to validate the end-to-end query workflow before integrating an LLM.

### 3.2 Similarity-Based Matching Version

An improved no-API version that supports:

- question normalization
- keyword extraction
- semantic similarity scoring
- candidate question selection
- match logging

### 3.3 Pure AI Version (Gemini API)

The main AI pipeline supports:

- natural language input
- SQL generation with Gemini
- MySQL query execution
- AI-generated business summary
- execution logging for LLMOps-style evaluation

### 3.4 Monitoring and Diagnosis with Power BI

The project includes a 3-page BI dashboard to analyze:

- overall runtime performance
- success rate and latency
- token usage
- business domain distribution
- SQL complexity boundary
- failure patterns and optimization directions

---

## 4. Tech Stack

- Python
- MySQL 8.0
- Google Gemini API
- PyMySQL
- Power BI

---

## 5. Data Tables

### Business Tables

- `orders`
- `payments`
- `products`
- `users`
- `reviews`

### Logging / Evaluation Tables

- `ai_agent_eval_log`
- `question_bank`
- `match_log`

---

## 6. Project Workflow

### Step 1: Generate Mock Business Data

Use `generate_copilot_data.py` to generate mock data for:

- users
- products
- orders
- payments
- reviews

### Step 2: Validate the Basic Query Workflow

Use:

- `demo_no_api_v1.py`
- `demo_no_api_v2.py`

to validate:

- question matching
- SQL execution
- result formatting
- logging behavior

### Step 3: Run the Pure AI Copilot

Use `demo_pure_ai.py` to:

- send user questions to Gemini
- generate SQL
- run SQL on MySQL
- generate AI summaries
- write execution logs into `ai_agent_eval_log`

### Step 4: Simulate Traffic

Use `simulate_traffic.py` to batch-run test questions and generate runtime logs for evaluation and dashboard analysis.

### Step 5: Analyze with Power BI

Load `ai_agent_eval_log` into Power BI and build dashboards for:

- runtime overview
- capability diagnosis
- optimization suggestions

---

## 7. Repository Structure

```text
ai_copilot_project/
├─ dashboard/                    # Power BI dashboard file
├─ data/                         # Mock business CSV files
├─ docs/                         # Chinese project notes
├─ report/                       # Dashboard screenshots
├─ sql/                          # Table creation and analysis SQL scripts
├─ .env.example                  # Example environment variable configuration
├─ .gitignore
├─ demo_no_api_v1.py             # Exact-match prototype
├─ demo_no_api_v2.py             # Similarity-based no-API version
├─ demo_pure_ai.py               # Gemini-based AI copilot
├─ generate_copilot_data.py      # Generate mock business data
├─ requirements.txt
├─ README.md
└─ simulate_traffic.py           # Batch traffic simulation
```

---

## 8. Dashboard Design

### Page 1 — Runtime Overview
![Runtime Overview](report/01_runtime_overview.png)

This page focuses on high-level health metrics of the copilot:

- total query count
- SQL success rate
- average AI latency
- average SQL execution time
- average token usage
- zero-row result ratio
- business domain distribution
- SQL complexity distribution
- daily query trend

### Page 2 — Capability Diagnosis
![Capability Diagnosis](report/02_capability_diagnosis.png)
This page diagnoses where the copilot performs well and where it struggles:

- success rate by SQL complexity
- average AI latency by business domain
- average token usage by business domain
- failed query cases

### Page 3 — Optimization & Root Cause Analysis
![Optimization & Root Cause Analysis](report/03_optimization_analysis.png)
This page helps summarize the next optimization priorities:

- top high-latency questions
- top high-token questions
- failed cases by SQL complexity
- written diagnosis and optimization suggestions

---

## 9. Key Findings

Based on the current mock/demo evaluation results:

1. The copilot performs relatively well on **simple and medium SQL tasks**.
2. **Complex SQL scenarios** remain the main capability boundary, especially those involving JOINs, CTEs, or ranking/window-style logic.
3. **User insight questions** tend to have higher latency and token consumption, suggesting more context and reasoning are needed.
4. A structured log table plus BI dashboard makes it possible to continuously monitor:
   - success rate
   - latency
   - token cost
   - failure concentration
   - optimization opportunities

---

## 10. Demo / Data Note

Due to Gemini API free-tier quota limits, the dashboard shown in this repository is based on **sample runtime logs** prepared for demonstration.

However, these sample logs follow the same schema and metric design as the actual execution pipeline. The main purpose is to demonstrate:

- copilot architecture
- logging design
- BI monitoring capability
- failure diagnosis logic
- optimization thinking

This project therefore emphasizes **system design, evaluation logic, and monitoring workflow**, rather than large-scale online traffic itself.

---

## 11. How to Run

### 11.1 Install dependencies

```bash
pip install -r requirements.txt
```

### 11.2 Configure environment variables

Create a `.env` file based on `.env.example`:

```bash
GEMINI_API_KEY=your_gemini_api_key
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=ai_data_copilot
MYSQL_CHARSET=utf8mb4
```

### 11.3 Generate mock data

```bash
python generate_copilot_data.py
```

### 11.4 Run the no-API prototype

```bash
python demo_no_api_v1.py
```

or

```bash
python demo_no_api_v2.py
```

### 11.5 Run the Gemini-based AI copilot

```bash
python demo_pure_ai.py
```

### 11.6 Simulate traffic for logging

```bash
python simulate_traffic.py
```

### 11.7 Refresh the Power BI dashboard

After logs are written into MySQL, refresh the Power BI report to update all monitoring pages.

---

## 12. Security Note

Sensitive information such as:

- API keys
- MySQL passwords

should **never** be hard-coded in uploaded project files.

This repository uses environment variables for configuration.  
Please do **not** commit your real `.env` file.

---

## 13. Future Improvements

Possible next steps include:

- improving Text-to-SQL prompts for complex queries
- adding more benchmark questions for difficult SQL patterns
- introducing answer correctness evaluation
- adding prompt-version comparison
- building a lightweight web UI (e.g. Streamlit)
- adding more fine-grained failure categorization
- extending from demo logs to larger-scale evaluation data

---

## 14. Why This Project Matters

This project is not only about calling an LLM.

It is about answering a more practical product question:

> Can AI become a usable, monitorable, and optimizable data analysis assistant for business users who do not write SQL?

That is why this project combines:

- AI application prototyping
- Text-to-SQL workflow design
- structured logging
- BI dashboarding
- diagnosis and optimization analysis

It is best understood as a **hybrid AI application + data analysis + evaluation system project**.
