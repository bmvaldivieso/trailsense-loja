document.addEventListener('DOMContentLoaded', function () {
    const reporteId = window.REPORTE_ID;
    const URL_DETALLE = `/api/reportes/panel/${reporteId}/`;
    const URL_SENDEROS = '/api/reportes/panel/senderos-geojson/';

    let mapa = null;
    let estadoSeleccionado = 'pendiente';
    let escala = 1;
    let offsetX = 0, offsetY = 0;
    let arrastrando = false;
    let inicioX = 0, inicioY = 0;

    const elDescripcion = document.getElementById('detalleDescripcion');
    const elLat = document.getElementById('detalleLat');
    const elLon = document.getElementById('detalleLon');
    const elSendero = document.getElementById('detalleSendero');
    const elDistancia = document.getElementById('detalleDistanciaSendero');
    const elComentario = document.getElementById('detalleComentario');
    const grillaFotos = document.getElementById('grillaFotos');
    const btnGuardar = document.getElementById('btnGuardarEstado');
    const opcionesEstado = document.querySelectorAll('.opcion-estado');
    const lightboxOverlay = document.getElementById('lightboxOverlay');
    const lightboxImagen = document.getElementById('lightboxImagen');
    const elVotos = document.getElementById('detalleVotos');

    function actualizarTransform() {
        lightboxImagen.style.transform = `translate(${offsetX}px, ${offsetY}px) scale(${escala})`;
    }

    function marcarEstadoSeleccionado(estado) {
        estadoSeleccionado = estado;
        opcionesEstado.forEach(op => {
            const elegido = op.dataset.estado === estado;
            op.classList.toggle('seleccionado', elegido);
            op.setAttribute('aria-pressed', elegido);
        });
    }

    opcionesEstado.forEach(op => op.addEventListener('click', () => marcarEstadoSeleccionado(op.dataset.estado)));

    function cargarDetalle() {
        fetch(URL_DETALLE, { credentials: 'same-origin' })
            .then(resp => resp.json())
            .then(renderizarDetalle)
            .catch(e => console.error('Error cargando el detalle de la incidencia:', e));
    }

    function renderizarDetalle(data) {
        elDescripcion.textContent = data.descripcion;
        elLat.value = data.lat;
        elLon.value = data.lon;
        elSendero.value = data.sendero_nombre || 'Sin sendero';
        elDistancia.value = data.distancia_sendero_m != null ? `${data.distancia_sendero_m.toFixed(1)} m` : 'No calculada';
        elVotos.value = data.votos_confirmacion ?? 0;
        elComentario.value = data.comentario_admin || '';

        marcarEstadoSeleccionado(data.estado);

        grillaFotos.innerHTML = '';
        (data.fotos || []).forEach((foto, i) => {
            const boton = document.createElement('button');
            boton.type = 'button';
            boton.className = 'btn-foto';
            boton.setAttribute('aria-label', `Ampliar foto ${i + 1} del reporte`);
            const img = document.createElement('img');
            img.src = foto.imagen;
            img.alt = '';
            boton.appendChild(img);
            boton.addEventListener('click', () => abrirLightbox(foto.imagen, boton));
            grillaFotos.appendChild(boton);
        });

        dibujarMapa(data);
    }

    function dibujarMapa(data) {
        if (mapa) { mapa.remove(); mapa = null; }

        const centro = [data.lat, data.lon];
        mapa = L.map('mapaDetalleIncidencia').setView(centro, 15);

        const cartoKey = window.CARTO_API_KEY || '';
        const tileUrl = cartoKey
            ? `https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png?key=${cartoKey}`
            : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

        L.tileLayer(tileUrl, {
            attribution: '&copy; OpenStreetMap contributors &copy; CARTO',
            maxZoom: 19, subdomains: 'abcd',
        }).addTo(mapa);

        L.marker(centro).addTo(mapa).bindPopup('Punto del reporte');

        // Dibuja los senderos como referencia de proximidad
        fetch(URL_SENDEROS, { credentials: 'same-origin' })
            .then(resp => resp.json())
            .then(geojson => {
                L.geoJSON(geojson, { style: { color: '#94a3b8', weight: 3, opacity: 0.7 } }).addTo(mapa);
            })
            .catch(e => console.error('Error cargando los senderos de referencia:', e));

        setTimeout(() => mapa.invalidateSize(), 150);
    }

    btnGuardar.addEventListener('click', function () {
        const comentario = elComentario.value.trim();

        if (estadoSeleccionado === 'rechazado' && !comentario) {
            alert('El comentario es obligatorio para rechazar un reporte.');
            return;
        }

        btnGuardar.disabled = true;
        btnGuardar.textContent = 'Guardando...';

        fetch(URL_DETALLE, {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': obtenerCsrfToken() },
            body: JSON.stringify({ estado: estadoSeleccionado, comentario_admin: comentario }),
        })
            .then(resp => resp.json().then(data => ({ ok: resp.ok, data })))
            .then(({ ok, data }) => {
                if (!ok) { alert(data.message || 'No se pudo guardar.'); return; }
                alert('Estado actualizado correctamente.');
            })
            .catch(() => alert('Error de conexión.'))
            .finally(() => {
                btnGuardar.disabled = false;
                btnGuardar.textContent = 'Guardar';
            });
    });

    function obtenerCsrfToken() {
        const match = document.cookie.match(/csrftoken=([^;]+)/);
        return match ? match[1] : '';
    }

    // Lightbox: zoom con rueda del mouse, cierre al clic fuera de la imagen
    let fotoOrigen = null;

    function abrirLightbox(src, origen) {
        fotoOrigen = origen;
        lightboxImagen.src = src;
        escala = 1;
        offsetX = 0;
        offsetY = 0;
        actualizarTransform();
        lightboxOverlay.classList.remove('d-none');
        lightboxOverlay.focus();
    }

    function cerrarLightbox() {
        lightboxOverlay.classList.add('d-none');
        fotoOrigen?.focus();
    }

    lightboxOverlay.addEventListener('click', function (e) {
        if (e.target === lightboxOverlay) cerrarLightbox();
    });

    document.addEventListener('keydown', function (e) {
        if (lightboxOverlay.classList.contains('d-none')) return;
        if (e.key === 'Escape') cerrarLightbox();
        if (e.key === 'Tab') e.preventDefault();   // el foco se queda en el visor
    });

    lightboxImagen.addEventListener('wheel', function (e) {
        e.preventDefault();
        escala = Math.min(Math.max(escala + (e.deltaY < 0 ? 0.15 : -0.15), 1), 4);
        if (escala === 1) { offsetX = 0; offsetY = 0; }
        actualizarTransform();
    });

    // Arrastrar con clic izquierdo mientras hay zoom
    lightboxImagen.addEventListener('mousedown', function (e) {
        if (escala <= 1) return;
        arrastrando = true;
        inicioX = e.clientX - offsetX;
        inicioY = e.clientY - offsetY;
        lightboxImagen.style.cursor = 'grabbing';
        e.preventDefault();
    });

    document.addEventListener('mousemove', function (e) {
        if (!arrastrando) return;
        offsetX = e.clientX - inicioX;
        offsetY = e.clientY - inicioY;
        actualizarTransform();
    });

    document.addEventListener('mouseup', function () {
        if (arrastrando) {
            arrastrando = false;
            lightboxImagen.style.cursor = escala > 1 ? 'grab' : 'zoom-out';
        }
    });

    cargarDetalle();
});