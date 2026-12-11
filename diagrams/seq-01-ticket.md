# Последовательность 01. Обычный тикет

Сценарий, когда `security` не блокирует текст, Router разбирает JSON, Critic оставляет `action=draft`. Показан путь режима `ollama`. В режиме `mock` те же узлы вызывают `chat_json`, но HTTP к Ollama нет, а черновик остаётся шаблоном.

```mermaid
sequenceDiagram
participant Op as Оператор
participant CLI as CLI
participant G as graph.invoke
participant S as security
participant R as router
participant P as planner
participant E as executor
participant KB as search_kb
participant C as critic
participant Out as project_output

Op->>CLI: JSON ticket_id, user_id, subject, body, locale
CLI->>G: invoke
G->>S: subject и body
S-->>G: sanitized_body, blocked=false
G->>R: ROUTER_MODEL, по умолчанию qwen2.5:7b
R-->>G: category, confidence, needs_human
G->>P: DRAFT_MODEL, по умолчанию qwen2.5:7b
Note over P: Шаги в коде фиксированы. Модель пишет только kb_query
P-->>G: plan и kb_query
G->>E: plan
E->>KB: search_kb по теме, тексту и kb_query
KB-->>E: до 3 статей
E->>E: create_draft из шаблона
Note over E: В режиме ollama DRAFT_MODEL может переформулировать шаблон
E-->>G: citations и draft_response
G->>C: черновик
Note over C: check_policy и CRITIC_MODEL. Подробно на seq-04
C-->>G: action=draft
G->>Out: словарь без memory_hits
Out-->>Op: черновик оператору
```

Узел `escalate` на этом пути не вызывается. Ребро из `critic` ведёт в `END`.
