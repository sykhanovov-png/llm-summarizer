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
#    - LLM_BASE_URL = https://gigachat.devices.sberbank.ru/api/v1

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
| `LLM_BASE_URL` | `https://gigachat.devices.sberbank.ru/api/v1` | Базовый URL GigaChat API |
| `LLM_MODEL` | `GigaChat` | Имя модели (GigaChat, GigaChat-Plus, GigaChat-Pro, GigaChat-Max) |
| `LLM_TIMEOUT` | `30` | Таймаут запроса (сек) |
| `GIGACHAT_USE_OAUTH` | `false` | Включить GigaChat OAuth-режим |
| `GIGACHAT_TOKEN_URL` | `https://ngw.devices.sberbank.ru:9443/api/v2/oauth` | URL для получения OAuth-токена |
| `GIGACHAT_SCOPE` | `GIGACHAT_API_PERS` | Область действия токена |
| `GIGACHAT_CLIENT_ID` | (пусто) | Client ID для HTTP Basic OAuth (опционально) |
| `GIGACHAT_CLIENT_SECRET` | (пусто) | Client Secret для HTTP Basic OAuth (опционально) |
| `CACHE_TTL_SECONDS` | `300` | Время жизни кэша (сек) |
| `CACHE_MAX_SIZE` | `1000` | Максимум записей в in-memory кэше |
| `LOG_LEVEL` | `INFO` | Уровень логирования |

### Локальные переопределения (`local.env`)

Помимо `.env`, приложение загружает файл `local.env` (если он существует) —
значения из него имеют **приоритет** над `.env`. Это позволяет локально
скорректировать параметры (например, `LLM_BASE_URL` и `LLM_MODEL`) без правки
основного `.env`. Если значения в `local.env` больше не нужны — удалите файл.

## Настройка GigaChat

1. Получите API-ключ в личном кабинете GigaChat.
2. В `.env`:

```env
LLM_API_KEY=ваш_ключ
GIGACHAT_USE_OAUTH=true
LLM_BASE_URL=https://gigachat.devices.sberbank.ru/api/v1
LLM_MODEL=GigaChat
```

3. Сервис автоматически получит OAuth-токен и кэширует его до истечения срока
   (с запасом 60 секунд). Запрос токена выполняется потокобезопасно.

При использовании официального GigaChat OAuth задайте также client credentials —
тогда токен будет запрашиваться через HTTP Basic auth (`base64(client_id:client_secret)`),
тело запроса отправляется как `application/x-www-form-urlencoded`, а в заголовки
добавляется `RqUID`:

```env
GIGACHAT_CLIENT_ID=ваш_client_id
GIGACHAT_CLIENT_SECRET=ваш_client_secret
GIGACHAT_SCOPE=GIGACHAT_API_PERS
```

Если credentials не заданы, в заголовке `Authorization` отправляется `Bearer <LLM_API_KEY>`
(режим совместимости с кастомными прокси).

## Тесты

```bash
# Установите dev-зависимости (pytest, ruff) и запустите тесты
pip install -r requirements-dev.txt
pytest tests/ -v
```

Рекомендуется использовать локальное виртуальное окружение `.venv` — его
автоматически подхватывает IDE (VS Code / Pylance), а путь к нему закреплён в
`pyrightconfig.json`:

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest tests/ -v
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
- [x] **GigaChat OAuth** — автоматическое получение и кэширование токена (HTTP Basic + form-urlencoded + `RqUID`, потокобезопасно)
- [x] **Бизнес-логика** — ограниченный in-memory кэш (SHA-256, TTL, LRU-вытеснение, потокобезопасный), fallback при ошибке LLM, постобработка (strip, лимит 2000 символов)
- [x] **Конфигурация** — переменные окружения через pydantic-settings, никаких хардкодов
- [x] **Логирование** — стандартный logging, формат `%(asctime)s %(levelname)s %(name)s %(message)s`
- [x] **Тесты** — pytest: валидация, успешный запрос, реальная логика кэша, fallback, health
- [x] **CI (GitHub Actions)** — ruff + pytest на push/PR, матрица Python 3.10–3.12
- [x] **Безопасность** — `.env` в `.gitignore`, `.env.example` без ключей
- [x] **Типизация** — type hints везде, Python 3.10+
- [x] **Запуск** — `uvicorn main:app --reload`

## Скриншоты

![](images/0_zapusk_0.png)
![](images/0_zapusk_1.png)
![](images/0_zapusk_2.png)
![](images/1_health_0.png)
![](images/2_Swagger%20UI_0.png)
![](images/3_validaciya_0.png)
![](images/4_cache_0.png)
![](images/5_0.png)
![](images/5_1.png)
![](images/6_0.png)
![](images/7_0.png)
![](images/8_0.png)
![](images/9_0.png)