from django.core.files.storage import InMemoryStorage, storages
from django.db import connection
from django.test import TestCase


class EntornoPruebasTests(TestCase):
    """Verifica que las pruebas se ejecutan aisladas y sin servicios externos."""

    def test_base_temporal_con_postgis(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT postgis_lib_version()")
            version = cursor.fetchone()[0]
        self.assertTrue(version)
        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))

    def test_archivos_no_se_suben_a_s3(self):
        self.assertIsInstance(storages["default"], InMemoryStorage)