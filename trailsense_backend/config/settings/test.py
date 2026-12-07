from .base import *  # noqa: F401,F403

# Configuración usada solo al ejecutar las pruebas (caja blanca).
# Los archivos se guardan en memoria: nunca se suben a S3 ni a la carpeta media.
USE_S3 = False
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
MEDIA_URL = "/media/"

# Los correos se quedan en memoria: no se envía nada por SMTP.
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"