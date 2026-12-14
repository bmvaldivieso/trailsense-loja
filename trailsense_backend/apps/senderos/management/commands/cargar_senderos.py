"""
Carga de senderos reales obtenidos de Wikiloc (sección 5.1.2 del TIC).

Lee un archivo índice JSON (una entrada por sendero) y el GPX de cada uno, y crea los
senderos con las mismas reglas que el formulario del panel web:
  - procesar_traza(): lectura segura del GPX, quita duplicados, simplifica (RDP, máx. 500 puntos)
    y calcula la longitud desde el trazado completo.
  - completar_direccion(): calles/dirección con Nominatim (1 consulta por segundo).

Uso:
  python manage.py cargar_senderos --carpeta "ruta/data senderos wikiloc" --usuario correo@dominio --simulacion
  python manage.py cargar_senderos --carpeta "ruta/data senderos wikiloc" --usuario correo@dominio

Cada ejecución genera un archivo de registro (log) con el resultado de cada sendero y los totales.
"""
import json
from datetime import datetime
from pathlib import Path

from defusedxml import ElementTree as ET
from django.contrib.auth import get_user_model
from django.contrib.gis.geos import GEOSGeometry
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.actividad.utils import registrar_actividad
from apps.senderos.models import Sendero
from apps.senderos.servicios_geo import (
    ArchivoTrazaError, completar_direccion, extraer_puntos, haversine_m, procesar_traza,
)

DIFICULTADES = {'baja', 'media', 'alta'}
CAMPOS_OBLIGATORIOS = ('gpx', 'nombre', 'dificultad', 'canton', 'autor_wikiloc')
SALTO_SOSPECHOSO_M = 300      # distancia entre dos puntos seguidos que sugiere un salto de GPS
DIFERENCIA_LONGITUD_PCT = 15  # diferencia con la longitud de Wikiloc que conviene revisar


