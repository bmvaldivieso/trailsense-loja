import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';
import 'package:latlong2/latlong.dart';

import '../controllers/senderos_controller.dart';
import '../../data/models/sendero_model.dart';

import '../widgets/filtros_senderos_sheet.dart';

import '../widgets/marquee_text.dart';

import '../../../../core/widgets/panel_deslizable.dart';
import '../../../../core/constants/colores.dart';

class SenderosScreen extends GetView<SenderosController> {
  const SenderosScreen({super.key});

  static const Color _azul = Colores.azul;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Stack(
        children: [
          Obx(() => _buildMapa()),

          // Panel inferior: se oculta/muestra arrastrando la barra o el encabezado.
          // El botón "mi ubicación" viaja pegado al borde superior del panel.
          PanelDeslizable(
            botonFlotante: FloatingActionButton.small(
              heroTag: 'gps_senderos',
              tooltip: 'Mi ubicación',
              backgroundColor: Colors.white,
              onPressed: controller.centrarEnMiUbicacion,
              child: Obx(() => controller.buscandoUbicacion.value
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.my_location, color: Colors.black87)),
            ),
            decoration: const BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
              boxShadow: [BoxShadow(color: Colors.black12, blurRadius: 10, spreadRadius: 2)],
            ),
            encabezado: const Row(
              children: [
                Text('SENDEROS', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
              ],
            ),
            cuerpo: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                SizedBox(height: 12.h),
                _buildBuscador(),
                SizedBox(height: 12.h),
                Obx(() => _buildListaSenderos()),
                const Divider(height: 1),
                _buildBarraFiltros(context),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // ============================================================
  // Mapa
  // ============================================================
  Widget _buildMapa() {
    final LatLng? ubicacion = controller.ubicacionActual.value;
    return FlutterMap(
      mapController: controller.mapController,
      options: MapOptions(
        initialCenter: controller.centroInicial,
        initialZoom: 13.0,
      ),
      children: [
        TileLayer(
          urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
          userAgentPackageName: 'com.trailsenseloja.trailsense_mobile',
        ),
        PolylineLayer(
          polylines: controller.senderos.map(_polilinea).toList(),
        ),
        if (ubicacion != null && controller.precisionM.value > 0) _circuloPrecision(ubicacion),
        // Marcadores tipo pin
        MarkerLayer(
          markers: [
            // 1. Marcadores de los senderos (puntos de inicio y fin)
            ...controller.senderos.expand(_marcadoresSendero),
            // 2. Marcador de la ubicación actual del dispositivo (si está disponible)
            if (ubicacion != null) _marcadorUbicacion(ubicacion),
          ],
        ),
      ],
    );
  }

  Polyline _polilinea(SenderoModel s) {
    final esSeleccionado = controller.senderoSeleccionado.value?.id == s.id;
    return Polyline(
      points: s.puntos,
      strokeWidth: esSeleccionado ? 5.0 : 3.0,
      color: esSeleccionado ? _azul : Colores.gris,
    );
  }

  Widget _circuloPrecision(LatLng punto) {
    return CircleLayer(
      circles: [
        CircleMarker(
          point: punto,
          radius: controller.precisionM.value,
          useRadiusInMeter: true,
          color: _azul.withValues(alpha: 0.15),
          borderColor: _azul.withValues(alpha: 0.5),
          borderStrokeWidth: 1,
        ),
      ],
    );
  }

  List<Marker> _marcadoresSendero(SenderoModel s) {
    if (s.puntos.isEmpty) return <Marker>[];
    return [
      _pin(s.puntos.first),
      _pin(s.puntos.last),
    ];
  }

  Marker _pin(LatLng punto) {
    return Marker(
      point: punto,
      width: 34.w,
      height: 34.h,
      child: const Icon(Icons.location_on, color: Color(0xFF1E293B), size: 34),
    );
  }

  Marker _marcadorUbicacion(LatLng punto) {
    return Marker(
      point: punto,
      width: 24.w,
      height: 24.h,
      child: Container(
        decoration: BoxDecoration(
          color: Colors.redAccent,
          shape: BoxShape.circle,
          border: Border.all(color: Colors.white, width: 3),
          boxShadow: const [
            BoxShadow(
              color: Colors.black26,
              blurRadius: 6,
              offset: Offset(0, 2),
            ),
          ],
        ),
      ),
    );
  }

  // ============================================================
  // Panel inferior
  // ============================================================
  Widget _buildBuscador() {
    // Buscador por nombre
    return TextField(
      onChanged: controller.actualizarBusqueda,
      decoration: InputDecoration(
        hintText: 'Buscar sendero por nombre...',
        hintStyle: TextStyle(fontSize: 13.sp, color: Colores.grisSobreFondo),
        prefixIcon: const Icon(Icons.search, color: _azul),
        filled: true,
        fillColor: const Color(0xFFF0F2F5),
        contentPadding: EdgeInsets.symmetric(vertical: 0, horizontal: 12.w),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(30.r),
          borderSide: BorderSide.none,
        ),
      ),
    );
  }

  Widget _buildListaSenderos() {
    if (controller.isLoading.value) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 24),
        child: Center(child: CircularProgressIndicator()),
      );
    }

    final lista = controller.senderosFiltrados;

    if (lista.isEmpty) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 24),
        child: Center(child: Text('No hay senderos disponibles')),
      );
    }

    return SizedBox(
      height: 180.h,
      child: ListView.builder(
        physics: const BouncingScrollPhysics(),
        itemCount: lista.length,
        itemBuilder: (context, index) {
          final sendero = lista[index];
          final activo = controller.senderoSeleccionado.value?.id == sendero.id;
          return _buildTrailCard(context, sendero, activo);
        },
      ),
    );
  }

  Widget _buildBarraFiltros(BuildContext context) {
    return Padding(
      padding: EdgeInsets.zero,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          TextButton(
            onPressed: () => mostrarFiltrosSenderos(context, controller),
            style: TextButton.styleFrom(
              foregroundColor: Colors.black87,
              padding: EdgeInsets.zero,
              minimumSize: const Size(48, 48),
            ),
            child: const Row(
              children: [
                Text('Filtros', style: TextStyle(fontWeight: FontWeight.bold)),
                Icon(Icons.chevron_right, size: 18),
              ],
            ),
          ),
          Obx(
            () => (controller.filtroDificultad.value.isNotEmpty ||
                    controller.filtroEstado.value.isNotEmpty)
                ? TextButton(
                    onPressed: controller.limpiarFiltros,
                    child: const Text(
                      'Limpiar',
                      style: TextStyle(color: _azul),
                    ),
                  )
                : const SizedBox.shrink(),
          ),
        ],
      ),
    );
  }

  Widget _buildTrailCard(BuildContext context, SenderoModel sendero, bool activo) {
    return GestureDetector(
      onTap: () => controller.seleccionarSendero(sendero),
      child: Container(
        margin: EdgeInsets.only(bottom: 10.h),
        padding: EdgeInsets.all(12.r),
        decoration: BoxDecoration(
          color: activo ? const Color(0xFFEFF6FF) : const Color(0xFFF8FAFC),
          borderRadius: BorderRadius.circular(12.r),
          border: activo ? Border.all(color: _azul, width: 1.2) : null,
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(sendero.nombre.toUpperCase(),
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14.sp)),
                  MarqueeText(
                    [sendero.canton, sendero.direccion].where((t) => t.isNotEmpty).join(' · '),
                    style: TextStyle(color: Colores.gris, fontSize: 12.sp),
                  ),
                  SizedBox(height: 8.h),
                  Row(
                    children: [
                      Text('${sendero.longitudKm} km',
                          style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14.sp)),
                      SizedBox(width: 12.w),
                      Icon(Icons.terrain, size: 16.r, color: _azul),
                      Text(' ${sendero.dificultad}', style: TextStyle(fontSize: 12.sp)),
                    ],
                  ),
                ],
              ),
            ),
            IconButton(
              tooltip: 'Ver detalle de ${sendero.nombre}',
              icon: const Icon(Icons.chevron_right, color: Colors.black54),
              onPressed: () => Get.toNamed('/detalle-sendero', arguments: sendero.id),
            ),
            if (sendero.imagenPortadaUrl != null)
              ClipRRect(
                borderRadius: BorderRadius.circular(8.r),
                child: Image.network(sendero.imagenPortadaUrl!, width: 110.w, height: 65.h, fit: BoxFit.cover),
              ),
          ],
        ),
      ),
    );
  }
}
