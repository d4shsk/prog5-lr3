# Лабораторная работа 3. RPC, gRPC и Protobuf

Автор: Даниил Шарманов

Выполнил локально практику по Protocol Buffers и gRPC из ноутбука курса (адаптировано под запуск на Windows в отдельном виртуальном окружении). В репозитории есть как учебные примеры из частей 1-5, так и связка двух микросервисов из части 6 (`Recommendations` на gRPC и `Marketplace` на FastAPI) с тестами и файлами для Docker Compose.

## Структура репозитория

- `generate_protos.py` - генерация `*_pb2.py`, `*_pb2.pyi` и `*_pb2_grpc.py` из всех `.proto` файлов
- `requirements.txt` - зависимости для локального запуска
- `practice/` - локальные скрипты по частям 1-5 (Protobuf, бинарный формат и эволюция схем, `Greeter` с `SayMyName` и `SayGoodbye`, потоковый `Stats`, `LibraryService` с ошибками, метаданными, дедлайнами, `AddBooks`, reflection и `grpc.aio`)
- `microservices/protos/recommendations.proto` - общий контракт микросервисов (добавлено поле `exclude_ids`)
- `microservices/recommendations/` - внутренний gRPC-сервис (`recommendations.py`, `test_recommendations.py`, `Dockerfile`, `requirements.txt`)
- `microservices/marketplace/` - веб-сервис на FastAPI (`marketplace.py`, `test_marketplace_unit.py`, `test_marketplace_integration.py`, `Dockerfile`, `requirements.txt`)
- `microservices/compose.yaml` и `microservices/.dockerignore` - сборка и запуск сервисов через Docker Compose

## Локальное развертывание (Windows / PowerShell)

1. Создать виртуальное окружение и поставить зависимости:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Сгенерировать Python-модули из `.proto`:

```powershell
python generate_protos.py
```

После этого в `practice/` и в папках обоих микросервисов появятся `*_pb2.py`, `*_pb2.pyi` и `*_pb2_grpc.py`.

## Запуск микросервисов локально

В первом терминале запустить gRPC-сервис `Recommendations` (порт `50051`):

```powershell
cd microservices/recommendations
..\..\.venv\Scripts\python.exe recommendations.py
```

Во втором терминале запустить FastAPI-приложение `Marketplace` (на Windows порт `8000` бывает занят системой, поэтому запускал на `8080`):

```powershell
cd microservices/marketplace
$env:RECOMMENDATIONS_HOST = "localhost"
..\..\.venv\Scripts\python.exe -m uvicorn marketplace:app --host 127.0.0.1 --port 8080
```

После запуска доступны:
- главная HTML-страница: `http://127.0.0.1:8080/` (поддерживает параметр `?category=science_fiction`)
- REST API: `http://127.0.0.1:8080/api/v1/recommendations?user_id=1&category=science_fiction&max_results=2`
- документация OpenAPI (Swagger): `http://127.0.0.1:8080/docs`

### Проверка работы и тестов

Модульные тесты `Recommendations`:

```powershell
cd microservices/recommendations
..\..\.venv\Scripts\pytest.exe -v
```

```text
test_recommendations.py::test_recommend_returns_requested_number PASSED
test_recommendations.py::test_recommend_is_limited_by_catalog_size PASSED
test_recommendations.py::test_recommend_respects_exclude_ids PASSED
test_recommendations.py::test_errors[1-0-StatusCode.INVALID_ARGUMENT] PASSED
test_recommendations.py::test_errors[0-1-StatusCode.INVALID_ARGUMENT] PASSED
test_recommendations.py::test_errors[99-1-StatusCode.NOT_FOUND] PASSED
6 passed in 0.16s
```

Модульные и интеграционные тесты `Marketplace`:

```powershell
cd microservices/marketplace
..\..\.venv\Scripts\pytest.exe -v test_marketplace_unit.py
$env:MARKETPLACE_URL = "http://127.0.0.1:8080"
..\..\.venv\Scripts\pytest.exe -v test_marketplace_integration.py
```

