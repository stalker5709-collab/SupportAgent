# Как собрана эта копия

В репозитории две части.

Agent Core — код в `src/triage_agent`, промпты, skills, `soul/SOUL.md`, `data/kb.json`, `data/policies.json` и `tests/test_smoke.py`. Это реализация Кирилла. При переносе эти файлы не заменялись.

Infrastructure, evals и документы перенесены из отдельного проекта и подогнаны к этому ядру. `docs/observability.md` описывает текущий стек метрик, логов и трасс. Остальные файлы `docs/*.md`, `diagrams/` и JSON в `evals/results/` описывают предыдущую реализацию и измерения, которые на ней уже были сняты. Они не являются повторным прогоном текущего графа.

## Что делает текущее ядро

Проверено чтением кода, без запуска Ollama.

- Вход: `python -m triage_agent.run`. Граф: `security` → `router` → `planner` → `executor` → `critic`, дальше конец, повтор planner или `escalate`.
- Модели в `src/triage_agent/llm/client.py`: router `phi3:mini`, draft и draft_complex `qwen2.5:7b-instruct-q4_K_M` (сейчас это один и тот же тег), critic `llama3.1:8b-instruct-q4_K_M`. Отдельного mock-режима нет.
- Действия ядра: `auto_reply`, `escalate`, `needs_more_info`. Черновик лежит в `draft_response`.
- Инструменты ядра: `kb_search` и `policy_check`. Поля `tool_calls` граф не заполняет.
- Причины эскалации ядра: `prompt_injection_detected`, `low_router_confidence`, `critic_rejected_after_max_iterations`, `critic_escalated`, `empty_draft`, `manual_escalation`.
- Метрики Prometheus называются так же, как панели Grafana: `triage_requests_total`, `triage_request_duration_seconds`, `triage_critic_reject_total`, `triage_escalation_total`, `triage_llm_tokens_total`, `triage_llm_cost_usd_total`. Порт по умолчанию — **8001**. `infra/prometheus/prometheus.yml` смотрит на `host.docker.internal:8001`.
- Счётчик запросов увеличивается в `run.py` после ответа. Прямой `graph.invoke` сам по себе ряд `triage_requests_total` не создаёт.
- Базы знаний ядра — `data/kb.json`. Каталог `kb/articles/` — статьи предыдущего проекта, этот граф их не читает.
- `data/policies.json` оставлен в схеме ядра. Текст политик предыдущего проекта сохранён отдельно в `data/policies.previous-agent.json` и загрузчиком не используется.

## Чего в этом ядре нет

- Контейнера агента и Dockerfile. `docker-compose.yml` поднимает Prometheus, Grafana и Alertmanager. Профиль `langfuse` описан и этим процессом Python не вызывается.
- Клиента Langfuse. Пустые `LANGFUSE_PUBLIC_KEY` и `LANGFUSE_SECRET_KEY` ничего не отправляют.
- Внешнего получателя Alertmanager. Receiver — `local-null`.
- Экспортеров CPU, RAM и GPU.
- SQLite-памяти обращений. Документ `docs/memory.md` относится к предыдущей реализации.
- Независимого Judge. Исторические JSON помечены `judge.source=rules`: там повторно вызывалась проверка политики того агента.

## Результаты экспериментов

Их числа не изменялись и на этом графе не пересчитывались.

| Файл | Что это |
| --- | --- |
| `evals/results/ollama-config1-qwen-author.json` | Предыдущий агент, Qwen author + Llama critic, 200 тикетов, `graph:ollama` |
| `evals/results/ollama-config2-llama-author.json` | Предыдущий агент, Llama author + Qwen critic, 200 тикетов, `graph:ollama` |
| `evals/results/ollama-config3-mistral-author.json` | Предыдущий агент, Mistral author + Llama critic, 200 тикетов, `graph:ollama` |
| `evals/results/latest.json` | Восстановленная копия конфигурации 2, не результат Mistral и не прогон этого ядра |
| `evals/results/mock-200.json` | Mock предыдущего агента, `graph:mock`, не замер LLM |
| `evals/results/latest.before-final.json` | Старый mock на 20 тикетах |

`draft_acceptance_rate` в файлах на 200 тикетов равен `null`: 50 полей `human_accept` пустые. Сравнивались связки author + critic, не модели по отдельности.

Новый запуск `python evals/run_evals.py` пишет только `evals/results/core-latest.json`. Исторические файлы он не перезаписывает. Такой запуск ходит в Ollama и в этой интеграции не выполнялся. `--stub` подставляет эталон датасета и качество модели не измеряет. `--mode mock` для этого ядра отклонён: mock-LLM в коде нет.

Эталон `evals/dataset/tickets.jsonl` размечен словами предыдущего контракта (`draft`, `search_kb`, `create_draft`, `check_policy`). Скрипт сравнивает `draft` с `auto_reply` и оставляет причины эскалации в словаре ядра, поэтому accuracy причин с историческими JSON не сопоставима.
