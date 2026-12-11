# Support Ticket Triage Agent

Репозиторий объединяет Agent Core и перенесённые Infrastructure, Evals и документы. Граница между ними — в [docs/integration.md](docs/integration.md). Документы в `docs/` и JSON в `evals/results/` описывают предыдущую реализацию и уже снятые измерения. На этом графе те измерения не повторялись.

## Agent Core

Нужен Python 3.11+ и локальный Ollama. Зависимости ядра: `openai`, `langgraph`, `prometheus_client`.

```powershell
pip install -e .
pip install -e ".[dev]"
```

Группа `dev` ставит pytest. Код ядра mock-режима не содержит: классификация и черновик идут в Ollama.

```powershell
$env:OLLAMA_URL = "http://localhost:11434/v1"
python -m triage_agent.run --subject "Проблема с возвратом" --body "Оформил возврат 5 дней назад, деньги не пришли."
```

Метрики этого процесса слушаются на порту **8001** (`--metrics-port`, переменная `METRICS_PORT`). Модели заданы в `src/triage_agent/llm/client.py`: router `phi3:mini`, draft `qwen2.5:7b-instruct-q4_K_M`, critic `llama3.1:8b-instruct-q4_K_M`. `scripts/benchmark_models.py` отдельно сравнивает три модели на короткой задаче классификации и в этой интеграции не запускался.

`tests/test_smoke.py` вызывает живой граф и Ollama. В этой интеграции он не запускался.

## Мониторинг

Prometheus, Grafana и Alertmanager описаны в `docker-compose.yml`. Контейнера агента и Dockerfile нет: агент остаётся процессом на хосте.

```powershell
docker compose up -d
```

- Prometheus: http://localhost:9095, цель `host.docker.internal:8001`
- Alertmanager: http://localhost:9093, получатель `local-null`, наружу уведомления не уходят
- Grafana: http://localhost:3002, дашборды `Triage LLM usage` и `Triage agent behavior`

В этой копии стек не запускался. Имена метрик на панелях совпадают с `src/triage_agent/metrics.py`. CPU, RAM и GPU не снимаются. У Prometheus нет тома данных.

Профиль Langfuse в обычный `docker compose up -d` не входит. Клиента Langfuse в ядре нет, профиль здесь не запускался.

## Evals

Датасет: `evals/dataset/tickets.jsonl`, 200 синтетических тикетов. Три реальных прогона Ollama и mock лежат отдельными файлами в `evals/results/`. Числа в них не менялись. `mock-200.json` — это `graph:mock`, не качество LLM. `latest.json` — копия связки Llama author + Qwen critic с предыдущего агента.

Повторный полный прогон через текущее ядро требует Ollama и здесь не выполнялся:

```powershell
python evals/run_evals.py
```

Скрипт пишет `evals/results/core-latest.json` и исторические JSON не затирает. `draft_acceptance_rate` по-прежнему не из чего считать: ручные `human_accept` пустые.

## Ограничения

- Контейнер агента не реализован.
- Langfuse не подключён к процессу и не запускался.
- Alertmanager никуда не отправляет сообщения.
- Независимый Judge не использовался: в исторических файлах `rules` повторяет проверку политики того агента.
- Trajectory распределённой трассировки нет. Последовательность узлов видна по графу и по `latency_ms` в ответе CLI.
