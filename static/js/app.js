/**
  Corre en : http://localhost:5000
  
  StockMaster - Módulo front-end (JavaScript)
  Proyecto formativo: Sistema de inventario - Panadería Las Delicias
 
  Casos de uso implementados:
   - Verificar cantidad de existencias (RF-001, RF-002)
   - Ingresar producto a inventario     (RF-003, RF-004, RF-005)
   - Vender producto                    (RF-006, RF-007)
   - Validación de datos                (RF-008, RF-009)
 
  Estándares aplicados:
   - Nombres en camelCase para variables y funciones
   - Funciones con responsabilidad única
   - Comentarios de bloque y de línea
   - Manejo de errores con mensajes al usuario
 */

/* ========== REFERENCIAS AL DOM ========== */
const codigoInput   = document.getElementById('codigo');
const cantidadInput = document.getElementById('cantidad');
const mensajeEl     = document.getElementById('mensaje');
const resultadoEl   = document.getElementById('resultado');
const modalNuevo    = document.getElementById('modal-nuevo');
const modalAlerta   = document.getElementById('modal-alerta');
const modalError    = document.getElementById('modal-error');
const errorTexto    = document.getElementById('error-texto');
const tablaProductos = document.getElementById('tabla-productos');

/* ========== FUNCIONES DE INTERFAZ ========== */

/**
  Muestra un mensaje informativo en pantalla.
  @param {string} texto - Texto a mostrar
  @param {string} [tipo=''] - Clase adicional (success | error)
 */
function mostrarMensaje(texto, tipo = '') {
    mensajeEl.textContent = texto;
    mensajeEl.className = 'mensaje ' + tipo;
    mensajeEl.classList.remove('hidden');
    resultadoEl.classList.add('hidden');
}

/**
  Muestra el resultado de existencias (RF-001).
  @param {string} texto - Texto del resultado
 */
function mostrarResultado(texto) {
    resultadoEl.textContent = texto;
    resultadoEl.classList.remove('hidden');
    mensajeEl.classList.add('hidden');
}

/**
  Muestra modal de error (RF-009).
  @param {string} texto - Mensaje de error
 */
function mostrarError(texto) {
    errorTexto.textContent = texto;
    modalError.classList.remove('hidden');
}

/** Cierra todos los modales activos */
function cerrarModales() {
    modalNuevo.classList.add('hidden');
    modalAlerta.classList.add('hidden');
    modalError.classList.add('hidden');
}

/* ========== COMUNICACIÓN CON EL BACKEND ========== */

/**
  Realiza una petición POST al API del sistema.
  @param {string} url - Endpoint
  @param {Object} body - Datos a enviar
  @returns {Promise<Object>} Respuesta JSON
 */
async function api(url, body) {
    const respuesta = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    });
    // Si la sesión expiró, redirigir al login
    if (respuesta.status === 401) {
        window.location.href = '/login';
        return { ok: false };
    }
    return respuesta.json();
}

/**
 Carga y renderiza el inventario actual en pantalla.
 */
async function cargarInventario() {
    try {
        const respuesta = await fetch('/api/productos');
        if (respuesta.status === 401) {
            window.location.href = '/login';
            return;
        }
        const productos = await respuesta.json();

        tablaProductos.innerHTML = productos.map(function (producto) {
            const claseBajo = producto.cantidad < 5 ? 'bajo' : '';
            return `
                <div class="prod-item ${claseBajo}">
                    <span class="prod-codigo">${producto.codigo}</span>
                    <span>${producto.nombre || '—'}</span>
                    <span>${producto.cantidad} uds</span>
                </div>
            `;
        }).join('');
    } catch (error) {
        console.error('Error al cargar inventario:', error);
    }
}

/* ========== CASOS DE USO ========== */

/**
  CU: Verificar cantidad de existencias
  RF-001 / RF-002
 */
document.getElementById('btn-verificar').addEventListener('click', async function () {
    cerrarModales();
    const codigo = codigoInput.value.trim();

    if (!codigo) {
        mostrarError('Debe ingresar un código de producto');
        return;
    }

    const data = await api('/api/verificar', { codigo: codigo });

    if (data.ok) {
        mostrarResultado('Existencias ' + data.cantidad);
        cantidadInput.value = data.cantidad;

        // RF-007: Alerta si stock < 5
        if (data.cantidad < 5) {
            setTimeout(function () {
                modalAlerta.classList.remove('hidden');
            }, 400);
        }
    } else if (data.sugerir_nuevo) {
        // RF-002: Código no existe → ofrecer generar uno nuevo
        modalNuevo.classList.remove('hidden');
    } else {
        mostrarError(data.error);
    }
});

