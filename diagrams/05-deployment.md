# 05. Развёртывание, как в репозитории

Уровень C4: **Deployment**. Фактическое размещение по `docker-compose.yml` и способу запуска агента. Контейнера агента здесь нет. Планируемая граница вынесена в диаграмму 07 и в Compose не описана.

```mermaid
C4Deployment
title 05 Deployment — одна машина, агент на хосте

Deployment_Node(laptop, "Рабочая станция") {
  Deployment_Node(hostproc, "Процессы хоста") {
    Container(ollama, "Ollama", ":11434", "по умолчанию qwen2.5:7b и llama3.1:8b")
    Container(agent, "triage_agent", ":8000/metrics", "CLI, evals, граф")
    ContainerDb(sqlite, "case_memory.sqlite", "файл на хосте", "память агента, не Redis")
  }
  Deployment_Node(dock, "Docker Compose") {
    Container(prom, "Prometheus", ":9095", "scrape host.docker.internal:8000")
    Container(graf, "Grafana", ":3002", "два дашборда")
    Container(am, "Alertmanager", ":9093", "локальный receiver")
    Container(lf, "Langfuse", ":3000", "профиль langfuse: web, worker, Postgres, ClickHouse, Redis, MinIO")
  }
}

Rel(agent, ollama, "localhost")
Rel(agent, sqlite, "memory.py")
Rel(prom, agent, "host.docker.internal")
Rel(graf, prom, "сеть compose")
Rel(prom, am, "alerts")
Rel(agent, lf, "LANGFUSE_HOST, если ключи заданы")
```

У сервисов Compose нет `read_only`, `user`, `cap_drop` и `security_opt`. Эта схема не изображает sandbox.
