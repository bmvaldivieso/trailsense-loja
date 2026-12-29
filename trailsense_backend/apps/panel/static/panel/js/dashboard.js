document.addEventListener('DOMContentLoaded', function () {
    const API = window.DASHBOARD_API;
    const INTERVALO_REFRESCO_MS = 60000;

    const IMG_AVATAR = 'https://cdn.pixabay.com/photo/2015/10/05/22/37/blank-profile-picture-973460_1280.png';
    const IMG_SENDERO = 'https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=400&q=80';
    const COLOR_ESTADO_SENDERO = { bueno: '#1d4ed8', alerta: '#b45309', critico: '#dc2626' };
    const COLORES_CATEGORIA = ['#f97316', '#eab308', '#16a34a', '#ef4444', '#4f46e5'];
    const TEXTO_CATEGORIA = ['#111827', '#111827', '#111827', '#111827', '#ffffff'];
    const NOMBRE_CORTO_SALUD = { bueno: 'Bueno', alerta: 'Alerta', critico: 'Crítico' };
    const ICONOS_TIPO = {
        reporte_creado: 'bi-megaphone text-danger',
        perfil_actualizado: 'bi-person-gear text-primary',
        recorrido_finalizado: 'bi-signpost-split text-success',
        descarga_pdf_estadisticas: 'bi-file-earmark-pdf text-warning',
        sendero_creado: 'bi-plus-circle text-success',
        sendero_actualizado: 'bi-pencil-square text-primary',
        sendero_eliminado: 'bi-trash text-danger',
        descarga_pdf_historial: 'bi-file-earmark-pdf text-warning',
        notificacion_creada: 'bi-bell text-info',
    };

    const graficos = {};
    let mapa = null, capaCalor = null;
    let ultimaListaSinActividad = [];

    const el = id => document.getElementById(id);

    // La guía vive dentro del contenido con scroll: se mueve al <body> para que el modal se muestre bien
    const modalGuia = el('modalGuiaDashboard');
    if (modalGuia) document.body.appendChild(modalGuia);

    // Los nombres y descripciones los escriben usuarios: se escapan antes de insertarlos como HTML
    function esc(t) {
        return String(t ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    }

    function hace(min) {
        if (min < 60) return `${min} min`;
        return `${Math.floor(min / 60)} h ${min % 60} min`;
    }

    // ------------------------------------------------------------ bloques HTML
    function renderKpis(kpis) {
        el('kpisDashboard').innerHTML = kpis.map(k => `
            <div class="col-6 col-md-4 col-xl kpi-col">
                <div class="card-dash kpi-card">
                    <div class="kpi-icono bg-${k.color} bg-opacity-10 text-${k.color}"><i class="bi ${k.icono}"></i></div>
                    <div class="kpi-texto">
                        <div class="kpi-etiqueta text-muted small">${esc(k.etiqueta)}</div>
                        <div class="fs-4 fw-bold">${esc(k.valor)}</div>
                    </div>
                </div>
            </div>`).join('');
    }

    function renderKV(id, items) {
        const c = el(id);
        if (!c) return;
        c.innerHTML = items.map(i => `
            <div class="kv-fila"><span class="text-muted">${esc(i.etiqueta)}</span><span class="kv-valor">${esc(i.valor)}</span></div>`).join('');
    }

    function renderSenderos(lista) {
        const c = el('listaSenderosDestacados');
        if (!c) return;
        c.innerHTML = lista.length ? lista.map((s, i) => `
            <div class="col-12 col-md-6 d-flex">
                <div class="sendero-card-dash ${i === 0 ? 'primero' : ''}">
                    <div class="sendero-card-cuerpo">
                        <img class="img-dash-grande" src="${esc(s.imagen || IMG_SENDERO)}" alt="">
                        <div class="d-flex justify-content-between gap-2">
                            <div style="min-width:0">
                                <div class="small opacity-75">Nombre:</div>
                                <div class="fw-bold text-truncate">${esc(s.nombre)}</div>
                            </div>
                            <div class="text-end flex-shrink-0">
                                <div class="small opacity-75">Longitud:</div>
                                <div class="fw-bold">${esc(s.longitud_km)} Km</div>
                            </div>
                        </div>
                    </div>
                    <div class="sendero-card-pie small">
                        <span>${s.recorridos} recorridos</span>
                        <span><span class="punto-estado" style="background:${COLOR_ESTADO_SENDERO[s.estado] || '#999'}"></span>${esc(s.estado_display)}</span>
                    </div>
                </div>
            </div>`).join('') : '<div class="col-12 text-muted small">Aún no hay senderos registrados.</div>';
    }

    // Tarjetas informativas
    function renderIncidencias(lista) {
        const c = el('listaIncidenciasRecientes');
        if (!c) return;
        c.innerHTML = lista.length ? lista.map((r, i) => `
            <div class="col-12 col-md-6 d-flex">
                <div class="sendero-card-dash ${i === 0 ? 'primero' : ''}">
                    <div class="sendero-card-cuerpo">
                        ${r.foto
                            ? `<img class="img-dash-grande" src="${esc(r.foto)}" alt="">`
                            : `<div class="img-dash-grande img-dash-vacia"><i class="bi bi-image"></i></div>`}
                        <div style="min-width:0">
                            <div class="small opacity-75">Sendero:</div>
                            <div class="fw-bold text-truncate">${esc(r.sendero_nombre)}</div>
                            <div class="small opacity-75 mt-2">Categoría:</div>
                            <div class="fw-bold text-truncate">${esc(r.categoria)}</div>
                        </div>
                    </div>
                    <div class="sendero-card-pie small"><span class="text-truncate">${esc(r.descripcion)}</span></div>
                </div>
            </div>`).join('') : '<div class="col-12 text-muted small">Aún no hay incidencias.</div>';
    }

    function renderActividad(id, lista) {
        const c = el(id);
        if (!c) return;
        if (!lista || !lista.length) {
            c.innerHTML = '<div class="text-muted small py-3">Sin actividad registrada aún.</div>';
            return;
        }
        c.innerHTML = lista.map(a => `
            <div class="actividad-item">
                <div class="actividad-icono"><i class="bi ${ICONOS_TIPO[a.tipo] || 'bi-info-circle text-muted'}"></i></div>
                <div class="flex-grow-1"><div class="fw-semibold">${esc(a.usuario)}</div><div class="small text-muted">${esc(a.fecha)}</div></div>
                <div class="small fw-semibold text-end">${esc(a.tipo_display)}</div>
            </div>`).join('');
    }

    function renderCarrusel(id, bloque) {
        const c = el(id);
        if (!c || !bloque) return;
        el(id + 'Total').textContent = bloque.total;
        c.innerHTML = bloque.items.length ? bloque.items.map(p => `
            <div class="persona-item">
                <img src="${esc(p.foto || IMG_AVATAR)}" alt="">
                <div class="small fw-semibold mt-1">${esc(p.nombre)}</div>
                <div class="small text-primary">${esc(p.subtitulo)}</div>
            </div>`).join('') : '<div class="text-muted small">Sin registros aún.</div>';
    }

    // ---------------------------------------------------------------- gráficos
    // Texto alternativo del gráfico: el canvas por sí solo no dice nada a un lector de pantalla
    function describir(id, titulo, etiquetas, series) {
        const canvas = el(id);
        if (!canvas) return;
        const datos = etiquetas.map((e, i) => `${e}: ${series.map(s => `${s.nombre}${s.valores[i]}`).join(', ')}`).join('; ');
        canvas.setAttribute('role', 'img');
        canvas.setAttribute('aria-label', `${titulo}. ${datos}`);
    }

    // Escribe cada etiqueta dentro de su segmento (o fuera si no cabe), para no depender solo del color
    const etiquetasSegmentos = {
        id: 'etiquetasSegmentos',
        afterDatasetsDraw(chart, _args, opciones) {
            if (!opciones.textos) return;
            const ctx = chart.ctx;
            ctx.save();
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.font = 'bold 12px system-ui, sans-serif';
            chart.getDatasetMeta(0).data.forEach((arco, i) => {
                if (!chart.data.datasets[0].data[i] || !chart.getDataVisibility(i)) return;
                const { x, y, startAngle, endAngle, innerRadius, outerRadius } =
                    arco.getProps(['x', 'y', 'startAngle', 'endAngle', 'innerRadius', 'outerRadius'], true);
                const angulo = (startAngle + endAngle) / 2;
                const radio = innerRadius ? (innerRadius + outerRadius) / 2 : outerRadius * 0.65;
                const lineas = opciones.textos[i];
                const ancho = Math.max(...lineas.map(t => ctx.measureText(t).width));
                // Va dentro solo si las cuatro esquinas del texto quedan dentro del segmento
                const tx = x + Math.cos(angulo) * radio, ty = y + Math.sin(angulo) * radio;
                const medio = ancho / 2 + 2, alto = lineas.length * 7;
                const cabe = [[-medio, -alto], [medio, -alto], [-medio, alto], [medio, alto]].every(([dx, dy]) => {
                    const px = tx + dx - x, py = ty + dy - y, dist = Math.hypot(px, py);
                    const giro = (Math.atan2(py, px) - startAngle + 4 * Math.PI) % (2 * Math.PI);
                    return dist >= innerRadius && dist <= outerRadius && giro <= endAngle - startAngle + 0.001;
                });
                const r = cabe ? radio : outerRadius + 16;
                const cx = x + Math.cos(angulo) * r, cy = y + Math.sin(angulo) * r;
                if (!cabe) {
                    ctx.strokeStyle = '#475569';
                    ctx.beginPath();
                    ctx.moveTo(x + Math.cos(angulo) * outerRadius, y + Math.sin(angulo) * outerRadius);
                    ctx.lineTo(x + Math.cos(angulo) * (outerRadius + 7), y + Math.sin(angulo) * (outerRadius + 7));
                    ctx.stroke();
                }
                ctx.fillStyle = cabe ? opciones.colores[i] : '#111827';
                const salida = cabe ? lineas : [lineas.join(' ')];
                salida.forEach((t, j) => ctx.fillText(t, cx, cy + (j - (salida.length - 1) / 2) * 14));
            });
            ctx.restore();
        },
    };

    function dibujar(id, config) {
        const canvas = el(id);
        if (!canvas) return;
        if (graficos[id]) graficos[id].destroy();
        graficos[id] = new Chart(canvas, config);
    }

    const opcionesBase = {
        responsive: true, maintainAspectRatio: false,
        scales: { y: { beginAtZero: true, ticks: { precision: 0 } }, x: { grid: { display: false } } },
    };

    function dibujarGraficos(d) {
        const s = d.actividad_semanal;
        dibujar('graficoSemanal', {
            type: 'bar',
            data: { labels: s.etiquetas, datasets: [
                { label: 'Reportes', data: s.reportes, backgroundColor: '#5eead4', borderColor: '#115e59', borderWidth: 2, borderRadius: 8 },
                { label: 'Recorridos', data: s.recorridos, backgroundColor: '#1e3a8a', borderRadius: 8 },
            ] },
            options: { ...opcionesBase, plugins: { legend: { position: 'top', align: 'end' } } },
        });

        describir('graficoSemanal', 'Actividad semanal', s.etiquetas, [{ nombre: 'reportes ', valores: s.reportes }, { nombre: 'recorridos ', valores: s.recorridos }]);

        const cats = d.incidencias_categoria;
        const hayCats = cats.some(c => c.valor > 0);
        dibujar('graficoCategorias', {
            type: 'pie',
            data: hayCats
                ? { labels: cats.map((c, i) => `${i + 1} · ${c.etiqueta} (${c.valor})`), datasets: [{ data: cats.map(c => c.valor), backgroundColor: COLORES_CATEGORIA, borderWidth: 2, borderColor: '#fff' }] }
                : { labels: ['Sin datos'], datasets: [{ data: [1], backgroundColor: ['#e5e7eb'] }] },
            plugins: [etiquetasSegmentos],
            options: { responsive: true, maintainAspectRatio: false, layout: { padding: 24 }, plugins: {
                legend: { position: 'bottom' }, tooltip: { enabled: hayCats },
                etiquetasSegmentos: { textos: hayCats ? cats.map((c, i) => [String(i + 1)]) : null, colores: TEXTO_CATEGORIA },
            } },
        });

        dibujar('graficoBalance', {
            type: 'line',
            data: { labels: d.balance_mensual.etiquetas, datasets: [{ label: 'Reportes', data: d.balance_mensual.valores, borderColor: '#3b82f6', backgroundColor: 'rgba(59,130,246,0.15)', fill: true, tension: 0.4, pointRadius: 3 }] },
            options: { ...opcionesBase, plugins: { legend: { display: false } } },
        });

        dibujar('graficoRegistros', {
            type: 'bar',
            data: { labels: d.registros_mensuales.etiquetas, datasets: [{ label: 'Nuevos senderistas', data: d.registros_mensuales.valores, backgroundColor: '#8b5cf6', borderRadius: 8 }] },
            options: { ...opcionesBase, plugins: { legend: { display: false } } },
        });

        dibujar('graficoRecorridos', {
            type: 'line',
            data: { labels: d.recorridos_mensuales.etiquetas, datasets: [{ label: 'Recorridos finalizados', data: d.recorridos_mensuales.valores, borderColor: '#14b8a6', backgroundColor: 'rgba(20,184,166,0.15)', fill: true, tension: 0.4, pointRadius: 3 }] },
            options: { ...opcionesBase, plugins: { legend: { display: false } } },
        });

        const salud = d.salud_senderos;
        const haySalud = salud.some(x => x.valor > 0);
        dibujar('graficoSalud', {
            type: 'doughnut',
            data: haySalud
                ? { labels: salud.map(x => `${x.etiqueta} (${x.valor})`), datasets: [{ data: salud.map(x => x.valor), backgroundColor: salud.map(x => COLOR_ESTADO_SENDERO[x.clave]), borderWidth: 2, borderColor: '#fff' }] }
                : { labels: ['Sin datos'], datasets: [{ data: [1], backgroundColor: ['#e5e7eb'] }] },
            plugins: [etiquetasSegmentos],
            options: { responsive: true, maintainAspectRatio: false, cutout: '35%', layout: { padding: 24 }, plugins: {
                legend: { position: 'bottom' }, tooltip: { enabled: haySalud },
                etiquetasSegmentos: { textos: haySalud ? salud.map(x => [NOMBRE_CORTO_SALUD[x.clave] || x.etiqueta, String(x.valor)]) : null, colores: salud.map(() => '#ffffff') },
            } },
        });

        const unaSerie = (id, titulo, x) => describir(id, titulo, x.etiquetas, [{ nombre: '', valores: x.valores }]);
        unaSerie('graficoBalance', 'Historial de balance de incidencias', d.balance_mensual);
        unaSerie('graficoRegistros', 'Nuevos senderistas por mes', d.registros_mensuales);
        unaSerie('graficoRecorridos', 'Recorridos finalizados por mes', d.recorridos_mensuales);
        describir('graficoCategorias', 'Incidencias por categoría', cats.map(c => c.etiqueta), [{ nombre: '', valores: cats.map(c => c.valor) }]);
        describir('graficoSalud', 'Estado de los senderos', salud.map(x => x.etiqueta), [{ nombre: '', valores: salud.map(x => x.valor) }]);
    }

    // -------------------------------------------------------------------- mapa
    function iniciarMapa() {
        mapa = L.map('mapaCalor').setView([-3.9973, -79.2005], 12);
        const key = window.CARTO_API_KEY || '';
        const url = key
            ? `https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png?key=${key}`
            : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
        L.tileLayer(url, { attribution: '&copy; OpenStreetMap contributors &copy; CARTO', maxZoom: 19, subdomains: 'abcd' }).addTo(mapa);
        setTimeout(() => mapa.invalidateSize(), 200);
    }

    function renderCalor(puntos) {
        if (capaCalor) { mapa.removeLayer(capaCalor); capaCalor = null; }
        if (!puntos.length) return;
        capaCalor = L.heatLayer(puntos, {
            radius: 28, blur: 22, maxZoom: 17, minOpacity: 0.4,
            gradient: { 0.2: '#3b82f6', 0.45: '#22d3ee', 0.65: '#facc15', 0.85: '#f97316', 1: '#dc2626' },
        }).addTo(mapa);
        mapa.fitBounds(puntos.map(p => [p[0], p[1]]), { padding: [40, 40], maxZoom: 15 });
    }

    function renderSinActividad(lista, umbral) {
        el('umbralSinActividad').textContent = umbral;
        ultimaListaSinActividad = lista;
        const c = el('listaSinActividad');
        if (!lista.length) {
            c.innerHTML = '<div class="text-success small py-2">Ningún recorrido en curso presenta pérdida de señal GPS.</div>';
            return;
        }
        // Conserva aquí EXACTAMENTE tu plantilla actual de cada .alerta-item (con data-i="${i}")
        const conFoco = c.contains(document.activeElement) ? document.activeElement.dataset.i : null;
        c.innerHTML = lista.map((s, i) => `<div class="alerta-item" data-i="${i}" role="button" tabindex="0">
            <strong>${esc(s.usuario)}</strong> · ${esc(s.sendero)}<br>
            <small>hace ${hace(s.hace_minutos)} · ±${s.precision_m} m</small></div>`).join('');
        if (conFoco) c.querySelector(`[data-i="${conFoco}"]`)?.focus({ preventScroll: true });
    }

    // ---- Mapa propio del modal "sin señal" ----
    let mapaSenal = null;
    let sesionSenal = null;
    const modalSenalEl = el('modalMapaSenal');
    document.body.appendChild(modalSenalEl);           // evita problemas de z-index
    const modalSenal = new bootstrap.Modal(modalSenalEl);

    el('listaSinActividad').addEventListener('click', function (e) {
        const item = e.target.closest('.alerta-item');
        if (!item) return;
        sesionSenal = ultimaListaSinActividad[Number.parseInt(item.dataset.i, 10)];
        if (!sesionSenal) return;
        el('modalSenalTitulo').textContent = sesionSenal.usuario;
        el('modalSenalSub').textContent = sesionSenal.sendero;
        el('modalSenalDetalle').textContent =
            'Última señal: ' + sesionSenal.ultima_hora + ' · hace ' + hace(sesionSenal.hace_minutos) +
            ' · precisión ±' + sesionSenal.precision_m + ' m';
        modalSenal.show();
    });

    // Enter o espacio abren la alerta igual que el clic
    el('listaSinActividad').addEventListener('keydown', function (e) {
        const item = e.target.closest('.alerta-item');
        if (!item || (e.key !== 'Enter' && e.key !== ' ')) return;
        e.preventDefault();
        item.click();
    });

    modalSenalEl.addEventListener('shown.bs.modal', function () {
        const s = sesionSenal;
        if (!s) return;
        mapaSenal = L.map('mapaSenal', { attributionControl: true }).setView([s.lat, s.lon], 16);
        mapaSenal.attributionControl.setPosition('topright');

        let capaBase = null;
        mapa.eachLayer(function (l) {
            if (!capaBase && l instanceof L.TileLayer) capaBase = l;
        });
        if (capaBase) L.tileLayer(capaBase._url, capaBase.options).addTo(mapaSenal);

        if (s.precision_m) {
            L.circle([s.lat, s.lon], { radius: s.precision_m, color: '#b91c1c', weight: 1, fillOpacity: 0.12 }).addTo(mapaSenal);
        }
        L.circleMarker([s.lat, s.lon], { radius: 9, color: '#b91c1c', fillColor: '#ef4444', fillOpacity: 0.9, weight: 2 })
            .addTo(mapaSenal)
            .bindPopup('<strong>' + esc(s.usuario) + '</strong><br>' + esc(s.sendero) +
                    '<br>Última posición a las ' + esc(String(s.ultima_hora)) +
                    '<br>Hace ' + hace(s.hace_minutos) + ' · ±' + s.precision_m + ' m')
            .openPopup();
        mapaSenal.invalidateSize();
    });

    modalSenalEl.addEventListener('hidden.bs.modal', function () {
        if (mapaSenal) { mapaSenal.remove(); mapaSenal = null; }
        const i = ultimaListaSinActividad.indexOf(sesionSenal);
        el('listaSinActividad').querySelector(`[data-i="${i >= 0 ? i : 0}"]`)?.focus();
    });

    // ------------------------------------------------------------------- carga
    async function cargar(primera) {
        try {
            const resp = await fetch(API, { credentials: 'same-origin' });
            if (!resp.ok) return;
            const d = await resp.json();

            // Estos bloques se refrescan siempre (el de "sin señal" es sensible al tiempo)
            renderKpis(d.kpis);
            renderSinActividad(d.sin_actividad, d.umbral_sin_senal_min);
            renderActividad('listaActividad', d.actividad_reciente);

            if (!primera) return;

            renderKV('sensadoOportunista', d.sensado.oportunista);
            renderKV('sensadoParticipativo', d.sensado.participativo);
            renderKV('listaComunidad', d.comunidad);
            renderSenderos(d.senderos_destacados || []);
            renderIncidencias(d.incidencias_recientes || []);
            renderActividad('listaActividadSenderistas', d.actividad_reciente_senderistas);
            renderCarrusel('carruselPrincipal', d.carrusel_principal);
            renderCarrusel('carruselSenderistas', d.carrusel_senderistas);
            dibujarGraficos(d);
            renderCalor(d.calor);
        } catch (e) {
            console.error('Error cargando el dashboard:', e);
        }
    }

    iniciarMapa();
    void cargar(true);   // cargar() captura sus propios errores
    setInterval(() => cargar(false), INTERVALO_REFRESCO_MS);
});