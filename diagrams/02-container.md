# 02. Контейнеры

Уровень C4: **Container**. Процессы и хранилища. Агент и Ollama — на хосте. Docker Compose держит только наблюдение. Redis профиля `langfuse` к памяти агента не относится: долгая память — файл SQLite рядом с процессом.

```mermaid
C4Container
title 02 Containers — Support Ticket Triage

Person(operator, "Оператор", "CLI или evals")

Container_Boundary(host, "Хост") {
  Container(agent, "triage_agent", "Python, LangGraph", "Шесть узлов, метрики :8000")
  Container(ollama, "Ollama", "локальные модели", "OLLAMA_BASE_URL :11434/v1")
  ContainerDb(kb, "kb/articles", "Markdown", "11 статей")
  ContainerDb(policies, "policies.json", "JSON", "Актуальные запреты")
  ContainerDb(sqlite, "case_memory.sqlite", "SQLite", "Итоги по user_id")
}

Container_Boundary(docker, "Docker Compose") {
  Container(prom, "Prometheus", ":9095", "Скрейп host.docker.internal:8000")
  Container(grafana, "Grafana", ":3002", "Два дашборда")
  Container(am, "Alertmanager", ":9093", "HighEscalationRate, CriticRejects")
  Container(langfuse, "Langfuse", "профиль langfuse", "web :3000, Postgres, ClickHouse, Redis, MinIO")
}

Rel(operator, agent, "JSON тикета")
Rel(agent, ollama, "ROUTER_MODEL, DRAFT_MODEL, CRITIC_MODEL")
Rel(agent, kb, "search_kb")
Rel(agent, policies, "check_policy")
Rel(agent, sqlite, "memory.py")
Rel(prom, agent, "scrape /metrics")
Rel(grafana, prom, "PromQL")
Rel(prom, am, "alerts")
Rel(agent, langfuse, "спаны, если заданы ключи")
```

Сервиса агента в `docker-compose.yml` нет. Планируемый контейнер — диаграмма 07, он не развёрнут.
