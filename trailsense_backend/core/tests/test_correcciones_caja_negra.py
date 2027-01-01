"""Correcciones previas a las pruebas de caja negra: permisos, contraseñas y parámetros."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.senderos.models import Sendero
from apps.usuarios.models import CodigoVerificacion

Usuario = get_user_model()
CLAVE = 'Sendero-Loja-2027'
DEBIL = '12345678'

DATOS_SENDERO = {
    "nombre": "Sendero de prueba", "dificultad": "media", "estado": "bueno",
    "canton": "Loja", "longitud_km": 1,
    "geometria": {"type": "LineString", "coordinates": [[-79.2, -4.0], [-79.21, -4.01]]},
}


def crear_usuario(email, **extra):
    return Usuario.objects.create_user(
        username=email, email=email, password=CLAVE, is_verified=True, **extra)


def cliente_de(usuario):
    cliente = APIClient()
    cliente.force_authenticate(usuario)
    return cliente


class PermisoSenderosApiTests(TestCase):
    def setUp(self):
        self.con_permiso = crear_usuario('con@test.com', rol='administrador', is_staff=True)
        self.sin_permiso = crear_usuario('sin@test.com', rol='administrador', is_staff=False)
        self.superusuario = crear_usuario('super@test.com', rol='superusuario')
        self.senderista = crear_usuario('senderista@test.com', rol='ciudadano')

    def _crear(self, usuario):
        return cliente_de(usuario).post('/api/senderos/', DATOS_SENDERO, format='json')

    def test_con_permiso_y_superusuario_gestionan_senderos(self):
        for usuario in (self.con_permiso, self.superusuario):
            respuesta = self._crear(usuario)
            self.assertEqual(respuesta.status_code, 201)
            url = f"/api/senderos/{respuesta.data['id']}/"
            cliente = cliente_de(usuario)
            self.assertEqual(cliente.patch(url, {"nombre": "Otro"}, format='json').status_code, 200)
            self.assertEqual(cliente.delete(url).status_code, 204)

    def test_sin_permiso_no_crea_edita_ni_borra(self):
        pk = self._crear(self.superusuario).data['id']
        url = f'/api/senderos/{pk}/'
        for usuario in (self.sin_permiso, self.senderista):
            cliente = cliente_de(usuario)
            self.assertEqual(self._crear(usuario).status_code, 403)
            self.assertEqual(cliente.patch(url, {"nombre": "Otro"}, format='json').status_code, 403)
            self.assertEqual(cliente.delete(url).status_code, 403)
        self.assertEqual(Sendero.objects.count(), 1)

    def test_la_consulta_sigue_disponible(self):
        pk = self._crear(self.superusuario).data['id']
        for usuario in (self.senderista, self.sin_permiso):
            self.assertEqual(cliente_de(usuario).get('/api/senderos/').status_code, 200)
            self.assertEqual(cliente_de(usuario).get(f'/api/senderos/{pk}/').status_code, 200)

    def test_herramientas_de_trazado_exigen_permiso(self):
        self.client.force_login(self.sin_permiso)
        archivo = SimpleUploadedFile('a.txt', b'x')
        self.assertEqual(self.client.post(
            '/api/senderos/panel/procesar-traza/', {'archivo': archivo}).status_code, 403)
        self.assertEqual(self.client.post(
            '/api/senderos/panel/direccion-sugerida/', {'wkt': 'x'},
            content_type='application/json').status_code, 403)


class ContrasenasDebilesTests(TestCase):
    def test_registro_rechaza_contrasena_debil_con_mensaje(self):
        respuesta = APIClient().post('/api/auth/register/', {
            "email": "nuevo@test.com", "password": DEBIL, "password2": DEBIL})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('demasiado común', respuesta.data['message'])
        self.assertFalse(Usuario.objects.filter(email='nuevo@test.com').exists())

    def test_restablecer_rechaza_y_no_consume_el_codigo(self):
        usuario = crear_usuario('reset@test.com')
        codigo = CodigoVerificacion.objects.create(
            usuario=usuario, codigo='1234', tipo='recuperacion',
            expira_en=timezone.now() + timedelta(minutes=15))
        respuesta = APIClient().post('/api/auth/password-reset/confirm/', {
            "email": usuario.email, "codigo": "1234", "password": DEBIL, "password2": DEBIL})
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['error'], 'password_debil')
        codigo.refresh_from_db()
        self.assertFalse(codigo.usado)

    def test_cambio_de_contrasena_rechaza_debil(self):
        usuario = crear_usuario('cambio@test.com')
        respuesta = cliente_de(usuario).post('/api/auth/perfil/cambiar-password/', {
            "password_actual": CLAVE, "password_nueva": DEBIL, "password_nueva2": DEBIL})
        self.assertEqual(respuesta.status_code, 400)
        usuario.refresh_from_db()
        self.assertTrue(usuario.check_password(CLAVE))

    def test_creacion_de_administrador_rechaza_debil(self):
        self.client.force_login(crear_usuario('super@test.com', rol='superusuario'))
        respuesta = self.client.post('/api/auth/panel/admins/', {
            "email": "admin@test.com", "password": DEBIL})
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.json()['error'], 'password_debil')
        self.assertFalse(Usuario.objects.filter(email='admin@test.com').exists())


class ParametrosInvalidosTests(TestCase):
    def test_filtros_de_senderos(self):
        cliente = cliente_de(crear_usuario('a@test.com'))
        for consulta in ('longitud_min=abc', 'longitud_max=abc', 'lat=abc&lon=1',
                         'lat=-4&lon=abc', 'lat=-4&lon=-79&radio_km=abc',
                         'longitud_min=nan', 'lat=999&lon=0', 'lat=-4&lon=-79&radio_km=-1'):
            with self.subTest(consulta=consulta):
                respuesta = cliente.get(f'/api/senderos/?{consulta}')
                self.assertEqual(respuesta.status_code, 400)
                self.assertEqual(respuesta.data['error'], 'parametro_invalido')
        self.assertEqual(cliente.get(
            '/api/senderos/?lat=-4&lon=-79.2&radio_km=1&longitud_min=0').status_code, 200)

    def test_filtro_de_reportes(self):
        cliente = cliente_de(crear_usuario('b@test.com'))
        self.assertEqual(cliente.get('/api/reportes/?sendero=abc').status_code, 400)
        self.assertEqual(
            cliente.get('/api/reportes/?sendero=999999999999999999999').status_code, 200)

    def test_fechas_del_historial(self):
        self.client.force_login(crear_usuario('s@test.com', rol='superusuario'))
        for grupo in ('senderistas', 'admins'):
            for ruta in ('', 'pdf/'):
                for consulta in ('desde=abc', 'hasta=2027-13-45'):
                    url = f'/api/actividad/{grupo}/{ruta}?{consulta}'
                    with self.subTest(url=url):
                        self.assertEqual(self.client.get(url).status_code, 400)
            url = f'/api/actividad/{grupo}/?desde=2027-01-01&hasta=2027-01-31'
            self.assertEqual(self.client.get(url).status_code, 200)
