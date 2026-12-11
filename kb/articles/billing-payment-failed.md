---
id: kb-billing-payment-failed
title: Отказ оплаты подписки Stripe
category: billing
keywords: карта, отклонена, decline, card_error, оплата не прошла, payment method, 402
organization: Stripe
source_title: How subscriptions work; Errors
source_url: https://docs.stripe.com/billing/subscriptions/overview
source_url_2: https://docs.stripe.com/api/errors
retrieved: 2026-12-11
---

Источники, оба просмотрены 2026-12-11: Stripe, «How subscriptions work», https://docs.stripe.com/billing/subscriptions/overview; Stripe API Reference, «Errors», https://docs.stripe.com/api/errors. Страница https://docs.stripe.com/declines открывается как оглавление и не содержит таблицы кодов. Конкретных кодов отказа карты из неё сюда не переносились.

Если первый платёж подписки не проходит из-за ошибки карты, PaymentIntent получает `requires_payment_method`, подписка остаётся `incomplete`, счёт — `open`. Документация предлагает слушать `invoice.payment_failed`, проверить подпись webhook, запросить у клиента новый способ оплаты и подтвердить им PaymentIntent открытого счёта, затем обновить способ оплаты по умолчанию. Пока подписка `incomplete`, Smart Retries первый платёж не повторяют.

В справочнике ошибок `card_error` назван самым частым типом: карта не может быть списана. Код HTTP 402 означает, что параметры запроса были допустимы, но сам запрос не выполнился. Код 429 — слишком много запросов, рекомендован экспоненциальный backoff. Это не обещание, что повтор через час пройдёт.
