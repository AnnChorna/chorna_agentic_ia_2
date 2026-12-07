# ReAct-агент/Plan-execute: DevOps асистент

## 1. Опис проєкту

Агент побудовано для виконання руттинної DevOps роботи зі дослідженні логів та аналізу проблем системи.

## 2. Доменна задача

- **Домен:** DevOps
- **Що вирішує агент:** парсить логи, надає дані щодо кількості, типів та наповнення логів систем.

- **Інструменти (tools):**
    - `get_service_logs` — читання логів з файлу, парсинг та фільтрація за параметрами
    - `generate_incident_report` — створення файлу з звітом по проблемі, виявленій в логах
    - `parallel_search` — пошук додаткових даних для вирішення задач
    - `get_file_tree` — Повертає ієрархічну структуру файлів та директорій.
    - `search_knowledge` — Виконує семантичний пошук у внутрішній документації мікросервісів.
    - `service_status` — Перевіряє стан сервісу.
    - `metrics_query` — Отримує метрики сервісу за вказаний період.
    - `dns_lookup` — Перевіряє DNS-розрішення доменного імені.
    - `service_restart` — Виконує перезапуску сервісу.

## 3. Архітектура

Агент використовує модель glm-5.3-flash-nvfp4.
Архітектура графа передбачає вибір між Think<->Act та Plan-execute, залежно від складності задачі
Агент сам обирає між підхід для виконання задачі.

## 4. Інструкція запуску

1. Встановити залежності: `pip install -r requirements.txt`.
2. Налаштувати API-ключ та інші параменти зазначені нижче).
3. Запустити main: `python main.py`.

## Environment Variables

| VAR                  | Default                    | Description                                                  |
|----------------------|----------------------------|--------------------------------------------------------------|
| `OPENAI_API_KEY`     | —                          | OpenAI API key for generating embeddings.                    |
| `MODEL_NAME`         | —                          | Name of the LLM used by the agent.                           |
| `MODEL_URL`          | —                          | Base URL of the OpenAI-compatible LLM API.                   |
| `TAVILY_API_KEY`     | —                          | API key for external web searches.                           |
| `CHECKPOINT_PATH`    | `/user/checkpoints.sqlite` | Path to the SQLite checkpoint database.                      |
| `DOCUMENTATION_PATH` | `/user/documentation`      | Directory containing internal service documentation.         |
| `CHROMA_PATH`        | `/user/chroma`             | Directory for persistent ChromaDB storage.                   |
| `COLLECTION_NAME`    | `service_documentation`    | ChromaDB collection name.                                    |
| `CHUNK_SIZE`         | `1000`                     | Maximum document chunk size in characters.                   |
| `CHUNK_OVERLAP`      | `200`                      | Number of overlapping characters between consecutive chunks. |
| `RAG_TOP_K`          | `5`                        | Number of relevant document chunks to retrieve.              |
| `PLAYGROUND_PATH`    | `/user/agent_playground`   | Root directory containing resources accessible to the agent. |
| `LOGS_PATH`          | `/user/agent_logs`         | Directory for storing agent execution trajectories.          |
| `SYSTEM_PROMPT`      | Вказано нижче              | Custom system prompt for the agent.                          |

```Ти DevOps-агент для аналізу мікросервісів.
Використовуй tools для виконання завдань. Не використовуй tools без потреби.
Не вигадуй факти, орієнтуйся тільки на підтверджену інформацію.
Після аналізу сформуй короткий висновок.
```

Демонстрації:

