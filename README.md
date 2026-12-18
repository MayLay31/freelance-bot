# 🤖 Freelance Bot

**Telegram-бот-менеджер заявок для фрилансера**

> Клиент проходит короткую анкету в боте, заявка сохраняется в SQLite и дублируется
> в Excel, а владелец получает уведомление в Telegram и управляет заявками
> командами. Проект сделан и как рабочий инструмент, и как портфолио-пример чистой
> слоистой архитектуры.

`Python 3.12` · `aiogram 3.15` · `SQLAlchemy 2 (async)` · `SQLite` · `Alembic` · `Pydantic 2` · `Docker`

---

## 🚀 Быстрый старт (Docker)

```bash
git clone https://github.com/MayLay31/freelance-bot && cd freelance-bot
cp .env.example .env        # заполнить BOT_TOKEN и ADMIN_TG_ID
docker compose up --build -d
docker compose logs -f
```

- 🧭 Контейнер сам применяет миграции (`alembic upgrade head`) и запускает бота.
- 💾 Данные и логи живут в `data/` и `logs/` на хосте (bind-mount) и переживают перезапуск.
- 🔐 Секреты в образ **не попадают**: `.dockerignore` исключает `.env`, `venv/`, `data/` и `logs/` из контекста сборки, а `.env` передаётся в рантайме через `env_file`.

> ⚠️ **Long polling — один экземпляр на токен.** Не запускайте локального бота
> одновременно с контейнером: Telegram начнёт делить апдейты между ними.

## 💻 Локальный запуск (без Docker)

```bash
python -m venv venv
venv\Scripts\activate           # Windows; на Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # заполнить
alembic upgrade head            # создать/обновить схему БД
python -m src.main
```

## ✨ Возможности

### Для клиента

- 📝 Анкета по шагам: имя, контакт, задача, ТЗ, бюджет, срок, доп. информация.
- ↩️ Кнопка «Отмена» на любом шаге и подтверждение перед отправкой.
- ❓ Раздел «Частые вопросы».
- ✅ Валидация каждого поля (Pydantic); тексты ошибок — из `messages.yaml`.

### Для владельца

- 🔔 Уведомление о каждой новой заявке.
- 📋 `/list` — последние заявки.
- 🔍 `/view <id|номер>` — полная карточка заявки.
- 🔄 `/status <id|номер> <new|in_progress|done|rejected>` — смена статуса.
- 📤 `/export` — полная пересборка Excel из БД.
- 🛡 Антиспам: не более 5 сообщений в минуту и 1 заявки за 10 минут с одного пользователя.

## 🧱 Стек

| Слой | Технологии |
|---|---|
| Runtime | Python 3.12 |
| Telegram | aiogram 3.15 (long polling) |
| Хранение | SQLAlchemy 2 (async) + SQLite (aiosqlite), миграции — Alembic |
| Валидация и конфиг | Pydantic 2, pydantic-settings, PyYAML |
| Интеграции | openpyxl (Excel-дубль) |
| Инфраструктура | loguru, Docker + docker-compose |

## 🏗 Архитектура

```text
Telegram ──► handlers ──► services ──► repositories ──► SQLite
                │            │
                │            └──► integrations (Excel)
                └──► keyboards / states / filters / middlewares
```

- **handlers** — тонкие: принимают апдейт, вызывают сервис, отвечают пользователю.
- **services** — бизнес-логика, без знаний о Telegram API и SQL.
- **repositories** — БД за абстрактным интерфейсом: SQLite сейчас, PostgreSQL — сменой одной строки подключения.
- **integrations** — внешние системы (Excel).
- **Тексты** — только в `config/messages.yaml`, **секреты** — только в `.env`.

## 📁 Структура проекта

```text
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
├── .dockerignore          # что не попадает в образ
├── .env.example           # шаблон секретов
├── Dockerfile
└── docker-compose.yml
```

## 📜 Команды

| Команда | Кто | Что делает |
|---|---|---|
| `/start` | все | приветствие и главное меню |
| `/help` | все | справка и меню |
| «Частые вопросы» | все | раздел FAQ |
| «Оставить заявку» | все | анкета (7 шагов) |
| `/list` | админ | последние 10 заявок |
| `/view <id\|номер>` | админ | полная карточка заявки |
| `/status <id\|номер> <статус>` | админ | смена статуса |
| `/export` | админ | полная пересборка Excel из БД |

Статусы: `new`, `in_progress`, `done`, `rejected`.

## ⚙️ Переменные окружения

Шаблон — `.env.example`. Файл `.env` не коммитится.

| Переменная | Обязательна | По умолчанию | Назначение |
|---|:---:|---|---|
| `BOT_TOKEN` | ✅ | — | токен бота от @BotFather |
| `ADMIN_TG_ID` | ✅ | — | Telegram ID владельца |
| `DB_PATH` | — | `data/applications.db` | путь к файлу SQLite |
| `EXCEL_PATH` | — | `data/applications.xlsx` | путь к Excel-дублю |
| `LOG_LEVEL` | — | `INFO` | уровень логирования |
| `ANTISPAM_MSG_PER_MIN` | — | `5` | сообщений в минуту на пользователя |
| `ANTISPAM_APPLY_PER_10MIN` | — | `1` | заявок за 10 минут на пользователя |

## ✅ Проверки

Ручные скрипты (не pytest), запуск из корня проекта:

```bash
python -m tests.check_pipeline     # анкета → БД → Excel → уведомление
python -m tests.check_admin        # /list, /view, /status, /export
python -m tests.check_antispam     # антиспам и глобальный error-handler
python -m tests.check_concurrency  # параллельные заявки: public_id не дублируется
python -m tests.check_acceptance   # приёмка MVP целиком
```

Результаты печатаются и сохраняются в `tests/_result_*.txt`; подробнее — `tests/README.md`.

## 🔐 Данные и секреты

- **БД** — `data/applications.db` на хосте (bind-mount), источник правды. Переживает `stop`/`down`/пересборку образа.
- **Excel** — `data/applications.xlsx`, человекочитаемый дубль. Если запись не удалась, заявка остаётся в БД, а файл пересобирается командой `/export`.
- **Логи** — `logs/bot.log`, ротация 10 МБ × 5.
- **Секреты** — только в `.env`; исключены из git (`.gitignore`) и из образа (`.dockerignore`).
- **Бэкап SQLite** — согласованным способом, без копирования «на горячую»:

```bash
sqlite3 data/applications.db ".backup 'backup-$(date +%F).db'"
```

## 🖼 Скриншоты

> **Главное меню (`/start`)**
> 
> ![Вид при команде /start](images/start.png)
> 
> **Частые вопросы**
> 
> ![Вид при команде «Частые вопросы»](images/FAQ.png)
> 
> **Уведомление админа о новой заявке**
> 
> ![Вид при уведомлении админа о новой заявке](images/notification.jpg)
