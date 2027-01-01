from datetime import date

from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication

from core.permissions.roles import EsAdminOSuperusuario, EsSuperusuario
from .models import RegistroActividad
from .utils import registrar_actividad
from .pdf import generar_pdf_actividades

from django.utils import timezone


def _filtrar_por_fechas(qs, params):
    """Aplica ?desde= y ?hasta= (AAAA-MM-DD). Responde 400 si la fecha no es válida."""
    for nombre, filtro in (('desde', 'fecha__date__gte'), ('hasta', 'fecha__date__lte')):
        texto = params.get(nombre)
        if not texto:
            continue
        try:
            fecha = date.fromisoformat(texto)
        except ValueError:
            raise ValidationError({
                "error": "parametro_invalido",
                "message": f"La fecha «{nombre}» no es válida. Usa el formato AAAA-MM-DD.",
            })
        qs = qs.filter(**{filtro: fecha})
    return qs


class HistorialSenderistasListView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated, EsAdminOSuperusuario]

    def get(self, request):
        actividades = self._queryset(request)
        data = [{
            "id": a.id, "tipo": a.tipo, "tipo_display": a.get_tipo_display(),
            "fecha": timezone.localtime(a.fecha).strftime('%d/%m/%Y %H:%M'),
            "usuario_nombre": f"{a.usuario.first_name} {a.usuario.last_name}".strip() or a.usuario.email,
            "descripcion": a.descripcion,
        } for a in actividades]
        return Response(data)

    def _queryset(self, request):
        qs = RegistroActividad.objects.filter(usuario__rol='ciudadano').select_related('usuario')
        return _filtrar_por_fechas(qs, request.query_params)


class HistorialSenderistasPDFView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated, EsAdminOSuperusuario]

    def get(self, request):
        actividades = HistorialSenderistasListView()._queryset(request)
        registrar_actividad(request.user, 'descarga_pdf_historial', 'Historial de senderistas')
        return generar_pdf_actividades('Historial de Actividad — Senderistas', actividades, 'historial_senderistas.pdf')


class HistorialAdminsListView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated, EsSuperusuario]

    def get(self, request):
        actividades = self._queryset(request)
        data = [{
            "id": a.id, "tipo": a.tipo, "tipo_display": a.get_tipo_display(),
            "fecha": timezone.localtime(a.fecha).strftime('%d/%m/%Y %H:%M'),
            "usuario_nombre": f"{a.usuario.first_name} {a.usuario.last_name}".strip() or a.usuario.email,
            "descripcion": a.descripcion,
        } for a in actividades]
        return Response(data)

    def _queryset(self, request):
        qs = RegistroActividad.objects.filter(usuario__rol__in=('administrador', 'superusuario')).select_related('usuario')
        return _filtrar_por_fechas(qs, request.query_params)


class HistorialAdminsPDFView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated, EsSuperusuario]

    def get(self, request):
        actividades = HistorialAdminsListView()._queryset(request)
        registrar_actividad(request.user, 'descarga_pdf_historial', 'Historial de administradores')
        return generar_pdf_actividades('Historial de Actividad — Administradores', actividades, 'historial_admins.pdf')