"""Unidad 4 de la Tabla 26: recorridos y métricas (RF-03, RF-10) — cálculo y cierre.

Cubre apps/sesiones/cierre.py (distancia, duración, velocidad, cierre normal y
automático, sesiones huérfanas y reparación de históricos) y las vistas que
inician y finalizan una sesión.
"""
from datetime import timedelta

from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.actividad.models import RegistroActividad
from apps.sesiones import cierre
from apps.sesiones.models import SesionCaminata
from core.tests.datos import crear_sendero, crear_usuario, desplazar

from .datos_sesiones import agregar_punto, crear_sesion, puntos_de

TOLERANCIA_KM = 0.002


class DistanciaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario('senderista1')

    def setUp(self):
        self.sesion = crear_sesion(self.usuario)

    def test_sin_puntos_es_cero(self):
        self.assertEqual(cierre.distancia_km([]), 0.0)

    def test_un_solo_punto_es_cero(self):
        agregar_punto(self.sesion, 0)
        self.assertEqual(cierre.distancia_km(puntos_de(self.sesion)), 0.0)

    def test_dos_puntos(self):
        agregar_punto(self.sesion, 0, minutos=1)
        agregar_punto(self.sesion, 100, minutos=2)
        self.assertAlmostEqual(cierre.distancia_km(puntos_de(self.sesion)), 0.1, delta=TOLERANCIA_KM)

    def test_la_pausa_no_une_los_tramos(self):
        agregar_punto(self.sesion, 0, minutos=1)
        agregar_punto(self.sesion, 100, minutos=2)
        agregar_punto(self.sesion, 500, minutos=5, inicia_tramo=True)
        agregar_punto(self.sesion, 600, minutos=6)
        self.assertAlmostEqual(cierre.distancia_km(puntos_de(self.sesion)), 0.2, delta=TOLERANCIA_KM)

    def test_tramo_de_un_solo_punto_se_ignora(self):
        agregar_punto(self.sesion, 0, minutos=1)
        agregar_punto(self.sesion, 100, minutos=2)
        agregar_punto(self.sesion, 500, minutos=5, inicia_tramo=True)
        self.assertAlmostEqual(cierre.distancia_km(puntos_de(self.sesion)), 0.1, delta=TOLERANCIA_KM)


class RecorridoRealTests(SimpleTestCase):
    """Mínimos para que un cierre automático conserve el recorrido."""

    def test_cumple_los_tres_minimos(self):
        self.assertTrue(cierre._es_recorrido_real(cierre.MIN_PUNTOS, cierre.MIN_DISTANCIA_KM, cierre.MIN_DURACION_S))

    def test_pocos_puntos(self):
        self.assertFalse(cierre._es_recorrido_real(cierre.MIN_PUNTOS - 1, 1.0, 600))

    def test_distancia_corta(self):
        self.assertFalse(cierre._es_recorrido_real(10, cierre.MIN_DISTANCIA_KM / 2, 600))

    def test_duracion_corta(self):
        self.assertFalse(cierre._es_recorrido_real(10, 1.0, cierre.MIN_DURACION_S - 1))


