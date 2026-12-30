from datetime import datetime
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.sesiones.models import SesionCaminata
from apps.usuarios.models import Usuario


def _fecha(anio, mes, dia):
    return timezone.make_aware(datetime(anio, mes, dia, 12, 0))


class GraficoMensualTests(TestCase):
    """El gráfico debe mostrar los 6 últimos meses de calendario, sin repetir ni saltar."""

    def setUp(self):
        self.usuario = Usuario.objects.create_user(username='grafico', email='grafico@example.com')
        self.client = APIClient()
        self.client.force_authenticate(self.usuario)

    def _sesion(self, fecha, km):
        sesion = SesionCaminata.objects.create(usuario=self.usuario, estado='finalizada', distancia_km=km)
        # iniciado_en es auto_now_add: se corrige después de crear
        SesionCaminata.objects.filter(pk=sesion.pk).update(iniciado_en=fecha)

    def _mensuales(self, ahora):
        with patch('django.utils.timezone.now', return_value=ahora):
            respuesta = self.client.get(reverse('metricas-personales'))
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.data['mensuales']

    def test_fin_de_anio_incluye_julio_y_no_repite_agosto(self):
        self._sesion(_fecha(2026, 7, 15), 2.0)
        self._sesion(_fecha(2026, 8, 15), 3.0)

        mensuales = self._mensuales(_fecha(2026, 12, 29))

        self.assertEqual([m['mes'] for m in mensuales], ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])
        self.assertEqual([m['km'] for m in mensuales], [2.0, 3.0, 0, 0, 0, 0])

    def test_cruce_de_anio(self):
        mensuales = self._mensuales(_fecha(2027, 2, 28))

        self.assertEqual([m['mes'] for m in mensuales], ['Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb'])
