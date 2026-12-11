# Последовательность 02. Эскалация

Условия взяты из рёбер `graph.py` и порядка `_decide` в `critic`. Инструмент `escalate` только записывает причину в состояние. Внешнюю очередь он не вызывает.

```mermaid
sequenceDiagram
participant G as graph.invoke
participant S as security
participant R as router
participant P as planner
participant E as executor
participant C as critic
participant Esc as escalate

G->>S: subject и body
alt фраза инъекции
  S-->>G: blocked, escalation_reason=security_block
  G->>Esc: мимо router, planner, executor и critic
else текст пропущен
  G->>R: ROUTER_MODEL
  alt JSON не разобран
    R-->>G: parse_error
    G->>Esc: мимо planner
  else категория есть
    G->>P: DRAFT_MODEL, kb_query
    G->>E: search_kb и create_draft
    G->>C: check_policy и CRITIC_MODEL
    alt action=escalate
      Note over C: Сначала policy_violation, затем needs_human, затем confidence ниже 0.55
      G->>Esc: инструмент escalate с этой причиной
    else action=draft
      C-->>G: END, узел escalate не вызывается
    end
  end
end
Esc-->>G: action=escalate
Note over G: После узла escalate граф тоже заканчивается
```

При `security_block` черновик пустой. При `low_confidence`, `needs_human` и `policy_violation` черновик уже собран и остаётся в состоянии для оператора.
