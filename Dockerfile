FROM python:3.12-slim

# Не создавать .pyc, не буферизовать stdout — чтобы логи сразу шли в docker
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Сначала зависимости — кэш слоёв эффективнее
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Потом исходники
COPY . .

CMD ["python", "-m", "src.main"]
