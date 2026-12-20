# LLM Summarizer

Сервис краткой суммаризации текстов с использованием LLM (GigaChat).

## Возможности

- Суммаризация текста в 3–5 пунктов через LLM
- In-memory кэш с настраиваемым TTL (избегает дублирующих вызовов)
- Fallback-ответ при недоступности LLM
- Поддержка GigaChat (OAuth)
- Логирование всех этапов пайплайна

## Быстрый старт

```bash
# 1. Установите зависимости
pip install -r requirements.txt

# 2. Скопируйте и настройте .env
cp .env.example .env

# 3. Заполните LLM_API_KEY в .env
#    - GIGACHAT_USE_OAUTH=true
#    - LLM_BASE_URL = https://gigachat.devices.aisber.sberdevices.ru/api/v1

# 4. Запустите сервер
uvicorn main:app --reload
```

Сервер доступен по адресу: `http://localhost:8000`

## API

### POST /summarize

Суммаризация текста.

**Request body:**

```json
{
  "text": "Длинный текст для суммаризации..."
}
```

**Response (200):**

```json
{
  "summary": "- Пункт 1\n- Пункт 2\n- Пункт 3",
  "cached": false,
  "fallback": false
}
```

**Примеры curl:**

```bash
# Успешный запрос
curl -X POST http://localhost:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"text": "Это длинный текст для демонстрации работы сервиса суммаризации. Он содержит достаточно информации для формирования краткого резюме."}'

# Ошибка валидации (текст слишком короткий)
curl -X POST http://localhost:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"text": "Короткий"}'

# Повторный запрос (cache hit)
curl -X POST http://localhost:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"text": "Это длинный текст для демонстрации работы сервиса суммаризации. Он содержит достаточно информации для формирования краткого резюме."}'
# cached: true
```

### GET /health

Проверка работоспособности сервиса.

```bash
curl http://localhost:8000/health
# {"status": "ok"}
```

## Переменные окружения

| Переменная | По умолчанию | Описание |
|---|---|---|
| `LLM_API_KEY` | (пусто) | API-ключ для аутентификации |
| `LLM_BASE_URL` | `https://gigachat.devices.aisber.sberdevices.ru/api/v1` | Базовый URL GigaChat API |
| `LLM_MODEL` | `gigachat` | Имя модели |
| `LLM_TIMEOUT` | `30` | Таймаут запроса (сек) |
| `GIGACHAT_USE_OAUTH` | `false` | Включить GigaChat OAuth-режим |
| `GIGACHAT_TOKEN_URL` | `https://ngw.ru/ssoaas/api/v1/auth` | URL для получения OAuth-токена |
| `GIGACHAT_SCOPE` | `PERS:BASICS` | Область действия токена |
| `CACHE_TTL_SECONDS` | `300` | Время жизни кэша (сек) |
| `LOG_LEVEL` | `INFO` | Уровень логирования |

## Настройка GigaChat

1. Получите API-ключ в личном кабинете GigaChat.
2. В `.env`:

```env
LLM_API_KEY=ваш_ключ
GIGACHAT_USE_OAUTH=true
LLM_BASE_URL=https://gigachat.devices.aisber.sberdevices.ru/api/v1
LLM_MODEL=gigachat
```

3. Сервис автоматически получит OAuth-токен и кэширует его до истечения срока.

## Тесты

```bash
pytest tests/ -v
```

## Архитектура

```
api/         — HTTP-слой (FastAPI), маршруты и валидация
services/    — бизнес-логика (кэш → LLM → постобработка)
llm/         — клиент LLM (промпт, HTTP, ошибки)
config/      — конфигурация через переменные окружения
tests/       — pytest-тесты
```

## Пошаговый запуск

1. **Установите зависимости**
   ```bash
   pip install -r requirements.txt
   ```

2. **Скопируйте и настройте окружение**
   ```bash
   cp .env.example .env
   ```

3. **Заполните API-ключ в `.env`**
   Откройте `.env` и укажите:
   - `LLM_API_KEY` — ваш ключ GigaChat
   - `GIGACHAT_USE_OAUTH=true` — включение OAuth-режима

4. **Запустите сервер**
   ```bash
   uvicorn main:app --reload
   ```

5. **Откройте документацию API**
   Перейдите в браузере: `http://localhost:8000/docs`

## Чек-лист соответствия требованиям

- [x] **API (FastAPI)** — эндпоинт `POST /summarize`, валидация (10–10000 символов), возврат 422 при ошибке
- [x] **Выходной JSON** — `summary`, `cached`, `fallback`
- [x] **LLM-модуль** — httpx с таймаутом, system+user промпт, обработка таймаутов и HTTP-ошибок, кастомное исключение `LLMError`
- [x] **GigaChat OAuth** — автоматическое получение и кэширование токена
- [x] **Бизнес-логика** — кэш в памяти (SHA-256, TTL), fallback при ошибке LLM, постобработка (strip, лимит 2000 символов)
- [x] **Конфигурация** — переменные окружения через pydantic-settings, никаких хардкодов
- [x] **Логирование** — стандартный logging, формат `%(asctime)s %(levelname)s %(name)s %(message)s`
- [x] **Тесты** — 8 тестов pytest: валидация, успешный запрос, кэш, fallback, health
- [x] **CI (GitHub Actions)** — ruff + pytest на push/PR
- [x] **Безопасность** — `.env` в `.gitignore`, `.env.example` без ключей
- [x] **Типизация** — type hints везде, Python 3.9+
- [x] **Запуск** — `uvicorn main:app --reload`


