document.addEventListener('DOMContentLoaded', function () {
    // Los datos los escriben usuarios: se escapan antes de insertarlos como HTML
    const esc = t => String(t ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    fetch('/api/reportes/panel/', { credentials: 'same-origin' })
        .then(resp => resp.json())
        .then(data => {
            document.getElementById('indTotal').textContent = data.contadores.total;
            document.getElementById('indPendientes').textContent = data.contadores.pendientes;
            document.getElementById('indRechazadas').textContent = data.contadores.rechazados;
            document.getElementById('indAprobadas').textContent = data.contadores.aprobados;

            const tbody = document.getElementById('cuerpoTablaIncidencias');
            data.reportes.forEach(r => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td>${String(r.id).padStart(2, '0')}</td>
                    <td>${esc(r.usuario_nombre)}</td>
                    <td>${esc(r.sendero_nombre)}</td>
                    <td>${esc(r.categoria)}</td>
                    <td><span class="badge text-bg-primary rounded-pill">${r.votos}</span></td>
                    <td>${esc(capitalizar(r.estado))}</td>
                    <td>${esc(r.fecha_creacion)}</td>
                    <td>
                        <a href="/panel/mapa/?incidencia=${r.id}" class="btn btn-light btn-gps-visual me-2 d-inline-flex align-items-center justify-content-center align-middle p-0" title="Ver en el mapa"><i class="bi bi-geo-alt"></i></a>
                        <a href="/panel/incidencias/${r.id}/" class="btn btn-outline-primary btn-sm rounded-pill">Ver Detalles</a>
                    </td>
                `;
                tbody.appendChild(tr);
            });

            $('#tablaIncidencias').DataTable({
                order: [[4, 'desc'], [0, 'desc']],
                language: {
                    search: "Buscar:",
                    lengthMenu: "Mostrar _MENU_ registros",
                    info: "Mostrando _START_ a _END_ de _TOTAL_ registros",
                    paginate: { previous: "Anterior", next: "Siguiente" }, aria: { paginate: { previous: 'Anterior', next: 'Siguiente' } },
                    zeroRecords: "No se encontraron incidencias",
                },
            });
        })
        .catch(e => console.error('Error cargando las incidencias:', e));

    function capitalizar(texto) {
        return texto.charAt(0).toUpperCase() + texto.slice(1);
    }
});