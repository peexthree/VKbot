# 🔮 АНТИ-ТАР — кроссплатформенный ИИ-оракул (VK + Telegram)

[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/downloads/)
[![VK](https://img.shields.io/badge/VK-vkbottle%204.3-blueviolet.svg)](https://github.com/vkbottle/vkbottle)
[![Telegram](https://img.shields.io/badge/Telegram-aiogram%203-blue.svg)](https://github.com/aiogram/aiogram)
[![AI](https://img.shields.io/badge/AI-Gemini-orange.svg)](https://deepmind.google/technologies/gemini/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**АНТИ-ТАР** — эзотерическая ИИ-платформа «всё в одном»: VK-бот, Telegram-бот с Mini App, единый аккаунт и лендинг. 20 ИИ-наставников с разными характерами, карта дня из 78 арканов, хиромантия по фото, синастрия, гримуар и глянцевые PDF-отчёты.

| Площадка | Ссылка |
| :--- | :--- |
| 🤖 Telegram-бот | https://t.me/ANTITAR_BOT |
| 📣 Telegram-канал | https://t.me/antitar_channel |
| 💬 VK-бот | https://vk.ru/im/convo/-219181948 |
| 🌐 Лендинг | https://antitar.vercel.app |

---

## ✨ Возможности

- 🃏 **Карта дня** — бесплатный ежедневный ритуал из 78 арканов со стриками и накопительными бонусами.
- 📷 **Хиромантия по фото** — анализ снимка ладони через Gemini Vision.
- 💞 **Синастрия** — совместимость по датам рождения.
- 🌙 **Ежедневные транзиты** — персональный прогноз приходит сам.
- 📜 **PDF-отчёты** — глянцевые отчёты по каждому платному разбору (Jinja2 + WeasyPrint).
- 📖 **Гримуар** — коллекционирование вытянутых карт, ранги и «секретные искусства».
- 🎭 **20 персонажей** — скины с уникальными стилями общения и разблокировкой через квесты.
- 🤖 **«Призрачный интерфейс»** — бот редактирует свои сообщения, а не спамит ленту.
- ✨ **Честный биллинг** — валюта «Энергия звёзд» (10 ✨ = 1 ₽); списание только после успешной генерации, при сбое энергия возвращается.
- 🗂 **Единый аккаунт** — синхронизация профиля и гримуара между VK и Telegram.

## 🏗 Архитектура

```
[ Пользователь VK / Telegram ]
        |
[ vkbottle (VK) ]        [ aiogram 3 + Mini App (TG) ]
        |                        |
        └────> [ modules/ · bots/tg/ ]  <----> [ Upstash Redis: FSM + кэш + блокировки ]
                        |
        [ Supabase: профили, балансы, история, гримуар ]
                        |
        [ Gemini API: расклады, Vision, PDF-секции ]
                        |
        [ Сообщение · PDF (WeasyPrint) · YooKassa / Lavatop / VK Pay ]
```

## 📁 Структура репозитория

| Каталог / файл | Назначение |
| :--- | :--- |
| `main.py` | VK-бот: aiohttp-сервер, вебхуки VK, кроны, диагностика |
| `modules/` | Логика VK: таро, платежи, админка, рассылки, скины |
| `main_tg.py` + `bots/tg/` | Telegram-бот (aiogram 3): 13 хендлеров, платежи, TMA API, планировщик |
| `landing/` | Лендинг (SEO, PWA) + Mini App `landing/tma/` |
| `ai/` | Слой Gemini: ротация ключей, санитайз ввода, JSON-очистка |
| `database/`, `cache.py` | Supabase и Upstash Redis |
| `templates/` | HTML-шаблоны PDF-отчётов |
| `prompts/` | Системные промпты и персонажи |
| `tests/` | pytest: 33 тест-файла |
| `.github/workflows/ci.yml` | CI: Python 3.11/3.12 |

## 🚀 Быстрый старт

### 1. VK-бот (vkbottle, pydantic v1)

```bash
pip install -r requirements.txt   # или poetry install --no-root --no-cache
cp .env.example .env              # заполните переменные VK_* из таблицы ниже
python main.py                    # USE_WEBHOOKS=true → webhook, иначе long polling
```

### 2. Telegram-бот (aiogram 3, pydantic v2)

```bash
pip install -r bots/tg/requirements.txt
# переменные TG_* из таблицы ниже
python main_tg.py                 # USE_WEBHOOKS=true → aiohttp-сервер + webhook
```

> ⚠️ VK- и TG-зависимости изолированы: `requirements.txt` (vkbottle + pydantic **v1**) и `bots/tg/requirements.txt` (aiogram 3 + pydantic **v2**). Запускать оба бота из одного окружения нельзя — используйте Docker (см. `Dockerfile` и `Dockerfile.tg`).

## 🔑 Переменные окружения

### VK-сервис

| Переменная | Описание | Где получить |
| :--- | :--- | :--- |
| `VK_TOKEN` | Токен сообщества | Настройки сообщества → Работа с API |
| `VK_CONFIRMATION_CODE` | Код подтверждения Callback API | Настройки сообщества → Callback API |
| `VK_SECRET_KEY` | Секрет Callback API | Настройки сообщества → Callback API |
| `VK_MINI_APP_SECRET` | Секрет Mini App (Гримуар, /api/user/info) | Настройки сообщества → Мини-приложение |
| `ADMIN_ID`, `GROUP_ID` | ID администратора и сообщества | vk.com |
| `GEMINI_API_KEYS` | Ключи Gemini через запятую (ротация для отказоустойчивости) | [Google AI Studio](https://aistudio.google.com/) |
| `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` | БД; в проде — service_role | [Supabase](https://supabase.com/) → Settings → API |
| `UPSTASH_REDIS_REST_URL/TOKEN` | Redis REST (FSM, кэш) | [Upstash](https://upstash.com/) |
| `YOOKASSA_SHOP_ID/SECRET_KEY` | Платежи | [YooKassa](https://yookassa.ru/) |

### Telegram-сервис

| Переменная | Описание |
| :--- | :--- |
| `TG_BOT_TOKEN` | Токен бота из @BotFather |
| `TG_WEBHOOK_PATH`, `TG_WEBHOOK_SECRET` | Путь и secret_token вебхука |
| `WEBHOOK_BASE_URL` / `RENDER_EXTERNAL_URL` | Базовый URL для set_webhook |
| `USE_WEBHOOKS`, `PORT` | `true` для webhook-режима, порт 10000 |
| `TG_ADMIN_ID`, `TG_CHANNEL_ID`, `TG_CHANNEL_URL`, `TG_BOT_USERNAME` | Админ, канал и имена для рассылок |
| `TG_TMA_URL`, `TG_TMA_ORIGIN` | Ссылка и origin Mini App |
| `LAVATOP_API_KEY/URL/CURRENCY/DEFAULT_OFFER_ID/WEBHOOK_SECRET` | Платёжный провайдер Lavatop |
| `YOOKASSA_SHOP_ID/SECRET_KEY`, `SENTRY_DSN` | Платежи и мониторинг |

> Примените `database/security_fixes.sql` в Supabase SQL Editor **до** первого деплоя с этим кодом (используется RPC `spend_user_balance`).

## ☁️ Деплой на Render

- **VK-сервис:** blueprint `render.yaml` (все секреты через Environment Variables, `sync: false`). Для PDF-отчётов выбирайте рантайм **Docker** (`Dockerfile` ставит Pango для WeasyPrint — в нативном рантайме файловая система read-only).
- **TG-сервис:** отдельный web service из `Dockerfile.tg` (Pango + кириллические шрифты), start: `python main_tg.py`, health check `/`.

## 🛠 Разработка

```bash
PYTHONPATH=. python -m pytest tests/   # тесты
```

- **Новый скин:** описание в `prompts/personas.py` + ассет в `modules/utils/consts.py` (`SKIN_ASSETS`).
- **Новый расклад:** логика в `modules/tarot/` → кнопка в `modules/keyboards.py` → обработчик в `modules/services.py` (аналогично `bots/tg/handlers/` для TG).

## ❗ Troubleshooting

- **VKAPIError_9 (Flood Control):** паузы уже встроены (`modules/utils/ui.py`); при ошибках увеличьте задержку.
- **Ошибка 911 (Keyboard invalid):** VK ограничивает клавиатуры 6×5 — проверьте динамическую генерацию.
- **Пустой PDF:** убедитесь, что установлены Pango/WeasyPrint (в нативном рантайме Render недоступны — используйте Docker).
- **Poetry на Render:** `poetry.lock` собран Poetry 2.4.1 — пинируйте `POETRY_VERSION`, иначе lock читается как «изменён».

## 📜 Лицензия и дисклеймер

Проект распространяется под лицензией [MIT](LICENSE). Сервис носит **развлекательный характер, 18+** и не заменяет консультации профильных специалистов.

---
*Разработано с душой и магией ИИ.*
