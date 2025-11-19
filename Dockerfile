FROM python:3.10-slim

WORKDIR /app

# system deps for ffmpeg if needed (transcoding)
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_RUN_HOST=0.0.0.0
ENV FLASK_RUN_PORT=5000

CMD ["gunicorn", "-b", "0.0.0.0:5000", "app:app"]
