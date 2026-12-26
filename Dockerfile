FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY debate_bot.py .
ENV PYTHONUNBUFFERED=1
CMD ["python", "debate_bot.py"]
