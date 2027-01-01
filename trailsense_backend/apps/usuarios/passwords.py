from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


def error_de_password(password, usuario):
    """
    Aplica AUTH_PASSWORD_VALIDATORS. Devuelve el mensaje en español
    para mostrar al usuario, o None si la contraseña es aceptable.
    """
    try:
        validate_password(password, user=usuario)
    except ValidationError as e:
        return " ".join(e.messages)
    return None
