async function cargarCandidaturas() {
    const respuesta = await fetch("/candidaturas");   // ← era absoluta http://127.0.0.1:8000
    const datos = await respuesta.json();
    console.log(datos);

    const tbody = document.getElementById("lista-candidaturas");
    tbody.innerHTML = "";

    datos.forEach(function(candidatura) {
        tbody.innerHTML += `
            <tr>
                <td>${candidatura[3]}</td>
                <td>${candidatura[4]}</td>
                <td><span class="estado-badge estado-${candidatura[1]}">${candidatura[1]}</span></td>
                <td>${candidatura[2]}</td>
                <td>${candidatura[7]}</td>
                <td>${candidatura[8]}</td>
                <td>${candidatura[6]}</td>
                <td><a href="${candidatura[5]}" target="_blank">Ver</a></td>
                <td>
                    <button onclick="borrarCandidatura('${candidatura[0]}')">Borrar</button>
                    <button onclick="cambiarEstado('${candidatura[0]}')">Estado</button>
                    <button onclick="editarCandidatura('${candidatura[0]}')">Editar</button>
                </td>
            </tr>
        `;
    });

    const stats = document.getElementById("stats");
    const total = datos.length;
    const ofertas = datos.filter(c => c[1] === "oferta").length;
    const entrevistas = datos.filter(c => c[1] === "entrevista").length;
    const rechazadas = datos.filter(c => c[1] === "rechazada").length;

    stats.innerHTML = `
        <div class="stat"><div class="num">${total}</div><div class="label">Total</div></div>
        <div class="stat"><div class="num">${ofertas}</div><div class="label">Ofertas</div></div>
        <div class="stat"><div class="num">${entrevistas}</div><div class="label">Entrevistas</div></div>
        <div class="stat"><div class="num">${rechazadas}</div><div class="label">Rechazadas</div></div>
    `;
}

async function borrarCandidatura(id) {
    await fetch("/candidaturas/" + id, {   // ← le faltaba la / inicial
        method: "DELETE"
    });
    cargarCandidaturas();
}

async function anadirCandidatura() {
    const nueva = {
        estado: document.getElementById("estado").value,
        fecha_peticion: document.getElementById("fecha_peticion").value,
        empresa: document.getElementById("empresa").value,
        puesto: document.getElementById("puesto").value,
        link_oferta: document.getElementById("link_oferta").value,
        portal: document.getElementById("portal").value,
        ubicacion: document.getElementById("ubicacion").value,
        modalidad: document.getElementById("modalidad").value
    };

    await fetch("/candidaturas", {   // ← esta ya estaba bien
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(nueva)
    });

    cargarCandidaturas();
}

async function cambiarEstado(id) {
    const nuevoEstado = prompt("Nuevo estado (enviada/contactado/entrevista/oferta/rechazada/pendiente):");

    if (nuevoEstado === null) {
        return;
    }

    await fetch("/candidaturas/" + id, {   // ← era "candidaturas" + id: sin / inicial Y sin / antes del id (ROTA)
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ estado: nuevoEstado })
    });

    cargarCandidaturas();
}

async function editarCandidatura(id) {
    const estado = prompt("Estado (enviada/contactado/entrevista/oferta/rechazada/pendiente):");
    const fecha_peticion = prompt("Fecha (AAAA-MM-DD):");
    const empresa = prompt("Empresa:");
    const puesto = prompt("Puesto:");
    const link_oferta = prompt("Link:");
    const portal = prompt("Portal:");
    const ubicacion = prompt("Ubicación:");
    const modalidad = prompt("Modalidad:");

    await fetch("/candidaturas/" + id, {   // ← era absoluta http://127.0.0.1:8000
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ estado, fecha_peticion, empresa, puesto, link_oferta, portal, ubicacion, modalidad })
    });

    cargarCandidaturas();
}

document.getElementById("btn-anadir").onclick = anadirCandidatura;

cargarCandidaturas();