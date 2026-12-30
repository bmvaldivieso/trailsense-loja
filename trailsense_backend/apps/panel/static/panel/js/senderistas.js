document.addEventListener('DOMContentLoaded', function () {
    const IMG_PLACEHOLDER = 'https://cdn.pixabay.com/photo/2015/10/05/22/37/blank-profile-picture-973460_1280.png';
    const esc = t => String(t ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const sidebar = document.getElementById('sidebarDetalleSenderista');
    const overlay = document.getElementById('overlayDetalleSenderista');
    const contenido = document.getElementById('contenidoDetalleSenderista');

    function cerrarDetalle() { sidebar.classList.remove('abierto'); overlay.classList.add('d-none'); }
    overlay.addEventListener('click', cerrarDetalle);

    fetch('/api/auth/panel/senderistas/', { credentials: 'same-origin' })
        .then(r => r.json())
        .then(data => {
            document.getElementById('indTotalSenderistas').textContent = data.total_senderistas;
            document.getElementById('indTotalIncidencias').textContent = data.total_incidencias;
            document.getElementById('indTotalRecorridos').textContent = data.total_recorridos;

            const tbody = document.getElementById('cuerpoTablaSenderistas');
            data.senderistas.forEach(s => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td><img src="${esc(s.foto || IMG_PLACEHOLDER)}" alt="Foto de ${esc(s.nombre)}" class="foto-tabla"></td>
                    <td>${esc(s.nombre)}</td>
                    <td>${s.total_reportes}</td>
                    <td>${s.total_recorridos}</td>
                    <td>${esc(s.email)}</td>
                    <td><button type="button" class="btn btn-outline-primary btn-sm rounded-pill btn-ver-senderista" data-id="${s.id}">Ver Detalles</button></td>
                `;
                tbody.appendChild(tr);
            });

            const tabla = $('#tablaSenderistas').DataTable({
                language: { search: "Buscar:", lengthMenu: "Mostrar _MENU_ registros", info: "Mostrando _START_ a _END_", paginate: { previous: "Anterior", next: "Siguiente" }, aria: { paginate: { previous: 'Anterior', next: 'Siguiente' } }, zeroRecords: "Sin resultados" },
            });
            resaltarDesdeUrl(tabla, data.senderistas);
        })
        .catch(e => console.error('Error cargando los senderistas:', e));

    document.getElementById('cuerpoTablaSenderistas').addEventListener('click', function (e) {
        const btn = e.target.closest('.btn-ver-senderista');
        if (btn) abrirDetalle(btn.dataset.id);
    });

    // Llegada desde el buscador superior (?id=): filtra la tabla, resalta la fila y abre el detalle
    function resaltarDesdeUrl(tabla, lista) {
        const id = Number.parseInt(new URLSearchParams(window.location.search).get('id'), 10);
        if (!id) return;
        const s = lista.find(x => Number(x.id) === id);
        if (!s) return;

        tabla.search(s.email).draw();   // el correo es único: deja solo a ese senderista
        const btn = document.querySelector(`#cuerpoTablaSenderistas .btn-ver-senderista[data-id="${id}"]`);
        if (btn) btn.closest('tr').classList.add('fila-resaltada');
        abrirDetalle(id);
        history.replaceState(null, '', window.location.pathname);   // al recargar no se vuelve a abrir
    }

    function abrirDetalle(id) {
        sidebar.classList.add('abierto');
        overlay.classList.remove('d-none');
        contenido.innerHTML = '<div class="text-center py-5"><span class="spinner-border"></span></div>';

        fetch(`/api/auth/panel/senderistas/${id}/`, { credentials: 'same-origin' })
            .then(r => r.json())
            .then(s => {
                contenido.innerHTML = `
                    <div class="text-center mb-3"><img src="${esc(s.foto || IMG_PLACEHOLDER)}" alt="Foto de perfil" class="foto-perfil-detalle"></div>
                    <label for="fSendNombre" class="form-label small fw-semibold">Nombres</label>
                    <input type="text" id="fSendNombre" class="form-control form-control-pill mb-2" value="${esc(s.nombre || '')}" readonly disabled>
                    <label for="fSendApellido" class="form-label small fw-semibold">Apellidos</label>
                    <input type="text" id="fSendApellido" class="form-control form-control-pill mb-2" value="${esc(s.apellido || '')}" readonly disabled>
                    <label for="fSendCorreo" class="form-label small fw-semibold">Correo</label>
                    <input type="text" id="fSendCorreo" class="form-control form-control-pill mb-2" value="${esc(s.email)}" readonly disabled>
                    <label for="fSendFecha" class="form-label small fw-semibold">Fecha Registro</label>
                    <input type="text" id="fSendFecha" class="form-control form-control-pill mb-2" value="${esc(s.fecha_registro)}" readonly disabled>
                    <label for="fSendActivo" class="form-label small fw-semibold">Activo</label>
                    <input type="text" id="fSendActivo" class="form-control form-control-pill mb-2" value="${s.is_active ? 'Sí' : 'No'}" readonly disabled>
                    <label for="fSendCedula" class="form-label small fw-semibold">Cedula</label>
                    <input type="text" id="fSendCedula" class="form-control form-control-pill mb-2" value="${esc(s.cedula || 'No registrada')}" readonly disabled>
                    <label for="fSendKm" class="form-label small fw-semibold">Kilómetros recorridos</label>
                    <input type="text" id="fSendKm" class="form-control form-control-pill mb-2" value="${s.kilometros_recorridos} km" readonly disabled>
                    <label for="fSendReputacion" class="form-label small fw-semibold">Reputacion</label>
                    <input type="text" id="fSendReputacion" class="form-control form-control-pill mb-3" value="${s.reputacion_score}" readonly disabled>
                    <button type="button" class="btn btn-primary rounded-pill w-100 btn-cerrar-detalle-senderista">Cerrar</button>
                `;
            })
            .catch(() => { contenido.innerHTML = '<div class="text-danger p-3">No se pudo cargar el senderista.</div>'; });
    }

    contenido.addEventListener('click', function (e) {
        if (e.target.closest('.btn-cerrar-detalle-senderista')) cerrarDetalle();
    });
});