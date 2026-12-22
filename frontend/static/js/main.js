const ESTADOS = ["enviada", "contactado", "entrevista", "oferta", "rechazada", "pendiente"];
const CAMPOS = ["estado", "fecha_peticion", "empresa", "puesto", "link_oferta", "portal", "ubicacion", "modalidad"];

const formulario = document.getElementById("form-candidatura");
const btnNueva = document.getElementById("btn-nueva");
const aviso = document.getElementById("aviso");

let idEnEdicion = null;   // null = el formulario está en modo alta

// --- Comunicación con la API ---

// Hace la petición y, si falla, muestra el aviso y devuelve null
async function pedir(url, opciones) {
    aviso.hidden = true;
    try {
        const respuesta = await fetch(url, opciones);
        if (!respuesta.ok) {
            throw new Error("error " + respuesta.status);
        }
        return respuesta;
    } catch (error) {
        aviso.textContent = "No se ha podido completar la operación (" + error.message + ").";
        aviso.hidden = false;
        return null;
    }
}

function enviar(url, metodo, datos) {
    return pedir(url, {
        method: metodo,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(datos)
    });
}

// --- Listado ---

async function cargarCandidaturas() {
    const respuesta = await pedir("/candidaturas");
    if (!respuesta) {
        return;
    }
    const datos = await respuesta.json();

    const tbody = document.getElementById("lista-candidaturas");
    tbody.replaceChildren();
    datos.forEach(candidatura => pintarFila(tbody, candidatura));
    document.getElementById("vacio").hidden = datos.length > 0;

    pintarEstadisticas(datos);
}

function pintarFila(tbody, candidatura) {
    const [id, estado, fecha, empresa, puesto, link, portal, ubicacion, modalidad] = candidatura;
    const fila = tbody.insertRow();

    function celda(etiqueta, contenido) {
        const td = fila.insertCell();
        td.dataset.label = etiqueta;   // en móvil se muestra junto al valor
        td.append(contenido);   // append trata las cadenas como texto, nunca como HTML
        return td;
    }

    // Devuelve el valor o, si está vacío, un texto comodín atenuado
    function oComodin(valor, comodin) {
        if (valor.trim()) {
            return valor;
        }
        const span = document.createElement("span");
        span.className = "comodin";
        span.textContent = comodin;
        return span;
    }

    celda("Empresa", oComodin(empresa, "Sin empresa"));
    celda("Puesto", oComodin(puesto, "Sin puesto"));
    celda("Estado", crearSelectorEstado(id, estado, empresa));
    celda("Fecha", oComodin(fecha, "Sin fecha"));
    celda("Ubicación", oComodin(ubicacion, "No especificada"));
    celda("Modalidad", oComodin(modalidad, "No especificada"));
    celda("Portal", oComodin(portal, "No especificado"));

    // Solo se crea el enlace si es http o https
    if (/^https?:\/\//i.test(link)) {
        const a = document.createElement("a");
        a.href = link;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = "Ver";
        celda("Link", a);
    } else {
        celda("Link", oComodin("", "Sin enlace"));
    }

    const acciones = celda("Acciones", "");
    acciones.className = "acciones";
    pintarAcciones(acciones, candidatura);
}

// Desplegable con aspecto de etiqueta: al elegir un estado se guarda
function crearSelectorEstado(id, estado, empresa) {
    const selector = document.createElement("select");
    selector.className = "estado-badge estado-" + estado;
    selector.setAttribute("aria-label", "Estado de " + empresa);
    ESTADOS.forEach(valor => selector.add(new Option(valor, valor)));
    selector.value = estado;

    selector.onchange = async function() {
        selector.disabled = true;
        await enviar("/candidaturas/" + id, "PUT", { estado: selector.value });
        await cargarCandidaturas();   // si falló, vuelve a verse el estado guardado
        selector.disabled = false;
    };
    return selector;
}

function crearBoton(texto, clase, accion) {
    const boton = document.createElement("button");
    boton.type = "button";
    boton.textContent = texto;
    boton.className = clase;
    boton.onclick = accion;
    return boton;
}

function pintarAcciones(celda, candidatura) {
    celda.replaceChildren(
        crearBoton("Editar", "", () => abrirFormulario(candidatura)),
        crearBoton("Borrar", "peligro", () => pedirConfirmacion(celda, candidatura))
    );
}

// Confirmación dentro de la propia fila
function pedirConfirmacion(celda, candidatura) {
    const id = candidatura[0];
    const pregunta = document.createElement("span");
    pregunta.textContent = "¿Borrar?";

    const cancelar = crearBoton("No", "", () => pintarAcciones(celda, candidatura));
    const confirmar = crearBoton("Sí, borrar", "peligro", async function() {
        confirmar.disabled = true;
        if (await pedir("/candidaturas/" + id, { method: "DELETE" })) {
            if (idEnEdicion === id) {
                cerrarFormulario();
            }
            await cargarCandidaturas();
        } else {
            pintarAcciones(celda, candidatura);
        }
    });

    celda.replaceChildren(pregunta, confirmar, cancelar);
    cancelar.focus();
}

