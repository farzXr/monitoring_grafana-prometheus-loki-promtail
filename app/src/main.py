from fastapi import FastAPI, Response
from prometheus_client import Counter, Histogram, generate_latest
import time
import random
import logging

# Настраиваем логирование
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("../logs/main.log"),  # Пишем в файл
        logging.StreamHandler()           # И выводим в консоль
    ]
)
logger = logging.getLogger("app")

app = FastAPI()

# Создаем метрики Prometheus
REQUEST_COUNT = Counter('http_requests_total', 'Всего HTTP запросов', ['method', 'endpoint'])
REQUEST_DURATION = Histogram('http_request_duration_seconds', 'Длительность HTTP запроса')


@app.get("/")
def hello():
    # Логируем и возвращаем ответ
    logger.info("Главная страница")
    return {"message": "Hello World"}


@app.get("/random")
def random_number():
    number = random.randint(1, 10)

    if number == 1:
        logger.error("Ошибка в /random")
        raise ValueError("Случайная ошибка!")

    logger.info(f"Число: {number}")
    return {"number": number}


# Endpoint для Prometheus чтобы забрать метрики
@app.get("/metrics")
def get_metrics():
    return Response(generate_latest(), media_type="text/plain")


# Middleware для автоматического сбора метрик
@app.middleware("http")
async def collect_metrics(request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time

    # Собираем метрики
    REQUEST_COUNT.labels(method=request.method, endpoint=request.url.path).inc()
    REQUEST_DURATION.observe(duration)

    # Логируем
    logger.info(f"{request.method} {request.url.path} - {response.status_code} - {duration:.3f}сек")

    return response


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)