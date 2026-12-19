# Business Logger Bot + Mini App

Telegram Business-бот, который сохраняет сообщения, правки, удаления и медиа (включая попытку сохранить view-once / исчезающие).

Внутри Telegram открывается **Mini App** с архивом, поиском, фильтрами и статистикой.

---

## Возможности

- Сохранение всех business-сообщений
- Лог правок (было → стало)
- Лог удалений + пересылка тебе копии (включая медиа)
- Скачивание фото, видео, кружков, голосовых, документов
- Попытка сохранить **исчезающие (view once)** медиа сразу при получении
- Mini App: список, поиск, фильтры, статистика

---

## Быстрый старт (локально)

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Отредактируй .env — вставь BOT_TOKEN и OWNER_ID

python main.py
```

Бот запустится на `http://0.0.0.0:8000`.  
Для Mini App локально нужен HTTPS-туннель (cloudflared / ngrok).

---

## Деплой на Render (бесплатно)

### 1. Подготовка

1. Создай бота у [@BotFather](https://t.me/BotFather)
2. Включи **Business Mode**:
   - BotFather → твой бот → Bot Settings → Business → Enable
3. Узнай свой ID у [@userinfobot](https://t.me/userinfobot)

### 2. Залей код на GitHub

```bash
git init
git add .
git commit -m "Business Logger Bot"
# Создай репозиторий на GitHub и запушь
git remote add origin https://github.com/ТВОЙ_ЮЗЕР/business-logger-bot.git
git push -u origin main
```

### 3. Создай сервис на Render

1. Зайди на [render.com](https://render.com) → Sign Up (через GitHub)
2. **New +** → **Web Service**
3. Подключи репозиторий
4. Настройки:

| Поле | Значение |
|------|----------|
| Name | `business-logger-bot` (или любое) |
| Runtime | `Python 3` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Instance Type | **Free** |

5. **Environment Variables** (добавь):

```
BOT_TOKEN=токен_от_BotFather
OWNER_ID=твой_telegram_id
API_SECRET=любая_случайная_строка_для_защиты
WEBAPP_URL=https://ИМЯ-СЕРВИСА.onrender.com
```

> `WEBAPP_URL` укажи **после** того, как Render выдаст ссылку (или сразу, если знаешь имя сервиса).

6. Нажми **Create Web Service**

### 4. Настрой бота

После деплоя Render даст URL вида:
`https://business-logger-bot-xxxx.onrender.com`

1. Убедись, что в Environment Variables стоит:
   ```
   WEBAPP_URL=https://business-logger-bot-xxxx.onrender.com
   ```
2. В @BotFather:
   - Bot Settings → Menu Button → Configure menu button
   - Или просто используй команду `/app` в боте
3. Подключи бота к Business:
   - Telegram → Настройки → Telegram Business → Чат-боты → добавить бота

### 5. Проверка

- Напиши боту `/start` (от своего аккаунта)
- Напиши `/app` — должна появиться кнопка Mini App
- Отправь себе тестовое сообщение через Business — оно должно сохраниться
- Удали сообщение — бот пришлёт тебе копию

---

## Важно про бесплатный план Render

- Сервис **засыпает** после ~15 минут бездействия
- Первый запрос после сна может занять 30–60 секунд
- Для бота это значит: polling может прерваться при долгом простое
- Решения:
  - Периодически пинговать `/health` (UptimeRobot бесплатно)
  - Или перейти на платный план ($7/мес)

**UptimeRobot** (рекомендуется):
1. Зарегистрируйся на uptimerobot.com
2. Add New Monitor → HTTP(s)
3. URL: `https://твой-сервис.onrender.com/health`
4. Interval: 5 minutes

---

## Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Инструкция + кнопка Mini App |
| `/app` | Открыть архив |
| `/stats` | Краткая статистика |

---

## Ограничения Telegram

| Что | Работает? |
|-----|-----------|
| Новые сообщения | ✅ |
| Правки | ✅ |
| Удаления | ✅ (только в Business) |
| Обычные медиа | ✅ |
| Кружки, голосовые | ✅ |
| View-once (исчезающие) | ⚠️ Скачивается только если бот успел до просмотра. Часто Telegram блокирует скачивание |

---

## Структура

```
business_logger_bot/
├── main.py           # FastAPI + запуск бота
├── config.py
├── database.py
├── bot/
│   ├── handlers.py   # business + команды
│   └── media.py      # скачивание медиа
├── api/
│   └── routes.py     # API для Mini App
├── webapp/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── media/            # скачанные файлы
├── requirements.txt
└── .env.example
```