1. plan-execute
```aiignore
/Users/black/GOIT_AIML/agentic_ai/hw_2/.venv/bin/python /Users/black/GOIT_AIML/agentic_ai/chorna_agentic_ia/main.py 
Session ID: plan-execute
DevOps AI Agent
Commands: /state, /resume, /approve, /reject, /exit

Ваш запит: Проаналізуй production-логи notification-service за 25–27 листопада 2026 року. Визнач найпоширеніші помилки, знайди можливі причини у внутрішній документації та запропонуй способи їх усунення.
Статус: awaiting_approval

Підтвердіть дію:
[
  {
    "type": "tool_approval",
    "tool": "generate_incident_report",
    "arguments": {
      "path": "logs/production/notification_service_incident_report_2026-11-25_27.txt",
      "content": "ЗВІТ ПО ІНЦИДЕНТАХ: notification-service (production)\nПеріод: 2026-11-25 00:00 – 2026-11-27 23:59 (UTC)\nДжерела: logs/production/microservices_2026-11-25.log, microservices_2026-11-26.log, microservices_2026-11-27.log\n\n1. ЗВІДКА ПОМИЛОК (ERROR/FATAL)\nВсього ERROR: 28 (25.11 — 4; 26.11 — 14; 27.11 — 10). FATAL не зафіксовано.\n\nТоп-помилки за частотою:\n1) 'Invalid request payload status=422' — 12 (43%)\n   Розподіл по компонентах: DeliveryService — 5, RetryScheduler — 4, NotificationConsumer — 3, SmtpClient — 2 (errata: усього компонентів 14 записів 422 з урахуванням усіх днів; SmtpClient — 1 у 26.11 12:54).\n2) 'OptimisticLockException: concurrent update; operation rolled back' — 9 (32%)\n   Компоненти: RetryScheduler — 4, SmtpClient — 3, NotificationConsumer — 1, DeliveryService — 1.\n3) 'Upstream request failed status=502; retry scheduled' — 7 (25%)\n   Компоненти: NotificationConsumer — 3, DeliveryService — 2, RetryScheduler — 2.\n\nДинаміка: 26.11 — пік (14 ERROR); 422 рівномірно розподілені по всіх днях; OptimisticLock та 502 концентруються 26–27.11.\n\n2. ПОВʼЯЗАНІ ДЕГРАДАЦІЇ (WARN, всього 119)\n- 'Consumer processing delayed; database pool exhausted' (incidentId=INC-27) — 23 записи, лише NotificationConsumer, 27.11 09:42–14:44. Кластеризований сплеск ~5 годин.\n- 'Transient upstream timeout; retry scheduled' — 26 записів (25.11 — 3; 26.11 — 3; 27.11 — 20, сплеск 27.11).\n- 'Cache miss; fallback to database' — 29 записів.\n- 'Slow request durationMs=820' — 26 записів.\n- 'Queue depth above baseline' — 15 записів.\n\nКореляції:\n- Спалах WARN 'database pool exhausted' (INC-27) 27.11 передує/супроводжує зростання OptimisticLockException та повільних запитів.\n- WARN 'Transient upstream timeout' корелює з ERROR 502 upstream (retry scheduled).\n- 'Queue depth above baseline' + 'Slow request' вказують на накопичення навантаження в чергах 26.11 (пік).\n\n3. ПРИЧИНИ ЗА ВНУТРІШНЬОЮ ДОКУМЕНТАЦІЄЮ\n- INC-27 (notification-service/05-observability-incidents.md; api-service/04-postgresql-runbook.md): 23 записи затримки consumer через вичерпання DB-пулу співпадають за часом з acquisition timeout/503 в api-service та lock contention у report-service. Пріоритетна гіпотеза — спільна проблема доступу до PostgreSQL (виснаження пулу/контеншн). Документація прямо вказує: не приписувати першопричину Kafka або SMTP без додаткових доказів. Конфігурація quarkus.datasource.jdbc.max-size=10 (notification-service/03-configuration-retry.md) — невеликий пул на тлі 'Queue depth above baseline' та 'Cache miss; fallback to database' (кожен cache miss додає навантаження на БД).\n- 422 Invalid request payload: за API-контрактом (api-service/02-api-contract.md) 422 означає некоректні бізнес-дані — 'Виправити payload'. Наявність 422 у RetryScheduler та NotificationConsumer вказує, що невалідні повідомлення повторно потрапляють у обробку (retry не фільтрує непоправні помилки).\n- 502 Upstream request failed: повʼязаний з транзитними таймаутами upstream (WARN 'Transient upstream timeout'); retry заплановано штатно, але частота 26–27.11 вказує на деградацію зовнішньої залежності або перевантаження через зростання черг.\n- OptimisticLockException: конкурентні оновлення одного запису; ймовірний звʼязок з contention у PostgreSQL (та сама гіпотеза INC-27) та з повторною обробкою одних і тих же подій consumer/RetryScheduler.\n\nОбмеження даних: у логах відсутні eventId/deliveryId — точну кількість унікальних порушених доставок визначити неможливо (документація вимагає підрахунку за унікальними ідентифікаторами). Документація описує INC-27 як staging-інцидент; збіг incidentId у production-логах потребує підтвердження. Звʼязок 422/502 з INC-27 не доведено.\n\n4. РЕКОМЕНДАЦІЇ\nP1 (терміново, 27.11 — активний сплеск):\n- Перевірити утилізацію DB connection pool notification-service та PostgreSQL (active connections, lock waits, SQLState 55P03/53300); узгодити з api-service/report-service щодо спільної причини INC-27.\n- Збільшити quarkus.datasource.jdbc.max-size (зараз 10) та/або додати statement/connection timeout, за потреби масштабувати інстанси БД.\n- Увімкнути/перевірити алерти: DB pool utilization > 90% за 5 хв, consumer lag > 500 за 5 хв, retry queue age > 10 хв, частка невдалих доставок > 5% за 10 хв, DLQ зростає за 15 хв.\nP2:\n- 422: додати валідацію payload на вході (contract validation) та DLQ/dead-letter для непоправних 422, щоб виключити повторні спроби у RetryScheduler; виправити джерело невалідних payload (провайдери подій).\n- 502/upstream: переглянути таймаути та retry policy до upstream (exponential backoff, circuit breaker); зібрати метрики доступності upstream за 26–27.11.\n- OptimisticLockException: додати обмежену кількість повторів з jitter, ревʼю транзакційних меж у DeliveryService/SmtpClient, зменшити тривалість транзакцій.\nP3:\n- Додати eventId/deliveryId у логи для точного підрахунку унікальних інцидентів.\n- Оптимізувати кеш (зменшити 'Cache miss; fallback to database') та моніторити queue depth проти baseline.\n- Впровадити шаблон звіту з документації (середовище, UTC-період, симптоми, докази, гіпотези, невідомі, вплив, дії, критерії відновлення).\n\nКритерії відновлення: відсутність нових 'database pool exhausted' протягом 1 години; споживання черг повернулось до baseline; ERROR 5xx та OptimisticLock повернулись до фонового рівня (< 1/год)."
    },
    "risk": "Створення нового файлу",
    "message": "Підтвердіть виконання операції"
  }
]
Команди: /approve or /reject

Ваш запит: /approve
Статус: awaiting_approval

Підтвердіть дію:
[
  {
    "type": "tool_approval",
    "tool": "generate_incident_report",
    "arguments": {
      "path": "logs/production/notification_service_incident_report_2026-11-25_27_v2.txt",
      "content": "ЗВІТ ПО ІНЦИДЕНТАХ: notification-service (production)\nПеріод: 2026-11-25 00:00 – 2026-11-27 23:59 (UTC)\nДжерела: logs/production/microservices_2026-11-25.log, microservices_2026-11-26.log, microservices_2026-11-27.log\n\n1. ЗВІДКА ПОМИЛОК (ERROR/FATAL)\nВсього ERROR: 28 (25.11 — 4; 26.11 — 14; 27.11 — 10). FATAL не зафіксовано.\n\nТоп-помилки за частотою:\n1) 'Invalid request payload status=422' — 12 (43%)\n   Розподіл по компонентах: DeliveryService — 5, RetryScheduler — 4, NotificationConsumer — 3, SmtpClient — 2 (errata: усього компонентів 14 записів 422 з урахуванням усіх днів; SmtpClient — 1 у 26.11 12:54).\n2) 'OptimisticLockException: concurrent update; operation rolled back' — 9 (32%)\n   Компоненти: RetryScheduler — 4, SmtpClient — 3, NotificationConsumer — 1, DeliveryService — 1.\n3) 'Upstream request failed status=502; retry scheduled' — 7 (25%)\n   Компоненти: NotificationConsumer — 3, DeliveryService — 2, RetryScheduler — 2.\n\nДинаміка: 26.11 — пік (14 ERROR); 422 рівномірно розподілені по всіх днях; OptimisticLock та 502 концентруються 26–27.11.\n\n2. ПОВʼЯЗАНІ ДЕГРАДАЦІЇ (WARN, всього 119)\n- 'Consumer processing delayed; database pool exhausted' (incidentId=INC-27) — 23 записи, лише NotificationConsumer, 27.11 09:42–14:44. Кластеризований сплеск ~5 годин.\n- 'Transient upstream timeout; retry scheduled' — 26 записів (25.11 — 3; 26.11 — 3; 27.11 — 20, сплеск 27.11).\n- 'Cache miss; fallback to database' — 29 записів.\n- 'Slow request durationMs=820' — 26 записів.\n- 'Queue depth above baseline' — 15 записів.\n\nКореляції:\n- Спалах WARN 'database pool exhausted' (INC-27) 27.11 передує/супроводжує зростання OptimisticLockException та повільних запитів.\n- WARN 'Transient upstream timeout' корелює з ERROR 502 upstream (retry scheduled).\n- 'Queue depth above baseline' + 'Slow request' вказують на накопичення навантаження в чергах 26.11 (пік).\n\n3. ПРИЧИНИ ЗА ВНУТРІШНЬОЮ ДОКУМЕНТАЦІЄЮ\n- INC-27 (notification-service/05-observability-incidents.md; api-service/04-postgresql-runbook.md): 23 записи затримки consumer через вичерпання DB-пулу співпадають за часом з acquisition timeout/503 в api-service та lock contention у report-service. Пріоритетна гіпотеза — спільна проблема доступу до PostgreSQL (виснаження пулу/контеншн). Документація прямо вказує: не приписувати першопричину Kafka або SMTP без додаткових доказів. Конфігурація quarkus.datasource.jdbc.max-size=10 (notification-service/03-configuration-retry.md) — невеликий пул на тлі 'Queue depth above baseline' та 'Cache miss; fallback to database' (кожен cache miss додає навантаження на БД).\n- 422 Invalid request payload: за API-контрактом (api-service/02-api-contract.md) 422 означає некоректні бізнес-дані — 'Виправити payload'. Наявність 422 у RetryScheduler та NotificationConsumer вказує, що невалідні повідомлення повторно потрапляють у обробку (retry не фільтрує непоправні помилки).\n- 502 Upstream request failed: повʼязаний з транзитними таймаутами upstream (WARN 'Transient upstream timeout'); retry заплановано штатно, але частота 26–27.11 вказує на деградацію зовнішньої залежності або перевантаження через зростання черг.\n- OptimisticLockException: конкурентні оновлення одного запису; ймовірний звʼязок з contention у PostgreSQL (та сама гіпотеза INC-27) та з повторною обробкою одних і тих же подій consumer/RetryScheduler.\n\nОбмеження даних: у логах відсутні eventId/deliveryId — точну кількість унікальних порушених доставок визначити неможливо (документація вимагає підрахунку за унікальними ідентифікаторами). Документація описує INC-27 як staging-інцидент; збіг incidentId у production-логах потребує підтвердження. Звʼязок 422/502 з INC-27 не доведено.\n\n4. РЕКОМЕНДАЦІЇ\nP1 (терміново, 27.11 — активний сплеск):\n- Перевірити утилізацію DB connection pool notification-service та PostgreSQL (active connections, lock waits, SQLState 55P03/53300); узгодити з api-service/report-service щодо спільної причини INC-27.\n- Збільшити quarkus.datasource.jdbc.max-size (зараз 10) та/або додати statement/connection timeout, за потреби масштабувати інстанси БД.\n- Увімкнути/перевірити алерти: DB pool utilization > 90% за 5 хв, consumer lag > 500 за 5 хв, retry queue age > 10 хв, частка невдалих доставок > 5% за 10 хв, DLQ зростає за 15 хв.\nP2:\n- 422: додати валідацію payload на вході (contract validation) та DLQ/dead-letter для непоправних 422, щоб виключити повторні спроби у RetryScheduler; виправити джерело невалідних payload (провайдери подій).\n- 502/upstream: переглянути таймаути та retry policy до upstream (exponential backoff, circuit breaker); зібрати метрики доступності upstream за 26–27.11.\n- OptimisticLockException: додати обмежену кількість повторів з jitter, ревʼю транзакційних меж у DeliveryService/SmtpClient, зменшити тривалість транзакцій.\nP3:\n- Додати eventId/deliveryId у логи для точного підрахунку унікальних інцидентів.\n- Оптимізувати кеш (зменшити 'Cache miss; fallback to database') та моніторити queue depth проти baseline.\n- Впровадити шаблон звіту з документації (середовище, UTC-період, симптоми, докази, гіпотези, невідомі, вплив, дії, критерії відновлення).\n\nКритерії відновлення: відсутність нових 'database pool exhausted' протягом 1 години; споживання черг повернулось до baseline; ERROR 5xx та OptimisticLock повернулись до фонового рівня (< 1/год)."
    },
    "risk": "Створення нового файлу",
    "message": "Підтвердіть виконання операції"
  }
]
Команди: /approve or /reject

Ваш запит: /approve
Статус: completed
Відповідь:
 Аналіз production-логів notification-service за 25–27 листопада 2026 завершено. Повний звіт збережено у файлі logs/production/notification_service_incident_report_2026-11-25_27_v2.txt.

КЛЮЧОВІ РЕЗУЛЬТАТИ

Статистика помилок (ERROR/FATAL): всього 28 помилок (25.11 — 4; 26.11 — 14, пік; 27.11 — 10). FATAL не зафіксовано. Найпоширеніші помилки:
1. Invalid request payload status=422 — 12 випадків (~43%). Зустрічаються у всіх компонентах: DeliveryService, RetryScheduler, NotificationConsumer, SmtpClient; рівномірно розподілені по днях.
2. OptimisticLockException: concurrent update; operation rolled back — 9 випадків (~32%). Сконцентровані 26–27.11, переважно RetryScheduler та SmtpClient.
3. Upstream request failed status=502; retry scheduled — 7 випадків (~25%). Сконцентровані 26–27.11.

Важливі WARN-деградації: 23 записи 'Consumer processing delayed; database pool exhausted' з incidentId=INC-27 (27.11, 09:42–14:44, ~5 годинний сплеск); 26 'Transient upstream timeout'; 29 'Cache miss; fallback to database'; 26 'Slow request durationMs=820'; 15 'Queue depth above baseline'.

ПРИЧИНИ (за внутрішньою документацією):
- INC-27: сплеск затримок consumer через вичерпання DB connection pool збігається за часом з acquisition timeout/503 в api-service та lock contention у report-service — пріоритетна гіпотеза: спільна проблема доступу до PostgreSQL. Конфігурація quarkus.datasource.jdbc.max-size=10 є недостатньою; кожен 'Cache miss; fallback to database' додає навантаження на БД. Документація застерігає не приписувати першопричину Kafka або SMTP без доказів.
- 422: некоректні бізнес-дані за API-контрактом; наявність 422 у RetryScheduler/NotificationConsumer вказує, що непоправні помилки повторно потрапляють у обробку.
- 502: корелює з 'Transient upstream timeout' — деградація зовнішньої залежності або перевантаження через зростання черг.
- OptimisticLockException: конкурентні оновлення, ймовірно повʼязані з PostgreSQL contention (гіпотеза INC-27) та повторною обробкою подій.

РЕКОМЕНДАЦІЇ:
P1: перевірити утилізацію DB connection pool та PostgreSQL (lock waits, SQLState 55P03/53300), збільшити max-size пулу (зараз 10), активувати алерти (pool utilization > 90%, consumer lag > 500/5 хв, DLQ зростання).
P2: валідація payload на вході + DLQ для непоправних 422; exponential backoff/circuit breaker для upstream 502; обмежені повтори з jitter для OptimisticLockException, ревʼю транзакційних меж.
P3: додати eventId/deliveryId у логи, оптимізувати кеш та моніторинг queue depth, впровадити шаблон звіту з документації.

Критерії відновлення: відсутність нових 'database pool exhausted' протягом 1 години, повернення споживання черг до baseline, ERROR 5xx та OptimisticLock до фонового рівня (< 1/год).

Обмеження: у логах відсутні eventId/deliveryId, тому точна кількість унікальних порушених доставок не визначена; документація описує INC-27 як staging-інцидент — збіг incidentId у production потребує підтвердження; звʼязок 422/502 з INC-27 не доведено.

Ваш запит: exit

Process finished with exit code 0


```


