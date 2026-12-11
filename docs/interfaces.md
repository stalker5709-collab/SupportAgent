> Документ перенесён из предыдущей реализации агента. Он не описывает текущий `src/triage_agent` как тот же код. Что относится к этому репозиторию, а что является архивом измерений, записано в [integration.md](integration.md).

# Три интерфейса

Их достаточно, чтобы ядро агента и evals/дашборды не ждали друг друга.

## 1. Вход и выход графа

`graph.invoke(ticket)` в `src/triage_agent/graph.py` возвращает словарь, а не сырой state LangGraph.

Вход:

```json
{
  "ticket_id": "T001",
  "user_id": "U001",
  "subject": "Не пришёл счёт",
  "body": "Текст обращения",
  "locale": "ru"
}
```

Выход:

| Поле | Смысл |
|---|---|
| `category` | `billing` / `tech` / `refund` / `other` |
| `action` | `draft` или `escalate` |
| `draft_response` | Черновик. Пустой, если сработала security-блокировка |
| `citations` | Список `{id, title, snippet}` |
| `policy_check` | `{compliant, violations, policy_id, source}` |
| `escalation_reason` | `security_block`, `low_confidence`, `needs_human`, `policy_violation`, `parse_error` или `null` |
| `token_usage` | `{input, output, by_model, mode}` |
| `latency_ms` | Миллисекунды по узлам и `total` |
| `tool_calls` | Дополнительное поле для eval: порядок вызовов инструментов |

`mode` в `token_usage` равен `mock` или `ollama`. В mock токены — оценка длины, модель в Prometheus подписана `mock`.

Предыдущие обращения этого `user_id` читаются во внутреннее поле состояния `memory_hits` и после прогона пишутся в SQLite. В словарь `graph.invoke` они не входят. Planner использует краткий список только для `kb_query`. Категорию, черновик и политику узлы из-за него не назначают. Описание уровней — в [memory.md](memory.md).

## 2. Имена метрик Prometheus

Агент отдаёт их на `http://localhost:8000/metrics`.

| Метрика | Метки |
|---|---|
| `triage_requests_total` | `category`, `action` |
| `triage_request_duration_seconds` | `node` |
| `triage_critic_reject_total` | — |
| `triage_escalation_total` | `reason` |
| `triage_llm_tokens_total` | `model`, `kind` (`input` / `output`) |
| `triage_llm_cost_usd_total` | `model` |

Локальный Ollama по умолчанию пишет стоимость 0. Ненулевая цена задаётся `TRIAGE_PRICE_*_PER_MILLION`.

## 3. Endpoint моделей

| Роль | Переменная | По умолчанию |
|---|---|---|
| База | `OLLAMA_BASE_URL` | `http://localhost:11434/v1` |
| Router | `ROUTER_MODEL` | `qwen2.5:7b` (семейство Qwen) |
| Planner и Executor | `DRAFT_MODEL` | `qwen2.5:7b` (семейство Qwen) |
| Critic и judge в evals | `CRITIC_MODEL` | `llama3.1:8b` (семейство Llama) |

Узлы читают эти переменные из конфигурации и не содержат имён моделей. Planner использует `DRAFT_MODEL`, не `ROUTER_MODEL`. По умолчанию Critic из другого семейства, чем автор черновика. Разбор ролей и таблица сравнения трёх моделей — в [models.md](models.md). Judge в evals ходит на тот же endpoint и ту же модель критика.
