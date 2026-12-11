# Последовательность 04. Проверка черновика

Critic получает черновик от Executor. Источник запретов — `data/policies.json`. Вторая проверка — `CRITIC_MODEL`, по умолчанию `llama3.1:8b`. Это другое семейство, чем `DRAFT_MODEL` у Planner и Executor.

```mermaid
sequenceDiagram
participant E as executor
participant G as graph
participant C as critic
participant Pol as check_policy
participant Rules as policies.json
participant Llama as Ollama CRITIC_MODEL
participant Esc as escalate

E->>G: citations и draft_response
G->>C: category и черновик
C->>Pol: category, draft
Pol->>Rules: прочитать JSON
Rules-->>Pol: forbidden_phrases и required_signals
Pol-->>C: compliant и violations
C->>Llama: черновик и список запретов, по умолчанию llama3.1:8b
Llama-->>C: compliant и violations
alt правила и модель оба прошли, человек не запрошен, confidence не ниже 0.55
  C-->>G: action=draft
  Note over G: ребро в END, узел escalate не вызывается
else хотя бы одна проверка не прошла или сработали needs_human либо низкая уверенность
  C-->>G: action=escalate
  G->>Esc: инструмент escalate
  Note over Esc: policy_violation раньше needs_human, needs_human раньше low_confidence
end
```

В режиме `mock` блок Ollama не делает HTTP: локальный ответ критика смотрит те же запрещённые фразы. Годным черновик считается только когда прошли и правила, и ответ модели.
