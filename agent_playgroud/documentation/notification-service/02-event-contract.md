# Notification Service — Kafka event contract

> Навчальна документація для синтетичного DevOps-стенда. Опис контрактів, архітектури, конфігурації та порогів є запропонованим; статистика й наведені спостереження про staging-інциденти звірені з попередньо згенерованими логами. Не є документацією реального deployment.

## Запропонована схема
Topic: `orders.events.v1`; consumer group: `notification-service-staging`; DLQ: `notifications.dlq.v1`. Назви є тестовими, не підтвердженими deployment.

```json
{
  "eventId":"evt-test-001",
  "eventType":"ORDER_CREATED",
  "schemaVersion":1,
  "occurredAt":"2026-11-24T10:00:00Z",
  "correlationId":"corr-test-001",
  "orderId":"order-test-001",
  "recipientRef":"recipient-test-001",
  "channel":"EMAIL"
}
```

## Валідація
Обов'язкові eventId, eventType, schemaVersion, occurredAt, orderId, recipientRef, channel. Невідома версія або відсутнє обов'язкове поле — permanent validation failure; подію маршрутизувати до DLQ відповідно до політики. Не додавати реальні адреси отримувачів у логи.

## Idempotency
Ключ доставки: `(eventId, channel, recipientRef)`. У БД — унікальне обмеження. За повторного отримання події перевірити стан: DELIVERED не повторювати, PENDING не дублювати; UNKNOWN потребує окремої перевірки.

## Offset і replay
При rebalance uncommitted records можуть бути прочитані повторно. У staging INC-24 зустрічається `Partition revoked; uncommitted records will be replayed` і `Duplicate delivery suppressed by idempotency key`. Це свідчить про зафіксоване придушення дублікатів, але не дає кількості фактичних надісланих повідомлень.
