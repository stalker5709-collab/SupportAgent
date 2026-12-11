# Последовательность 03. Долгосрочная память

Чтение и запись делает `graph.invoke` через `memory.py`. В Planner попадает урезанный список. Остальные узлы SQLite не читают. Пустой `user_id` не открывает файл и не пишет строку.

```mermaid
sequenceDiagram
participant G as graph.invoke
participant M as memory.py
participant DB as case_memory.sqlite
participant P as planner
participant Graph as StateGraph

G->>M: load_prior_cases(user_id)
M->>DB: удалить строки с истекшим expires_at
M->>DB: выбрать до 5 живых строк этого user_id
DB-->>M: summary, category, action, escalation_reason
M-->>G: memory_hits
G->>Graph: состояние с memory_hits
Graph->>P: тот же TicketState
P->>P: prior_cases в user_payload, не больше пяти записей
Note over P: Это фон для kb_query. Категорию и политику память не назначает
Graph-->>G: итог прогона
G->>M: save_outcome
M->>DB: INSERT по ticket_id, повтор того же id обновляет срок
G->>G: project_output без memory_hits
```

В строке тема до 180 символов, категория, действие и причина эскалации. Текст черновика в SQLite не пишется. Ошибка файла не меняет ответ по тикету.
