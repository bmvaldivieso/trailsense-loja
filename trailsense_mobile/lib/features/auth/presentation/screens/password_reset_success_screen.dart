import 'package:flutter/material.dart';

import '../widgets/pantalla_exito_auth.dart';

class PasswordResetSuccessScreen extends StatelessWidget {
  const PasswordResetSuccessScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const PantallaExitoAuth(
      icono: Icons.lock_reset,
      titulo: 'Contraseña\nrestablecida',
      tamanoTitulo: 28,
      subtitulo: 'Ya puedes iniciar sesión con tu nueva contraseña.',
      textoBoton: 'Ir a iniciar sesión',
    );
  }
}
