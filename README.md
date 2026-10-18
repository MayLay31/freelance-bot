# Freelance Bot

Telegram-бот-менеджер заявок для фрилансера.

Клиент проходит в боте короткую анкету, заявка сохраняется в SQLite и дублируется
в Excel, а владелец получает уведомление в Telegram и управляет заявками
командами. Проект сделан и как рабочий инструмент, и как портфолио-пример чистой
слоистой архитектуры.

## Возможности

**Клиент**
- Анкета по шагам: имя, контакт, задача, ТЗ, бюджет, срок, доп. информация.
- Кнопка «Отмена» на любом шаге, FAQ, подтверждение перед отправкой.
- Валидация полей (Pydantic) с подсказками из `messages.yaml`.

**Владелец**
- Уведомление о каждой новой заявке.
- `/list` — последние заявки.
- `/view <id|номер>` — полная заявка.
- `/status <id|номер> <new|in_progress|done|rejected>` — смена статуса.
- `/export` — полная пересборка Excel из БД.
- Антиспам: не более 5 сообщений в минуту и 1 заявки за 10 минут с одного юзера.

## Стек

- Python 3.12, aiogram 3.15 (long polling)
- SQLAlchemy 2 (async) + SQLite (aiosqlite), миграции — Alembic
- Pydantic 2 + pydantic-settings, loguru, openpyxl, PyYAML
- Docker + docker-compose

## Архитектура

```
Telegram ──► handlers ──► services ──► repositories ──► SQLite
                │            │
                │            └──► integrations (Excel)
                └──► keyboards / states / filters / middlewares
```

- **handlers** — тонкие: принимают апдейт, зовут сервис, отвечают.
- **services** — бизнес-логика, без знаний о Telegram API и SQL.
- **repositories** — БД за абстрактным интерфейсом (SQLite сейчас; Postgres —
  сменой одной строки).
- **integrations** — внешние системы (Excel).
- Тексты — только в `config/messages.yaml`; секреты — только в `.env`.

## Структура проекта

```
├── src/
│   ├── main.py            # точка входа: Bot, Dispatcher, polling
│   ├── handlers/          # common, client, admin
│   ├── services/          # application, notifier
│   ├── repositories/      # base (ABC), models, sqlite
│   ├── integrations/      # excel
│   ├── keyboards/         # common, client, admin
│   ├── states/            # FSM анкеты
│   ├── filters/           # IsAdmin
│   ├── middlewares/       # db, antispam
│   └── utils/             # logger, validators
├── config/                # settings.py, messages.yaml
├── alembic/               # миграции
├── tests/                 # ручные проверки этапов (не pytest)
├── data/                  # SQLite + Excel (том)
├── logs/                  # логи (том)
├── Dockerfile
└── docker-compose.yml
```

## Быстрый старт (Docker)

```bash
git clone <repo> && cd freelance-bot
cp .env.example .env        # заполнить BOT_TOKEN и ADMIN_TG_ID
docker compose up --build -d
docker compose logs -f
```

Контейнер сам применяет миграции (`alembic upgrade head`) и запускает бота.
Данные и логи сохраняются в `data/` и `logs/` (смонтированы томами).

Секреты в образ **не попадают**: `.dockerignore` исключает `.env`, `venv/`,
`data/` и `logs/` из контекста сборки, а `docker-compose.yml` передаёт
переменные из `.env` во время запуска (`env_file`).

## Локальный запуск (без Docker)

```bash
python -m venv venv
venv\Scripts\activate           # Windows; на Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # заполнить
alembic upgrade head            # создать/обновить схему БД
python -m src.main
```

## Команды и переменные

| Команда | Кто | Что делает |
|---|---|---|
| `/start` | все | приветствие и главное меню |
| `/help` | все | справка и меню |
| «Частые вопросы» | все | FAQ |
| «Оставить заявку» | все | анкета |
| `/list` | админ | последние 10 заявок |
| `/view <id\|номер>` | админ | полная заявка |
| `/status <id\|номер> <статус>` | админ | смена статуса |
| `/export` | админ | принудительная выгрузка Excel |

Переменные `.env` (см. `.env.example`): `BOT_TOKEN`, `ADMIN_TG_ID`, `DB_PATH`,
`EXCEL_PATH`, `LOG_LEVEL`, `ANTISPAM_MSG_PER_MIN`, `ANTISPAM_APPLY_PER_10MIN`.

## Проверки

Ручные скрипты (не pytest), запуск из корня проекта:

```bash
python -m tests.check_pipeline     # анкета -> БД -> Excel -> уведомление
python -m tests.check_admin        # /list, /view, /status, /export
python -m tests.check_antispam     # антиспам и error-handler
python -m tests.check_concurrency  # параллельные заявки: public_id не дублируется
```

Результаты печатаются и сохраняются в `tests/_result_*.txt`; подробнее — `tests/README.md`.

## Скриншоты

_Добавляются владельцем: главное меню, шаги анкеты, уведомление админу, `/list`._