2. independent sessions

![img.png](demonstrations/sessions_1-2.png)

3. session memory

![img.png](demonstrations/session-memory.png)

Логи інших демонстрацій в папці ```demonstration```
- metrics_test
- reject_test
- test_react


Run tests:

```
python -m pytest tests/model_tests.py -v
```

Вивід:
![img.png](demonstrations/tests_output.png)

Практичне завдання №1

## Аналітичні питання

### 1. Чому service_restart є ризиковим інструментом і потребує HITL?

У перезапуску можуть бути наслідки різних розмірів критичності, від тимчасової недоступності сервісу до неможливості повторно запуститися сервіс взагалі.
Перед виконанням перезапуску потрібно буди впевненими, що все пройде без наслідків, тому не можна залишати цю дію на розсуд LLM.
Наприклад, якщо були здійснені якісь зміни в конфігурації сервісу, що стануть на заваді повторному старту сервісу

У поточній реалізації перезапуск є mock-операцією.

### 2. Як детекція повторів захищає від циклічного перезапуску сервісу?

У ReAct реалізовано функцію `is_looping()`, яка порівнює послідовності викликів інструментів за їхніми назвами та аргументами.
У Plan-and-Execute функція `is_plan_looping()` порівнює поточний крок із раніше виконаними кроками.

