# SprintTwin — лабораторные работы № 3 и 4

Пехтерев И. И., ИДБ-25-07, вариант 10. Прототип Scrum-доски с прогнозом срока спринта. В каталоге находятся текущие исходники. В архиве рядом с каталогом находится SprintTwin.bundle с историей Git. Восстановление истории: `git clone SprintTwin.bundle SprintTwin-git`.

## Запуск стенда

Из каталога с docker-compose.yml выполните в PowerShell:

```powershell
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://localhost:8001/health
```

Swagger UI: http://localhost:8001/docs. Prometheus: http://localhost:9090/targets. Grafana: http://localhost:3000/d/sprinttwin (учебный вход admin / sprinttwin_lab). Контейнеры общаются по именам app, db и prometheus. Порт БД не публикуется. Для остановки: `docker compose down`. При повторном запуске именованные тома сохраняют данные.

## Локальный API и тесты

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-test.txt
.\.venv\Scripts\python -m uvicorn sprinttwin.api:app --port 8001
```

Локальный API по умолчанию использует SQLite в рабочем каталоге. В Compose драйвер SQLAlchemy подключается к PostgreSQL. Применяется одна версия схемы schema.sql. Для проверки в другом окне:

```powershell
.\.venv\Scripts\python -m pytest -v tests/test_unit.py tests/test_sqlite.py tests/test_telemetry.py
.\.venv\Scripts\python -m pytest -v tests/test_http.py
.\.venv\Scripts\python -m pytest -v tests/test_postgres.py
.\.venv\Scripts\python -m pytest --cov=sprinttwin --cov-report=term-missing
```

Последние две команды требуют работающего Docker для PostgreSQL Testcontainers. В `evidence/` лежат журналы полученных результатов. Для офлайн-демонстрации после установки NumPy достаточно выполнить `python demo.py`. Для локального цикла проверки активируйте venv и запустите `.\local-ci.ps1`. Учебный API принимает X-Role и X-Actor как доверенные заголовки стенда. Используйте owner для создания проекта и задач, master для управления спринтом, developer для смены статусов. Проверка личности, членства в проекте и интерфейс доски находятся за границей прототипа.

## Воспроизведение в Swagger

1. POST /projects от owner с телом `{"name":"SprintTwin demo"}`. Скопируйте id проекта.
2. POST /projects/{p}/tasks от owner: `{"title":"История","points":5}`. Создайте вторую карточку с оценкой 3. Сохраните оба id.
3. POST /projects/{p}/sprints от master: `{"goal":"Поставка","start":"2025-01-01","end":"2025-01-15","team":3}`. Включите обе карточки через PUT /projects/{p}/sprints/{s}/tasks/{t}.
4. Для первой карточки PATCH /projects/{p}/tasks/{t}/status от developer: `{"status":"In Progress","version":2}`. Попытка Done с версией 3 даёт 409. Затем отправьте Review с версией 3 и Done с версией 4. GET истории должен вернуть три события.
5. POST .../forecast от owner возвращает insufficient при пустой истории. POST .../close от master с `{"closed":"2025-01-11"}` фиксирует план 8 и факт 5. GET списка задач показывает вторую карточку в бэклоге.
6. Для проверки панели сначала откройте /health, дождитесь двух сборов с интервалом 15 с, затем несколько раз вызовите /health и повторите предметные действия в новом проекте. Сравните /metrics, выдачу PromQL и графики за 5 минут. Счётчики относятся к одному процессу. Учебная история для численной проверки находится в tests/support.py.

## GitHub Actions

При push или pull request выполняются тесты и сборка образа. Публикация этого образа в GHCR предусмотрена для тегов вида v1.0. Для запуска в своём репозитории перенесите историю из bundle и отправьте ветку. В учебном архиве нет ссылки на опубликованный образ. Код версии ЛР 3 отмечен тегом lab3-v1, обработчики и тесты ЛР 4 после исправления граничного случая — lab4-v2.

