import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';
import '../../../../core/constants/colores.dart';

/// Pantalla de confirmación con fondo azul, círculos concéntricos, ícono, título,
/// subtítulo opcional y botón para volver al inicio de sesión.
/// La usan el registro exitoso y el restablecimiento de contraseña.
class PantallaExitoAuth extends StatelessWidget {
  static const Color _azul = Colores.azul;

  final IconData icono;
  final String titulo;
  final double tamanoTitulo;
  final String? subtitulo;
  final String textoBoton;

  const PantallaExitoAuth({
    super.key,
    required this.icono,
    required this.titulo,
    required this.tamanoTitulo,
    required this.textoBoton,
    this.subtitulo,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: _azul,
      body: SafeArea(
        child: Padding(
          padding: EdgeInsets.symmetric(horizontal: 24.w),
          child: Column(
            children: [
              const Spacer(flex: 3),
              Center(
                child: _circulo(
                  diametro: 260.r,
                  color: Colors.white.withValues(alpha: 0.08),
                  child: _circulo(
                    diametro: 200.r,
                    color: Colors.white.withValues(alpha: 0.12),
                    child: _circulo(
                      diametro: 140.r,
                      color: Colors.white,
                      child: Icon(icono, size: 80.sp, color: _azul),
                    ),
                  ),
                ),
              ),
              SizedBox(height: 32.h),
              Text(
                titulo,
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: tamanoTitulo.sp,
                  fontWeight: FontWeight.bold,
                  color: Colors.white,
                ),
              ),
              if (subtitulo != null) ...[
                SizedBox(height: 12.h),
                Text(
                  subtitulo!,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 15.sp,
                    color: Colors.white.withValues(alpha: 0.85),
                  ),
                ),
              ],
              const Spacer(flex: 5),
              SizedBox(
                width: double.infinity,
                height: 54.h,
                child: ElevatedButton(
                  onPressed: () => Get.offAllNamed('/login'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFFF5F7FA),
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12.r),
                    ),
                  ),
                  child: Text(
                    textoBoton,
                    style: TextStyle(
                      fontSize: 18.sp,
                      fontWeight: FontWeight.w600,
                      color: _azul,
                    ),
                  ),
                ),
              ),
              SizedBox(height: 64.h),
            ],
          ),
        ),
      ),
    );
  }

  Widget _circulo({required double diametro, required Color color, required Widget child}) {
    return Container(
      width: diametro,
      height: diametro,
      decoration: BoxDecoration(shape: BoxShape.circle, color: color),
      child: Center(child: child),
    );
  }
}