class Command(BaseCommand):
    help = 'Carga los senderos de Wikiloc desde un archivo índice JSON y sus archivos GPX.'

    def add_arguments(self, parser):
        parser.add_argument('--carpeta', required=True,
                            help='Carpeta "data senderos wikiloc" (se buscan los GPX en sus subcarpetas).')
        parser.add_argument('--indice', default='senderos_wikiloc.json',
                            help='Archivo índice JSON. Ruta relativa a --carpeta o absoluta.')
        parser.add_argument('--usuario', required=True,
                            help='Correo del superusuario que queda como creador de los senderos.')
        parser.add_argument('--simulacion', action='store_true',
                            help='Procesa y revisa todo sin guardar nada ni consultar Nominatim.')
        parser.add_argument('--sin-historial', action='store_true',
                            help='No registra "Sendero creado" en el historial de actividad.')
        parser.add_argument('--log', default=None,
                            help='Ruta del archivo de registro. Por defecto, dentro de --carpeta.')

    # ------------------------------------------------------------------ utilidades
    def _escribir(self, texto, estilo=None):
        self._log.write(texto + '\n')
        self._log.flush()
        self.stdout.write(estilo(texto) if estilo else texto)

    @staticmethod
    def _revisar_gpx(contenido, nombre, longitud_km, longitud_wikiloc):
        """Observaciones de calidad del trazado (no impiden la carga)."""
        obs = []
        raiz = ET.fromstring(contenido)
        segmentos = sum(1 for el in raiz.iter() if el.tag.rsplit('}', 1)[-1] == 'trkseg')
        if segmentos > 1:
            obs.append(f'{segmentos} segmentos (se unen en un solo trazado)')
        puntos = extraer_puntos(contenido, nombre)
        saltos = [haversine_m(puntos[i], puntos[i + 1]) for i in range(len(puntos) - 1)]
        grandes = [s for s in saltos if s > SALTO_SOSPECHOSO_M]
        if grandes:
            obs.append(f'{len(grandes)} saltos > {SALTO_SOSPECHOSO_M} m (máx. {max(grandes):.0f} m)')
        if longitud_wikiloc:
            dif = abs(longitud_km - longitud_wikiloc) / longitud_wikiloc * 100
            if dif > DIFERENCIA_LONGITUD_PCT:
                obs.append(f'longitud {longitud_km} km vs {longitud_wikiloc} km en Wikiloc ({dif:.0f} %)')
        inicio_fin = haversine_m(puntos[0], puntos[-1])
        return obs, inicio_fin

    @staticmethod
    def _rutas(o):
        carpeta = Path(o['carpeta']).expanduser().resolve()
        if not carpeta.is_dir():
            raise CommandError(f'No existe la carpeta: {carpeta}')
        indice = Path(o['indice'])
        indice = indice if indice.is_absolute() else carpeta / indice
        if not indice.is_file():
            raise CommandError(f'No existe el archivo índice: {indice}')
        return carpeta, indice

    @staticmethod
    def _superusuario(correo):
        usuario = get_user_model().objects.filter(email__iexact=correo).first()
        if usuario is None:
            raise CommandError(f'No existe un usuario con el correo {correo}.')
        if not (usuario.is_superuser or usuario.rol == 'superusuario'):
            raise CommandError(f'{usuario.email} no es superusuario.')
        return usuario

    @staticmethod
    def _validar_entrada(e):
        """Devuelve (nombre, dificultad) o lanza ValueError si la entrada del índice está incompleta."""
        faltan = [c for c in CAMPOS_OBLIGATORIOS if not str(e.get(c) or '').strip()]
        if faltan:
            raise ValueError(f'faltan campos en el índice: {", ".join(faltan)}')
        nombre = e['nombre'].strip()[:150]
        dificultad = e['dificultad'].strip().lower()
        if dificultad not in DIFICULTADES:
            raise ValueError(f'dificultad no válida: {e["dificultad"]}')
        return nombre, dificultad

    def _motivo_omision(self, nombre):
        """Devuelve el motivo para omitir el sendero, o None si se debe cargar."""
        clave = nombre.lower()
        if clave in self._nombres_vistos:
            return 'nombre repetido dentro del índice'
        self._nombres_vistos.add(clave)
        if Sendero.objects.filter(nombre__iexact=nombre).exists():
            return 'ya existe un sendero con ese nombre'
        return None

    @staticmethod
    def _descripcion(e):
        texto = (e.get('descripcion') or '').strip()
        credito = f'Información obtenida de Wikiloc. Autor original de la ruta: {e["autor_wikiloc"].strip()}.'
        return f'{texto}\n\n{credito}' if texto else credito

    def _guardar(self, sendero, etiqueta, detalle):
        completar_direccion(sendero)      # Nominatim; si falla, queda vacía
        if not sendero.direccion:
            self._totales['sin_direccion'] += 1
        with transaction.atomic():
            sendero.save()
            if not self._sin_historial:
                registrar_actividad(self._usuario, 'sendero_creado',
                                    f'Sendero: {sendero.nombre} (carga Wikiloc)')
        self._totales['insertados'] += 1
        self._escribir(f'{etiqueta}\n    INSERTADO (id {sendero.pk})\n{detalle}\n'
                       f'    Dirección: {sendero.direccion or "(sin resultado)"}', self.style.SUCCESS)

    def _procesar_entrada(self, e, etiqueta):
        nombre, dificultad = self._validar_entrada(e)

        motivo = self._motivo_omision(nombre)
        if motivo:
            self._totales['omitidos'] += 1
            self._escribir(f'{etiqueta}\n    OMITIDO: {motivo}', self.style.WARNING)
            return

        ruta_gpx = self._gpx_disponibles.get(e['gpx'].strip().lower())
        if ruta_gpx is None:
            raise ValueError(f'no se encontró el archivo {e["gpx"]}')
        contenido = ruta_gpx.read_bytes()
        traza = procesar_traza(contenido, ruta_gpx.name)
        geometria = GEOSGeometry(traza['wkt'], srid=4326)
        if not geometria.valid:
            raise ValueError(f'geometría no válida: {geometria.valid_reason}')

        obs, inicio_fin = self._revisar_gpx(contenido, ruta_gpx.name, traza['longitud_km'],
                                            e.get('longitud_wikiloc_km'))

        sendero = Sendero(
            nombre=nombre, descripcion=self._descripcion(e), canton=e['canton'].strip()[:100],
            dificultad=dificultad, estado='bueno', longitud_km=traza['longitud_km'],
            geometria=geometria, creado_por=self._usuario,
        )

        detalle = (f'    GPX: {ruta_gpx.parent.name}/{ruta_gpx.name}\n'
                   f'    Puntos: {traza["puntos_originales"]} -> {traza["puntos_resultantes"]} '
                   f'(tolerancia {traza["tolerancia_m"]} m)  |  Longitud: {traza["longitud_km"]} km '
                   f'(Wikiloc: {e.get("longitud_wikiloc_km", "-")} km)  |  Inicio-fin: {inicio_fin:.0f} m\n'
                   f'    Cantón: {sendero.canton}  |  Dificultad: {dificultad}')

        if self._simulacion:
            self._totales['validos_simulacion'] += 1
            self._escribir(f'{etiqueta}\n    VÁLIDO (simulación)\n{detalle}', self.style.SUCCESS)
        else:
            self._guardar(sendero, etiqueta, detalle)

        for ob in obs:
            self._escribir(f'    REVISAR: {ob}', self.style.WARNING)

    def _procesar_con_control_de_errores(self, e, etiqueta):
        try:
            self._procesar_entrada(e, etiqueta)
        except (ArchivoTrazaError, ValueError, OSError, ET.ParseError) as ex:
            self._totales['errores'] += 1
            self._escribir(f'{etiqueta}\n    ERROR: {ex}', self.style.ERROR)
        except Exception as ex:  # cualquier error inesperado no detiene la carga del resto
            self._totales['errores'] += 1
            self._escribir(f'{etiqueta}\n    ERROR inesperado: {type(ex).__name__}: {ex}', self.style.ERROR)

    def _escribir_resumen(self, ruta_log):
        t = self._totales
        self._escribir('=' * 78)
        if self._simulacion:
            self._escribir(f'RESUMEN SIMULACIÓN: válidos {t["validos_simulacion"]} | '
                           f'omitidos {t["omitidos"]} | errores {t["errores"]}')
        else:
            self._escribir(f'RESUMEN: insertados {t["insertados"]} | omitidos {t["omitidos"]} | '
                           f'errores {t["errores"]} | sin dirección {t["sin_direccion"]}')
            self._escribir(f'Total de senderos en la base de datos: {Sendero.objects.count()}')
        self._escribir(f'Fin: {datetime.now():%d/%m/%Y %H:%M:%S}')
        self._escribir(f'Log guardado en: {ruta_log}')
        self._escribir('=' * 78)

    # ------------------------------------------------------------------ principal
    def handle(self, *args, **o):
        carpeta, indice = self._rutas(o)
        self._usuario = self._superusuario(o['usuario'])

        with open(indice, encoding='utf-8') as f:
            entradas = json.load(f)

        self._gpx_disponibles = {p.name.lower(): p for p in carpeta.rglob('*.gpx')}
        self._simulacion = o['simulacion']
        self._sin_historial = o['sin_historial']
        self._totales = {'insertados': 0, 'validos_simulacion': 0, 'omitidos': 0, 'errores': 0, 'sin_direccion': 0}
        self._nombres_vistos = set()

        marca = datetime.now().strftime('%Y%m%d_%H%M%S')
        tipo = 'simulacion' if self._simulacion else 'real'
        ruta_log = Path(o['log']) if o['log'] else carpeta / f'carga_senderos_{tipo}_{marca}.log'

        with open(ruta_log, 'w', encoding='utf-8') as self._log:
            self._escribir('=' * 78)
            self._escribir(f'CARGA DE SENDEROS WIKILOC - {"SIMULACIÓN (no se guarda nada)" if self._simulacion else "CARGA REAL"}')
            self._escribir(f'Inicio: {datetime.now():%d/%m/%Y %H:%M:%S}')
            self._escribir(f'Base de datos: {Sendero.objects.db}  |  Usuario: {self._usuario.email}')
            self._escribir(f'Índice: {indice}  |  Entradas: {len(entradas)}  |  GPX encontrados: {len(self._gpx_disponibles)}')
            self._escribir('=' * 78)

            for n, e in enumerate(entradas, start=1):
                etiqueta = f'[{n:02d}/{len(entradas)}] {e.get("nombre", "(sin nombre)")}'
                self._procesar_con_control_de_errores(e, etiqueta)

            self._escribir_resumen(ruta_log)
