# Что лежит в этой папке

Файлы ниже скопированы как уже посчитанные результаты. Скрипт `evals/run_evals.py` их не перезаписывает.

- `ollama-config1-qwen-author.json` — предыдущий агент, Qwen author + Llama critic, 200 тикетов, реальный Ollama.
- `ollama-config2-llama-author.json` — предыдущий агент, Llama author + Qwen critic, 200 тикетов, реальный Ollama.
- `ollama-config3-mistral-author.json` — предыдущий агент, Mistral author + Llama critic, 200 тикетов, реальный Ollama.
- `latest.json` — восстановленная копия конфигурации 2, не прогон текущего ядра и не результат Mistral.
- `mock-200.json` — mock предыдущего агента (`graph:mock`), не замер LLM.
- `latest.before-final.json` — старый mock на 20 тикетах.

`core-latest.json` появляется только после нового запуска и к этой таблице не относится. В этой интеграции он не создавался.
