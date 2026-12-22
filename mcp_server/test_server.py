"""Pruebas del servidor MCP con datos inventados.

Desde la raíz del repo:  python -m unittest discover mcp_server
Arrancan una API temporal (solo en 127.0.0.1) con su propia base de datos.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

from mcp import Client, StdioServerParameters, stdio_client

CARPETA = os.path.dirname(os.path.abspath(__file__))
SERVIDOR = os.path.join(CARPETA, "server.py")
BACKEND = os.path.join(CARPETA, "..", "backend")
INEXISTENTE = "00000000-0000-0000-0000-000000000000"


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def cliente(url):
    entorno = {k: v for k, v in os.environ.items() if k != "JHMA_API_URL"}
    if url is not None:
        entorno["JHMA_API_URL"] = url
    return Client(stdio_client(StdioServerParameters(command=sys.executable, args=[SERVIDOR], env=entorno)))


class PruebasMcp(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        puerto = puerto_libre()
        self.url = f"http://127.0.0.1:{puerto}"
        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app:app", "--port", str(puerto), "--log-level", "warning"],
            cwd=BACKEND,
            env={**os.environ, "DB_PATH": os.path.join(carpeta.name, "prueba.db")},
        )
        self.addCleanup(api.wait)
        self.addCleanup(api.terminate)
        limite = time.monotonic() + 15
        while True:
            try:
                urllib.request.urlopen(self.url + "/candidaturas", timeout=1).close()
                break
            except OSError:
                if api.poll() is not None or time.monotonic() > limite:
                    self.fail("La API no ha arrancado")
                time.sleep(0.1)

    async def llamar(self, c, nombre, **argumentos):
        r = await c.call_tool(nombre, argumentos)
        return r.is_error, "\n".join(bloque.text for bloque in r.content)

    async def correcto(self, c, nombre, **argumentos):
        error, texto = await self.llamar(c, nombre, **argumentos)
        self.assertFalse(error, texto)
        return texto

    async def falla(self, c, mensaje, nombre, **argumentos):
        error, texto = await self.llamar(c, nombre, **argumentos)
        self.assertTrue(error, texto)
        self.assertIn(mensaje, texto)

    async def crear(self, c, empresa="Empresa Inventada"):
        await self.correcto(c, "anadir_candidatura", empresa=empresa, puesto="Analista",
                            fecha_peticion="2026-12-01")
        texto = await self.correcto(c, "listar_candidaturas", texto=empresa)
        return json.loads(texto)["id"]

    async def ver(self, c, id):
        return json.loads(await self.correcto(c, "ver_candidatura", id=id))

    async def test_herramientas_y_anotaciones(self):
        async with cliente(self.url) as c:
            herramientas = {h.name: h for h in (await c.list_tools()).tools}
        lectura = {"listar_candidaturas", "ver_candidatura"}
        destructivas = {"editar_candidatura", "cambiar_estado", "eliminar_candidatura"}
        self.assertEqual(set(herramientas), lectura | destructivas | {"anadir_candidatura"})
        for nombre, h in herramientas.items():
            self.assertEqual(h.annotations.read_only_hint, nombre in lectura, nombre)
            if nombre not in lectura:
                self.assertEqual(h.annotations.destructive_hint, nombre in destructivas, nombre)
            self.assertIn("no fiables", h.description, nombre)
        self.assertEqual(set(herramientas["eliminar_candidatura"].input_schema["required"]), {"id", "empresa"})

    async def test_anadir_ver_editar_y_cambiar_estado(self):
        async with cliente(self.url) as c:
            id = await self.crear(c)
            await self.correcto(c, "editar_candidatura", id=id, ubicacion="Ciudad Ficticia")
            await self.correcto(c, "cambiar_estado", id=id, estado="entrevista")
            candidatura = await self.ver(c, id)
            self.assertEqual(candidatura["ubicacion"], "Ciudad Ficticia")
            self.assertEqual(candidatura["estado"], "entrevista")
            self.assertEqual(candidatura["puesto"], "Analista")
            await self.falla(c, "422", "editar_candidatura", id=id, link_oferta="javascript:alert(1)")
            await self.falla(c, "ningún campo", "editar_candidatura", id=id)

    async def test_portal_y_modalidad_solo_de_la_lista(self):
        async with cliente(self.url) as c:
            id = await self.crear(c)
            await self.correcto(c, "editar_candidatura", id=id, portal="Web de la empresa", modalidad="Híbrido")
            antes = await self.ver(c, id)
            self.assertEqual((antes["portal"], antes["modalidad"]), ("Web de la empresa", "Híbrido"))
            for campo, valor in (("portal", "Portal Inventado"), ("modalidad", "Hibrido")):
                await self.falla(c, campo, "editar_candidatura", id=id, **{campo: valor})
                await self.falla(c, campo, "anadir_candidatura", empresa="Otra Ficticia", puesto="Analista",
                                 fecha_peticion="2026-12-01", **{campo: valor})
            self.assertEqual(await self.ver(c, id), antes)
            self.assertNotIn("Otra Ficticia", await self.correcto(c, "listar_candidaturas"))

            await self.correcto(c, "editar_candidatura", id=id, portal="", modalidad="")
            despues = await self.ver(c, id)
            self.assertEqual((despues["portal"], despues["modalidad"]), ("", ""))

    async def test_eliminar_exige_que_coincidan_id_y_empresa(self):
        async with cliente(self.url) as c:
            id = await self.crear(c)
            otra = await self.crear(c, "Otra Ficticia")
            await self.falla(c, "no coincide", "eliminar_candidatura", id=id, empresa="Otra Ficticia")
            await self.falla(c, "no coincide", "eliminar_candidatura", id=id, empresa="")
            await self.falla(c, "empresa", "eliminar_candidatura", id=id)
            await self.ver(c, id)

            await self.correcto(c, "eliminar_candidatura", id=id, empresa=" empresa inventada ")
            await self.falla(c, "404", "ver_candidatura", id=id)
            await self.falla(c, "404", "eliminar_candidatura", id=id, empresa="Empresa Inventada")
            await self.ver(c, otra)

    async def test_no_hay_borrado_masivo(self):
        async with cliente(self.url) as c:
            id = await self.crear(c)
            for valor in ([id, INEXISTENTE], "*", f"{id},{INEXISTENTE}", "../candidaturas"):
                error, _ = await self.llamar(c, "eliminar_candidatura", id=valor, empresa="Empresa Inventada")
                self.assertTrue(error, valor)
            await self.ver(c, id)

    async def test_id_inexistente(self):
        async with cliente(self.url) as c:
            await self.falla(c, "404", "ver_candidatura", id=INEXISTENTE)
            await self.falla(c, "404", "cambiar_estado", id=INEXISTENTE, estado="oferta")

    async def test_api_parada(self):
        async with cliente(f"http://127.0.0.1:{puerto_libre()}") as c:
            await self.falla(c, "no responde", "listar_candidaturas")

    async def test_sin_url_configurada(self):
        for url in (None, "", "file:///tmp"):
            async with cliente(url) as c:
                await self.falla(c, "JHMA_API_URL", "listar_candidaturas")


if __name__ == "__main__":
    unittest.main()
