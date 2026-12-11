# 07. Планируемый контейнер агента

Уровень C4: **Deployment**, представление на будущее. Этого сервиса в `docker-compose.yml` нет, Dockerfile в репозитории нет, образ не собирался. Схема не описывает текущий запуск.

```mermaid
C4Deployment
title 07 Deployment — план, в compose сервиса нет

Deployment_Node(laptop, "Та же рабочая станция") {
  Deployment_Node(host, "Хост, как и сейчас") {
    Container(ollama, "Ollama", ":11434", "Веса остаются на хосте")
  }
  Deployment_Node(plan, "План, не внедрён") {
    Container(box, "контейнер агента", "только /metrics", "Корень только для чтения, запись только SQLite")
    ContainerDb(sqlite, "case_memory.sqlite", "один том", "Память агента")
  }
  Deployment_Node(obs, "Docker Compose, уже описан") {
    Container(prom, "Prometheus", ":9095", "Наблюдение")
    Container(graf, "Grafana", ":3002", "Наблюдение")
    Container(am, "Alertmanager", ":9093", "Наблюдение")
    Container(lf, "Langfuse", "профиль langfuse", "Не память агента и не песочница")
  }
}

Rel(box, ollama, "только OLLAMA_BASE_URL")
Rel(box, sqlite, "единственная запись")
Rel(prom, box, "scrape /metrics")
```

Выбор этой границы и отказ от gVisor, Kata и Firecracker записаны в `docs/sandbox.md`. Пока агент запускается так, как на диаграмме 05.
