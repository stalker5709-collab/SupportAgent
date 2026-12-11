> Документ перенесён из предыдущей реализации агента. Он не описывает текущий `src/triage_agent` как тот же код. Что относится к этому репозиторию, а что является архивом измерений, записано в [integration.md](integration.md).

# Observability

Описание снято с `src/triage_agent/observability`, `docker-compose.yml`, `infra/prometheus`, `infra/alertmanager` и `infra/grafana`. Prometheus, Alertmanager и Grafana запущены и проверены по HTTP. Цель `triage-agent` в статусе DOWN: агент не запускался, поэтому рядов на панелях нет. Профиль Langfuse не запускался. Скриншотов нет: пустые панели не показывают работу агента.

## Архитектура

Агент — процесс на хосте. Метрики живут в памяти этого процесса и отдаются на `GET /metrics`, если `TRIAGE_METRICS_PORT` больше нуля. По умолчанию порт 8000.

Prometheus в Compose забирает `host.docker.internal:8000` каждые 5 секунд и считает правила каждые 15 секунд. Grafana ходит к Prometheus по адресу внутри сети Compose `http://prometheus:9090`. С хоста Prometheus открыт как `:9095`, Grafana как `:3002`, Alertmanager как `:9093`.

Langfuse — отдельный профиль `langfuse`. Профиль в Compose описан и не запускался: SDK не установлен, ключей проекта нет, реальные трассировки и совместимость версии SDK с вызываемым API не проверялись. Пока оба ключа пустые, спаны не создаются.

```text
процесс агента
  счётчики в памяти → :8000/metrics
  warning в stderr, если сбой памяти или Langfuse
  span только при ключах Langfuse

Prometheus → Grafana
Prometheus → Alertmanager → receiver local-null
```

## Metrics

Шесть метрик. Имена совпадают с контрактом. В установленном `prometheus_client` счётчик с суффиксом `_total` в имени отдаётся наружу один раз, без `triage_requests_total_total`. Это чтение исходника библиотеки, не ответ живого `/metrics`.

| Имя | Тип | Labels | Где растёт | Что измеряет | Где видно |
|---|---|---|---|---|---|
| `triage_requests_total` | Counter | `category`, `action` | `record_outcome` в конце `graph.invoke` | Завершённые обращения | Grafana «Requests», «Requests by category», «Requests by action», «Drafts» |
| `triage_request_duration_seconds` | Histogram | `node` | `observe_node` в `run_node` | Секунды на узел: security, router, planner, executor, critic, escalate | Grafana «Node latency p95» по `_bucket` |
| `triage_llm_tokens_total` | Counter | `model`, `kind` (`input` или `output`) | `record_tokens` в `chat_json`, один раз на вызов | Токены. В mock модель подписана `mock`, число — длина текста // 4 | Grafana «Tokens in», «Tokens out», «Token rate by model» |
| `triage_llm_cost_usd_total` | Counter | `model` | тот же `record_tokens` | Цена вызова. При нулевой цене ряд всё равно создаётся через `inc(0)` | Grafana «Cost USD» |
| `triage_escalation_total` | Counter | `reason` | `record_outcome`, только если `action=escalate` | Эскалации. Пустая причина пишется как `other` | Grafana «Escalation share», «Escalations by reason»; алерт `HighEscalationRate` |
| `triage_critic_reject_total` | Counter | нет | `record_outcome`, только если причина ровно `policy_violation` | Отказ по политике, не любая эскалация | Grafana «Critic rejects»; алерт `CriticRejects` |

Категория и действие есть. Latency узла есть. Токены и стоимость есть. Эскалации и отказ Critic есть.

Отдельного счётчика ошибок нет. Сбой JSON у Router становится `parse_error` и эскалацией, сбой Planner оставляет запасной запрос, сбой Critic помечает черновик. В лог это не пишется.

Использования инструментов в Prometheus нет. Список вызовов остаётся в поле ответа `tool_calls`: имя, аргументы, `ok`. В метрику он не переводится.

Инфраструктуры в конфиге нет. Нет node exporter, cAdvisor и GPU exporter, поэтому CPU, RAM и GPU не снимаются. Нет scrape Ollama и нет blackbox-проверок Prometheus, Grafana и Alertmanager. Доступность Ollama смотрит только CLI `--check-ollama`, и этот вызов метрику не обновляет. Healthcheck в Compose есть у Postgres, ClickHouse и Redis профиля Langfuse. Это проверка Docker, не ряд Prometheus и не алерт.

## Logs

Централизованного хранилища логов нет. Loki и файла журнала в проекте нет. Приложение не вызывает `logging.basicConfig`.

Единственные записи через `logging` — `logger.warning`, и каждое такое сообщение пишется один раз за процесс:

- Langfuse: нет SDK, клиент не стартовал, span не открылся или не закрылся, `flush` не прошёл. Текст фиксированный, без ключей и без исключения;
- память: SQLite не прочитан или не записан. Без текста тикета.

`ticket_id` в этих строках нет. Связать warning с обращением по журналу нельзя. В span metadata `ticket_id` есть, но только если трейс вообще ушёл.

Ошибки LLM и инструментов в журнал не пишутся. CLI печатает готовый JSON в stdout и короткие ошибки Ollama в stderr. Evals печатают сводку в stdout и `ticket_id` с причиной провала в stderr. Это вывод процесса, не система логов.

Секреты в warning не подставляются. Тело тикета в warning не пишется. stdout CLI содержит черновик и `ticket_id`.

## Traces

Трейс — это Langfuse, не строка лога.

`graph.invoke` открывает span `triage` с metadata `ticket_id`. Каждый узел через `run_node` открывает span со своим именем и тем же `ticket_id`. Других атрибутов код не передаёт: нет категории, черновика, аргументов инструментов и имени модели.

Включение по коду: оба ключа `LANGFUSE_PUBLIC_KEY` и `LANGFUSE_SECRET_KEY` непустые, пакет `langfuse` установлен, клиент создался. Иначе span ничего не делает, а узел выполняется как обычно. Исключение узла наружу пробрасывается. После ответа вызывается `flush`.

Сейчас этого нет. Профиль Compose описан и не запускался. SDK не установлен. Ключей проекта нет. Реальные трассировки не проверялись. Вызов `start_as_current_observation` относится к API, который ограничение `langfuse>=2.0` не закрепляет; совместимость версии не проверена.

Хранение, когда профиль поднят и ключи заданы: UI Langfuse на `:3000`, данные в томах Postgres, ClickHouse, логов ClickHouse, Redis и MinIO этого профиля. Без ключей записей нет. Что клиент реально дописывает дочерние span к `triage`, кодом не проверено: живой Langfuse не запускался.

Если Langfuse недоступен после старта клиента, сбой открытия, закрытия или flush даёт одно warning. Ответ по тикету из-за этого не меняется.

## Agent trajectories

Траектория — порядок узлов и инструментов в одном прогоне, не distributed trace.

Граф всегда входит в `security`. Дальше:

- инъекция → `escalate` с `security_block`, без модели и без черновика;
- ошибка разбора Router → `escalate` с `parse_error`;
- иначе `planner` → `executor` → `critic`;
- Critic при `policy_violation`, `needs_human` или уверенности ниже `CONFIDENCE_THRESHOLD` ставит `action=escalate`, и узел `escalate` вызывает инструмент `escalate`;
- иначе ребро ведёт в конец графа, инструмент `escalate` не вызывается.

Инструменты по пути черновика: `search_kb`, `create_draft`, `check_policy`. Промежуточные решения остаются в `TicketState`: категория, план, `kb_query`, цитаты, `policy_check`. В публичный словарь из этого попадают категория, действие, причина, черновик, цитаты, `policy_check`, `tool_calls`, `latency_ms` и `token_usage`. План и `memory_hits` наружу не копируются.

Пока Langfuse выключен, траектория видна в JSON ответа и в `latency_ms` по узлам. Это не трейс.

## Alerting

Два правила в `infra/prometheus/alerts.yml`. Prometheus шлёт их на `alertmanager:9093`.

| Alert | Условие | Сколько держится |
|---|---|---|
| `HighEscalationRate` | доля `rate` эскалаций к `rate` обращений за 10 минут больше 0.5 | 5 минут |
| `CriticRejects` | прирост `triage_critic_reject_total` за 15 минут не меньше 3 | 1 минута |

Оба с меткой `severity: warning`.

Receiver один: `local-null`. У него нет email, Slack, webhook и любого другого канала. Alertmanager запущен и проверен: HTTP готов, оба правила загружены и неактивны, пока агент не отдаёт метрики. Уведомления по этой конфигурации не уходят. Тестовый алерт не отправлялся, поэтому приём конкретного события внутри процесса не проверялся.

Алертов на ошибку LLM, latency, недоступность Ollama и ошибку инструмента нет.

`CriticRejects` на текущем экспериментальном датасете из 200 тикетов не из чего расти: золотого `policy_violation` нет, а счётчик увеличивается только на этой причине. `evals/results/ollama-config1-qwen-author.json` — Qwen author + Llama critic, 200 тикетов. `evals/results/ollama-config2-llama-author.json` — Llama author + Qwen critic, 200 тикетов. `evals/results/ollama-config3-mistral-author.json` — Mistral author + Llama critic, 200 тикетов. `evals/results/latest.json` — восстановленная копия результата конфигурации 2, не последний по времени прогон и не результат Mistral. `evals/results/mock-200.json` — отдельный mock-прогон на 200 тикетах. `evals/results/latest.before-final.json` — резервная копия старого mock-результата на 20 тикетах.