### 4. Опишіть сценарій, де replanner змінює план діагностики за результатами першого кроку.

Запит користувача: Чому api-service впав? Провед повний аналіз.

Початковий план:
1. Отримати структуру проєкту.
2. Дослідити архітектуру системи.
3. Перевірити стан сервісів.
4. Проаналізувати метрики та логи.
5. Сформувати звіт.
Після виконання get_file_tree агент виявляє документацію api-service та notification-service, а також доступні логи production і staging.

На основі отриманих результатів Replanner уточнює план:
1. Дослідити документацію конкретних сервісів.
2. Перевірити статус api-service та notification-service.
3. Отримати метрики помилок і CPU.
4. Проаналізувати конкретний файл production-логів.
5. Сформувати звіт про інцидент.
Перепланування дозволяє конкретизувати діагностику на основі фактичних даних та уникнути повторного виконання вже завершених кроків.

```trajectory-metrics_test.json```

### 5. Як checkpointer допоможе при довготривалій діагностиці, що переривається?

Checkpointer зберігає стан виконання графа, історію повідомлень, поточний план, результати завершених кроків та інформацію про наступні вузли.
Це дозволяє уникнути повторного виконання вже збережених кроків, зменшити кількість викликів LLM та інструментів.

### 6. Навіщо агенту RAG із runbooks, якщо він має доступ до інструментів діагностики?

RAG дозволяє агенту отримувати специфічні знання з документації, що не доступні LLM.
Поєднання інструментів діагностики та RAG дозволяє формувати обґрунтовані рекомендації з урахуванням особливостей конкретної системи.