"""Agrega verificación de integridad (SRI) a los recursos CDN de las plantillas del panel.

Para cada etiqueta <script src="https://..."> o <link href="https://..."> que todavía
no tenga el atributo integrity, descarga el archivo del CDN, calcula su hash SHA-384 y
agrega integrity="sha384-..." y crossorigin="anonymous". Corrige la regla de SonarQube
"Recursos externos cargados sin verificación de integridad".

Uso (dentro de trailsense_backend):
    python scripts/agregar_sri.py --simulacion   # solo muestra lo que haría
    python scripts/agregar_sri.py                # modifica las plantillas

Requisitos: conexión a internet. Las URL deben tener versión fija (por ejemplo,
paquete@1.2.3/archivo.js); las que no la tienen se omiten y se informan, porque su
contenido puede cambiar y el hash dejaría de coincidir.
"""
import argparse
import base64
import hashlib
import re
import sys
import urllib.request
from pathlib import Path

CARPETA_PLANTILLAS = Path('apps')
ETIQUETA = re.compile(
    r'<(?P<tipo>script|link)\b(?P<attrs>[^>]*?\b(?:src|href)="(?P<url>https://[^"]+)"[^>]*?)(?P<cierre>/?>)',
    re.IGNORECASE,
)
# Formas de versión fija aceptadas (una expresión por forma, sin alternativas ambiguas)
PATRONES_VERSION_FIJA = (
    re.compile(r'@\d+(?:\.\d+)*/'),                       # paquete@1.2.3/archivo.js
    re.compile(r'/\d+\.\d+(?:\.\d+)?/'),                  # /1.13.8/archivo.js
    re.compile(r'-\d+\.\d+\.\d+(?:\.min)?\.(?:js|css)$'),  # jquery-3.7.1.min.js
)


def tiene_version_fija(url):
    return any(patron.search(url) for patron in PATRONES_VERSION_FIJA)


def calcular_sri(url, cache):
    if url not in cache:
        peticion = urllib.request.Request(url, headers={'User-Agent': 'agregar-sri/1.0'})
        with urllib.request.urlopen(peticion, timeout=30) as respuesta:
            contenido = respuesta.read()
        cache[url] = 'sha384-' + base64.b64encode(hashlib.sha384(contenido).digest()).decode()
    return cache[url]


def procesar(archivo, simulacion, cache, resumen):
    texto = archivo.read_text(encoding='utf-8')

    def reemplazar(m):
        attrs, url = m.group('attrs'), m.group('url')
        if 'integrity=' in attrs.lower():
            return m.group(0)
        if m.group('tipo').lower() == 'link' and 'stylesheet' not in attrs.lower():
            return m.group(0)
        if not tiene_version_fija(url):
            resumen['sin_version'].add(url)
            return m.group(0)
        sri = calcular_sri(url, cache)
        resumen['cambios'].append((archivo, url))
        attrs_limpios = attrs.rstrip()
        return f'<{m.group("tipo")}{attrs_limpios} integrity="{sri}" crossorigin="anonymous"{m.group("cierre")}'

    nuevo = ETIQUETA.sub(reemplazar, texto)
    if nuevo != texto and not simulacion:
        archivo.write_text(nuevo, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--simulacion', action='store_true', help='solo muestra los cambios, sin modificar archivos')
    args = parser.parse_args()

    cache, resumen = {}, {'cambios': [], 'sin_version': set()}
    for archivo in sorted(CARPETA_PLANTILLAS.glob('**/templates/**/*.html')):
        procesar(archivo, args.simulacion, cache, resumen)

    modo = 'SIMULACIÓN (no se modificó ningún archivo)' if args.simulacion else 'CAMBIOS APLICADOS'
    print(f'\n{modo}\n')
    for archivo, url in resumen['cambios']:
        print(f'  {archivo.as_posix():<60} {url}')
    print(f'\nEtiquetas con SRI agregado: {len(resumen["cambios"])}')
    print(f'Recursos distintos (hashes calculados): {len(cache)}')
    if resumen['sin_version']:
        print('\nOMITIDAS por no tener versión fija (fíjala y vuelve a ejecutar):')
        for url in sorted(resumen['sin_version']):
            print(f'  {url}')
        sys.exit(1)


if __name__ == '__main__':
    main()
