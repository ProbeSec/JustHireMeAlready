from fastapi import FastAPI
from pydantic import BaseModel
from enum import Enum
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

class CandidaturaNueva(BaseModel):
    estado: EstadoEnum
    fecha_peticion: str
    empresa: str
    puesto: str
    link_oferta: str
    portal: str
    ubicacion: str
    modalidad: str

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
    return db.get_by_id(id)

@app.put("/candidaturas/{id}")
def editar_candidatura_estado(id: str, datos: EstadoUpdate):
    db.update_estado(id, datos.estado)
    return {"mensaje": "Candidatura modificada"}

@app.patch("/candidaturas/{id}")
def editar_candidatura_completa(id: str, datos: CandidaturaNueva):
    db.update_candidatura(id, datos.estado, datos.fecha_peticion, datos.empresa,
                          datos.puesto, datos.link_oferta, datos.portal,
                          datos.ubicacion, datos.modalidad)
    return {"mensaje": "Candidatura modificada totalmente"}

@app.delete("/candidaturas/{id}")
def borrar_candidatura(id: str):
    db.soft_delete_candidatura(id)
    return {"mensaje": "Candidatura eliminada"}

# StaticFiles al final: sirve el frontend. Es "atrapa-todo", por eso va tras los endpoints.
app.mount("/", StaticFiles(directory="../frontend", html=True), name="static")