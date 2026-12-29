import 'package:flutter/material.dart';
import 'package:get/get.dart';

/// AppBar blanca con la flecha de volver, común a las pantallas de autenticación y perfil.
class AppBarVolver extends StatelessWidget implements PreferredSizeWidget {
  /// Tamaño del ícono. Cada pantalla conserva su medida original (24.sp o 24.r).
  final double tamanoIcono;

  const AppBarVolver({super.key, required this.tamanoIcono});

  @override
  Size get preferredSize => const Size.fromHeight(kToolbarHeight);

  @override
  Widget build(BuildContext context) {
    return AppBar(
      backgroundColor: Colors.white,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      leading: IconButton(
        tooltip: 'Atrás',
        icon: Icon(Icons.arrow_back, color: Colors.black, size: tamanoIcono),
        onPressed: () => Get.back(),
      ),
    );
  }
}
