---
id: kb-tech-webhooks
title: Webhook Stripe
category: tech
keywords: webhook, вебхук, timeout, signature, stripe-signature, https, endpoint
organization: Stripe
source_title: Receive Stripe events in your webhook endpoint
source_url: https://docs.stripe.com/webhooks
retrieved: 2026-12-11
---

Источник: Stripe, «Receive Stripe events in your webhook endpoint», https://docs.stripe.com/webhooks, просмотрено 2026-12-11.

Webhook endpoint должен быть публичным HTTPS URL. Stripe шлёт событие JSON на этот адрес. Зарегистрировать адрес можно во вкладке Webhooks в Workbench. Одновременно можно иметь до 16 event destinations. Секрет подписи начинается с `whsec_`.

Подпись приходит в заголовке `Stripe-Signature`. Проверять её нужно по сырому телу запроса. Если каркас приложения изменит тело, проверка не сойдётся. Официальные библиотеки сверяют тело, заголовок и секрет endpoint.

Обработчик должен быстро вернуть успешный код 2xx, до тяжёлой работы, иначе возможна задержка и timeout. В live mode Stripe повторяет доставку до трёх дней с экспоненциальным backoff. Ручная повторная отправка не отменяет автоматические повторы. В sandbox неуспешные доставки повторяются три раза за несколько часов.

Для локальной проверки без публичного URL документация предлагает Stripe CLI, например `stripe listen`, и туннель вроде ngrok. Это не обещание, что чужой endpoint уже доступен из интернета.
