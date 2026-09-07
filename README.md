# JustHireMeAlready

Aplicación web para el seguimiento de candidaturas de empleo. Permite registrar, consultar, editar y filtrar las ofertas a las que te has postulado, con un panel visual del estado de cada proceso.

Proyecto personal desarrollado para reforzar habilidades full-stack y prácticas de seguridad en el desarrollo de APIs.

## Captura

![Panel de JustHireMeAlready](docs/dashboard.png)

## Características

- **CRUD completo** de candidaturas (crear, listar, editar, cambiar estado y borrar).
- **Borrado lógico**: las candidaturas no se eliminan físicamente, se marcan como borradas (preparado para sincronización futura entre dispositivos).
- **Dashboard** con contadores por estado (total, ofertas, entrevistas, rechazadas).
- **API REST** documentada automáticamente (Swagger UI).
- **Interfaz web** con tema oscuro, badges de estado por color y tabla filtrable.

## Enfoque de seguridad

Al estar orientado a un perfil de ciberseguridad, el proyecto aplica varias buenas prácticas de forma deliberada:

- **Validación de entrada en dos capas**: el modelo Pydantic (FastAPI) valida tipo y forma en la frontera de la API, y un `CHECK` en la base de datos actúa como última barrera. Ningún dato inválido llega a persistirse.
- **Consultas parametrizadas** en toda la capa de datos, evitando cualquier riesgo de inyección SQL.
- **CORS configurado con lista blanca** de orígenes, en lugar de permitir cualquier origen.
- **Identificadores UUID** generados en servidor, no expuestos al cliente para su manipulación.

## Stack tecnológico

- **Backend**: Python · FastAPI · SQLite
- **Frontend**: HTML · CSS · JavaScript (vanilla)
- **Servidor**: Uvicorn

## Arquitectura

El proyecto sigue una separación por capas:

- `backend/db.py` — capa de datos: todo el acceso a SQLite, aislado tras funciones. Único punto donde vive el SQL.
- `backend/app.py` — capa de API: expone los endpoints REST y valida la entrada.
- `frontend/` — interfaz web que consume la API vía `fetch`.

## Instalación y uso

Requisitos: Python 3.13+

```bash
# Clonar el repositorio
git clone https://github.com/ProbeSec/JustHireMeAlready.git
cd JustHireMeAlready

# Crear y activar el entorno virtual
python -m venv venv
.\venv\Scripts\activate        # Windows
# source venv/bin/activate     # Linux/Mac

# Instalar dependencias
pip install -r backend/requirements.txt

# Arrancar el backend (desde la carpeta backend/)
cd backend
uvicorn app:app --reload
```

La API quedará disponible en `http://127.0.0.1:8000` y su documentación interactiva en `http://127.0.0.1:8000/docs`.

Para el frontend, abrir `frontend/index.html` (por ejemplo con la extensión Live Server de VSCode).

## Estado del proyecto

En desarrollo activo. Funcionalidad principal completa; pendiente de despliegue y mejoras de interfaz responsive.