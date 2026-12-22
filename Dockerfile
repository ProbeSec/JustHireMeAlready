FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# Carpeta donde vivirá la base de datos (se montará como volumen)
# El proceso no corre como root. El volumen nuevo hereda el propietario de esta carpeta
ARG JHMA_UID=10642
RUN mkdir -p /app/data && chown ${JHMA_UID}:${JHMA_UID} /app/data
# Le decimos a la app que use esa ruta para la BD (la lee os.getenv en db.py)
ENV DB_PATH=/app/data/candidaturas.db

WORKDIR /app/backend
ENV PYTHONDONTWRITEBYTECODE=1
USER ${JHMA_UID}:${JHMA_UID}
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]