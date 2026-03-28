# 运行说明（中文）

## 1. 安装依赖

```bash
pip install -r requirements.txt
```

## 2. 配置环境变量

请根据 `.env.example` 配置以下内容：

- GEMINI_API_KEY
- MYSQL_HOST
- MYSQL_USER
- MYSQL_PASSWORD
- MYSQL_DATABASE
- MYSQL_CHARSET

## 3. 生成模拟业务数据

```bash
python generate_copilot_data.py
```

## 4. 运行无 API 原型

```bash
python demo_no_api_v1.py
```

或：

```bash
python demo_no_api_v2.py
```

## 5. 运行 Gemini API 版 Copilot

```bash
python demo_pure_ai.py
```

## 6. 批量模拟流量

```bash
python simulate_traffic.py
```

## 7. 刷新 Power BI 看板

在日志表写入新数据后，刷新 Power BI 文件查看最新结果。