import 'package:get/get.dart';

import '../../../../core/storage/token_storage.dart';

class SplashController extends GetxController {
  @override
  void onReady() {
    super.onReady();
    _startSplashSequence();
  }

  Future<void> _startSplashSequence() async {
    // 1. Espera 1 segundo en pantalla azul estática
    await Future.delayed(const Duration(seconds: 1));

    // 2. Duración del GIF (ajustar según tu archivo)
    await Future.delayed(const Duration(seconds: 2));

    // 3. Con sesión guardada entra a Inicio; sin ella, a la bienvenida.
    // Si el acceso venció, ApiClient lo renueva en la primera petición.
    Get.offNamed(TokenStorage().hasToken ? '/main' : '/welcome');
  }
}