# Notification Service — конфігурація та retry policy

> Навчальна документація для синтетичного DevOps-стенда. Опис контрактів, архітектури, конфігурації та порогів є запропонованим; статистика й наведені спостереження про staging-інциденти звірені з попередньо згенерованими логами. Не є документацією реального deployment.

## Приклад staging-конфігурації
```properties
kafka.bootstrap.servers=${KAFKA_BOOTSTRAP_SERVERS}
mp.messaging.incoming.orders.connector=smallrye-kafka
mp.messaging.incoming.orders.topic=orders.events.v1
mp.messaging.incoming.orders.group.id=notification-service-staging
mp.messaging.incoming.orders.enable.auto.commit=false
mp.messaging.incoming.orders.max.poll.interval.ms=300000
quarkus.datasource.jdbc.max-size=10
quarkus.mailer.host=${SMTP_HOST}
quarkus.mailer.port=${SMTP_PORT:587}
quarkus.mailer.username=${SMTP_USER}
quarkus.mailer.password=${SMTP_PASSWORD}
```
Приклад потребує адаптації до версії бібліотек, налаштувань TLS та фактичної реалізації acknowledgment.

## Запропонована retry policy
| Причина | Дія |
|---|---|
| SMTP 4xx / тимчасова мережна помилка до прийняття повідомлення | Retry з backoff та jitter |
| SMTP 5xx / некоректний payload | FAILED або DLQ; класифікувати за контекстом |
| Невідомий результат після передачі повідомлення | UNKNOWN; reconciliation |
| DB connection timeout | Не підтверджувати незбережене завдання, зменшити навантаження |

Максимум 5 спроб включно з першою. Базові затримки повторів: 30 с, 2 хв, 10 хв, 30 хв; jitter ±20%. Це тестова політика, а не встановлені параметри старих логів.

## Безпека та контроль
SMTP credentials у secret store; TLS перевіряється. У staging використовувати тестових отримувачів або mail sink, не реальні адреси. Контролювати retry queue age, delivery success rate, DLQ та невизначені результати.
