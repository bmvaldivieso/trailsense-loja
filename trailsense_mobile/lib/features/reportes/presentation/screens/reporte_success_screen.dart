import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';

import '../../../main/presentation/controllers/main_controller.dart';
import '../../../../core/constants/colores.dart';

class ReporteSuccessScreen extends StatelessWidget {
  const ReporteSuccessScreen({super.key});

  @override
  Widget build(BuildContext context) {
    
    final args = Get.arguments;
    final esVoto = args is Map && args['esVoto'] == true;

    return Scaffold(
      backgroundColor: Colores.azul,
      body: SafeArea(
        child: Padding(
          padding: EdgeInsets.symmetric(horizontal: 24.w),
          child: Column(
            children: [
              const Spacer(flex: 3),
              Center(
                child: Container(
                  width: 220.r, height: 220.r,
                  decoration: BoxDecoration(color: Colors.white.withOpacity(0.08), shape: BoxShape.circle),
                  child: Center(
                    child: Container(
                      width: 160.r, height: 160.r,
                      decoration: BoxDecoration(color: Colors.white.withOpacity(0.18), shape: BoxShape.circle),
                      child: Center(
                        child: Container(
                          width: 100.r, height: 100.r,
                          decoration: const BoxDecoration(color: Colors.white, shape: BoxShape.circle),
                          child: Icon(Icons.check, color: Colores.azul, size: 50.sp),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
              SizedBox(height: 32.h),
              Text(esVoto ? '¡Voto registrado!' : '¡Reporte enviado!', style: TextStyle(color: Colors.white, fontSize: 28.sp, fontWeight: FontWeight.bold)),
              SizedBox(height: 8.h),
              Text(
                esVoto
                    ? 'Gracias por confirmar. Tu voto ayuda a priorizar esta incidencia.'
                    : 'Gracias por ayudar a mantener seguros los senderos.',
                textAlign: TextAlign.center,
                style: TextStyle(color: Colors.white.withOpacity(0.85), fontSize: 14.sp),
              ),
              const Spacer(flex: 5),
              SizedBox(
                width: double.infinity, height: 54.h,
                child: ElevatedButton(
                  onPressed: () {
                    Get.until((route) => route.settings.name == '/main');
                    Get.find<MainController>().changePage(3);
                    if (!esVoto) Get.toNamed('/mis-reportes');
                  },
                  style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFFF5F7FA), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12.r))),
                  child: Text('Volver al listado de reportes', style: TextStyle(fontSize: 16.sp, fontWeight: FontWeight.bold, color: Colores.azul)),
                ),
              ),
              SizedBox(height: 40.h),
            ],
          ),
        ),
      ),
    );
  }
}