## Dashboards

Оба файла лежат в `infra/grafana/dashboards` и подхватываются провижинингом в папку Triage. Источник данных — Prometheus с uid `prometheus`. Запросы ссылаются на имена, которые есть в коде.

**Triage LLM usage** (`uid: triage-llm`): сумма входных токенов, сумма выходных, сумма стоимости, число обращений, скорость токенов по `model` и `kind`, p95 latency узла.

**Triage agent behavior** (`uid: triage-agent`): доля эскалаций, число отказов Critic, число черновиков, обращения по категории, эскалации по причине, скорость обращений по действию.

В живой Grafana оба дашборда открываются в папке Triage, в каждом по 6 панелей. Запросы к Prometheus выполняются и возвращают пустой ряд, пока цель агента DOWN.

Панелей CPU, RAM, GPU и статуса Ollama нет. Добавлять их без источника данных нельзя: они были бы пустыми.

Панели «Requests by category» и «Escalations by reason» показывают накопительный счётчик, не скорость. Для общего числа обращений это ожидаемо. p95 latency появится на графике только после нескольких scrape: `rate` по гистограмме на одном тикете почти ничего не рисует.

## Связь с Evals

`evals/run_evals.py` вызывает тот же `graph.invoke`, значит те же функции обновляют счётчики и, при ключах, те же span.

Связка с Prometheus есть только если порт метрик не ноль. Скрипт сам ставит `0`, когда порт не задан ни в оболочке, ни в `.env`. Тогда `/metrics` не слушается, и Grafana за этот прогон пустая. Чтобы ряд появился, перед запуском нужен `TRIAGE_METRICS_PORT=8000` и живой Prometheus.

JSON `evals/results/latest.json` — снимок точностей и средних latency/tokens. Он в Prometheus не импортируется. Точность routing в Grafana не нарисована: для неё нет счётчика «попадание в эталон».

Langfuse, если включён на время evals, хранит span прогона, а не файл результата.

Подробности формул — в `docs/evals.md`.

## Хранение данных

| Данные | Где |
|---|---|
| Счётчики живого процесса | память процесса, пока он слушает `/metrics`. После выхода процесса ряд на `:8000` пропадает |
| История Prometheus | файлы внутри контейнера. Тома под данные Prometheus в Compose нет, пересоздание контейнера историю стирает |
| Дашборды | JSON в репозитории, Grafana только показывает |
| Алерты | правила в репозитории. Состояние Alertmanager без своего тома не сохраняется |
| Трейсы | тома `langfuse_postgres_data`, `langfuse_clickhouse_data`, `langfuse_clickhouse_logs`, `langfuse_redis_data`, `langfuse_minio_data`, и только при запущенном профиле и ключах |
| Логи | stderr текущего процесса, никуда не складываются |
| Отчёт evals | `evals/results/latest.json` на хосте сейчас совпадает с восстановленной конфигурацией 2. Следующий прогон снова перезапишет этот файл. Три прогона Ollama и mock лежат отдельными файлами |

## Ограничения

Prometheus, Alertmanager и Grafana запущены и проверены. Рядов с агента нет: цель `triage-agent` DOWN. Langfuse не запускался. По конфигурации уже видно следующее.

- Уведомления не уходят: receiver `local-null` пустой.
- CPU, RAM, GPU и доступность Ollama не измеряются.
- Ошибки LLM и инструментов не имеют своего счётчика и не пишутся в журнал с `ticket_id`.
- Вызовы инструментов видны в JSON ответа, не в Grafana.
- Обычный evals с портом 0 не кормит Prometheus.
- История Prometheus не переживёт новый контейнер без тома.
- Скриншоты заполненных дашбордов, token usage, latency, CPU/GPU, логов и трейсов появятся только после реального запуска. В этот документ они не вставлены.

Минимальные исправления, которые имеет смысл сделать отдельно и которые здесь не делались:

1. Назначить Alertmanager получателя, если уведомление вообще нужно. Пустой receiver честно ничего не шлёт.
2. Повесить том на данные Prometheus, если история должна сохраняться.
3. Не добавлять панели CPU и GPU, пока нет exporter. Иначе график будет пустым по построению.
4. Сервисы Prometheus, Alertmanager и Grafana уже подняты. Чтобы панели показали данные, нужен агент с портом 8000 и несколько тикетов. Логи смотреть в stderr процесса. Трейсы смотреть в Langfuse только после запуска профиля, установки SDK и ключей проекта. Пока агент не запущен, а профиль Langfuse не проверен, ряды и трассировки считать подтверждёнными нельзя.
