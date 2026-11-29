# Notification Service — Runbook Kafka consumer lag і rebalance

> Навчальна документація для синтетичного DevOps-стенда. Опис контрактів, архітектури, конфігурації та порогів є запропонованим; статистика й наведені спостереження про staging-інциденти звірені з попередньо згенерованими логами. Не є документацією реального deployment.

## Відомий сценарій INC-24
Файл `microservices_staging_2026-11-24.log` містить 12 записів `Consumer lag exceeds 500 records`, 12 `Partition revoked; uncommitted records will be replayed`, 11 `CommitFailedException: consumer group rebalance in progress`, 11 `Duplicate delivery suppressed by idempotency key` та один запис про стабілізацію групи і зменшення lag.

Кількість записів не дорівнює кількості унікальних повідомлень. Логи не встановлюють, чому саме розпочався rebalance.

## Діагностика
```bash
kafka-consumer-groups.sh --bootstrap-server "$KAFKA_BOOTSTRAP_SERVERS" \
  --describe --group notification-service-staging
```
Перевірити lag по partition, частоту rebalance, тривалість обробки batch, `max.poll.interval.ms`, CPU/GC, DB acquisition time та кількість активних реплік. Звірити час з deployment events.

## Дії
1. Переконатися, що downstream PostgreSQL та SMTP не блокують обробку.
2. За потреби зменшити batch або винести тривалі операції з циклу polling.
3. Не збільшувати кількість consumers понад кількість partitions як універсальне рішення.
4. Не скидати offsets без погодження; перевірити idempotency перед replay.
5. Перевірити стабільність consumer group та зменшення lag.

## Критерії відновлення
Протягом 15 хвилин lag зменшується до нормального baseline, немає нових CommitFailedException та неконтрольованих повторних доставок. Наявність повідомлення `lag decreasing` сама по собі не підтверджує виконання всіх критеріїв.
