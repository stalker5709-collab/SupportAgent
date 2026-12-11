# 06. Проверка и два семейства моделей

Уровень C4: **Component**. Слой проверки отдельно от генерации. Router, Planner и Executor по умолчанию ходят в семейство Qwen. Critic ходит в семейство Llama. Оба адреса — один `OLLAMA_BASE_URL`. Имена берутся из `config.py`: `ROUTER_MODEL`, `DRAFT_MODEL`, `CRITIC_MODEL`.

```mermaid
C4Component
title 06 Components — проверка и модели

Container_Boundary(gen, "Генерация, семейство Qwen по умолчанию") {
  Component(router, "router", "ROUTER_MODEL", "qwen2.5:7b, категория")
  Component(planner, "planner", "DRAFT_MODEL", "qwen2.5:7b, kb_query")
  Component(executor, "executor", "DRAFT_MODEL", "qwen2.5:7b переписывает черновик только в режиме ollama")
}

Container_Boundary(tools, "Инструменты, без оболочки и сети") {
  Component(kb, "search_kb", "Python", "Читает markdown базы")
  Component(draft, "create_draft", "шаблон", "Собирает строку")
  Component(policy, "check_policy", "правила", "Сверяет черновик с JSON")
  Component(esc, "escalate", "словарь", "Возвращает reason, очередь не вызывает")
}

Container_Boundary(verify, "Проверка") {
  Component(security, "security", "регулярные выражения", "До любой модели")
  Component(critic, "critic", "CRITIC_MODEL", "llama3.1:8b, другое семейство")
  Component(hand, "escalate", "узел графа", "Вызывает инструмент escalate")
  ComponentDb(rules, "policies.json", "JSON", "Источник актуальных запретов")
}

Component_Ext(ollama, "Ollama", "HTTP /v1", "Один endpoint, разные имена моделей")

Rel(router, ollama, "ROUTER_MODEL")
Rel(planner, ollama, "DRAFT_MODEL")
Rel(executor, ollama, "DRAFT_MODEL")
Rel(critic, ollama, "CRITIC_MODEL")
Rel(executor, kb, "вызывает")
Rel(executor, draft, "вызывает")
Rel(critic, policy, "вызывает")
Rel(policy, rules, "читает")
Rel(security, router, "пускает дальше, если не blocked")
Rel(hand, esc, "вызывает")
```

Правила `check_policy` и ответ `CRITIC_MODEL` оба должны пройти, иначе Critic ставит `action=escalate`. В режиме `mock` HTTP к Ollama нет: узлы вызывают тот же `chat_json`, но ответ собирается локально. Judge evals при `--judge ollama` использует тот же `CRITIC_MODEL` и в этот граф не входит, поэтому на схеме его нет.
