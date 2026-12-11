---
id: kb-billing-subscriptions
title: Подписки Stripe Billing
category: billing
keywords: подписка, тариф, subscription, past_due, unpaid, canceled, trialing, invoice
organization: Stripe
source_title: How subscriptions work
source_url: https://docs.stripe.com/billing/subscriptions/overview
retrieved: 2026-12-11
---

Источник: Stripe, «How subscriptions work», https://docs.stripe.com/billing/subscriptions/overview, просмотрено 2026-12-11. Это описание статусов подписки, не демонстрационное окно возврата из policies.json.

Подписка — повторяющиеся платежи. При создании Stripe сам выставляет invoice, пытается списать оплату и ведёт статус. Если первая оплата нужна сразу, начальный статус `incomplete`, после оплаты первого счёта — `active`. Пробный период даёт `trialing`. Для `charge_automatically` клиенту даётся 23 часа на оплату первого счёта. Если за 23 часа оплаты нет, подписка становится `incomplete_expired`, а счёт — `void`.

Неуспешное продление при `charge_automatically` переводит подписку в `past_due`. Stripe продолжает выставлять счета и повторяет попытки по настройкам retry. После конца попыток настройки Dashboard решают, останется ли статус `past_due` или сменится на `unpaid` либо `canceled`. У `unpaid` Stripe больше не пытается списать оплату.

Тариф можно сменить без отмены и создания подписки заново: в документе названы повышение и понижение цены и пауза списания. Страница не описывает пересчёт уже оказанного периода. Отмена по умолчанию запрещает новые счета и останавливает автоматическое списание непогашенных счетов этой подписки. Чтобы оформить подписку снова, нужны новые платёжные данные и новая подписка.
