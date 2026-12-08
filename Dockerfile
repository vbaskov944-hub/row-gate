FROM python:3.12-slim
WORKDIR /app
COPY row_gate/ row_gate/
COPY static/ static/
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "row_gate.server", "--host", "0.0.0.0"]
