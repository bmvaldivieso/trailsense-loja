import math

from django.contrib.gis.geos import Point
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.measure import D
from rest_framework_gis.pagination import GeoJsonPagination

from rest_framework import viewsets, permissions
from rest_framework.exceptions import ValidationError
from .models import Sendero
from .serializers import SenderoSerializer
from core.permissions.roles import EsGestorSenderos

from django.shortcuts import get_object_or_404
from django.db.models import Count, Sum
from apps.sesiones.models import SesionCaminata

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status


def _parametro_numerico(params, nombre, minimo=None, maximo=None):
    """
    Devuelve el parámetro como número, o None si no se envió.
    Responde 400 si no es un número o está fuera del rango permitido.
    """
    texto = params.get(nombre)
    if not texto:
        return None
    try:
        valor = float(texto)
    except ValueError:
        valor = math.nan
    fuera_de_rango = (
        not math.isfinite(valor)
        or (minimo is not None and valor < minimo)
        or (maximo is not None and valor > maximo)
    )
    if fuera_de_rango:
        raise ValidationError({
            "error": "parametro_invalido",
            "message": f"El parámetro «{nombre}» no es un número válido.",
        })
    return valor


class SenderoViewSet(viewsets.ModelViewSet):
    serializer_class = SenderoSerializer
    pagination_class = GeoJsonPagination

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy'):
            return [permissions.IsAuthenticated(), EsGestorSenderos()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        qs = Sendero.objects.all()
        params = self.request.query_params

        dificultad = params.get('dificultad')
        if dificultad:
            qs = qs.filter(dificultad=dificultad)

        estado = params.get('estado')
        if estado:
            qs = qs.filter(estado=estado)

        longitud_min = _parametro_numerico(params, 'longitud_min', minimo=0)
        if longitud_min is not None:
            qs = qs.filter(longitud_km__gte=longitud_min)

        longitud_max = _parametro_numerico(params, 'longitud_max', minimo=0)
        if longitud_max is not None:
            qs = qs.filter(longitud_km__lte=longitud_max)

        lat = _parametro_numerico(params, 'lat', minimo=-90, maximo=90)
        lon = _parametro_numerico(params, 'lon', minimo=-180, maximo=180)
        radio_km = _parametro_numerico(params, 'radio_km', minimo=0)

        if lat is not None and lon is not None:
            punto = Point(lon, lat, srid=4326)
            qs = qs.annotate(distancia=Distance('geometria', punto))
            if radio_km is not None:
                qs = qs.filter(geometria__distance_lte=(punto, D(km=radio_km)))
            qs = qs.order_by('distancia')

        return qs


class SenderoEstadisticasView(APIView):
    """
    GET /api/senderos/<id>/estadisticas/

    Indicadores de uso de un sendero (Sprint 9): cuántos recorridos
    finalizados tuvo, distancia total caminada en él y cuántos
    senderistas distintos lo han recorrido.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        sendero = get_object_or_404(Sendero, pk=pk)
        stats = SesionCaminata.objects.filter(sendero=sendero, estado='finalizada').aggregate(
            total_recorridos=Count('id'),
            distancia_total_km=Sum('distancia_km'),
            senderistas_unicos=Count('usuario', distinct=True),
        )
        return Response({
            "sendero_id": sendero.id,
            "sendero_nombre": sendero.nombre,
            "total_recorridos": stats['total_recorridos'] or 0,
            "distancia_total_km": round(stats['distancia_total_km'] or 0, 2),
            "senderistas_unicos": stats['senderistas_unicos'] or 0,
        })        