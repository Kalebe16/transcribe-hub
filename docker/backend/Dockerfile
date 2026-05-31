FROM python:3.14-slim

WORKDIR /app

RUN apt update \
    && apt install -y curl \
    && apt install -y file

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/transcribe_hub ./transcribe_hub

CMD ["sh", "-c", "python -m transcribe_hub"]
