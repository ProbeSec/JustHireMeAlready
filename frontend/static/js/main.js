async function cargarCandidaturas() {
    const respuesta = await fetch("/candidaturas");   // ← era absoluta http://127.0.0.1:8000
    const datos = await respuesta.json();
    console.log(datos);

    const tbody = document.getElementById("lista-candidaturas");
    tbody.replaceChildren();

    datos.forEach(function(candidatura) {
        const [id, estado, fecha, empresa, puesto, link, portal, ubicacion, modalidad] = candidatura;
        const fila = tbody.insertRow();

        function celda(contenido) {
            const td = fila.insertCell();
            td.append(contenido);   // append trata las cadenas como texto, nunca como HTML
            return td;
        }

        celda(empresa);
        celda(puesto);

        const badge = document.createElement("span");
        badge.className = "estado-badge estado-" + estado;
        badge.textContent = estado;
        celda(badge);

        celda(fecha);
        celda(ubicacion);
        celda(modalidad);
        celda(portal);

        // Solo se crea el enlace si es http o https
        if (/^https?:\/\//i.test(link)) {
            const a = document.createElement("a");
            a.href = link;
            a.target = "_blank";
            a.rel = "noopener noreferrer";
            a.textContent = "Ver";
            celda(a);
        } else {
            celda("—");
        }

        const acciones = celda("");
        [["Borrar", borrarCandidatura], ["Estado", cambiarEstado], ["Editar", editarCandidatura]]
            .forEach(function([texto, accion]) {
                const boton = document.createElement("button");
                boton.textContent = texto;
                boton.onclick = () => accion(id);
                acciones.append(boton, " ");   // el espacio mantiene la separación entre botones
            });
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