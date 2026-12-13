import 'package:flutter/material.dart';

import '../widgets/pantalla_exito_auth.dart';

class RegisterSuccessScreen extends StatelessWidget {
  const RegisterSuccessScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const PantallaExitoAuth(
      icono: Icons.check,
      titulo: '¡Listo!',
      tamanoTitulo: 32,
      textoBoton: 'Volver a inicio de sesión',
    );
  }
}
