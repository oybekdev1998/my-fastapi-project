# my-fastapi-project

Два микросервиса на FastAPI с хранением данных в SQLite:

| Сервис | Папка | Порт (Docker) | Документация |
|---|---|---|---|
| ToDo-сервис (CRUD задач) | `todo_app/` | 8000 | http://localhost:8000/docs |
| Сервис коротких ссылок | `shorturl_app/` | 8001 | http://localhost:8001/docs |

База данных каждого сервиса лежит в `/app/data` внутри контейнера (`todo.db` / `shorturl.db`). Эта папка подключается как именованный том, поэтому данные сохраняются после перезапуска и пересоздания контейнера. Таблицы создаются автоматически при старте.

## Эндпоинты

**ToDo-сервис**
- `POST /items`: создать задачу `{"title": "...", "description": "...", "completed": false}`
- `GET /items`: список задач
- `GET /items/{item_id}`: задача по ID
- `PUT /items/{item_id}`: обновить задачу (можно передать только изменяемые поля)
- `DELETE /items/{item_id}`: удалить задачу

**Сервис коротких ссылок**
- `POST /shorten`: `{"url": "https://..."}` → `{"short_id", "short_url", "full_url"}`
- `GET /{short_id}`: редирект (307) на полный URL
- `GET /stats/{short_id}`: JSON с полным URL, датой создания и числом переходов

## Клонирование

```bash
git clone https://github.com/oybekdev1998/my-fastapi-project.git
cd my-fastapi-project
```

## Локальный запуск (без Docker)

```bash
cd todo_app            # или shorturl_app
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
База создаётся в `./data/`.

## Запуск через Docker

```bash
docker volume create todo_data
docker volume create shorturl_data

docker build -t oybekdev1998/todo-service:latest todo_app/
docker build -t oybekdev1998/shorturl-service:latest shorturl_app/

docker run -d -p 8000:80 -v todo_data:/app/data oybekdev1998/todo-service:latest
docker run -d -p 8001:80 -v shorturl_data:/app/data oybekdev1998/shorturl-service:latest
```

Или готовые образы с Docker Hub:
```bash
docker run -d -p 8000:80 -v todo_data:/app/data oybekdev1998/todo-service:latest
docker run -d -p 8001:80 -v shorturl_data:/app/data oybekdev1998/shorturl-service:latest
```

## Проверка через curl

```bash
# ToDo
curl -X POST http://localhost:8000/items -H "Content-Type: application/json" -d '{"title":"Купить хлеб"}'
curl http://localhost:8000/items
curl -X PUT http://localhost:8000/items/1 -H "Content-Type: application/json" -d '{"completed":true}'
curl -X DELETE http://localhost:8000/items/1

# Short URL
curl -X POST http://localhost:8001/shorten -H "Content-Type: application/json" -d '{"url":"https://github.com"}'
curl -i http://localhost:8001/<short_id>
curl http://localhost:8001/stats/<short_id>
```

Чтобы проверить сохранение данных: `docker restart <container_id>`, затем снова `GET /items` или `GET /stats/{short_id}`.

## Docker Hub

- https://hub.docker.com/r/oybekdev1998/todo-service
- https://hub.docker.com/r/oybekdev1998/shorturl-service
