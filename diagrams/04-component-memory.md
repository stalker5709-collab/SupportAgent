# 04. Память, база и политики

Уровень C4: **Component**. Краткосрочная и рабочая память — поля одного `TicketState` на время `graph.invoke`, не два хранилища. Долгосрочная — `memory.py` и файл SQLite. Статьи и `policies.json` — знания о продукте, не история клиента. Redis Langfuse на этой схеме нет.

```mermaid
C4Component
title 04 Components — память и знания

Container_Boundary(run, "Один TicketState") {
  Component(short, "Краткосрочная", "поля состояния", "Текст, флаги, категория, действие")
  Component(work, "Рабочая", "поля состояния", "plan, kb_hits, draft, policy_check, tool_calls")
  Component(planner, "planner", "DRAFT_MODEL", "prior_cases только как фон kb_query")
}

Container_Boundary(knowledge, "Знания о продукте") {
  Component(search, "search_kb", "Python", "Ключевые слова по статьям")
  ComponentDb(files, "kb/articles", "Markdown", "11 статей")
  Component(check, "check_policy", "Python", "Ищет запреты в черновике")
  ComponentDb(policies, "policies.json", "JSON", "Актуальные правила")
}

Container_Boundary(long, "Между обращениями") {
  Component(store, "memory.py", "sqlite3", "До 5 живых дел этого user_id")
  ComponentDb(file, "case_memory.sqlite", "SQLite", "TTL по умолчанию 90 дней")
}

Rel(store, short, "memory_hits до узлов")
Rel(short, planner, "summary, category, action, escalation_reason")
Rel(planner, work, "пишет kb_query")
Rel(work, search, "executor вызывает search_kb")
Rel(search, files, "читает")
Rel(work, check, "critic вызывает check_policy")
Rel(check, policies, "читает")
Rel(store, file, "читает прошлые и пишет итог")
```

`memory_hits` не входит в ответ `graph.invoke`. Категорию назначает Router. Черновик пишет Executor. Critic сверяет черновик с `policies.json` и не читает SQLite.
