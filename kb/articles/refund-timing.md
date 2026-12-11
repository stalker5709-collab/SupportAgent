---
id: kb-refund-timing
title: Срок и сбой возврата Stripe
category: refund
keywords: возврат, срок, 5-10, arn, failed, pending, отмена возврата, reversal
organization: Stripe
source_title: Refund and cancel payments
source_url: https://docs.stripe.com/refunds
retrieved: 2026-12-11
---

Источник тот же: Stripe, «Refund and cancel payments», https://docs.stripe.com/refunds, просмотрено 2026-12-11. Это сроки движения уже созданного возврата, а не обещание, что заявка будет одобрена.

Stripe отправляет запрос в банк или эмитенту карты. Клиент видит зачисление примерно через 5–10 рабочих дней, срок зависит от банка. Возврат вскоре после списания может пройти как reversal: исходная операция пропадает из выписки, отдельного зачисления нет.

Карточный возврат в Dashboard можно отменить в течение 30 минут после создания и нельзя после этого окна. Если банк не может провести возврат, деньги возвращаются на баланс Stripe. Это может занять до 30 дней с даты проведения. Статус Refund становится `failed`. Среди причин на странице указаны `declined`, `expired_or_canceled_card`, `insufficient_funds`, `lost_or_stolen_card`, `merchant_request`, `unknown` и спор по ещё не завершённому возврату. Для следа карточного возврата Stripe показывает ARN, STAN или RRN, если партнёр их отдаёт. ARN может появиться в срок до 7 рабочих дней и не бывает у reversal.

Для части способов оплаты без собственного возврата статус становится `requires_action`: Stripe пишет клиенту и просит банковские реквизиты.
