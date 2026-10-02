# Freelance Bot

Telegram-бот-менеджер заявок для фрилансера.

## Возможности
- Приём заявок от клиентов через пошаговую анкету.
- Хранение заявок в SQLite + дублирование в Excel.
- Уведомления админу о новых заявках.
- Админ-команды: `/list`, `/view`, `/status`, `/export`.

## Стек
- Python 3.12
- aiogram 3.x
- SQLAlchemy 2 (async) + SQLite
- Alembic
- Docker + docker-compose

## Запуск

1. Скопируй `.env.example` в `.env` и заполни.
2. Собери и запусти:

```bash
docker compose up --build -d
```

Логи:

```bash
docker compose logs -f
```