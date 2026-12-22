"""Pruebas de la API con una base de datos temporal y datos inventados.

Desde la raíz del repo:  python -m unittest discover tests
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

BACKEND = os.path.join(os.path.dirname(__file__), "..", "backend")

VALIDA = {
    "estado": "enviada",
    "fecha_peticion": "2026-12-01",
    "empresa": "Empresa Inventada",
    "puesto": "Analista de Pruebas",
    "link_oferta": "https://example.com/oferta",
    "portal": "LinkedIn",
    "ubicacion": "Ciudad Ficticia",
    "modalidad": "Remoto",
}


class PruebasApi(unittest.TestCase):
    def setUp(self):
        # Cada prueba arranca la API con su propia base de datos vacía
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            puerto = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{puerto}"
        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app:app", "--port", str(puerto), "--log-level", "warning"],
            cwd=BACKEND,
            env={**os.environ, "DB_PATH": os.path.join(carpeta.name, "prueba.db")},
        )
        # Se ejecutan en orden inverso: parar, esperar y después borrar la carpeta
        self.addCleanup(api.wait)
        self.addCleanup(api.terminate)

        limite = time.monotonic() + 15
        while True:
            try:
                self.pedir("GET", "/candidaturas")
                break
            except urllib.error.URLError:
                if api.poll() is not None or time.monotonic() > limite:
                    self.fail("La API no ha arrancado")
                time.sleep(0.1)

    def pedir(self, metodo, ruta, datos=None):
        peticion = urllib.request.Request(
            self.url + ruta,
            method=metodo,
            data=None if datos is None else json.dumps(datos).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(peticion, timeout=5) as respuesta:
                return respuesta.status, json.load(respuesta)
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.load(error)

    def listar(self):
        return self.pedir("GET", "/candidaturas")[1]

    def crear(self):
        self.assertEqual(self.pedir("POST", "/candidaturas", VALIDA)[0], 200)
        return self.listar()[0][0]

    def comprobar_rechazo(self, **cambios):
        """Los datos no válidos se rechazan al crear y al editar, y no se guarda nada."""
        id = self.crear()
        antes = self.listar()
        datos = {**VALIDA, **cambios}
        self.assertEqual(self.pedir("POST", "/candidaturas", datos)[0], 422, cambios)
        self.assertEqual(self.pedir("PATCH", f"/candidaturas/{id}", datos)[0], 422, cambios)
        self.assertEqual(self.listar(), antes)

    def test_empresa_obligatoria(self):
        self.comprobar_rechazo(empresa="")
        self.assertEqual(self.pedir("POST", "/candidaturas", {**VALIDA, "empresa": "   "})[0], 422)

    def test_puesto_obligatorio(self):
        self.comprobar_rechazo(puesto="")
        self.assertEqual(self.pedir("POST", "/candidaturas", {**VALIDA, "puesto": "   "})[0], 422)

    def test_fecha_real(self):
        self.comprobar_rechazo(fecha_peticion="2026-02-30")
        for fecha in ("", "ayer", "01/12/2026"):
            self.assertEqual(self.pedir("POST", "/candidaturas", {**VALIDA, "fecha_peticion": fecha})[0], 422, fecha)

    def test_enlace_solo_http_o_https(self):
        self.comprobar_rechazo(link_oferta="javascript:alert(1)")
        for enlace in ("data:text/html,x", "ftp://example.com", "example.com"):
            self.assertEqual(self.pedir("POST", "/candidaturas", {**VALIDA, "link_oferta": enlace})[0], 422, enlace)

    def test_enlace_vacio_o_http(self):
        for enlace in ("", "http://example.com", "HTTPS://example.com"):
            self.assertEqual(self.pedir("POST", "/candidaturas", {**VALIDA, "link_oferta": enlace})[0], 200, enlace)

    def test_longitud_maxima(self):
        base_link = "https://example.com/"
        for campo in ("empresa", "puesto", "ubicacion"):
            self.assertEqual(self.pedir("POST", "/candidaturas", {**VALIDA, campo: "a" * 100})[0], 200, campo)
            self.assertEqual(self.pedir("POST", "/candidaturas", {**VALIDA, campo: "a" * 101})[0], 422, campo)
        link = base_link + "a" * (2000 - len(base_link))
        self.assertEqual(self.pedir("POST", "/candidaturas", {**VALIDA, "link_oferta": link})[0], 200)
        self.comprobar_rechazo(link_oferta=link + "a")
        self.comprobar_rechazo(empresa="a" * 101)

    def test_portal_y_modalidad_solo_de_la_lista(self):
        listas = {
            "portal": ("", "LinkedIn", "InfoJobs", "Indeed", "TecnoEmpleo", "Web de la empresa", "Otro"),
            "modalidad": ("", "Remoto", "Híbrido", "Presencial"),
        }
        id = self.crear()
        for campo, opciones in listas.items():
            for valor in opciones:
                datos = {**VALIDA, campo: valor}
                self.assertEqual(self.pedir("POST", "/candidaturas", datos)[0], 200, valor)
                self.assertEqual(self.pedir("PATCH", f"/candidaturas/{id}", datos)[0], 200, valor)
        self.comprobar_rechazo(portal="Portal Inventado")
        self.comprobar_rechazo(portal="linkedin")
        self.comprobar_rechazo(modalidad="A distancia")
        self.comprobar_rechazo(modalidad="Hibrido")

    def test_id_existente(self):
        id = self.crear()
        ruta = f"/candidaturas/{id}"
        self.assertEqual(self.pedir("GET", ruta)[0], 200)
        self.assertEqual(self.pedir("PUT", ruta, {"estado": "oferta"})[0], 200)
        self.assertEqual(self.pedir("PATCH", ruta, {**VALIDA, "puesto": "Otro"})[0], 200)
        self.assertEqual(self.pedir("GET", ruta)[1][4], "Otro")
        self.assertEqual(self.pedir("DELETE", ruta)[0], 200)

    def comprobar_404(self, id):
        ruta = f"/candidaturas/{id}"
        for metodo, datos in (("GET", None), ("PUT", {"estado": "oferta"}), ("PATCH", VALIDA), ("DELETE", None)):
            self.assertEqual(self.pedir(metodo, ruta, datos)[0], 404, metodo)

    def test_id_inexistente(self):
        self.comprobar_404("00000000-0000-0000-0000-000000000000")
        self.assertEqual(self.listar(), [])

    def test_id_borrado(self):
        id = self.crear()
        self.assertEqual(self.pedir("DELETE", f"/candidaturas/{id}")[0], 200)
        self.comprobar_404(id)
        self.assertEqual(self.listar(), [])


if __name__ == "__main__":
    unittest.main()
