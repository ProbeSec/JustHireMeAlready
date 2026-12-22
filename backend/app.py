from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints, field_validator
from enum import Enum
from datetime import date
from typing import Annotated
import db
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# --- MODELOS DE DATOS ---
class EstadoEnum(str, Enum):
    enviada = "enviada"
    contactado = "contactado"
    entrevista = "entrevista"
    oferta = "oferta"
    rechazada = "rechazada"
    pendiente = "pendiente"

# Valores admitidos (los mismos que los desplegables de index.html); vacío = sin especificar
PORTALES = ("", "LinkedIn", "InfoJobs", "Indeed", "TecnoEmpleo", "Web de la empresa", "Otro")
MODALIDADES = ("", "Remoto", "Híbrido", "Presencial")

# Longitud máxima, contada después de recortar los espacios
MAX_TEXTO = 100
MAX_LINK = 2000

# Texto obligatorio: se recortan los espacios y no puede quedar vacío
TextoObligatorio = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TEXTO)]
# Texto opcional: puede quedar vacío (el frontend muestra un comodín)
TextoOpcional = Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAX_TEXTO)]
TextoLink = Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAX_LINK)]

class CandidaturaNueva(BaseModel):
    estado: EstadoEnum
    fecha_peticion: str
    empresa: TextoObligatorio
    puesto: TextoObligatorio
    link_oferta: TextoLink
    portal: TextoOpcional
    ubicacion: TextoOpcional
    modalidad: TextoOpcional

    @field_validator("fecha_peticion")
    @classmethod
    def validar_fecha(cls, valor):
        return date.fromisoformat(valor).isoformat()   # falla si no es una fecha real

    @field_validator("link_oferta")
    @classmethod
    def validar_link(cls, valor):
        if valor and not valor.lower().startswith(("http://", "https://")):
            raise ValueError("el link debe empezar por http:// o https://")
        return valor

    @field_validator("portal")
    @classmethod
    def validar_portal(cls, valor):
        if valor not in PORTALES:
            raise ValueError("el portal debe ser uno de: " + ", ".join(PORTALES[1:]) + " (o vacío)")
        return valor

    @field_validator("modalidad")
    @classmethod
    def validar_modalidad(cls, valor):
        if valor not in MODALIDADES:
            raise ValueError("la modalidad debe ser una de: " + ", ".join(MODALIDADES[1:]) + " (o vacía)")
        return valor

class EstadoUpdate(BaseModel):
    estado: EstadoEnum


app = FastAPI()

db.init_db()   # ← crea la tabla si no existe, al arrancar la app

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def no_encontrada():
    return HTTPException(status_code=404, detail="Candidatura no encontrada")

# --- ENDPOINTS ---
# (el endpoint home se ha eliminado: ahora la raíz "/" la sirve StaticFiles con index.html)

@app.get("/candidaturas")
def listar_candidaturas():
    return db.get_all()

@app.post("/candidaturas")
def crear_candidatura(candidatura: CandidaturaNueva):
    db.add_candidatura(candidatura.estado, candidatura.fecha_peticion, candidatura.empresa,
                       candidatura.puesto, candidatura.link_oferta, candidatura.portal,
                       candidatura.ubicacion, candidatura.modalidad)
    return {"mensaje": "Candidatura añadida"}

@app.get("/candidaturas/{id}")
def buscar_candidatura(id: str):
    candidatura = db.get_by_id(id)
    if candidatura is None:
        raise no_encontrada()
    return candidatura

@app.put("/candidaturas/{id}")
def editar_candidatura_estado(id: str, datos: EstadoUpdate):
    if not db.update_estado(id, datos.estado):
        raise no_encontrada()
    return {"mensaje": "Candidatura modificada"}

@app.patch("/candidaturas/{id}")
def editar_candidatura_completa(id: str, datos: CandidaturaNueva):
    if not db.update_candidatura(id, datos.estado, datos.fecha_peticion, datos.empresa,
                                 datos.puesto, datos.link_oferta, datos.portal,
                                 datos.ubicacion, datos.modalidad):
        raise no_encontrada()
    return {"mensaje": "Candidatura modificada totalmente"}

@app.delete("/candidaturas/{id}")
def borrar_candidatura(id: str):
    if not db.soft_delete_candidatura(id):
        raise no_encontrada()
    return {"mensaje": "Candidatura eliminada"}

# StaticFiles al final: sirve el frontend. Es "atrapa-todo", por eso va tras los endpoints.
app.mount("/", StaticFiles(directory="../frontend", html=True), name="static")