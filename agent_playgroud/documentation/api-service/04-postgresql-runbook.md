# API Service — Runbook PostgreSQL connection pool

> Навчальна документація для синтетичного DevOps-стенда. Опис контрактів, архітектури, конфігурації та порогів є запропонованим; статистика й наведені спостереження про staging-інциденти звірені з попередньо згенерованими логами. Не є документацією реального deployment.

## Симптоми та джерела
INC-23 (2026-11-23, staging): OrderService повідомляє `Connection pool utilization above 90%`, `SQLState=53300 remaining connection slots are reserved`, rollback після acquisition timeout. У файлі є також повідомлення про відновлення пулу.

INC-27 (2026-11-27, staging): `Connection acquisition timed out status=503` у api-service, `SQLState=55P03 lock not available` у report-service та затримка consumer у notification-service. Це узгоджується з гіпотезою contention і виснаження пулу, але не доводить конкретну блокуючу транзакцію.

## Діагностика (read-only)
```sql
SELECT state, count(*) FROM pg_stat_activity GROUP BY state;
SHOW max_connections;
SELECT pid, now()-xact_start AS tx_age, wait_event_type,
       pg_blocking_pids(pid) AS blockers
FROM pg_stat_activity WHERE xact_start IS NOT NULL
ORDER BY xact_start;
```
Перевірити active/idle connections, тривалість транзакцій, acquisition latency, кількість реплік, метрики slow queries. Запити запускати з авторизованого діагностичного облікового запису.

## Відновлення
1. Зменшити навантаження від некритичних batch/export задач за погодженням відповідального.
2. Встановити власника блокуючих транзакцій; не завершувати їх без погодження.
3. Перевірити повернення з'єднань у пул, ліміти та таймаути.
4. Відновлювати трафік поступово після нормалізації acquisition latency.

## Критерії завершення (запропоновані)
Протягом 15 хвилин немає нових 53300, acquisition timeout або пов'язаних 503; utilization нижче 80%; черги зменшуються. За відсутності метрик зафіксувати, що критерій не перевірено.
