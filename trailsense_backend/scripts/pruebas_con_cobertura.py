"""
Ejecuta todas las pruebas del backend midiendo la cobertura (equivale a
`coverage run manage.py test --settings=config.settings.test --noinput`).

Por qué existe: en Windows, `coverage run` carga la librería sqlite3 de Python
antes que Django. La librería GDAL necesita su propia versión de sqlite3, y al
encontrar ya cargada la de Python falla con
"OSError: [WinError 127] No se encontró el proceso especificado".
Este script carga GDAL primero y después inicia coverage, así cada librería
encuentra lo que necesita. La configuración de coverage se sigue leyendo de
.coveragerc, igual que con `coverage run`.

Uso (desde trailsense_backend, con el entorno virtual activado):
    python scripts/pruebas_con_cobertura.py
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
os.chdir(BASE_DIR)
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.test")

# 1. Cargar GDAL y GEOS antes que coverage (y, por tanto, antes que sqlite3).
from django.contrib.gis.gdal import libgdal  # noqa: E402,F401
from django.contrib.gis.geos import libgeos  # noqa: E402

libgeos.geos_version()  # fuerza la carga de GEOS, que es diferida

# 2. Iniciar coverage con la configuración de .coveragerc.
import coverage  # noqa: E402

cov = coverage.Coverage()
cov.erase()
cov.start()

# 3. Ejecutar las pruebas como lo haría manage.py.
from django.core.management import execute_from_command_line  # noqa: E402

try:
    execute_from_command_line(
        ["manage.py", "test", "--settings=config.settings.test", "--noinput"]
    )
finally:
    cov.stop()
    cov.save()
