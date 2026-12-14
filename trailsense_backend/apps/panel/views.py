from django.contrib.gis.geos import GEOSGeometry
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views import View
from django.views.generic import TemplateView

from core.mixins.panel_mixins import PanelAccesoMixin, SuperusuarioAccesoMixin, PermisoSenderosMixin, SoloAdministradorMixin
from apps.senderos.models import Sendero

from django.conf import settings

from apps.actividad.utils import registrar_actividad

from apps.notificaciones.servicios import notificar_cambio_estado

from apps.senderos.servicios_geo import completar_direccion

URL_DASHBOARD_SUPERUSUARIO = "panel:superusuario-dashboard"
URL_SENDEROS = "panel:senderos"
TEMPLATE_DETALLE_SENDERO = "panel/detalle_sendero.html"


class PanelLoginView(View):
    """
    Login del panel administrativo (basado en sesión, no JWT).
    Solo permite ingresar a usuarios con rol administrador/superusuario.
    """
    template_name = "panel/login.html"

    def get(self, request):
        if request.user.is_authenticated:
            if request.user.rol == "superusuario":
                return redirect(URL_DASHBOARD_SUPERUSUARIO)
            if request.user.rol == "administrador":
                return redirect("panel:dashboard")
        return render(request, self.template_name)

    def post(self, request):
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")

        if not email or not password:
            messages.error(request, "Ingresa tu correo y contraseña.")
            return render(request, self.template_name)

        usuario = authenticate(request, username=email, password=password)

        if usuario is None:
            messages.error(request, "Credenciales incorrectas.")
            return render(request, self.template_name)

        if usuario.rol not in ("administrador", "superusuario"):
            messages.error(request, "Tu cuenta no tiene permisos para acceder al panel.")
            return render(request, self.template_name)

        login(request, usuario)

        if usuario.rol == "superusuario":
            return redirect(URL_DASHBOARD_SUPERUSUARIO)
        return redirect("panel:dashboard")


class PanelLogoutView(View):
    def get(self, request):
        logout(request)
        return redirect("panel:login")

    def post(self, request):
        logout(request)
        return redirect("panel:login")


class DashboardView(PanelAccesoMixin, TemplateView):
    template_name = "panel/dashboard.html"

    # El superusuario nunca debe ver el dashboard del administrador
    def get(self, request, *args, **kwargs):
        if request.user.rol == "superusuario":
            return redirect(URL_DASHBOARD_SUPERUSUARIO)
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["active_page"] = "dashboard"
        context["page_title"] = "Descripción General"
        context["carto_api_key"] = settings.CARTO_BASEMAPS_API_KEY
        context["es_superusuario"] = False
        return context


class SenderosPanelView(PermisoSenderosMixin, View):
    template_name = "panel/senderos.html"

    def get(self, request):
        senderos = Sendero.objects.all()
        return render(request, self.template_name, {
            "active_page": "senderos",
            "page_title": "Senderos",
            "senderos": senderos,
        })


def _asignar_campos_sendero(sendero, datos):
    """Copia al sendero los campos del formulario (sin la geometría)."""
    sendero.nombre = datos.get("nombre", "").strip()
    sendero.descripcion = datos.get("descripcion", "").strip()
    sendero.canton = datos.get("canton", "Loja").strip()
    sendero.dificultad = datos.get("dificultad", "media")
    sendero.estado = datos.get("estado", "bueno")
    sendero.longitud_km = datos.get("longitud_km") or 0
    sendero.horario_apertura = datos.get("horario_apertura") or None
    sendero.horario_cierre = datos.get("horario_cierre") or None
    sendero.direccion = datos.get("direccion", "").strip()


def _geometria_desde_wkt(wkt):
    """Devuelve el LINESTRING del texto WKT, o None si no es válido."""
    try:
        # Limpia cualquier salto de línea o espacio oculto
        geom = GEOSGeometry(" ".join(wkt.split()), srid=4326)
    except Exception:
        return None
    return geom if geom.geom_type == "LineString" else None


def _actualizar_direccion(request, sendero, direccion_anterior, geometria_anterior):
    # Si el trazado cambió y el admin no tocó la dirección, la anterior ya no corresponde: se recalcula
    if (geometria_anterior is not None and sendero.direccion == direccion_anterior
            and not sendero.geometria.equals_exact(geometria_anterior, 1e-7)):
        sendero.direccion = ""
    completar_direccion(sendero)            # solo actúa si la dirección quedó vacía
    if not sendero.direccion:
        messages.warning(request, "No se pudo calcular la dirección automáticamente. Puedes escribirla al editar el sendero.")


