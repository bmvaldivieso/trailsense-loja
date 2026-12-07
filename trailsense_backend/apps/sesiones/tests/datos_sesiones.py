"""Utilidades para crear sesiones de caminata y puntos GPS en las pruebas."""
from datetime import timedelta

from django.utils import timezone

from apps.sesiones.models import PuntoGPS, SesionCaminata
from core.tests.datos import LON_BASE, desplazar


def crear_sesion(usuario, hace=timedelta(minutes=30), estado='en_curso', **extra):
    """Sesión iniciada hace `hace`. La hora de inicio se ajusta después de crearla."""
    sesion = SesionCaminata.objects.create(usuario=usuario, estado=estado, **extra)
    SesionCaminata.objects.filter(pk=sesion.pk).update(iniciado_en=timezone.now() - hace)
    sesion.refresh_from_db()
    return sesion


def agregar_punto(sesion, metros_norte=0, metros_este=0, minutos=0, inicia_tramo=False, lon=LON_BASE):
    """Punto GPS capturado `minutos` después del inicio de la sesión."""
    return PuntoGPS.objects.create(
        sesion=sesion,
        ubicacion=desplazar(metros_este=metros_este, metros_norte=metros_norte, lon=lon),
        capturado_en=sesion.iniciado_en + timedelta(minutes=minutos),
        inicia_tramo=inicia_tramo,
    )


def puntos_de(sesion):
    return list(sesion.puntos.order_by('capturado_en'))
