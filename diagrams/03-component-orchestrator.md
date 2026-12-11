# 03. Узлы LangGraph

Уровень C4: **Component**. Оркестратор — один `StateGraph` в `src/triage_agent/graph.py`. Имена узлов совпадают с функциями в `src/triage_agent/nodes`. `END` — конец графа из LangGraph, отдельного файла узла у него нет.

```mermaid
C4Component
title 03 Components — узлы LangGraph

Container_Boundary(agent, "triage_agent.graph") {
  Component(security, "security", "правила", "Инъекции и номера карт, без модели")
  Component(router, "router", "ROUTER_MODEL", "по умолчанию qwen2.5:7b")
  Component(planner, "planner", "DRAFT_MODEL", "по умолчанию qwen2.5:7b, только kb_query")
  Component(executor, "executor", "DRAFT_MODEL", "search_kb и create_draft")
  Component(critic, "critic", "CRITIC_MODEL", "по умолчанию llama3.1:8b и check_policy")
  Component(escalate, "escalate", "tool escalate", "Пишет action=escalate, внешнюю очередь не вызывает")
  Component(done, "END", "LangGraph", "action=draft, клиенту сам не отправляет")
}

Rel(security, router, "текст не заблокирован")
Rel(security, escalate, "security_block")
Rel(router, planner, "категория")
Rel(router, escalate, "parse_error")
Rel(planner, executor, "plan и kb_query")
Rel(executor, critic, "черновик и цитаты")
Rel(critic, escalate, "policy_violation, needs_human, low_confidence")
Rel(critic, done, "action=draft")
Rel(escalate, done, "после инструмента escalate")
```

Порядок шагов Planner в коде фиксирован: `search_kb`, `create_draft`, `check_policy`. Модель эти шаги не меняет. Security и Escalate к Ollama не ходят.
