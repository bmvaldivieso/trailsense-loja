"""Unidad 2 de la Tabla 26: votos y reportes similares (RF-04).

Cubre buscar_reportes_similares (apps/reportes/validaciones.py) y las acciones
'similares' y 'votar' de ReporteViewSet: búsqueda de reportes similares,
un único voto por usuario y prohibición de votar el propio reporte.
"""
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.reportes import validaciones as v
from apps.reportes.models import Reporte, VotoReporte
from core.tests.datos import LON_BASE, crear_reporte, crear_sendero, crear_usuario, desplazar


class BuscarSimilaresTests(TestCase):
    """Cada prueba deja un solo motivo para incluir o excluir el reporte."""

    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.otro_sendero = crear_sendero('Otro sendero', lon=LON_BASE + 0.01)
        cls.usuario = crear_usuario('senderista1')
        cls.autor = crear_usuario('senderista2')

    def _buscar(self, punto=None, categoria='deterioro', sendero=None):
        sendero = sendero or self.sendero
        return list(v.buscar_reportes_similares(self.usuario, sendero.pk, categoria, punto or desplazar()))

    def test_reporte_ajeno_cercano_y_reciente_es_similar(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        self.assertEqual(self._buscar(desplazar(metros_norte=v.RADIO_SIMILAR_M - 5)), [reporte])

    def test_reporte_propio_no_es_similar(self):
        crear_reporte(self.usuario, self.sendero, desplazar())
        self.assertEqual(self._buscar(), [])

    def test_reporte_lejano_no_es_similar(self):
        crear_reporte(self.autor, self.sendero, desplazar())
        self.assertEqual(self._buscar(desplazar(metros_norte=v.RADIO_SIMILAR_M + 10)), [])

    def test_otra_categoria_no_es_similar(self):
        crear_reporte(self.autor, self.sendero, desplazar(), categoria='residuos')
        self.assertEqual(self._buscar(categoria='deterioro'), [])

    def test_otro_sendero_no_es_similar(self):
        crear_reporte(self.autor, self.otro_sendero, desplazar())
        self.assertEqual(self._buscar(sendero=self.sendero), [])

    def test_reporte_antiguo_no_es_similar(self):
        crear_reporte(self.autor, self.sendero, desplazar(), hace=timedelta(days=v.VENTANA_SIMILAR_DIAS + 1))
        self.assertEqual(self._buscar(), [])

    def test_reporte_rechazado_no_es_similar(self):
        crear_reporte(self.autor, self.sendero, desplazar(), estado='rechazado')
        self.assertEqual(self._buscar(), [])

    def test_reporte_aprobado_si_es_similar(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar(), estado='aprobado')
        self.assertEqual(self._buscar(), [reporte])

    def test_reporte_ya_votado_no_es_similar(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        VotoReporte.objects.create(reporte=reporte, usuario=self.usuario)
        self.assertEqual(self._buscar(), [])

    def test_maximo_de_similares_y_orden_por_votos(self):
        for votos in (0, 5, 2, 1):
            reporte = crear_reporte(self.autor, self.sendero, desplazar())
            Reporte.objects.filter(pk=reporte.pk).update(votos_confirmacion=votos)
        resultado = self._buscar()
        self.assertEqual(len(resultado), v.MAX_SIMILARES)
        self.assertEqual([r.votos_confirmacion for r in resultado], [5, 2, 1])


class SimilaresVistaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.usuario = crear_usuario('senderista1')
        cls.autor = crear_usuario('senderista2')

    def setUp(self):
        self.client.force_authenticate(self.usuario)
        self.url = reverse('reporte-similares')

    def test_sin_parametros_se_rechaza(self):
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'parametros_invalidos')

    def test_categoria_invalida_se_rechaza(self):
        punto = desplazar()
        respuesta = self.client.get(self.url, {
            'sendero': self.sendero.pk, 'lat': punto.y, 'lon': punto.x, 'categoria': 'otra',
        })
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'categoria_invalida')

    def test_consulta_valida_devuelve_similares(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        punto = desplazar()
        respuesta = self.client.get(self.url, {
            'sendero': self.sendero.pk, 'lat': punto.y, 'lon': punto.x, 'categoria': 'deterioro',
        })
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual([r['id'] for r in respuesta.data], [reporte.pk])


class VotarVistaTests(APITestCase):
    """Decisiones de la acción 'votar', en el mismo orden en que se evalúan."""

    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.votante = crear_usuario('senderista1')
        cls.autor = crear_usuario('senderista2')

    def setUp(self):
        self.client.force_authenticate(self.votante)

    def _votar(self, reporte_pk, punto=None, datos=None):
        punto = punto or desplazar(metros_norte=v.RADIO_SIMILAR_M - 5)
        cuerpo = datos if datos is not None else {'lat': punto.y, 'lon': punto.x}
        return self.client.post(reverse('reporte-votar', args=[reporte_pk]), cuerpo, format='json')

    def test_reporte_inexistente_devuelve_404(self):
        self.assertEqual(self._votar(999999).status_code, status.HTTP_404_NOT_FOUND)

    def test_no_se_puede_votar_el_propio_reporte(self):
        reporte = crear_reporte(self.votante, self.sendero, desplazar())
        respuesta = self._votar(reporte.pk)
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'voto_propio')

    def test_no_se_puede_votar_un_reporte_rechazado(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar(), estado='rechazado')
        respuesta = self._votar(reporte.pk)
        self.assertEqual(respuesta.data['error'], 'reporte_rechazado')

    def test_no_se_puede_votar_un_reporte_antiguo(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar(),
                                hace=timedelta(days=v.VENTANA_SIMILAR_DIAS + 1))
        respuesta = self._votar(reporte.pk)
        self.assertEqual(respuesta.data['error'], 'reporte_antiguo')

    def test_sin_coordenadas_se_rechaza(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        respuesta = self._votar(reporte.pk, datos={})
        self.assertEqual(respuesta.data['error'], 'parametros_invalidos')

    def test_lejos_del_reporte_se_rechaza(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        respuesta = self._votar(reporte.pk, punto=desplazar(metros_norte=v.RADIO_SIMILAR_M + 10))
        self.assertEqual(respuesta.data['error'], 'fuera_de_rango')
        self.assertFalse(VotoReporte.objects.exists())

    def test_voto_valido_se_registra(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        respuesta = self._votar(reporte.pk)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['votos_confirmacion'], 1)
        self.assertTrue(VotoReporte.objects.filter(reporte=reporte, usuario=self.votante).exists())

    def test_segundo_voto_del_mismo_usuario_se_rechaza(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        self._votar(reporte.pk)
        respuesta = self._votar(reporte.pk)
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'ya_votaste')
        reporte.refresh_from_db()
        self.assertEqual(reporte.votos_confirmacion, 1)
