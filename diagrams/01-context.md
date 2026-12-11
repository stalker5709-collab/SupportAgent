# 01. Система и пользователь

Уровень C4: **Context**. Кто пользуется системой и какие внешние системы у неё есть. Отдельного интерфейса для клиента в коде нет: оператор передаёт тикет через CLI или evals.

```mermaid
C4Context
title 01 Context — Support Ticket Triage

Person(customer, "Клиент", "Автор текста обращения")
Person(operator, "Оператор", "Запускает CLI или evals")
System(triage, "Triage Agent", "Категория, база, черновик, политика, эскалация")
System_Ext(ollama, "Ollama", "ROUTER_MODEL и DRAFT_MODEL — Qwen, CRITIC_MODEL — Llama")
System_Ext(obs, "Наблюдаемость", "Prometheus, Grafana, Alertmanager и профиль Langfuse")

Rel(customer, operator, "Текст обращения")
Rel(operator, triage, "JSON тикета", "CLI")
Rel(triage, operator, "Черновик или эскалация")
Rel(triage, ollama, "Chat completions", "HTTP /v1")
Rel(triage, obs, "Метрики :8000 и спаны, если заданы ключи")
```

Клиенту ответ сам агент не отправляет. Черновик и причина эскалации возвращаются оператору словарём `graph.invoke`.
