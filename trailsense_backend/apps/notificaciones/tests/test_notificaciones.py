"""Unidad 5 de la Tabla 26: notificaciones automáticas (RF-09).

Cubre apps/notificaciones/servicios.py: avisos por proximidad, por acumulación
de reportes y por cambio de estado del sendero, además de la consulta de
notificaciones visibles y no leídas del senderista.
"""
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.notificaciones import servicios as srv
from apps.notificaciones.models import Notificacion, NotificacionLeida
from core.tests.datos import crear_reporte, crear_sendero, crear_usuario, desplazar, imagen_prueba


def _coordenadas(punto):
    return punto.y, punto.x


class AvisoProximidadTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.senderista = crear_usuario('senderista1')
        cls.autor = crear_usuario('senderista2')

    def _evaluar(self, metros_norte=0):
        return srv.evaluar_proximidad(self.senderista, *_coordenadas(desplazar(metros_norte=metros_norte)))

    def test_sin_incidencias_cercanas_no_avisa(self):
        self.assertIsNone(self._evaluar())

    def test_incidencia_cercana_genera_aviso(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar(metros_norte=50))
        aviso = self._evaluar()
        self.assertIsNotNone(aviso)
        self.assertEqual(aviso.tipo, 'proximidad')
        self.assertEqual(aviso.origen, 'automatica')
        self.assertEqual(aviso.destinatario, self.senderista)
        self.assertEqual(aviso.reporte, reporte)
        self.assertNotIn('más en esta zona', aviso.mensaje)

    def test_incidencia_lejana_no_avisa(self):
        crear_reporte(self.autor, self.sendero, desplazar(metros_norte=srv.RADIO_ALERTA_M + 50))
        self.assertIsNone(self._evaluar())

    def test_reporte_propio_no_avisa(self):
        crear_reporte(self.senderista, self.sendero, desplazar(metros_norte=50))
        self.assertIsNone(self._evaluar())

    def test_reporte_rechazado_no_avisa(self):
        crear_reporte(self.autor, self.sendero, desplazar(metros_norte=50), estado='rechazado')
        self.assertIsNone(self._evaluar())

    def test_reporte_antiguo_no_avisa(self):
        crear_reporte(self.autor, self.sendero, desplazar(metros_norte=50),
                      hace=timedelta(days=srv.VENTANA_REPORTES_DIAS + 1))
        self.assertIsNone(self._evaluar())

    def test_dentro_del_tiempo_de_espera_no_repite_el_aviso(self):
        crear_reporte(self.autor, self.sendero, desplazar(metros_norte=50))
        self.assertIsNotNone(self._evaluar())
        self.assertIsNone(self._evaluar())

    def test_pasado_el_tiempo_de_espera_vuelve_a_avisar(self):
        crear_reporte(self.autor, self.sendero, desplazar(metros_norte=50))
        anterior = self._evaluar()
        Notificacion.objects.filter(pk=anterior.pk).update(
            fecha_creacion=timezone.now() - timedelta(minutes=srv.COOLDOWN_MINUTOS + 1))
        self.assertIsNotNone(self._evaluar())

    def test_avisa_la_incidencia_mas_grave_y_cuenta_las_demas(self):
        crear_reporte(self.autor, self.sendero, desplazar(metros_norte=20), categoria='residuos')
        grave = crear_reporte(self.autor, self.sendero, desplazar(metros_norte=60), categoria='seguridad')
        aviso = self._evaluar()
        self.assertEqual(aviso.reporte, grave)
        self.assertIn('Hay 1 reporte(s) más', aviso.mensaje)

    def test_a_igual_gravedad_avisa_la_mas_reciente(self):
        crear_reporte(self.autor, self.sendero, desplazar(metros_norte=20), hace=timedelta(hours=2))
        reciente = crear_reporte(self.autor, self.sendero, desplazar(metros_norte=60), hace=timedelta(hours=1))
        self.assertEqual(self._evaluar().reporte, reciente)


class TiempoTranscurridoTests(TestCase):
    def _hace(self, **tiempo):
        return srv._hace(timezone.now() - timedelta(**tiempo))

    def test_menos_de_una_hora(self):
        self.assertEqual(self._hace(minutes=10), 'hace menos de una hora')

    def test_horas(self):
        self.assertEqual(self._hace(hours=3, minutes=5), 'hace 3 h')

    def test_un_dia(self):
        self.assertEqual(self._hace(hours=25), 'hace 1 día')

    def test_varios_dias(self):
        self.assertEqual(self._hace(hours=50), 'hace 2 días')


class AvisoAcumulacionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.autores = [crear_usuario(f'autor{i}') for i in range(srv.UMBRAL_ACUMULACION + 1)]

    def _reportes(self, cantidad, **campos):
        return [crear_reporte(self.autores[i], self.sendero, **campos) for i in range(cantidad)]

    def test_debajo_del_umbral_no_avisa(self):
        reportes = self._reportes(srv.UMBRAL_ACUMULACION - 1)
        self.assertIsNone(srv.evaluar_acumulacion(reportes[-1]))

    def test_al_alcanzar_el_umbral_avisa_a_todos(self):
        reportes = self._reportes(srv.UMBRAL_ACUMULACION)
        aviso = srv.evaluar_acumulacion(reportes[-1])
        self.assertIsNotNone(aviso)
        self.assertEqual(aviso.tipo, 'acumulacion')
        self.assertIsNone(aviso.destinatario)
        self.assertEqual(aviso.sendero, self.sendero)

    def test_los_rechazados_no_cuentan(self):
        reportes = self._reportes(srv.UMBRAL_ACUMULACION - 1)
        rechazado = crear_reporte(self.autores[-1], self.sendero, estado='rechazado')
        self.assertIsNone(srv.evaluar_acumulacion(rechazado))
        self.assertIsNone(srv.evaluar_acumulacion(reportes[-1]))

    def test_otra_categoria_no_cuenta(self):
        reportes = self._reportes(srv.UMBRAL_ACUMULACION - 1)
        crear_reporte(self.autores[-1], self.sendero, categoria='residuos')
        self.assertIsNone(srv.evaluar_acumulacion(reportes[-1]))

    def test_los_antiguos_no_cuentan(self):
        antiguos = self._reportes(srv.UMBRAL_ACUMULACION - 1, hace=timedelta(days=srv.VENTANA_REPORTES_DIAS + 1))
        nuevo = crear_reporte(self.autores[-1], self.sendero)
        self.assertIsNone(srv.evaluar_acumulacion(nuevo))
        self.assertEqual(len(antiguos), srv.UMBRAL_ACUMULACION - 1)

    def test_no_repite_el_mismo_aviso(self):
        reportes = self._reportes(srv.UMBRAL_ACUMULACION + 1)
        self.assertIsNotNone(srv.evaluar_acumulacion(reportes[-2]))
        self.assertIsNone(srv.evaluar_acumulacion(reportes[-1]))
        self.assertEqual(Notificacion.objects.filter(tipo='acumulacion').count(), 1)

    def test_crear_el_reporte_que_alcanza_el_umbral_genera_el_aviso(self):
        for autor in self.autores[:srv.UMBRAL_ACUMULACION - 1]:
            crear_reporte(autor, self.sendero, desplazar(metros_norte=-200))
        cliente = APIClient()
        cliente.force_authenticate(self.autores[-1])
        punto = desplazar(metros_este=10)
        respuesta = cliente.post(reverse('reporte-crear'), {
            'sendero': self.sendero.pk, 'lat': punto.y, 'lon': punto.x,
            'categoria': 'deterioro', 'descripcion': 'Tramo erosionado', 'fotos': [imagen_prueba()],
        }, format='multipart')
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Notificacion.objects.filter(tipo='acumulacion', sendero=self.sendero).exists())


class AvisoCambioEstadoTests(TestCase):
    def test_genera_aviso_con_los_dos_estados(self):
        sendero = crear_sendero(estado='critico')
        aviso = srv.notificar_cambio_estado(sendero, 'bueno')
        self.assertEqual(aviso.tipo, 'estado_sendero')
        self.assertIsNone(aviso.destinatario)
        self.assertIn('«Bueno»', aviso.mensaje)
        self.assertIn('«Crítico»', aviso.mensaje)


class NotificacionesVisiblesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario('senderista1')
        cls.otro = crear_usuario('senderista2')

    def _crear(self, destinatario=None):
        return Notificacion.objects.create(titulo='Aviso', mensaje='Texto', tipo='comunicado', destinatario=destinatario)

    def test_ve_las_generales_y_las_propias_pero_no_las_ajenas(self):
        general = self._crear()
        propia = self._crear(self.usuario)
        self._crear(self.otro)
        self.assertCountEqual(srv.visibles_para(self.usuario), [general, propia])

    def test_no_ve_las_anteriores_a_su_registro(self):
        antigua = self._crear()
        Notificacion.objects.filter(pk=antigua.pk).update(fecha_creacion=self.usuario.date_joined - timedelta(days=1))
        self.assertNotIn(antigua, srv.visibles_para(self.usuario))

    def test_cuenta_y_marca_las_no_leidas(self):
        leida = self._crear()
        self._crear()
        NotificacionLeida.objects.create(usuario=self.usuario, notificacion=leida)
        self.assertEqual(srv.contar_no_leidas(self.usuario), 1)
        estados = {n.pk: n.leida for n in srv.con_estado_lectura(srv.visibles_para(self.usuario), self.usuario)}
        self.assertTrue(estados[leida.pk])
        self.assertEqual(list(estados.values()).count(False), 1)


class ProximidadVistaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.senderista = crear_usuario('senderista1')
        cls.autor = crear_usuario('senderista2')

    def setUp(self):
        self.client.force_authenticate(self.senderista)
        self.url = reverse('notificaciones-proximidad')

    def test_sin_coordenadas_se_rechaza(self):
        respuesta = self.client.post(self.url, {}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_coordenadas_fuera_de_rango_se_rechazan(self):
        respuesta = self.client.post(self.url, {'lat': 95, 'lon': -79.2}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sin_incidencias_devuelve_vacio(self):
        lat, lon = _coordenadas(desplazar())
        respuesta = self.client.post(self.url, {'lat': lat, 'lon': lon}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIsNone(respuesta.data['notificacion'])

    def test_con_incidencia_devuelve_el_aviso(self):
        crear_reporte(self.autor, self.sendero, desplazar(metros_norte=50))
        lat, lon = _coordenadas(desplazar())
        respuesta = self.client.post(self.url, {'lat': lat, 'lon': lon}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(respuesta.data['notificacion'])
