# API Service — конфігурація staging

> Навчальна документація для синтетичного DevOps-стенда. Опис контрактів, архітектури, конфігурації та порогів є запропонованим; статистика й наведені спостереження про staging-інциденти звірені з попередньо згенерованими логами. Не є документацією реального deployment.

Приклад конфігурації Quarkus для навчального стенда. Значення нижче запропоновані для симуляції, а не витягнуті з реального deployment.

```properties
quarkus.datasource.db-kind=postgresql
quarkus.datasource.jdbc.url=${DB_URL}
quarkus.datasource.username=${DB_USER}
quarkus.datasource.password=${DB_PASSWORD}
quarkus.datasource.jdbc.min-size=2
quarkus.datasource.jdbc.max-size=20
quarkus.datasource.jdbc.acquisition-timeout=5S
quarkus.redis.hosts=${REDIS_URL}
kafka.bootstrap.servers=${KAFKA_BOOTSTRAP_SERVERS}
quarkus.oidc.auth-server-url=${OIDC_URL}
quarkus.oidc.client-id=${OIDC_CLIENT_ID}
quarkus.oidc.credentials.secret=${OIDC_CLIENT_SECRET}
quarkus.oidc.application-type=service
```

## Політики
- Секрети передаються через secret store або environment variables; не комітяться у Git.
- Загальний бюджет DB-з'єднань визначається сумою максимальних пулів усіх реплік і сервісів плюс резерв для адміністративних задач.
- Збільшення пулу без перевірки бюджету PostgreSQL може погіршити INC-23/INC-27.
- Readiness має відображати готовність обслуговувати трафік; liveness не повинна викликати масові рестарти через коротку відмову зовнішньої залежності.

## Контроль після deployment
Перевірити URL залежностей, доступність DNS/TLS, міграції, readiness та тестовий запит. Порівняти effective configuration між staging та production без розкриття секретів.