```text
test_marketplace_unit.py::test_fetch_recommendations_invalid_argument_returns_400 PASSED
test_marketplace_unit.py::test_fetch_recommendations_unavailable_returns_503 PASSED
2 passed in 0.49s

test_marketplace_integration.py::test_homepage_renders_three_books PASSED
test_marketplace_integration.py::test_homepage_accepts_category PASSED
test_marketplace_integration.py::test_api_returns_recommendations PASSED
test_marketplace_integration.py::test_api_validation_error_422 PASSED
4 passed in 0.12s
```

Проверка запроса с `exclude_ids=5` и поведения при остановке `Recommendations`:

```text
REST 200: 200 [{'id': 6, 'title': "Ender's Game"}, {'id': 7, 'title': 'Dune'}]
After stop recommendations: 503 {'detail': 'Recommendations service is unavailable'}
```

## Запуск через Docker Compose

Все файлы для контейнеризации лежат в `microservices/`. Внутри `Dockerfile` код из `protos/recommendations.proto` генерируется во время сборки образа, а локальные `*_pb2*.py` исключены через `.dockerignore`.

```powershell
cd microservices
docker compose up --build -d
docker compose ps
docker compose exec recommendations pytest -q
docker compose exec marketplace pytest -q test_marketplace_integration.py
docker compose down
```

По умолчанию `compose.yaml` пробрасывает `127.0.0.1:8080 -> 8000` (можно переопределить через переменную окружения `MARKETPLACE_PORT`).

## Результаты практических частей 1-5 (`practice/`)

1. Сериализация и сравнение с JSON (`python practice/protobuf_demo.py`):

```text
Book serialized: 99 bytes, restored equals original: True
Single message size: protobuf=99 bytes, json=238 bytes
1000 books: protobuf=49566 bytes, json=152597 bytes (x3.1)
Dump: protobuf 0.115 ms, json 0.938 ms
Load: protobuf 0.244 ms, json 0.879 ms

Encoding demo:
a = 150                   3 bytes: 08 96 01
a = 300                   3 bytes: 08 ac 02
negative = -1 (int32)    11 bytes: 18 ff ff ff ff ff ff ff ff ff 01
zigzag = -1 (sint32)      2 bytes: 20 01
nums = [1, 2, 300]        6 bytes: 2a 04 01 02 ac 02

Schema evolution:
v1 preserves unknown email field: True
v2 reads v1: 2 Bob ''
```

2. `Greeter` (`greeter_server.py` + `greeter_client.py`, включая `SayMyName` и `SayGoodbye`):

```text
Hello, you!
Hello again, you!
- You're Heisenberg.
- You're goddamn right.
Goodbye, you!
```

3. Потоковые вызовы (`stats_server.py` + `stats_client.py`):

```text
Countdown: [4, 3, 2, 1, 0]
Sum: total=16.5, count=4
RunningAverage: [(1, 10.0), (2, 15.0), (3, 20.0), (4, 25.0)]
Expected error: INVALID_ARGUMENT - start must be >= 0
```

4. `LibraryService` (`library_server.py` + `library_client.py` - метаданные, статусы, дедлайны, `AddBooks` и асинхронный `grpc.aio`):

```text
GetBook: Solaris - Stanislaw Lem
Trailing metadata: {'x-request-id': 'req-42', 'x-served-by': 'library-1'}
GetBook id=999: NOT_FOUND - Book 999 not found
GetBook id=0: INVALID_ARGUMENT - id must be positive
ListBooks (FICTION): ['1:Solaris', '4:Roadside Picnic']
BuildReport (no_token): UNAUTHENTICATED
BuildReport (short_deadline): DEADLINE_EXCEEDED
BuildReport (ok): total=4, {'GENRE_HISTORY': 1, 'GENRE_FICTION': 2, 'GENRE_SCIENCE': 1}
AddBooks: total=6, {'GENRE_HISTORY': 2, 'GENRE_FICTION': 3, 'GENRE_SCIENCE': 1}
async id=1: Solaris
async id=2: A Brief History of Time
async id=5: Dune
async id=42: NOT_FOUND
```

## Скриншоты

![Запуск сервисов в Docker Compose и тесты в контейнерах](screenshots/docker_compose.png)
![Главная страница Marketplace](screenshots/homepage.png)
![Документация OpenAPI (Swagger) и ответ API](screenshots/swagger.png)
