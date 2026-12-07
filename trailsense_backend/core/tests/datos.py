"""Datos y utilidades comunes para las pruebas de caja blanca.

Todo se crea en la base temporal de pruebas. Los usuarios no tienen
contraseña utilizable: en las pruebas se autentican con force_authenticate
o con un token JWT generado en el momento.
"""
import io
import math

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import LineString, Point
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework_simplejwt.tokens import RefreshToken

from apps.reportes.models import Reporte
from apps.senderos.models import Sendero

# Sendero de prueba: línea recta de sur a norte (unos 1,1 km) en la ciudad de Loja
LON_BASE = -79.2000
LAT_INICIO = -4.0000
LAT_FIN = -3.9900
LAT_MEDIA = -3.9950

METROS_POR_GRADO_LAT = 110574
METROS_POR_GRADO_LON_ECUADOR = 111320


def desplazar(metros_este=0, metros_norte=0, lon=LON_BASE, lat=LAT_MEDIA):
    """Punto desplazado unos metros desde (lon, lat). Por defecto, el centro del sendero."""
    dlat = metros_norte / METROS_POR_GRADO_LAT
    dlon = metros_este / (METROS_POR_GRADO_LON_ECUADOR * math.cos(math.radians(lat)))
    return Point(lon + dlon, lat + dlat, srid=4326)


def crear_usuario(alias, rol='ciudadano'):
    usuario_modelo = get_user_model()
    return usuario_modelo.objects.create_user(
        username=alias, email=f"{alias}@prueba.test", password=None, rol=rol,
    )


def crear_sendero(nombre='Sendero de prueba', lon=LON_BASE, **extra):
    geometria = LineString((lon, LAT_INICIO), (lon, LAT_FIN), srid=4326)
    return Sendero.objects.create(nombre=nombre, geometria=geometria, **extra)


def crear_reporte(usuario, sendero, punto=None, categoria='deterioro', estado='pendiente', hace=None):
    """Crea un reporte. Con `hace` (timedelta) se cambia su fecha de creación hacia atrás."""
    reporte = Reporte.objects.create(
        usuario=usuario, sendero=sendero, ubicacion=punto or desplazar(),
        categoria=categoria, descripcion='Reporte de prueba', estado=estado,
    )
    if hace is not None:
        Reporte.objects.filter(pk=reporte.pk).update(fecha_creacion=timezone.now() - hace)
        reporte.refresh_from_db()
    return reporte


def imagen_prueba(nombre='foto.png'):
    """Imagen PNG válida de 1x1 píxel, creada en memoria."""
    contenido = io.BytesIO()
    Image.new('RGB', (1, 1), color=(40, 109, 212)).save(contenido, 'PNG')
    return SimpleUploadedFile(nombre, contenido.getvalue(), content_type='image/png')


def token_para(usuario):
    return str(RefreshToken.for_user(usuario).access_token)
