# IT-дайджест в Telegram

Бот собирает публикации о Python и инструментах разработки, сохраняет их в SQLite и присылает подборку в личный чат. APScheduler запускает сбор при старте и затем каждый час. Утренняя рассылка в 09:00 по Екатеринбургу включает до пяти публикаций за последние сутки. Если за сутки ничего не вышло, бот пропускает рассылку.

## Источники

- [Python Insider](https://blog.python.org/rss.xml) — новости команды Python.
- [GitHub Changelog](https://blog.github.com/changelog/feed/) — обновления GitHub, включая инструменты для разработчиков.
- [Хабр · Python](https://habr.com/ru/rss/hubs/python/all/) — русскоязычные статьи и новости о Python.

Таблица `items` хранит идентификатор, заголовок, ссылку, источник, описание и дату публикации в UTC. Если лента не передала дату, используется время сбора. Ограничение `UNIQUE` на URL предотвращает повторную запись. Если один источник временно недоступен, сборщик продолжает работу с другим.

## Запуск

Нужен Python 3.12 или новее. Из папки проекта выполни команды PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Для проверки RSS и SQLite без Telegram выполни сбор дважды и посмотри последние записи.

```powershell
.\.venv\Scripts\python.exe -X utf8 main.py collect
.\.venv\Scripts\python.exe -X utf8 main.py collect
.\.venv\Scripts\python.exe -X utf8 main.py preview
```

Для Telegram вставь токен отдельного бота от [BotFather](https://t.me/BotFather) в `TELEGRAM_BOT_TOKEN` файла `.env`. Время и часовой пояс можно задать переменными `DIGEST_TIME` и `DIGEST_TIMEZONE`.

```powershell
.\.venv\Scripts\python.exe -X utf8 main.py run
```

- `/start` подписывает этот личный чат на утренние подборки.
- `/digest` показывает до пяти последних публикаций из базы.
- `/stop` выключает рассылку для чата.

## Пример собранной записи

| Поле | Значение |
|---|---|
| Заголовок | Billing contact email verification is now available |
| Источник | GitHub Changelog |
| Ссылка | [Оригинал публикации](https://blog.github.com/changelog/2026-12-04-billing-contact-emails-need-verification/) |

## Пример лога от 8 декабря 2026 года

```text
INFO Python Insider: прочитано 50, добавлено 50
INFO GitHub Changelog: прочитано 10, добавлено 10
INFO Хабр · Python: прочитано 40, добавлено 40
INFO Python Insider: прочитано 50, добавлено 0
INFO GitHub Changelog: прочитано 10, добавлено 0
INFO Хабр · Python: прочитано 40, добавлено 0
```

## Структура проекта

- `collectors/` загружает и разбирает RSS.
- `database/` ведёт SQLite с публикациями и подписками.
- `scheduler/` задаёт расписание сбора и рассылки.
- `bot/` обрабатывает команды Telegram и формирует дайджест.
- `main.py` запускает бота, сборщик или предпросмотр.