function pintarEstadisticas(datos) {
    const contar = estado => datos.filter(c => c[1] === estado).length;

    document.getElementById("stats").innerHTML = `
        <div class="stat"><div class="num">${datos.length}</div><div class="label">Total</div></div>
        <div class="stat stat-oferta"><div class="num">${contar("oferta")}</div><div class="label">Ofertas</div></div>
        <div class="stat stat-entrevista"><div class="num">${contar("entrevista")}</div><div class="label">Entrevistas</div></div>
        <div class="stat stat-rechazada"><div class="num">${contar("rechazada")}</div><div class="label">Rechazadas</div></div>
    `;
}

// --- Validación del formulario ---

function mensajeDeError(campo) {
    const valor = campo.value.trim();
    if (campo.required && !valor) {
        return campo.type === "date" ? "Indica una fecha válida." : "Este campo es obligatorio.";
    }
    if (campo.maxLength > 0 && valor.length > campo.maxLength) {
        return "Máximo " + campo.maxLength + " caracteres.";
    }
    if (campo.id === "link_oferta" && valor && !/^https?:\/\//i.test(valor)) {
        return "Debe empezar por http:// o https://";
    }
    return "";
}

function limpiarErrores() {
    formulario.querySelectorAll(".error").forEach(error => error.remove());
    formulario.querySelectorAll("[aria-invalid]").forEach(campo => campo.removeAttribute("aria-invalid"));
}

// Muestra cada error debajo de su campo y devuelve true si no hay ninguno
function validarFormulario() {
    limpiarErrores();
    let primero = null;

    CAMPOS.forEach(function(id) {
        const campo = document.getElementById(id);
        const mensaje = mensajeDeError(campo);
        if (mensaje) {
            const error = document.createElement("span");
            error.className = "error";
            error.textContent = mensaje;
            campo.after(error);
            campo.setAttribute("aria-invalid", "true");
            primero = primero || campo;
        }
    });

    if (primero) {
        primero.focus();
    }
    return !primero;
}

// --- Formulario desplegable (alta y edición) ---

// Un valor guardado que no está en la lista se añade como opción, para no perderlo al editar
function prepararSelector(id, valor) {
    const selector = document.getElementById(id);
    selector.querySelectorAll("[data-guardado]").forEach(opcion => opcion.remove());
    if (valor && !Array.from(selector.options).some(opcion => opcion.value === valor)) {
        const opcion = new Option(valor, valor);
        opcion.dataset.guardado = "";
        selector.add(opcion);
    }
}

function abrirFormulario(candidatura) {
    formulario.reset();
    limpiarErrores();
    idEnEdicion = candidatura ? candidatura[0] : null;
    prepararSelector("portal", candidatura ? candidatura[6] : "");
    prepararSelector("modalidad", candidatura ? candidatura[8] : "");

    if (candidatura) {
        // Las columnas 1 a 8 de la fila siguen el mismo orden que CAMPOS
        CAMPOS.forEach((campo, i) => document.getElementById(campo).value = candidatura[i + 1]);
    } else {
        // Fecha de hoy por defecto, en hora local y formato AAAA-MM-DD
        document.getElementById("fecha_peticion").value = new Date().toLocaleDateString("sv-SE");
    }

    document.getElementById("form-titulo").textContent = candidatura ? "Editar candidatura" : "Nueva candidatura";
    document.getElementById("btn-guardar").textContent = candidatura ? "Guardar cambios" : "Añadir";
    formulario.hidden = false;
    btnNueva.setAttribute("aria-expanded", "true");
    formulario.scrollIntoView({ behavior: "smooth", block: "nearest" });
    document.getElementById("empresa").focus({ preventScroll: true });
}

function cerrarFormulario() {
    formulario.hidden = true;
    formulario.reset();
    idEnEdicion = null;
    btnNueva.setAttribute("aria-expanded", "false");
}

async function guardarCandidatura(evento) {
    evento.preventDefault();
    if (!validarFormulario()) {
        return;
    }

    const datos = {};
    CAMPOS.forEach(campo => datos[campo] = document.getElementById(campo).value.trim());

    const boton = document.getElementById("btn-guardar");
    boton.disabled = true;   // evita altas duplicadas por doble clic
    const respuesta = idEnEdicion
        ? await enviar("/candidaturas/" + idEnEdicion, "PATCH", datos)
        : await enviar("/candidaturas", "POST", datos);
    boton.disabled = false;

    if (respuesta) {
        cerrarFormulario();
        await cargarCandidaturas();
    }
}

btnNueva.onclick = function() {
    // Si está abierto en modo alta, el botón lo pliega
    if (!formulario.hidden && idEnEdicion === null) {
        cerrarFormulario();
    } else {
        abrirFormulario(null);
    }
};
document.getElementById("btn-cancelar").onclick = cerrarFormulario;
formulario.onsubmit = guardarCandidatura;
formulario.onkeydown = evento => {
    if (evento.key === "Escape") {
        cerrarFormulario();
        btnNueva.focus();
    }
};

cargarCandidaturas();
