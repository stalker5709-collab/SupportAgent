> Документ перенесён из предыдущей реализации агента. Он не описывает текущий `src/triage_agent` как тот же код. Что относится к этому репозиторию, а что является архивом измерений, записано в [integration.md](integration.md).

# Отчёт: минимально защищаемый сценарий

Сделан агент разбора тикетов поддержки. Он классифицирует обращение, ищет статью в файловой базе, собирает черновик и проверяет его политикой. Низкая уверенность, просьба человека, инъекция в текст тикета и нарушение политики заканчиваются эскалацией, а не отправкой клиенту.

## Что работает

- LangGraph из шести узлов: `security`, `router`, `planner`, `executor`, `critic`, `escalate`.
- Инструменты `search_kb`, `create_draft`, `check_policy`, `escalate`.
- Два режима LLM. `mock` детерминированный и гоняется без GPU. `ollama` ходит в OpenAI-совместимый API. По коду Router берёт `ROUTER_MODEL`, Planner и Executor — `DRAFT_MODEL` (по умолчанию Qwen), Critic — `CRITIC_MODEL` (по умолчанию Llama). На 200 тикетах сняты три связки автора и критика. Mistral была только автором при критике Llama. Роли и числа — в [models.md](models.md) и [evals.md](evals.md).
- Контракт `graph.invoke`, имена Prometheus и endpoint моделей зафиксированы в `docs/interfaces.md`.
- 200 синтетических тикетов в `evals/dataset/tickets.jsonl` и `evals/run_evals.py`: routing, принятие черновика, policy compliance, escalation rate, tool-call accuracy, latency, tokens. Пятьдесят черновиков отмечены для ручной оценки, поле `human_accept` у них пустое, человек их ещё не оценивал. Статьи Stripe отделены от демонстрационной политики Northwind. Методика, mock-baseline и три прогона Ollama — в [evals.md](evals.md).
- Docker Compose: Prometheus `:9095` запущен и проверен, Alertmanager `:9093` запущен и проверен, Grafana `:3002` запущена и проверена. Оба дашборда доступны, в каждом по 6 панелей. Цель Prometheus `triage-agent` сейчас DOWN, потому что агент не запускался. Langfuse вынесен в профиль `langfuse` и не запускался. Профиль Compose описан (Postgres, ClickHouse, Redis, MinIO, web, worker): полный стек не нужен, чтобы прогнать агента, и на одной машине с двумя 7–8B моделями он спорит за память. SDK не установлен, ключей проекта нет, реальные трассировки не проверялись, совместимость версии SDK с вызываемым API не проверена. Состав метрик, пустой receiver алертов и отсутствие CPU/GPU — в [observability.md](observability.md).
- Семь диаграмм C4 и четыре последовательности в `diagrams/`. Контекст, контейнеры, узлы графа, память со SQLite, фактическое развёртывание, проверка двумя семействами моделей и отдельно планируемый контейнер агента, которого в Compose нет. Redis профиля Langfuse на схемах памяти не показан как память агента.

## Три связки Ollama

На одном датасете из 200 тикетов сравнены три связки автора и критика, не три модели по отдельности. Подробные таблицы, причины эскалации и ограничения — в [evals.md](evals.md), раздел «Реальное сравнение трёх связок».

- Qwen `qwen2.5:7b-instruct-q4_K_M` на Router и Draft, Llama `llama3.1:8b-instruct-q4_K_M` на Critic. Файл `evals/results/ollama-config1-qwen-author.json`: `action_accuracy` 0.34, `routing_accuracy` 0.845, `escalation_rate` 0.87, 167 failures, 26 черновиков.
- Llama на Router и Draft, Qwen на Critic. Файл `evals/results/ollama-config2-llama-author.json`: `action_accuracy` 0.995, `routing_accuracy` 0.855, `escalation_rate` 0.215, 38 failures, 157 черновиков.
- Mistral `mistral:7b-instruct-q4_K_M` на Router и Draft, Llama на Critic. Файл `evals/results/ollama-config3-mistral-author.json`: `action_accuracy` 0.27, `routing_accuracy` 0.74, `escalation_rate` 0.93, 178 failures, 14 черновиков и 186 эскалаций. Из причин 169 — `policy_violation`. Стенное время 2170 с.

На этом наборе лучший результат у связки Llama автор + Qwen критик. У неё остаются ошибки категории и причины эскалации. Связка Qwen автор эскалирует 174 из 200 тикетов при эталоне 42. Связка Mistral автор слабее: действие 0.27 и 186 эскалаций из 200. Это результат этих весов, этого датасета и этих пар, не общий рейтинг семейств. `draft_acceptance_rate` во всех трёх файлах `null`: 50 ручных меток пустые, человек черновики не оценивал. Judge — `rules`, 0 расхождений с повторной проверкой правил; отдельная модель-судья не запускалась. `evals/results/mock-200.json` — mock-baseline ключевых слов, runner `graph:mock`, не замер LLM.

## Что проверено здесь

Старый mock на 20 тикетах Northwind лежит в `evals/results/latest.before-final.json`: точности 1.0 были совпадением шаблонов, не замером Qwen. К текущим 200 тикетам он не относится. Mock этих 200 строк — `evals/results/mock-200.json`. Три прогона Ollama выше выполнены на установленных instruct-весах Q4_K_M. `evals/results/latest.json` восстановлен и снова относится к конфигурации 2, не к Mistral. Дашборды Grafana проверены в запущенной Grafana: два дашборда, по 6 панелей, запросы совпадают с именами метрик и пока без рядов, потому что цель агента DOWN. Langfuse не запускался.

## Чего нет, и это следующий шаг

- Векторная и специализированная память (Qdrant, Mem0, Zep, Letta) не подключались. Долгосрочные обращения лежат в локальном SQLite, см. [memory.md](memory.md). Поиск по продукту идёт по восьми статьям Stripe в `kb/articles`. Redis в профиле Langfuse к памяти агента не относится.
- Песочница не внедрена. Сравнение Docker, gVisor, Kata, Firecracker и кратко E2B с OpenSandbox, а также выбранный, но не добавленный контейнер агента — в [sandbox.md](sandbox.md). Текущий Compose наблюдает метрики и агента не изолирует.
- Ручная оценка 50 черновиков ещё не сделана: T001–T016, T061–T074, T111–T124, T166–T171. `human_accept` там `null`. Исторический mock на 20 тикетах — `evals/results/latest.before-final.json`. Текущий `latest.json` восстановлен как конфигурация 2. Прогон Mistral — `evals/results/ollama-config3-mistral-author.json`. `latest.json` отдельным архивом не служит.
- Отдельный прогон judge на Llama. Флаг `--judge ollama` есть, для него нужен поднятый critic-модель.
- Запись демо через asciinema. Вместо неё — `python scripts/demo.py`.

Порог эскалации — `CONFIDENCE_THRESHOLD` (0.55). Security не отдаёт инъекцию в модель: такой тикет не получает черновика.