class CierreNormalTests(TestCase):
    """Cierre hecho por el senderista desde la app (automatico=False)."""

    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario('senderista1')

    def test_calcula_las_metricas(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(minutes=10))
        agregar_punto(sesion, 0, minutos=1)
        agregar_punto(sesion, 300, minutos=9)

        sesion = cierre.cerrar_sesion(sesion, pasos=500, tiempo_pausado=60)

        self.assertEqual(sesion.estado, 'finalizada')
        self.assertFalse(sesion.cierre_automatico)
        self.assertIsNotNone(sesion.traza)
        self.assertEqual(sesion.pasos, 500)
        self.assertAlmostEqual(sesion.duracion_segundos, 540, delta=2)
        self.assertAlmostEqual(sesion.distancia_km, 0.3, delta=TOLERANCIA_KM)
        self.assertAlmostEqual(sesion.velocidad_promedio_kmh, 2.0, delta=0.05)
        self.assertEqual(sesion.numero_usuario, 1)
        self.usuario.refresh_from_db()
        self.assertAlmostEqual(self.usuario.kilometros_recorridos, 0.3, delta=TOLERANCIA_KM)
        self.assertTrue(RegistroActividad.objects.filter(usuario=self.usuario, tipo='recorrido_finalizado').exists())

    def test_sin_puntos_igual_se_finaliza(self):
        sesion = cierre.cerrar_sesion(crear_sesion(self.usuario))
        self.assertEqual(sesion.estado, 'finalizada')
        self.assertIsNone(sesion.traza)
        self.assertEqual(sesion.distancia_km, 0)
        self.assertEqual(sesion.velocidad_promedio_kmh, 0)

    def test_pausa_mayor_que_el_tiempo_total_da_duracion_cero(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(minutes=1))
        sesion = cierre.cerrar_sesion(sesion, tiempo_pausado=600)
        self.assertEqual(sesion.duracion_segundos, 0)
        self.assertEqual(sesion.velocidad_promedio_kmh, 0)

    def test_numero_correlativo_por_senderista(self):
        crear_sesion(self.usuario, estado='finalizada', numero_usuario=1)
        sesion = cierre.cerrar_sesion(crear_sesion(self.usuario))
        self.assertEqual(sesion.numero_usuario, 2)

    def test_numero_ya_asignado_se_conserva(self):
        sesion = cierre.cerrar_sesion(crear_sesion(self.usuario, numero_usuario=7))
        self.assertEqual(sesion.numero_usuario, 7)


class CierreAutomaticoTests(TestCase):
    """Cierre hecho por el sistema (app cerrada o sin conexión)."""

    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario('senderista1')

    def test_recorrido_real_se_finaliza_en_la_ultima_actividad(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(hours=1))
        agregar_punto(sesion, 0, minutos=1)
        ultimo = agregar_punto(sesion, 300, minutos=20)

        sesion = cierre.cerrar_sesion(sesion, automatico=True)

        self.assertEqual(sesion.estado, 'finalizada')
        self.assertTrue(sesion.cierre_automatico)
        self.assertEqual(sesion.finalizado_en, ultimo.capturado_en)
        self.assertEqual(sesion.duracion_segundos, 20 * 60)

    def test_sin_recorrido_real_queda_interrumpida(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(hours=1))
        agregar_punto(sesion, 0, minutos=1)

        sesion = cierre.cerrar_sesion(sesion, automatico=True)

        self.assertEqual(sesion.estado, 'interrumpida')
        self.assertIsNone(sesion.numero_usuario)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.kilometros_recorridos, 0)
        self.assertFalse(RegistroActividad.objects.filter(usuario=self.usuario).exists())

    def test_sin_puntos_queda_interrumpida_con_duracion_cero(self):
        sesion = cierre.cerrar_sesion(crear_sesion(self.usuario, hace=timedelta(hours=1)), automatico=True)
        self.assertEqual(sesion.estado, 'interrumpida')
        self.assertEqual(sesion.duracion_segundos, 0)


class SesionesHuerfanasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario('senderista1')
        cls.otro = crear_usuario('senderista2')

    def test_cierra_solo_las_abiertas_del_usuario(self):
        en_curso = crear_sesion(self.usuario, estado='en_curso')
        pausada = crear_sesion(self.usuario, estado='pausada')
        finalizada = crear_sesion(self.usuario, estado='finalizada')
        ajena = crear_sesion(self.otro, estado='en_curso')

        cerradas = cierre.cerrar_huerfanas(usuario=self.usuario)

        self.assertCountEqual([s.pk for s in cerradas], [en_curso.pk, pausada.pk])
        finalizada.refresh_from_db()
        ajena.refresh_from_db()
        self.assertEqual(ajena.estado, 'en_curso')
        self.assertIsNone(finalizada.finalizado_en)

    def test_con_fecha_solo_cierra_las_inactivas(self):
        inactiva = crear_sesion(self.usuario, hace=timedelta(hours=3))
        agregar_punto(inactiva, 0, minutos=1)
        sin_puntos = crear_sesion(self.usuario, hace=timedelta(hours=3))
        activa = crear_sesion(self.usuario, hace=timedelta(minutes=10))
        agregar_punto(activa, 0, minutos=9)

        cerradas = cierre.cerrar_huerfanas(sin_actividad_desde=timezone.now() - timedelta(hours=1))

        self.assertCountEqual([s.pk for s in cerradas], [inactiva.pk, sin_puntos.pk])
        activa.refresh_from_db()
        self.assertEqual(activa.estado, 'en_curso')

    def test_firma_de_huerfana_con_pasos(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(hours=2))
        self.assertFalse(cierre.parece_cierre_de_huerfana(sesion, pasos=100, tiempo_pausado=0))

    def test_firma_de_huerfana_con_pausa(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(hours=2))
        self.assertFalse(cierre.parece_cierre_de_huerfana(sesion, pasos=0, tiempo_pausado=30))

    def test_firma_de_huerfana_sin_actividad_reciente(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(hours=2))
        agregar_punto(sesion, 0, minutos=1)
        self.assertTrue(cierre.parece_cierre_de_huerfana(sesion, pasos=0, tiempo_pausado=0))

    def test_firma_de_huerfana_con_actividad_reciente(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(minutes=10))
        agregar_punto(sesion, 0, minutos=9)
        self.assertFalse(cierre.parece_cierre_de_huerfana(sesion, pasos=0, tiempo_pausado=0))


class RepararHistoricaTests(TestCase):
    """Sesiones ya finalizadas que versiones anteriores de la app cerraron mal."""

    KM_GUARDADOS = 0.5

    def setUp(self):
        self.usuario = crear_usuario('senderista1')
        self.usuario.kilometros_recorridos = self.KM_GUARDADOS
        self.usuario.save()

    def _historica(self, con_puntos=True, **campos):
        sesion = crear_sesion(self.usuario, hace=timedelta(hours=3), estado='finalizada')
        if con_puntos:
            agregar_punto(sesion, 0, minutos=1)
            agregar_punto(sesion, 300, minutos=20)
        valores = {'finalizado_en': timezone.now(), 'duracion_segundos': 3 * 3600,
                   'distancia_km': self.KM_GUARDADOS, 'pasos': 0, 'cierre_automatico': False}
        valores.update(campos)
        SesionCaminata.objects.filter(pk=sesion.pk).update(**valores)
        sesion.refresh_from_db()
        return sesion

    def test_con_pasos_no_se_repara(self):
        self.assertIsNone(cierre.reparar_historica(self._historica(pasos=800)))

    def test_ya_cerrada_automaticamente_no_se_repara(self):
        self.assertIsNone(cierre.reparar_historica(self._historica(cierre_automatico=True)))

    def test_sin_fecha_de_fin_no_se_repara(self):
        self.assertIsNone(cierre.reparar_historica(self._historica(finalizado_en=None)))

    def test_cierre_cercano_a_la_ultima_actividad_no_se_repara(self):
        sesion = self._historica()
        ultimo = sesion.puntos.order_by('-capturado_en').first().capturado_en
        SesionCaminata.objects.filter(pk=sesion.pk).update(finalizado_en=ultimo + timedelta(minutes=5))
        sesion.refresh_from_db()
        self.assertIsNone(cierre.reparar_historica(sesion))

    def test_simulacion_devuelve_cambios_sin_guardar(self):
        sesion = self._historica()
        cambios = cierre.reparar_historica(sesion, aplicar=False)
        self.assertEqual(cambios['duracion_despues_s'], 20 * 60)
        self.assertEqual(cambios['estado_nuevo'], 'finalizada')
        sesion.refresh_from_db()
        self.assertEqual(sesion.duracion_segundos, 3 * 3600)

    def test_aplicar_corrige_un_recorrido_real(self):
        sesion = self._historica()
        cierre.reparar_historica(sesion, aplicar=True)
        sesion.refresh_from_db()
        self.assertEqual(sesion.duracion_segundos, 20 * 60)
        self.assertTrue(sesion.cierre_automatico)
        self.assertEqual(sesion.estado, 'finalizada')
        self.usuario.refresh_from_db()
        self.assertAlmostEqual(self.usuario.kilometros_recorridos, 0.3, delta=TOLERANCIA_KM)

    def test_aplicar_sin_recorrido_real_lo_interrumpe(self):
        sesion = self._historica(con_puntos=False)
        cierre.reparar_historica(sesion, aplicar=True)
        sesion.refresh_from_db()
        self.assertEqual(sesion.estado, 'interrumpida')
        self.assertEqual(sesion.velocidad_promedio_kmh, 0)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.kilometros_recorridos, 0)


class IniciarSesionVistaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.usuario = crear_usuario('senderista1')

    def setUp(self):
        self.client.force_authenticate(self.usuario)
        self.url = reverse('sesion-iniciar')

    def test_con_ubicacion_cercana_detecta_el_sendero(self):
        punto = desplazar(metros_este=10)
        respuesta = self.client.post(self.url, {'lat': punto.y, 'lon': punto.x}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(SesionCaminata.objects.get(pk=respuesta.data['id']).sendero, self.sendero)

    def test_sin_ubicacion_queda_sin_sendero(self):
        respuesta = self.client.post(self.url, {}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(SesionCaminata.objects.get(pk=respuesta.data['id']).sendero)

    def test_cierra_las_sesiones_que_quedaron_abiertas(self):
        anterior = crear_sesion(self.usuario, hace=timedelta(hours=2))
        self.client.post(self.url, {}, format='json')
        anterior.refresh_from_db()
        self.assertIn(anterior.estado, cierre.ESTADOS_CERRADOS)


class FinalizarSesionVistaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario('senderista1')
        cls.otro = crear_usuario('senderista2')

    def setUp(self):
        self.client.force_authenticate(self.usuario)

    def _finalizar(self, sesion, datos=None):
        return self.client.post(reverse('sesion-finalizar', args=[sesion.pk]), datos or {}, format='json')

    def test_sesion_de_otro_usuario_devuelve_404(self):
        ajena = crear_sesion(self.otro)
        self.assertEqual(self._finalizar(ajena).status_code, status.HTTP_404_NOT_FOUND)

    def test_sesion_ya_cerrada_no_se_modifica(self):
        sesion = crear_sesion(self.usuario, estado='finalizada', numero_usuario=3)
        respuesta = self._finalizar(sesion, {'pasos': 999})
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        sesion.refresh_from_db()
        self.assertEqual(sesion.pasos, 0)

    def test_cierre_normal_desde_la_app(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(minutes=10))
        agregar_punto(sesion, 0, minutos=1)
        agregar_punto(sesion, 300, minutos=9)
        respuesta = self._finalizar(sesion, {'pasos': 1200, 'tiempo_pausado_segundos': 0})
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['estado'], 'finalizada')
        self.assertFalse(respuesta.data['cierre_automatico'])
        self.assertEqual(respuesta.data['pasos'], 1200)

    def test_firma_de_version_anterior_se_trata_como_automatico(self):
        sesion = crear_sesion(self.usuario, hace=timedelta(hours=2))
        agregar_punto(sesion, 0, minutos=1)
        agregar_punto(sesion, 300, minutos=20)
        respuesta = self._finalizar(sesion, {'pasos': 0, 'tiempo_pausado_segundos': 0})
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertTrue(respuesta.data['cierre_automatico'])
