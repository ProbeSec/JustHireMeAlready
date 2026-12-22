# JustHireMeAlready

App web para seguir las ofertas de empleo a las que me he apuntado. Guardo cada candidatura con su empresa, puesto, fecha, portal, enlace, ubicación y modalidad, y voy cambiando su estado según avanza: enviada, contactado, entrevista, oferta, rechazada o pendiente.

Es un proyecto personal, hecho sobre todo por diversión y para aprender. No pretende ser un producto: lo uso yo, para mi propia búsqueda de trabajo.

## Captura

![Panel de JustHireMeAlready](docs/dashboard.png)

## Qué hace

- **CRUD completo** de candidaturas: crear, listar, editar, cambiar estado y borrar.
- **Borrado lógico**: las candidaturas no se borran de verdad, se marcan como eliminadas. Así queda todo listo para una futura sincronización entre dispositivos.
- **Panel** con contadores: total, ofertas, entrevistas y rechazadas de un vistazo. Al pulsar el de un estado se filtra el listado.
- **Búsqueda por empresa**, sin distinguir mayúsculas ni tildes.
- **API REST** con documentación interactiva automática (Swagger UI).
- **Interfaz** con tema oscuro y listado en tarjetas, también adaptada a móvil. El estado se cambia desde la propia tarjeta y el borrado pide confirmación.

## Cómo se hizo

Este proyecto tiene dos etapas, y la segunda la hice con un agente de IA a propósito, para aprender a trabajar con uno.

- **La base, hecha por mí (septiembre de 2026):** el diseño, la capa de datos con SQLite, la API con FastAPI, la primera interfaz y el Dockerfile inicial.
- **La ampliación, con Claude Code (diciembre de 2026):** el agente escribió el código de la validación, las pruebas, el rediseño, la vista móvil, el servidor MCP y la configuración del despliegue. Yo decidí qué hacer, probé los cambios y desplegué la app en mi servidor.

Un ejemplo de lo que aprendí: el agente detectó un XSS almacenado en la tabla. Lo reproduje, se corrigió pintando los datos como texto en vez de como HTML, y comprobé que ya no se ejecutaba.

## El lado de seguridad

Como voy hacia ciberseguridad, quise cuidar este apartado a propósito:

- **Validación en la API** (Pydantic): empresa y puesto obligatorios, longitud máxima en los textos, fecha real, enlaces solo `http://` o `https://`, y estado, portal y modalidad limitados a las opciones de los desplegables. Lo que no cumple se rechaza con un 422. La base de datos repite la comprobación del estado con un `CHECK`.
- **Datos pintados como texto**, nunca como HTML, y enlaces solo si son `http` o `https`.
- **Consultas parametrizadas** en toda la capa de datos: cero hueco para inyección SQL.
- **Mismo origen**: la API sirve la interfaz. La lista blanca de CORS solo admite `http://127.0.0.1:5500`.
- **UUIDs generados en el servidor**, para que el cliente no pueda trastear con los identificadores.

## Con qué está hecho

- **Backend**: Python · FastAPI · SQLite
- **Frontend**: HTML · CSS · JavaScript (vanilla, sin frameworks)
- **Servidor**: Uvicorn
- **Despliegue**: Docker Compose

## Cómo está montado

Separado por capas, cada una a lo suyo:

- `backend/db.py` — la capa de datos. Todo el SQL vive aquí y solo aquí, escondido tras funciones.
- `backend/app.py` — la API. Expone los endpoints, valida lo que entra y sirve el frontend.
- `frontend/` — la interfaz, que habla con la API por `fetch`.
- `mcp_server/` — el servidor MCP para usar la app desde Claude.
- `tests/` — las pruebas de la API.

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

La app se abre en `http://127.0.0.1:8000/` y la documentación de la API en `http://127.0.0.1:8000/docs`. El frontend lo sirve el propio backend: no hay que abrir `index.html` aparte.

Las pruebas de la API usan una base de datos temporal. Desde la raíz del repo:

```bash
python -m unittest discover tests
```

Para desplegarla con Docker en un servidor propio, sigue la [guía de despliegue](docs/despliegue.md).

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

En uso. Está desplegada en un servidor propio con Docker y solo es accesible desde mi red privada (Tailscale), porque no tiene inicio de sesión.