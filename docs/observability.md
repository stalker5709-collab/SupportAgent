# Observability

Стек проверен на живом прогоне трёх синтетических тикетов через текущий граф. Числа ниже сняты с Prometheus, Loki и Tempo после этого прогона, а не подставлены в панели.

## Архитектура

Агент остаётся процессом Python на хосте. Обычный `python -m triage_agent.run` обрабатывает один тикет и завершается: так устроен исходный CLI, и `tests/test_smoke.py` ждёт код возврата. Постоянный сервер метрик на порту **8001** — тот же модуль с флагом `--hold`. Второй процесс на этот порт не запускается. Docker поднимает только наблюдение.

| Компонент | Где | Порт на хосте |
| --- | --- | --- |
| Grafana | контейнер `supportagent-grafana-1` | 3002 |
| Prometheus | контейнер `supportagent-prometheus-1` | 9095 |
| Alertmanager | контейнер `supportagent-alertmanager-1` | 9093 |
| Loki | контейнер `supportagent-loki-1` | 3100 |
| Promtail | контейнер `supportagent-promtail-1` | только внутри сети |
| Tempo | контейнер `supportagent-tempo-1`, приём OTLP | 3200, 4317, 4318 |
| Метрики агента | процесс Python | 8001 |
| CPU и GPU Windows | `observability/host_exporter.py` | 9101 |

Prometheus скрейпит `host.docker.internal:8001` и `:9101`. Promtail читает `logs/agent.jsonl`. Агент шлёт трассы на `http://127.0.0.1:4318/v1/traces`.

Контейнера агента нет. Профиль Langfuse в обычный `docker compose up -d` не входит и этим процессом не вызывается.

## Откуда берутся значения

Токены — поля `prompt_tokens` и `completion_tokens` объекта `usage` в ответе Ollama через OpenAI-совместимый клиент. Если объекта `usage` нет, растёт `triage_llm_usage_missing_total`, а длина текста в токены не переводится. На прогоне трёх тикетов API вернул 3656 входных и 711 выходных токенов, ряд missing не появился.

Задержка LLM — время `chat.completions.create`, гистограмма `triage_llm_duration_seconds`. Задержка узла — обёртка вокруг существующей функции узла, `triage_request_duration_seconds`. Задержка запроса — время всего `graph.invoke`, `triage_request_latency_seconds`. Единицы на панелях — секунды.

CPU — счётчик Windows `\Processor(*)\% Processor Time`, ряд `windows_cpu_usage_percent`. RAM — `psutil.virtual_memory()` на том же host exporter: `windows_memory_total_bytes`, `windows_memory_used_bytes`, `windows_memory_available_bytes`.

GPU — счётчики Windows `\GPU Engine(*)\Utilization Percentage` и `\GPU Adapter Memory(*)\Dedicated Usage`. Экспортёр увидел адаптер `AMD Radeon RX 6700 XT`. Загрузка считается по LUID: у адаптера `0x00000000_0x0000b3af` compute-движок доходил примерно до 96%, dedicated memory в момент запроса к Prometheus была около 9.3 ГБ. Второй LUID почти пустой. Docker к этой видеокарте не подключается, поэтому exporter работает на хосте, а не в контейнере.

Температура и мощность GPU этими счётчиками не отдаются. Отдельных панелей для них нет.

Логи — JSON-строки с полями `ts`, `level`, `request_id`, `trace_id`, `node`, `event`, `category`, `action`. Текст тикета, черновик и ключи в файл не пишутся. Уровни — стандартные уровни logging: INFO и ERROR. WARNING в этом прогоне не было. Панель Errors only пустая, потому что событий ERROR не было.

Трассы — спаны OpenTelemetry: `request`, `node.security`, `node.router`, `node.planner`, `node.executor`, `node.critic`, `node.escalate`, `llm`, `tool.kb_search`, `tool.policy_check`. Для `obs-refund` Tempo показал trace `7005c182bc365fd5dce345ccfea0f440`, 12 спанов, 20.83 с. Это не текстовый список узлов.

## Дашборды

Папка Grafana `Triage`:

- LLM Observability — токены, запросы, latency LLM.
- Infrastructure — CPU по ядрам, GPU utilization и память.
- Agent Behavior — `auto_reply` / `escalate`, категории, latency узлов.
- Logs and Traces — поток логов, фильтр уровня и `request_id`, ссылка из `trace_id` в Tempo.

Панели Errors и API usage missing показывают No data, если счётчик ни разу не увеличился. На этом прогоне ошибок не было и `usage` приходил в ответе.

Процентили latency — оценка гистограммы по трём запросам. Стены этих запросов: `obs-billing` 45.5 с, `obs-refund` 20.8 с, `obs-injection` 5.4 с. p99 на панели может лежать на границе бакета и не равен среднему времени.

## Запуск

```powershell
docker compose up -d
python observability/host_exporter.py
$env:PYTHONPATH = "src"
$env:OLLAMA_URL = "http://127.0.0.1:11434/v1"
$env:NO_PROXY = "localhost,127.0.0.1"
$env:OTEL_EXPORTER_OTLP_ENDPOINT = "http://127.0.0.1:4318"
python -m triage_agent.run --hold --requests scripts/stability_tickets.jsonl
```

Остановка тех же процессов: `python observability/host_exporter.py --stop` и `python -m triage_agent.run --stop`. Повторный запуск отказывается стартовать, если pid-файл ещё живой. `scripts/observe_requests.py` только вызывает эту команду и сам порт 8001 не занимает.

Prometheus хранит TSDB в томе `prometheus_data`, Loki — в `loki_data`, Tempo — в `tempo_data`. Пересоздание контейнера эти каталоги не стирает.

Проверка:

- http://localhost:9095/targets — `triage-agent` и `windows-host` в состоянии UP.
- http://localhost:3002 — дашборды папки Triage, интервал Last 30 minutes.
- http://localhost:3100 — запрос `{job="triage-agent"}`.
- http://localhost:3200/api/search — сервис `triage-agent`.
- http://localhost:9093 — Alertmanager.

Скриншоты этого прогона: `docs/observability/screenshots/`.

## Алерты

В Prometheus загружены правила `HighEscalationRate`, `CriticRejects`, `HighLatency`, `HighErrorRate`, `AgentDown`, `TargetDown`, `HighCPU`. На момент снимка ни одна группа не была активна: обе цели UP, пороги latency и CPU не держались нужное время. Получатель Alertmanager — `local-null`. Почты, Slack и webhook нет, внешняя доставка не проверялась.

## Ограничения

- Тома `prometheus_data`, `loki_data` и `tempo_data` сохраняют историю после пересоздания. Первое подключение тома начинает запись заново: ряды, которые жили только в файловой системе контейнера, в том не переносятся.
- Температура и потребление GPU не измеряются.
- RAM хоста — панель Host RAM на дашборде Infrastructure.
- Нулевое число ошибок не рисуется нулём, пока счётчик не увеличится хотя бы один раз.
- Langfuse не используется.
- Исторические JSON в `evals/results/` этим прогоном не менялись и к этим панелям не относятся.
