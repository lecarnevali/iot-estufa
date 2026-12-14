# Gemeo digital + controle + pagina (so biblioteca padrao)
FROM python:3.12-slim
WORKDIR /app
COPY app.py ./
COPY web ./web
EXPOSE 5000
CMD ["python", "-u", "app.py"]
