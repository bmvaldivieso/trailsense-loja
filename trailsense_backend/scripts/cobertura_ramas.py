"""Resume la cobertura de los módulos de la Tabla 26 a partir de coverage.json.

Uso (dentro de trailsense_backend, después de `coverage json`):
    python scripts/cobertura_ramas.py

El informe de texto de coverage.py combina sentencias y ramas en un solo
porcentaje. Este script separa ambos valores, porque el criterio de la
Tabla 34 se evalúa con la cobertura de ramas de estos módulos.
"""
import json
from pathlib import Path

MODULOS_TABLA_26 = (
    'apps/reportes/validaciones.py',
    'apps/reportes/reputacion.py',
    'apps/reportes/views.py',
    'apps/sesiones/cierre.py',
    'apps/sesiones/matching.py',
    'apps/notificaciones/servicios.py',
    'core/permissions/roles.py',
)
META_RAMAS = 70.0
# Ruta fija: el informe se lee siempre de trailsense_backend/coverage.json (no se acepta una ruta externa).
RUTA_INFORME = Path(__file__).resolve().parent.parent / 'coverage.json'


def porcentaje(parte, total):
    return 100.0 * parte / total if total else 100.0


def fila(nombre, sentencias, cubiertas, ramas, ramas_cubiertas):
    return (f"{nombre:<36}{sentencias:>8}{porcentaje(cubiertas, sentencias):>10.1f}"
            f"{ramas:>8}{ramas_cubiertas:>10}{porcentaje(ramas_cubiertas, ramas):>10.1f}")


def main():
    datos = json.loads(RUTA_INFORME.read_text(encoding='utf-8'))
    archivos = {clave.replace('\\', '/'): valor['summary'] for clave, valor in datos['files'].items()}

    print(f"{'Módulo':<36}{'Sent.':>8}{'% sent.':>10}{'Ramas':>8}{'Cubiertas':>10}{'% ramas':>10}")
    print('-' * 82)
    total = [0, 0, 0, 0]
    for modulo in MODULOS_TABLA_26:
        resumen = next((r for clave, r in archivos.items() if clave.endswith(modulo)), None)
        if resumen is None:
            print(f"{modulo:<36}  no aparece en coverage.json")
            continue
        valores = [resumen['num_statements'], resumen['covered_lines'],
                   resumen.get('num_branches', 0), resumen.get('covered_branches', 0)]
        total = [a + b for a, b in zip(total, valores)]
        print(fila(modulo, *valores))
    print('-' * 82)
    print(fila('TOTAL unidades Tabla 26', *total))

    t = datos['totals']
    print(fila('TOTAL backend (informativo)', t['num_statements'], t['covered_lines'],
               t.get('num_branches', 0), t.get('covered_branches', 0)))

    ramas = porcentaje(total[3], total[2])
    estado = 'CUMPLE' if ramas >= META_RAMAS else 'NO CUMPLE'
    print(f"\nCobertura de ramas de las unidades: {ramas:.1f} % (meta >= {META_RAMAS:.0f} %): {estado}")


if __name__ == '__main__':
    main()
