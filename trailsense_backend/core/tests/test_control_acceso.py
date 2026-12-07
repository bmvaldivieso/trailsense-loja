"""Unidad 6 de la Tabla 26: control de acceso (RF-15).

Cubre las clases de permiso de core/permissions/roles.py y la respuesta de los
endpoints según el rol del usuario y la ausencia o validez del token JWT.
La API de la app usa token JWT; los endpoints del panel usan sesión de Django
y solo admiten administradores y superusuarios.
"""
from datetime import timedelta
from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from core.permissions import roles
from core.tests.datos import crear_reporte, crear_sendero, crear_usuario, desplazar, token_para

ROLES = ('ciudadano', 'administrador', 'superusuario')


class ClasesDePermisoTests(TestCase):
    """Cada clase se evalúa con los tres roles y con un usuario no autenticado."""

    @classmethod
    def setUpTestData(cls):
        cls.usuarios = {rol: crear_usuario(f'usuario_{rol}', rol=rol) for rol in ROLES}

    def _permite(self, clase, usuario):
        return clase().has_permission(SimpleNamespace(user=usuario), view=None)

    def _verificar(self, clase, roles_permitidos):
        for rol, usuario in self.usuarios.items():
            with self.subTest(clase=clase.__name__, rol=rol):
                self.assertEqual(self._permite(clase, usuario), rol in roles_permitidos)
        with self.subTest(clase=clase.__name__, rol='anónimo'):
            self.assertFalse(self._permite(clase, AnonymousUser()))

    def test_es_ciudadano(self):
        self._verificar(roles.EsCiudadano, {'ciudadano'})

    def test_es_administrador(self):
        self._verificar(roles.EsAdministrador, {'administrador'})

    def test_es_superusuario(self):
        self._verificar(roles.EsSuperusuario, {'superusuario'})

    def test_es_admin_o_superusuario(self):
        self._verificar(roles.EsAdminOSuperusuario, {'administrador', 'superusuario'})


class AccesoApiConTokenTests(APITestCase):
    """Endpoints de la app móvil: requieren un token JWT válido."""

    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario('senderista1')

    def setUp(self):
        self.url = reverse('reporte-list')

    def _con_token(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        return self.client.get(self.url)

    def test_sin_token_se_rechaza(self):
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_invalido_se_rechaza(self):
        self.assertEqual(self._con_token('token-no-valido').status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_expirado_se_rechaza(self):
        token = AccessToken.for_user(self.usuario)
        token.set_exp(lifetime=-timedelta(minutes=1))
        self.assertEqual(self._con_token(str(token)).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_valido_se_acepta(self):
        self.assertEqual(self._con_token(token_para(self.usuario)).status_code, status.HTTP_200_OK)


class AccesoPanelTests(APITestCase):
    """Endpoints del panel web: sesión de Django y rol administrativo."""

    URLS_PANEL = ('reportes-panel-list', 'reportes-panel-senderos', 'sesiones-panel-list')

    @classmethod
    def setUpTestData(cls):
        cls.usuarios = {rol: crear_usuario(f'usuario_{rol}', rol=rol) for rol in ROLES}
        crear_reporte(cls.usuarios['ciudadano'], crear_sendero(), desplazar())

    def _respuestas(self):
        return {nombre: self.client.get(reverse(nombre)).status_code for nombre in self.URLS_PANEL}

    def test_sin_sesion_se_rechaza(self):
        for nombre, codigo in self._respuestas().items():
            with self.subTest(endpoint=nombre):
                self.assertEqual(codigo, status.HTTP_403_FORBIDDEN)

    def test_ciudadano_con_sesion_se_rechaza(self):
        self.client.force_login(self.usuarios['ciudadano'])
        for nombre, codigo in self._respuestas().items():
            with self.subTest(endpoint=nombre):
                self.assertEqual(codigo, status.HTTP_403_FORBIDDEN)

    def test_administrador_con_sesion_se_acepta(self):
        self.client.force_login(self.usuarios['administrador'])
        for nombre, codigo in self._respuestas().items():
            with self.subTest(endpoint=nombre):
                self.assertEqual(codigo, status.HTTP_200_OK)

    def test_superusuario_con_sesion_se_acepta(self):
        self.client.force_login(self.usuarios['superusuario'])
        for nombre, codigo in self._respuestas().items():
            with self.subTest(endpoint=nombre):
                self.assertEqual(codigo, status.HTTP_200_OK)

    def test_el_panel_no_acepta_token_jwt(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token_para(self.usuarios["administrador"])}')
        for nombre, codigo in self._respuestas().items():
            with self.subTest(endpoint=nombre):
                self.assertEqual(codigo, status.HTTP_403_FORBIDDEN)

    def test_listado_del_panel_incluye_contadores(self):
        self.client.force_login(self.usuarios['administrador'])
        respuesta = self.client.get(reverse('reportes-panel-list'))
        self.assertEqual(respuesta.data['contadores']['total'], 1)
        self.assertEqual(respuesta.data['contadores']['pendientes'], 1)


class ConsultaDeReportesTests(APITestCase):
    """Filtros del listado de reportes de la app: el senderista puede ver solo los suyos."""

    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario('senderista1')
        otro = crear_usuario('senderista2')
        cls.sendero = crear_sendero()
        cls.otro_sendero = crear_sendero('Otro sendero', lon=desplazar(metros_este=500).x)
        cls.propio = crear_reporte(cls.usuario, cls.sendero, categoria='deterioro')
        cls.ajeno = crear_reporte(otro, cls.otro_sendero, desplazar(metros_este=500), categoria='residuos')

    def setUp(self):
        self.client.force_authenticate(self.usuario)

    def _ids(self, **filtros):
        return [r['id'] for r in self.client.get(reverse('reporte-list'), filtros).data]

    def test_sin_filtros_devuelve_todos(self):
        self.assertCountEqual(self._ids(), [self.propio.pk, self.ajeno.pk])

    def test_solo_mis_reportes(self):
        self.assertEqual(self._ids(mios='true'), [self.propio.pk])

    def test_filtro_por_categoria(self):
        self.assertEqual(self._ids(categoria='residuos'), [self.ajeno.pk])

    def test_filtro_por_sendero(self):
        self.assertEqual(self._ids(sendero=self.sendero.pk), [self.propio.pk])

    def test_detalle_incluye_las_fotos(self):
        respuesta = self.client.get(reverse('reporte-detail', args=[self.propio.pk]))
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIn('fotos', respuesta.data)
