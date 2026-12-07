"""Unidad 1 de la Tabla 26: validación de reportes (RF-04).

Cubre las decisiones de apps/reportes/validaciones.py y de CrearReporteView:
proximidad al sendero, reporte duplicado, límite diario y número de fotos.
"""
from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.reportes import validaciones as v
from apps.reportes.models import Reporte
from apps.reportes.validaciones import ValidacionReporteError
from core.tests.datos import crear_reporte, crear_sendero, crear_usuario, desplazar, imagen_prueba


class ProximidadSenderoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()

    def test_dentro_del_umbral_se_acepta(self):
        v.validar_proximidad_sendero(self.sendero, v.UMBRAL_PROXIMIDAD_SENDERO_M - 10)

    def test_fuera_del_umbral_se_rechaza(self):
        with self.assertRaises(ValidacionReporteError) as ctx:
            v.validar_proximidad_sendero(self.sendero, v.UMBRAL_PROXIMIDAD_SENDERO_M + 10)
        self.assertEqual(ctx.exception.codigo, 'fuera_de_rango')

    def test_distancia_desconocida_se_rechaza(self):
        with self.assertRaises(ValidacionReporteError) as ctx:
            v.validar_proximidad_sendero(self.sendero, None)
        self.assertEqual(ctx.exception.codigo, 'fuera_de_rango')


class ReporteDuplicadoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.usuario = crear_usuario('senderista1')
        cls.otro = crear_usuario('senderista2')

    def test_sin_reportes_previos_se_acepta(self):
        v.validar_no_duplicado(self.usuario, desplazar())

    def test_reporte_cercano_y_reciente_es_duplicado(self):
        crear_reporte(self.usuario, self.sendero, desplazar(metros_norte=0))
        with self.assertRaises(ValidacionReporteError) as ctx:
            v.validar_no_duplicado(self.usuario, desplazar(metros_norte=v.RADIO_DUPLICADO_M - 10))
        self.assertEqual(ctx.exception.codigo, 'posible_duplicado')

    def test_reporte_cercano_pero_antiguo_no_es_duplicado(self):
        crear_reporte(self.usuario, self.sendero, desplazar(),
                      hace=timedelta(minutes=v.VENTANA_DUPLICADO_MINUTOS + 1))
        v.validar_no_duplicado(self.usuario, desplazar())

    def test_reporte_reciente_pero_lejano_no_es_duplicado(self):
        crear_reporte(self.usuario, self.sendero, desplazar(metros_norte=0))
        v.validar_no_duplicado(self.usuario, desplazar(metros_norte=v.RADIO_DUPLICADO_M + 20))

    def test_reporte_de_otro_usuario_no_es_duplicado(self):
        crear_reporte(self.otro, self.sendero, desplazar())
        v.validar_no_duplicado(self.usuario, desplazar())


class LimiteDiarioTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.usuario = crear_usuario('senderista1')

    def _crear_reportes(self, cantidad, hace):
        for _ in range(cantidad):
            crear_reporte(self.usuario, self.sendero, hace=hace)

    def test_debajo_del_limite_se_acepta(self):
        self._crear_reportes(v.LIMITE_REPORTES_POR_DIA - 1, hace=timedelta(hours=1))
        v.validar_limite_diario(self.usuario)

    def test_al_alcanzar_el_limite_se_rechaza(self):
        self._crear_reportes(v.LIMITE_REPORTES_POR_DIA, hace=timedelta(hours=1))
        with self.assertRaises(ValidacionReporteError) as ctx:
            v.validar_limite_diario(self.usuario)
        self.assertEqual(ctx.exception.codigo, 'limite_diario_alcanzado')

    def test_reportes_de_mas_de_24_horas_no_cuentan(self):
        self._crear_reportes(v.LIMITE_REPORTES_POR_DIA, hace=timedelta(hours=25))
        v.validar_limite_diario(self.usuario)


class CrearReporteVistaTests(APITestCase):
    """Decisiones de CrearReporteView, en el mismo orden en que se evalúan."""

    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.usuario = crear_usuario('senderista1')

    def setUp(self):
        self.client.force_authenticate(self.usuario)
        self.url = reverse('reporte-crear')

    def _datos(self, punto=None, fotos=1):
        punto = punto or desplazar(metros_este=10)
        return {
            'sendero': self.sendero.pk, 'lat': punto.y, 'lon': punto.x,
            'categoria': 'deterioro', 'descripcion': 'Tramo con barro',
            'fotos': [imagen_prueba(f'foto{i}.png') for i in range(fotos)],
        }

    def _enviar(self, datos):
        return self.client.post(self.url, datos, format='multipart')

    def test_datos_incompletos_se_rechazan(self):
        respuesta = self._enviar({'sendero': self.sendero.pk})
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sin_fotos_se_rechaza(self):
        respuesta = self._enviar(self._datos(fotos=0))
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'fotos_requeridas')

    def test_mas_de_cinco_fotos_se_rechaza(self):
        respuesta = self._enviar(self._datos(fotos=6))
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'maximo_fotos')

    def test_cinco_fotos_se_acepta(self):
        respuesta = self._enviar(self._datos(fotos=5))
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Reporte.objects.get().fotos.count(), 5)

    def test_reporte_valido_se_crea(self):
        respuesta = self._enviar(self._datos(fotos=1))
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        reporte = Reporte.objects.get()
        self.assertEqual(reporte.usuario, self.usuario)
        self.assertEqual(reporte.estado, 'pendiente')
        self.assertLessEqual(reporte.distancia_sendero_m, v.UMBRAL_PROXIMIDAD_SENDERO_M)

    def test_lejos_del_sendero_se_rechaza(self):
        lejos = desplazar(metros_este=v.UMBRAL_PROXIMIDAD_SENDERO_M + 10)
        respuesta = self._enviar(self._datos(punto=lejos))
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'fuera_de_rango')
        self.assertFalse(Reporte.objects.exists())

    def test_duplicado_se_rechaza(self):
        crear_reporte(self.usuario, self.sendero, desplazar(metros_este=5))
        respuesta = self._enviar(self._datos(punto=desplazar(metros_este=10)))
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'posible_duplicado')

    def test_limite_diario_se_rechaza(self):
        for _ in range(v.LIMITE_REPORTES_POR_DIA):
            crear_reporte(self.usuario, self.sendero, hace=timedelta(hours=1))
        respuesta = self._enviar(self._datos())
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'limite_diario_alcanzado')

    def test_error_en_aviso_de_acumulacion_no_impide_crear(self):
        with patch('apps.reportes.views.evaluar_acumulacion', side_effect=RuntimeError('fallo simulado')):
            with self.assertLogs('apps.reportes.views', level='ERROR'):
                respuesta = self._enviar(self._datos())
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
