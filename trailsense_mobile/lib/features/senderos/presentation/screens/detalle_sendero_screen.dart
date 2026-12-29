import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';

import '../controllers/detalle_sendero_controller.dart';
import '../widgets/marquee_text.dart';

import '../../../main/presentation/controllers/main_controller.dart';

import '../../../../core/widgets/panel_deslizable.dart';

class DetalleSenderoScreen extends GetView<DetalleSenderoController> {
  const DetalleSenderoScreen({super.key});

  void _volverASenderos() {
    Get.find<MainController>().changePage(1); // Pestaña Senderos
    Get.back();
  }

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, result) {
        if (didPop) return;
        _volverASenderos();
      },
      child: Scaffold(
        body: Obx(() {
          if (controller.isLoading.value || controller.sendero.value == null) {
            return const Center(child: CircularProgressIndicator());
          }

          final sendero = controller.sendero.value!;

          return Stack(
            children: [
              FlutterMap(
                options: MapOptions(
                  initialCenter: sendero.puntoInicio,
                  initialZoom: 14.0,
                ),
                children: [
                  TileLayer(
                    urlTemplate:
                        'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                    userAgentPackageName:
                        'com.trailsenseloja.trailsense_mobile',
                  ),
                  PolylineLayer(
                    polylines: [
                      Polyline(
                        points: sendero.puntos,
                        strokeWidth: 4.0,
                        color: const Color(0xFF3B82F6),
                      ),
                    ],
                  ),
                ],
              ),

              // IgnorePointer para que el mapa siga siendo interactivo
              IgnorePointer(
                child: Container(color: Colors.black.withOpacity(0.15)),
              ),

              SafeArea(
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: 16.w,
                    vertical: 8.h,
                  ),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      CircleAvatar(
                        radius: 24,
                        backgroundColor: Colors.white,
                        child: IconButton(
                          tooltip: 'Atrás',
                          icon: const Icon(
                            Icons.arrow_back,
                            color: Colors.black,
                            size: 20,
                          ),
                          onPressed: _volverASenderos,
                        ),
                      ),
                      SizedBox(width: 12.w),
                      Flexible(
                        child: Container(
                          padding: EdgeInsets.symmetric(
                            horizontal: 14.w,
                            vertical: 8.h,
                          ),
                          decoration: BoxDecoration(
                            color: Colors.white,
                            borderRadius: BorderRadius.circular(12.r),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Flexible(
                                child: MarqueeText(
                                  '${sendero.nombre} - ${sendero.canton}',
                                  style: TextStyle(
                                    fontWeight: FontWeight.bold,
                                    color: Colors.black87,
                                    fontSize: 13.sp,
                                  ),
                                ),
                              ),
                              Icon(
                                Icons.chevron_right,
                                size: 18.r,
                                color: Colors.grey,
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),

              PanelDeslizable(
                encabezado: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Expanded(
                      child: MarqueeText(
                        sendero.nombre,
                        style: TextStyle(fontWeight: FontWeight.bold, fontSize: 20.sp),
                      ),
                    ),
                    IconButton(
                      tooltip: 'Cerrar',
                      icon: Icon(Icons.cancel, color: Colors.grey.shade400, size: 24.r),
                      onPressed: _volverASenderos,
                    ),
                  ],
                ),
                cuerpo: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SizedBox(height: 4.h),

                    // Botón "Crear Incidencia"
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton(
                        style: ElevatedButton.styleFrom(
                          backgroundColor: const Color(0xFF3B82F6),
                          padding: EdgeInsets.symmetric(vertical: 14.h),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12.r)),
                        ),
                        onPressed: () => Get.toNamed(
                          '/crear-reporte',
                          arguments: {
                            'senderoId': sendero.id,
                            'senderoNombre': sendero.nombre,
                          },
                        ),
                        child: Text(
                          'Crear Incidencia',
                          style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16.sp),
                        ),
                      ),
                    ),

                    SizedBox(height: 10.h),

                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              _MetricItem(
                                icon: Icons.alt_route,
                                text: 'Estado: ${sendero.estado}',
                                iconColor: const Color(0xFF3B82F6),
                              ),
                              SizedBox(height: 8.h),
                              _MetricItem(
                                icon: Icons.location_on_outlined,
                                text: '${sendero.longitudKm} km de recorrido',
                                iconColor: Colors.redAccent,
                              ),
                              SizedBox(height: 8.h),
                              _MetricItem(
                                icon: Icons.location_city,
                                text: 'Cantón: ${sendero.canton.isNotEmpty ? sendero.canton : 'No registrado'}',
                                iconColor: const Color(0xFF3B82F6),
                              ),
                              if (sendero.direccion.isNotEmpty) ...[
                                SizedBox(height: 8.h),
                                _MetricItem(
                                  icon: Icons.map_outlined,
                                  text: 'Calles: ${sendero.direccion}',
                                  iconColor: Colors.teal,
                                ),
                              ],
                              if (sendero.horarioApertura != null) ...[
                                SizedBox(height: 8.h),
                                _MetricItem(
                                  icon: Icons.timer_outlined,
                                  text: '${sendero.horarioApertura} - ${sendero.horarioCierre}',
                                  iconColor: Colors.redAccent,
                                ),
                              ],
                              SizedBox(height: 8.h),
                              _MetricItem(
                                icon: Icons.terrain,
                                text: 'Dificultad: ${sendero.dificultad}',
                                iconColor: Colors.amber.shade700,
                              ),
                            ],
                          ),
                        ),
                        if (sendero.imagenPortadaUrl != null)
                          ClipRRect(
                            borderRadius: BorderRadius.circular(10.r),
                            child: Image.network(
                              sendero.imagenPortadaUrl!,
                              width: 140.w,
                              height: 90.h,
                              fit: BoxFit.cover,
                            ),
                          ),
                      ],
                    ),
                    SizedBox(height: 16.h),

                    Text(
                      'DESCRIPCIÓN:',
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12.sp, color: const Color(0xFF474B66)),
                    ),
                    SizedBox(height: 4.h),
                    Text(
                      sendero.descripcion.isNotEmpty ? sendero.descripcion : 'Sin descripción disponible.',
                      style: TextStyle(fontSize: 13.sp, color: const Color(0xFF474B66), height: 1.4),
                    ),
                    SizedBox(height: 12.h),
                  ],
                ),
              ),
            ],
          );
        }),
      ),
    );
  }
}

class _MetricItem extends StatelessWidget {
  final IconData icon;
  final String text;
  final Color iconColor;

  const _MetricItem({
    required this.icon,
    required this.text,
    required this.iconColor,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(icon, size: 18.r, color: iconColor),
        SizedBox(width: 8.w),
        Expanded(
          child: Text(
            text,
            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13.sp),
          ),
        ),
      ],
    );
  }
}
