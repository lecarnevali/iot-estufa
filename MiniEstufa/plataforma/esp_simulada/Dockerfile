# A caixa inteira em software, nos mesmos topicos do firmware
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir paho-mqtt==2.1.0
COPY esp_simulada.py ./
CMD ["python", "-u", "esp_simulada.py"]