class DetalleSenderoPanelView(PermisoSenderosMixin, View):
    template_name = TEMPLATE_DETALLE_SENDERO

    def get(self, request, pk=None):
        sendero = get_object_or_404(Sendero, pk=pk) if pk else None
        return render(request, self.template_name, {
            "active_page": "senderos",
            "page_title": f"Editar {sendero.nombre}" if sendero else "Nuevo Sendero",
            "sendero": sendero,
            "carto_api_key": settings.CARTO_BASEMAPS_API_KEY,
        })

    def post(self, request, pk=None):
        es_creacion = pk is None
        sendero = get_object_or_404(Sendero, pk=pk) if pk else Sendero()
        estado_anterior = sendero.estado
        direccion_anterior = sendero.direccion
        geometria_anterior = None if es_creacion else sendero.geometria

        _asignar_campos_sendero(sendero, request.POST)

        geom = _geometria_desde_wkt(request.POST.get("geometria_wkt", "").strip())
        if geom is None:
            messages.error(
                request,
                "La geometría no es válida. Usa el formato: LINESTRING(lon lat, lon lat, ...)"
            )
            return render(request, self.template_name, {
                "active_page": "senderos",
                "page_title": "Nuevo Sendero" if pk is None else f"Editar {sendero.nombre}",
                "sendero": sendero if pk else None,
                "carto_api_key": settings.CARTO_BASEMAPS_API_KEY,
            })
        sendero.geometria = geom

        _actualizar_direccion(request, sendero, direccion_anterior, geometria_anterior)

        if "imagen_portada" in request.FILES:
            sendero.imagen_portada = request.FILES["imagen_portada"]

        if es_creacion:
            sendero.creado_por = request.user

        sendero.save()

        if not es_creacion and estado_anterior != sendero.estado:
            notificar_cambio_estado(sendero, estado_anterior)

        registrar_actividad(
            request.user,
            'sendero_creado' if es_creacion else 'sendero_actualizado',
            f"Sendero: {sendero.nombre}"
        )

        messages.success(request, "Sendero guardado correctamente.")
        return redirect(URL_SENDEROS)


class EliminarSenderoPanelView(PermisoSenderosMixin, View):
    def post(self, request, pk):
        sendero = get_object_or_404(Sendero, pk=pk)
        nombre = sendero.nombre
        sendero.delete()
        registrar_actividad(request.user, 'sendero_eliminado', f"Sendero: {nombre}")
        messages.success(request, "Sendero eliminado correctamente.")
        return redirect(URL_SENDEROS)






class RecorridosPanelView(PanelAccesoMixin, View):
    template_name = "panel/recorridos.html"

    def get(self, request):
        return render(request, self.template_name, {
            "active_page": "recorridos",
            "page_title": "Recorridos",
            "carto_api_key": settings.CARTO_BASEMAPS_API_KEY,
        })        






class IncidenciasPanelView(PanelAccesoMixin, View):
    template_name = "panel/incidencias.html"

    def get(self, request):
        return render(request, self.template_name, {"active_page": "incidencias", "page_title": "Incidencias"})


class DetalleIncidenciaPanelView(PanelAccesoMixin, View):
    template_name = "panel/detalle_incidencia.html"

    def get(self, request, pk):
        return render(request, self.template_name, {
            "active_page": "incidencias",
            "page_title": "Detalle de Incidencia",
            "reporte_id": pk,
            "carto_api_key": settings.CARTO_BASEMAPS_API_KEY,
        })






class DashboardSuperusuarioPanelView(SuperusuarioAccesoMixin, TemplateView):
    template_name = "panel/dashboard_superusuario.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["active_page"] = "superusuario-dashboard"
        context["page_title"] = "Descripción General"
        context["carto_api_key"] = settings.CARTO_BASEMAPS_API_KEY
        context["es_superusuario"] = True
        return context


class AdminsPanelView(SuperusuarioAccesoMixin, View):
    def get(self, request):
        return render(request, "panel/usuarios.html", {"active_page": "superusuario-usuarios", "page_title": "Usuarios"})


class SenderistasPanelView(PanelAccesoMixin, View):
    def get(self, request):
        return render(request, "panel/senderistas.html", {"active_page": "senderistas", "page_title": "Senderistas"})


class HistorialSenderistasPanelView(PanelAccesoMixin, View):
    def get(self, request):
        return render(request, "panel/historial_senderistas.html", {"active_page": "historial", "page_title": "Historial de actividad"})


class HistorialAdminsPanelView(SuperusuarioAccesoMixin, View):
    def get(self, request):
        return render(request, "panel/historial_admins.html", {"active_page": "superusuario-historial", "page_title": "Historial de actividad"})



class NotificacionesPanelView(PanelAccesoMixin, View):
    def get(self, request):
        return render(request, "panel/notificaciones.html", {"active_page": "notificaciones", "page_title": "Notificaciones"})



class MapaInteractivoPanelView(SoloAdministradorMixin, View):
    def get(self, request):
        return render(request, "panel/mapa.html", {
            "active_page": "mapa",
            "page_title": "Mapa",
            "carto_api_key": settings.CARTO_BASEMAPS_API_KEY,
        })