# JustHireMeAlready

App web para llevar el control de mis candidaturas de empleo. Registro las ofertas a las que me postulo, en qué estado está cada una, y las voy siguiendo desde un panel visual sin perderme entre mil correos y pestañas.

Proyecto personal para practicar desarrollo full-stack y, de paso, aplicar buenas prácticas de seguridad en una API real.

## Captura

![Panel de JustHireMeAlready](docs/dashboard.png)

## Qué hace

- **CRUD completo** de candidaturas: crear, listar, editar, cambiar estado y borrar.
- **Borrado lógico**: las candidaturas no se borran de verdad, se marcan como eliminadas. Así queda todo listo para una futura sincronización entre dispositivos.
- **Panel** con contadores por estado: total, ofertas, entrevistas y rechazadas de un vistazo.
- **API REST** con documentación interactiva automática (Swagger UI).
- **Interfaz** con tema oscuro, estados con badges de color y tabla filtrable.

## El lado de seguridad

Como voy hacia ciberseguridad, quise cuidar este apartado a propósito:

- **Validación en dos capas**: FastAPI (con Pydantic) filtra tipo y formato en la puerta de la API, y un `CHECK` en la base de datos hace de última barrera. Si un dato no es válido, no llega a guardarse ni de casualidad.
- **Consultas parametrizadas** en toda la capa de datos: cero hueco para inyección SQL.
- **CORS con lista blanca** de orígenes concretos, nada de abrir la API a todo el mundo.
- **UUIDs generados en el servidor**, para que el cliente no pueda trastear con los identificadores.

## Con qué está hecho

- **Backend**: Python · FastAPI · SQLite
- **Frontend**: HTML · CSS · JavaScript (vanilla, sin frameworks)
- **Servidor**: Uvicorn

## Cómo está montado

Separado por capas, cada una a lo suyo:

- `backend/db.py` — la capa de datos. Todo el SQL vive aquí y solo aquí, escondido tras funciones.
- `backend/app.py` — la API. Expone los endpoints y valida lo que entra.
- `frontend/` — la interfaz, que habla con la API por `fetch`.

## Cómo arrancarlo

Necesitas Python 3.13 o superior.

```bash
# Clona el repo
git clone https://github.com/ProbeSec/JustHireMeAlready.git
cd JustHireMeAlready

# Crea y activa el entorno virtual
python -m venv venv
.\venv\Scripts\activate        # Windows
# source venv/bin/activate     # Linux/Mac

# Instala las dependencias
pip install -r backend/requirements.txt

# Arranca el backend (desde la carpeta backend/)
cd backend
uvicorn app:app --reload
```

La API se queda en `http://127.0.0.1:8000` y su documentación en `http://127.0.0.1:8000/docs`.

Para el frontend, abre `frontend/index.html` (por ejemplo con la extensión Live Server de VSCode).

## Usarlo con Claude (MCP)

`mcp_server/server.py` es un servidor MCP local (stdio) para listar, ver, añadir, editar, cambiar de estado y eliminar candidaturas desde Claude. Usa la API HTTP, así que **la app tiene que estar arrancada**. La URL se indica en la variable de entorno `JHMA_API_URL` (obligatoria).

```bash
# Con el entorno virtual activado, desde la raíz del repo
pip install -r mcp_server/requirements.txt
python -m unittest discover mcp_server   # pruebas
```

**Claude Code** (PowerShell, desde la raíz del repo):

```powershell
claude mcp add --scope user --env JHMA_API_URL=http://127.0.0.1:8000 --transport stdio justhiremealready -- "$PWD\venv\Scripts\python.exe" "$PWD\mcp_server\server.py"
```

**Claude Desktop** (Ajustes → Desarrollador → Editar configuración), con tus rutas absolutas:

```json
{
  "mcpServers": {
    "justhiremealready": {
      "command": "C:\\ruta\\al\\repo\\venv\\Scripts\\python.exe",
      "args": ["C:\\ruta\\al\\repo\\mcp_server\\server.py"],
      "env": { "JHMA_API_URL": "http://127.0.0.1:8000" }
    }
  }
}
```

Ten en cuenta que las candidaturas que Claude consulte se envían a Anthropic como parte de la conversación.

## Estado

En desarrollo. Lo esencial ya funciona y la app está desplegada en un VPS privado; queda pulir la interfaz para móvil.