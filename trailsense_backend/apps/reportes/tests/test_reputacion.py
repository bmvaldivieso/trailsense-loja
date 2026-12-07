"""Unidad 3 de la Tabla 26: reputación (RF-04, RF-06).

Cubre actualizar_reputacion (apps/reportes/reputacion.py) y su uso al crear
un reporte y al aprobarlo o rechazarlo desde el panel (ReporteDetalleAdminView).
"""
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.reportes import reputacion as rep
from core.tests.datos import crear_reporte, crear_sendero, crear_usuario, desplazar, imagen_prueba


class ActualizarReputacionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario('senderista1')

    def test_suma_puntos(self):
        rep.actualizar_reputacion(self.usuario, 3)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.reputacion_score, 3)

    def test_resta_puntos(self):
        self.usuario.reputacion_score = 5
        rep.actualizar_reputacion(self.usuario, -2)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.reputacion_score, 3)

    def test_nunca_queda_negativa(self):
        self.usuario.reputacion_score = 1
        rep.actualizar_reputacion(self.usuario, -2)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.reputacion_score, 0)

    def test_valor_vacio_se_toma_como_cero(self):
        self.usuario.reputacion_score = None
        rep.actualizar_reputacion(self.usuario, 1)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.reputacion_score, 1)


class ReputacionAlCrearTests(APITestCase):
    def test_crear_reporte_suma_puntos_y_contador(self):
        sendero = crear_sendero()
        usuario = crear_usuario('senderista1')
        self.client.force_authenticate(usuario)
        punto = desplazar(metros_este=10)
        respuesta = self.client.post(reverse('reporte-crear'), {
            'sendero': sendero.pk, 'lat': punto.y, 'lon': punto.x,
            'categoria': 'residuos', 'descripcion': 'Basura junto al camino',
            'fotos': [imagen_prueba()],
        }, format='multipart')
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        usuario.refresh_from_db()
        self.assertEqual(usuario.reputacion_score, rep.PUNTOS_POR_REPORTE_CREADO)
        self.assertEqual(usuario.total_reportes, 1)


class ReputacionAlRevisarTests(APITestCase):
    """Revisión de reportes desde el panel por un administrador."""

    PUNTAJE_INICIAL = 5

    @classmethod
    def setUpTestData(cls):
        cls.sendero = crear_sendero()
        cls.admin = crear_usuario('admin1', rol='administrador')

    def setUp(self):
        self.autor = crear_usuario('autor1')
        self.autor.reputacion_score = self.PUNTAJE_INICIAL
        self.autor.save()
        self.client.force_authenticate(self.admin)

    def _revisar(self, reporte, estado, comentario=''):
        url = reverse('reportes-panel-detail', args=[reporte.pk])
        return self.client.post(url, {'estado': estado, 'comentario_admin': comentario}, format='json')

    def _puntaje_autor(self):
        self.autor.refresh_from_db()
        return self.autor.reputacion_score

    def test_ver_detalle_del_reporte(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        respuesta = self.client.get(reverse('reportes-panel-detail', args=[reporte.pk]))
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['id'], reporte.pk)

    def test_aprobar_suma_puntos(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        respuesta = self._revisar(reporte, 'aprobado')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(self._puntaje_autor(), self.PUNTAJE_INICIAL + rep.PUNTOS_POR_REPORTE_VALIDADO)

    def test_rechazar_con_comentario_resta_puntos(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        respuesta = self._revisar(reporte, 'rechazado', 'La foto no corresponde al sendero')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(self._puntaje_autor(), self.PUNTAJE_INICIAL - rep.PUNTOS_POR_REPORTE_RECHAZADO)

    def test_rechazar_sin_comentario_no_se_permite(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        respuesta = self._revisar(reporte, 'rechazado')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'comentario_requerido')
        self.assertEqual(self._puntaje_autor(), self.PUNTAJE_INICIAL)

    def test_estado_invalido_no_se_permite(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar())
        respuesta = self._revisar(reporte, 'archivado')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['error'], 'estado_invalido')

    def test_mismo_estado_no_cambia_puntos(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar(), estado='aprobado')
        self._revisar(reporte, 'aprobado')
        self.assertEqual(self._puntaje_autor(), self.PUNTAJE_INICIAL)

    def test_volver_a_pendiente_no_cambia_puntos(self):
        reporte = crear_reporte(self.autor, self.sendero, desplazar(), estado='aprobado')
        self._revisar(reporte, 'pendiente')
        self.assertEqual(self._puntaje_autor(), self.PUNTAJE_INICIAL)

    def test_reporte_inexistente_devuelve_404(self):
        respuesta = self.client.post(reverse('reportes-panel-detail', args=[999999]), {'estado': 'aprobado'}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_404_NOT_FOUND)
