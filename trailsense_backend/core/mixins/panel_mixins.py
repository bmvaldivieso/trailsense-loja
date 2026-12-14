from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

URL_LOGIN_PANEL = "panel:login"


class PanelAccesoMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Restringe el acceso al panel administrativo únicamente a
    usuarios con rol 'administrador' o 'superusuario'.
    """
    login_url = URL_LOGIN_PANEL

    def test_func(self):
        return self.request.user.rol in ("administrador", "superusuario")

    def handle_no_permission(self):
        from django.contrib.auth import logout
        from django.shortcuts import redirect
        from django.contrib import messages

        if self.request.user.is_authenticated:
            # Usuario autenticado pero sin rol suficiente: fuera del panel
            messages.error(
                self.request,
                "Tu cuenta no tiene permisos para acceder al panel administrativo."
            )
            logout(self.request)

        return redirect(URL_LOGIN_PANEL)


class SuperusuarioAccesoMixin(LoginRequiredMixin, UserPassesTestMixin):
    login_url = URL_LOGIN_PANEL

    def test_func(self):
        return self.request.user.rol == "superusuario"

    def handle_no_permission(self):
        from django.contrib.auth import logout
        from django.shortcuts import redirect
        from django.contrib import messages

        if self.request.user.is_authenticated:
            messages.error(self.request, "Solo el superusuario puede acceder a esta sección.")
            logout(self.request)
        return redirect(URL_LOGIN_PANEL)


class PermisoSenderosMixin(PanelAccesoMixin):
    """Exige, además del acceso general al panel, el permiso explícito de senderos (is_staff)."""
    def test_func(self):
        if not super().test_func():
            return False
        return self.request.user.rol == "superusuario" or self.request.user.is_staff  


class SoloAdministradorMixin(PanelAccesoMixin):
    """Pantallas exclusivas del administrador. El superusuario es redirigido a su propio dashboard."""

    def test_func(self):
        return self.request.user.rol == "administrador"

    def handle_no_permission(self):
        from django.contrib import messages
        from django.shortcuts import redirect

        user = self.request.user
        if user.is_authenticated and user.rol == "superusuario":
            messages.error(self.request, "El mapa interactivo es exclusivo del panel de administración.")
            return redirect("panel:superusuario-dashboard")
        return super().handle_no_permission()