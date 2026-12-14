from datetime import timedelta

from django.db.models import Q
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django.utils.timesince import timesince
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.estadisticas.dashboard import sin_actividad
from apps.reportes.models import Reporte
from apps.senderos.models import Sendero
from apps.usuarios.models import Usuario
from core.permissions.roles import EsAdminOSuperusuario

from apps.actividad.models import RegistroActividad

LIMITE = 5
URL_SENDEROS = 'panel:senderos'
URL_INCIDENCIAS = 'panel:incidencias'


def _url(nombre, *args, alterno='panel:dashboard'):
    try:
        return reverse(nombre, args=args)
    except NoReverseMatch:
        return reverse(alterno)


def _filtro_persona(q, prefijo=''):
    return (Q(**{f'{prefijo}first_name__icontains': q}) | Q(**{f'{prefijo}last_name__icontains': q})
            | Q(**{f'{prefijo}email__icontains': q}))


def _persona(u, url):
    return {'titulo': f'{u.first_name} {u.last_name}'.strip() or u.email,
            'detalle': u.email, 'url': f'{url}?id={u.pk}'}


class BuscadorGlobalAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated, EsAdminOSuperusuario]

    def get(self, request):
        q = (request.query_params.get('q') or '').strip()
        if len(q) < 2:
            return Response({'grupos': []})

        es_super = request.user.rol == 'superusuario'

        if es_super:                                           # solo administradores
            url_admins = _url('panel:superusuario-usuarios')
            admins = Usuario.objects.filter(rol='administrador').filter(
                _filtro_persona(q) | Q(cedula__icontains=q))[:LIMITE]
            grupos = [{'nombre': 'Administradores', 'icono': 'bi-shield-check',
                       'items': [_persona(u, url_admins) for u in admins]}]
            return Response({'grupos': [g for g in grupos if g['items']]})

        grupos = []
        if request.user.is_staff:
            senderos = Sendero.objects.filter(
                Q(nombre__icontains=q) | Q(canton__icontains=q) | Q(direccion__icontains=q))[:LIMITE]
            grupos.append({'nombre': 'Senderos', 'icono': 'bi-signpost-split', 'items': [
                {'titulo': s.nombre, 'detalle': ' · '.join(t for t in (s.canton, s.direccion) if t),
                 'url': _url('panel:detalle-sendero', s.pk, alterno=URL_SENDEROS)} for s in senderos]})

            filtro = (Q(descripcion__icontains=q) | Q(sendero__nombre__icontains=q) | _filtro_persona(q, 'usuario__'))
            if q.isdigit():
                filtro |= Q(pk=int(q))
            incidencias = (Reporte.objects.select_related('usuario', 'sendero')
                        .filter(filtro).order_by('-fecha_creacion')[:LIMITE])
            grupos.append({'nombre': 'Incidencias', 'icono': 'bi-megaphone', 'items': [
                {'titulo': f'Incidencia {r.pk} · {r.get_categoria_display()}',
                'detalle': f'{r.sendero.nombre} · {r.get_estado_display()}',
                'url': _url('panel:detalle-incidencia', r.pk, alterno=URL_INCIDENCIAS)} for r in incidencias]})

        url_senderistas = _url('panel:senderistas')
        senderistas = Usuario.objects.filter(rol='ciudadano').filter(_filtro_persona(q) | Q(cedula__icontains=q))[:LIMITE]
        grupos.append({'nombre': 'Senderistas', 'icono': 'bi-person', 'items': [
            _persona(u, url_senderistas) for u in senderistas]})

        return Response({'grupos': [g for g in grupos if g['items']]})


def _alertas_sin_senal(es_super):
    n = len(sin_actividad())
    if not n:
        return [], 0
    return [{'icono': 'bi-wifi-off', 'color': '#ef4444',
             'titulo': f'{n} recorrido(s) sin señal GPS',
             'detalle': 'Revisa su última posición conocida',
             'url': _url('panel:superusuario-dashboard' if es_super else 'panel:dashboard')}], n


def _alertas_superusuario():
    items, total = [], 0
    semana = timezone.now() - timedelta(days=7)
    n = Usuario.objects.filter(rol='administrador', date_joined__gte=semana).count()
    if n:
        total += n
        items.append({'icono': 'bi-person-plus', 'color': '#3b82f6',
                      'titulo': f'{n} administrador(es) nuevo(s)', 'detalle': 'En los últimos 7 días',
                      'url': _url('panel:superusuario-usuarios')})

    hace_24h = timezone.now() - timedelta(hours=24)
    n_act = RegistroActividad.objects.filter(usuario__rol='administrador', fecha__gte=hace_24h).count()
    if n_act:                    # informativo: NO suma al número rojo
        items.append({'icono': 'bi-clock-history', 'color': '#64748b',
                      'titulo': f'{n_act} acción(es) de administradores', 'detalle': 'En las últimas 24 horas',
                      'url': _url('panel:superusuario-historial')})
    return items, total


def _alertas_senderos_criticos(usuario):
    if not usuario.is_staff:
        return [], 0
    criticos = Sendero.objects.filter(estado='critico').order_by('nombre')
    n = criticos.count()
    if not n:
        return [], 0
    items = [{'icono': 'bi-exclamation-triangle', 'color': '#f97316',
              'titulo': f'{n} sendero(s) en estado crítico',
              'detalle': 'Ver solo los críticos',
              'url': _url(URL_SENDEROS) + '?estado=critico'}]
    for s in criticos[:LIMITE]:          # uno por sendero, igual que las incidencias pendientes
        items.append({'icono': 'bi-signpost-split', 'color': '#dc2626',
                      'titulo': s.nombre,
                      'detalle': ' · '.join(t for t in ('Estado crítico', s.canton) if t),
                      'url': _url('panel:detalle-sendero', s.pk, alterno=URL_SENDEROS)})
    return items, n


def _alertas_incidencias_pendientes():
    pendientes = Reporte.objects.filter(estado='pendiente')
    n = pendientes.count()
    if not n:
        return [], 0
    items = [{'icono': 'bi-hourglass-split', 'color': '#eab308',
              'titulo': f'{n} incidencia(s) pendiente(s) de revisión',
              'detalle': 'Aprobar o rechazar', 'url': _url(URL_INCIDENCIAS)}]
    for r in pendientes.select_related('sendero').order_by('-fecha_creacion')[:LIMITE]:
        items.append({'icono': 'bi-megaphone', 'color': '#64748b',
                      'titulo': f'Incidencia {r.pk} · {r.get_categoria_display()}',
                      'detalle': f'{r.sendero.nombre} · hace {timesince(r.fecha_creacion).split(",")[0]}',
                      'url': _url('panel:detalle-incidencia', r.pk, alterno=URL_INCIDENCIAS)})
    return items, n


class AlertasPanelAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated, EsAdminOSuperusuario]

    def get(self, request):
        es_super = request.user.rol == 'superusuario'
        items, total = _alertas_sin_senal(es_super)

        if es_super:
            grupos = [_alertas_superusuario()]
        else:
            grupos = [_alertas_senderos_criticos(request.user), _alertas_incidencias_pendientes()]
        for items_grupo, total_grupo in grupos:
            items += items_grupo
            total += total_grupo

        return Response({'total': total, 'items': items})
