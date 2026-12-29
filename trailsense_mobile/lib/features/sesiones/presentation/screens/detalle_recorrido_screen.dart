import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';
import 'package:latlong2/latlong.dart';
import 'package:trailsense_mobile/features/sesiones/presentation/controllers/sesiones_controller.dart';

import '../controllers/detalle_recorrido_controller.dart';

import 'package:marquee/marquee.dart';

import '../../../../core/utils/fechas.dart';
import '../../../../core/widgets/panel_deslizable.dart';
import '../../../../core/constants/colores.dart';

class DetalleRecorridoScreen extends GetView<DetalleRecorridoController> {
  const DetalleRecorridoScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Obx(() {
        if (controller.isLoading.value || controller.sesion.value == null) {
          return const Center(child: CircularProgressIndicator());
        }

        final sesion = controller.sesion.value!;
        final centro = sesion.traza.isNotEmpty ? sesion.traza.first : const LatLng(-3.9973, -79.2005);

        return Stack(
          children: [
            FlutterMap(
              options: MapOptions(initialCenter: centro, initialZoom: 14.0),
              children: [
                TileLayer(urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', userAgentPackageName: 'com.trailsenseloja.trailsense_mobile'),
                if (sesion.traza.length > 1)
                  PolylineLayer(polylines: [Polyline(points: sesion.traza, strokeWidth: 4.0, color: Colores.azul)]),
              ],
            ),
            SafeArea(
              child: Padding(
                padding: EdgeInsets.symmetric(horizontal: 16.w, vertical: 8.h),
                child: CircleAvatar(
                  radius: 24,
                  backgroundColor: Colors.white,
                  child: IconButton(
                    tooltip: 'Atrás',
                    icon: const Icon(Icons.arrow_back, color: Colors.black, size: 20),
                    onPressed: () {
                      if (Get.isRegistered<SesionesController>()) {
                        Get.find<SesionesController>().cargarSesiones();
                      }
                      Get.back();
                    },
                  ),
                ),
              ),
            ),
            PanelDeslizable(
              espacioBajoBarra: 16.h,
              encabezado: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: SizedBox(
                      height: 24.h, // altura fija acorde al tamaño de fuente
                      child: sesion.nombreMostrable.length > 22
                          ? Marquee(
                              text: sesion.nombreMostrable,
                              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 20.sp),
                              velocity: 30.0,
                              blankSpace: 40.0,
                              pauseAfterRound: const Duration(seconds: 1),
                              startPadding: 0,
                              accelerationDuration: const Duration(seconds: 1),
                              accelerationCurve: Curves.linear,
                              decelerationDuration: const Duration(milliseconds: 500),
                              decelerationCurve: Curves.easeOut,
                            )
                          : Text(
                              sesion.nombreMostrable,
                              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 20.sp),
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                    ),
                  ),
                  IconButton(tooltip: 'Cerrar', icon: Icon(Icons.cancel, color: Colores.gris, size: 24.r), onPressed: () => Get.back()),
                ],
              ),
              cuerpo: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SizedBox(height: 6.h),
                  Text(fechaHoraEcuador(sesion.iniciadoEn), style: TextStyle(fontSize: 14.sp, color: Colores.gris)),
                  SizedBox(height: 24.h),
                  Row(children: [
                    Expanded(child: _MetricItem(icon: Icons.straighten, text: '${sesion.distanciaKm.toStringAsFixed(2)} km', iconColor: Colors.redAccent)),
                    Expanded(child: _MetricItem(icon: Icons.timer_outlined, text: formatearDuracion(sesion.duracionSegundos), iconColor: Colors.redAccent)),
                  ]),
                  SizedBox(height: 14.h),
                  Row(children: [
                    Expanded(child: _MetricItem(icon: Icons.speed, text: '${sesion.velocidadPromedioKmh.toStringAsFixed(1)} km/h', iconColor: Colores.azul)),
                    Expanded(child: _MetricItem(icon: Icons.directions_walk, text: '${sesion.pasos} pasos', iconColor: Colores.ambar)),
                  ]),
                  SizedBox(height: 20.h),
                ],
              ),
            ),
          ],
        );
      }),
    );
  }
}

class _MetricItem extends StatelessWidget {
  final IconData icon;
  final String text;
  final Color iconColor;
  const _MetricItem({required this.icon, required this.text, required this.iconColor});

  @override
  Widget build(BuildContext context) {
    return Row(children: [
      Icon(icon, size: 18.r, color: iconColor),
      SizedBox(width: 8.w),
      Text(text, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13.sp)),
    ]);
  }
}