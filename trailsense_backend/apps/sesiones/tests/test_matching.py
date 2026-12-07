"""Unidad 4 de la Tabla 26: recorridos y métricas (RF-03, RF-10) — vinculación con el sendero.

Cubre apps/sesiones/matching.py: el sendero más cercano al iniciar una sesión
y la vinculación definitiva al finalizarla según la proporción de puntos cercanos.
"""
from django.test import TestCase

from apps.sesiones import matching
from core.tests.datos import crear_sendero, crear_usuario, desplazar

from .datos_sesiones import agregar_punto, crear_sesion

LEJOS_M = 200


class SenderoCercanoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero('Sendero A')

    def test_punto_dentro_del_umbral(self):
        punto = desplazar(metros_este=matching.UMBRAL_METROS - 10)
        self.assertEqual(matching.detectar_sendero_cercano(punto), self.sendero)

    def test_punto_fuera_del_umbral(self):
        punto = desplazar(metros_este=matching.UMBRAL_METROS + 20)
        self.assertIsNone(matching.detectar_sendero_cercano(punto))

    def test_elige_el_mas_cercano(self):
        vecino = crear_sendero('Sendero B', lon=desplazar(metros_este=40).x)
        self.assertEqual(matching.detectar_sendero_cercano(desplazar(metros_este=15)), self.sendero)
        self.assertEqual(matching.detectar_sendero_cercano(desplazar(metros_este=25)), vecino)


class SenderoParaSesionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero('Sendero A')
        cls.usuario = crear_usuario('senderista1')

    def setUp(self):
        self.sesion = crear_sesion(self.usuario)

    def _agregar(self, cercanos, lejanos):
        for i in range(cercanos):
            agregar_punto(self.sesion, metros_norte=i * 50, metros_este=5, minutos=i)
        for i in range(lejanos):
            agregar_punto(self.sesion, metros_norte=i * 50, metros_este=LEJOS_M, minutos=cercanos + i)

    def test_sin_puntos_no_se_vincula(self):
        self.assertIsNone(matching.detectar_sendero_para_sesion(self.sesion))

    def test_todos_los_puntos_cerca_se_vincula(self):
        self._agregar(cercanos=5, lejanos=0)
        self.assertEqual(matching.detectar_sendero_para_sesion(self.sesion), self.sendero)

    def test_proporcion_menor_al_minimo_no_se_vincula(self):
        self._agregar(cercanos=2, lejanos=3)   # 40 %
        self.assertIsNone(matching.detectar_sendero_para_sesion(self.sesion))

    def test_proporcion_igual_al_minimo_se_vincula(self):
        self._agregar(cercanos=3, lejanos=2)   # 60 %
        self.assertEqual(matching.detectar_sendero_para_sesion(self.sesion), self.sendero)

    def test_elige_el_sendero_con_mayor_proporcion(self):
        vecino = crear_sendero('Sendero B', lon=desplazar(metros_este=40).x)
        for i in range(3):   # a 5 m de A y a 35 m de B
            agregar_punto(self.sesion, metros_norte=i * 50, metros_este=5, minutos=i)
        for i in range(2):   # a 35 m de A y a 5 m de B
            agregar_punto(self.sesion, metros_norte=i * 50, metros_este=35, minutos=3 + i)
        self.assertEqual(matching.detectar_sendero_para_sesion(self.sesion), self.sendero)
        self.assertNotEqual(matching.detectar_sendero_para_sesion(self.sesion), vecino)

    def test_un_sendero_sin_coincidencias_no_reemplaza_al_mejor(self):
        crear_sendero('Sendero lejano', lon=desplazar(metros_este=LEJOS_M * 5).x)
        self._agregar(cercanos=5, lejanos=0)
        self.assertEqual(matching.detectar_sendero_para_sesion(self.sesion), self.sendero)