/**
  CU: Ingresar producto a inventario
  RF-003 / RF-004 / RF-005 / RF-008
 */
document.getElementById('btn-ingresar').addEventListener('click', async function () {
    cerrarModales();
    const codigo = codigoInput.value.trim();
    const cantidad = cantidadInput.value;

    if (!codigo) {
        mostrarError('Debe ingresar un código de producto');
        return;
    }

    // RF-008 / RF-009: Validación de cantidad
    if (!cantidad || isNaN(cantidad) || Number(cantidad) <= 0) {
        mostrarError('Datos ingresados no válidos');
        return;
    }

    const data = await api('/api/ingresar', {
        codigo: codigo,
        cantidad: cantidad
    });

    if (data.ok) {
        mostrarResultado('Existencias ' + data.cantidad);
        mostrarMensaje(data.mensaje, 'success');
        cargarInventario();

        if (data.alerta) {
            setTimeout(function () {
                modalAlerta.classList.remove('hidden');
            }, 400);
        }
    } else if (data.sugerir_nuevo) {
        modalNuevo.classList.remove('hidden');
    } else {
        mostrarError(data.error);
    }
});

/**
  CU: Vender producto
  RF-006 / RF-007 / RF-008
 */
document.getElementById('btn-vender').addEventListener('click', async function () {
    cerrarModales();
    const codigo = codigoInput.value.trim();
    const cantidad = cantidadInput.value;

    if (!codigo) {
        mostrarError('Debe ingresar un código de producto');
        return;
    }

    if (!cantidad || isNaN(cantidad) || Number(cantidad) <= 0) {
        mostrarError('Datos ingresados no válidos');
        return;
    }

    const data = await api('/api/vender', {
        codigo: codigo,
        cantidad: cantidad
    });

    if (data.ok) {
        mostrarResultado('Existencias ' + data.cantidad);
        mostrarMensaje(data.mensaje, 'success');
        cargarInventario();

        // RF-007: Alerta de escasez
        if (data.alerta) {
            setTimeout(function () {
                modalAlerta.classList.remove('hidden');
            }, 400);
        }
    } else if (data.sugerir_nuevo) {
        modalNuevo.classList.remove('hidden');
    } else {
        mostrarError(data.error);
    }
});

/**
  RF-002: Generar código único automático
 */
document.getElementById('btn-generar').addEventListener('click', async function () {
    const data = await api('/api/generar_codigo', {});

    if (data.ok) {
        codigoInput.value = data.codigo;
        modalNuevo.classList.add('hidden');
        mostrarMensaje(
            'Código generado: ' + data.codigo + '. Ahora ingrese la cantidad y pulse Ingresar.',
            'success'
        );
    }
});

/** Cierre del modal de error */
document.getElementById('btn-aceptar-error').addEventListener('click', function () {
    modalError.classList.add('hidden');
});

/** RF-007: Generar recordatorio de reposición (simulado) */
document.getElementById('btn-recordatorio').addEventListener('click', function () {
    modalAlerta.classList.add('hidden');
    mostrarMensaje(
        'Recordatorio de reposición generado. Se notificará al encargado.',
        'success'
    );
});

/* ========== ATAJOS DE TECLADO (RNF-003) ========== */
document.addEventListener('keydown', function (evento) {
    // No interferir mientras se escribe en un input
    if (evento.target.tagName === 'INPUT') {
        return;
    }

    if (evento.key === 'v' || evento.key === 'V') {
        document.getElementById('btn-vender').click();
    }
    if (evento.key === 'i' || evento.key === 'I') {
        document.getElementById('btn-ingresar').click();
    }
    if (evento.key === 'e' || evento.key === 'E') {
        document.getElementById('btn-verificar').click();
    }
});

/* Navegación con Enter entre campos */
codigoInput.addEventListener('keydown', function (evento) {
    if (evento.key === 'Enter') {
        cantidadInput.focus();
    }
});

cantidadInput.addEventListener('keydown', function (evento) {
    if (evento.key === 'Enter') {
        document.getElementById('btn-verificar').click();
    }
});

/* ========== INICIALIZACIÓN ========== */
cargarInventario();