import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';
import 'package:latlong2/latlong.dart';

import '../controllers/detalle_reporte_controller.dart';
import '../../data/models/reporte_model.dart';
import '../../../../core/constants/categorias_reporte.dart';

import '../../../main/presentation/controllers/main_controller.dart';

import '../../../../core/widgets/panel_deslizable.dart';

import '../../../senderos/presentation/widgets/marquee_text.dart' as ancho;

import '../../../../core/widgets/visor_imagen.dart';
import '../../../../core/constants/colores.dart';

class DetalleReporteScreen extends GetView<DetalleReporteController> {
  const DetalleReporteScreen({super.key});

  static const Color _colorTexto = Color(0xFF474B66);

  void _volverAReportes() {
    Get.find<MainController>().changePage(3); // Pestaña Reportes
    Get.back();
  }

  void _abrirImagenCompleta(BuildContext context, String url) => abrirVisorImagen(context, url);

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, result) {
        if (didPop) return;
        _volverAReportes();
      },
      child: Scaffold(
        body: Obx(() {
          if (controller.isLoading.value || controller.reporte.value == null) {
            return const Center(child: CircularProgressIndicator());
          }
          return _buildContenido(context, controller.reporte.value!);
        }),
      ),
    );
  }

  Widget _buildContenido(BuildContext context, ReporteModel reporte) {
    final CategoriaReporte cat = categoriaPorValor(reporte.categoria);
    return Stack(
      children: [
        _buildMapa(reporte, cat),
        IgnorePointer(
          child: Container(color: Colors.black.withValues(alpha: 0.15)),
        ),
        _buildBarraSuperior(reporte, cat),
        _buildPanel(context, reporte, cat),
      ],
    );
  }

  Widget _buildMapa(ReporteModel reporte, CategoriaReporte cat) {
    final ubicacion = LatLng(reporte.lat, reporte.lon);
    final sendero = controller.senderoAsociado.value;
    return FlutterMap(
      options: MapOptions(
        initialCenter: ubicacion,
        initialZoom: 15.0,
      ),
      children: [
        TileLayer(
          urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
          userAgentPackageName: 'com.trailsenseloja.trailsense_mobile',
        ),
        if (sendero != null)
          PolylineLayer(
            polylines: [
              Polyline(
                points: sendero.puntos,
                strokeWidth: 4.0,
                color: Colores.azul,
              ),
            ],
          ),
        MarkerLayer(
          markers: [
            Marker(
              point: ubicacion,
              width: 40.w,
              height: 40.h,
              child: Icon(cat.icono, color: cat.color, size: 36),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildBarraSuperior(ReporteModel reporte, CategoriaReporte cat) {
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.symmetric(horizontal: 16.w, vertical: 8.h),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            CircleAvatar(
              radius: 24,
              backgroundColor: Colors.white,
              child: IconButton(
                tooltip: 'Atrás',
                icon: const Icon(Icons.arrow_back, color: Colors.black, size: 20),
                onPressed: () => _volverAReportes(),
              ),
            ),
            Container(
              padding: EdgeInsets.symmetric(horizontal: 14.w, vertical: 8.h),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12.r),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(cat.icono, size: 16.r, color: cat.color),
                  SizedBox(width: 6.w),
                  Text(
                    reporte.senderoNombre,
                    style: TextStyle(fontWeight: FontWeight.bold, color: Colors.black87, fontSize: 13.sp),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildPanel(BuildContext context, ReporteModel reporte, CategoriaReporte cat) {
    return PanelDeslizable(
      constraints: BoxConstraints(maxHeight: 0.55.sh),
      encabezado: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Expanded(
            child: Text(
              cat.etiqueta,
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 20.sp),
            ),
          ),
          IconButton(
            tooltip: 'Cerrar',
            icon: Icon(Icons.cancel, color: Colores.gris, size: 24.r),
            onPressed: () => _volverAReportes(),
          ),
        ],
      ),
      cuerpo: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(height: 4.h),
            Text(
              reporte.senderoNombre,
              style: TextStyle(fontSize: 13.sp, color: Colores.gris),
            ),
            SizedBox(height: 16.h),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(child: _buildMetricas(reporte, cat)),
                // Imagen principal
                if (reporte.fotos.isNotEmpty)
                  Semantics(
                    button: true,
                    label: 'Ampliar foto 1',
                    excludeSemantics: true,
                    onTap: () => _abrirImagenCompleta(context, reporte.fotos.first.url),
                    child: GestureDetector(
                      onTap: () => _abrirImagenCompleta(context, reporte.fotos.first.url),
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(10.r),
                        child: Image.network(
                          reporte.fotos.first.url,
                          width: 140.w,
                          height: 90.h,
                          fit: BoxFit.cover,
                        ),
                      ),
                    ),
                  ),
              ],
            ),
            SizedBox(height: 16.h),
            Text(
              'DESCRIPCIÓN:',
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12.sp, color: _colorTexto),
            ),
            SizedBox(height: 4.h),
            Text(
              reporte.descripcion,
              style: TextStyle(fontSize: 13.sp, color: _colorTexto, height: 1.4),
            ),
            if (reporte.fotos.length > 1) ..._buildMasFotos(context, reporte),
            SizedBox(height: 12.h),
          ],
        ),
      ),
    );
  }

  Widget _buildMetricas(ReporteModel reporte, CategoriaReporte cat) {
    final estado = _estadoVisual(reporte.estado);
    final String autor = reporte.usuarioNombre.isNotEmpty ? reporte.usuarioNombre : 'Senderista';
    final String votos = reporte.votosConfirmacion == 1 ? 'voto de confirmación' : 'votos de confirmación';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _MetricItem(icon: cat.icono, text: cat.etiqueta, iconColor: cat.color),
        SizedBox(height: 8.h),
        _MetricItem(
          icon: Icons.calendar_today_outlined,
          text: reporte.fechaTexto,
          iconColor: Colors.redAccent,
        ),
        SizedBox(height: 8.h),
        _MetricItem(
          icon: Icons.person_outline,
          text: 'Reportado por: $autor',
          iconColor: const Color(0xFF8B5CF6),
          desplazable: true,
        ),
        SizedBox(height: 8.h),
        _MetricItem(icon: estado.icono, text: estado.texto, iconColor: estado.color),
        SizedBox(height: 8.h),
        // Solo lectura: el voto se da únicamente al crear una incidencia
        _MetricItem(
          icon: Icons.thumb_up_alt_outlined,
          text: '${reporte.votosConfirmacion} $votos',
          iconColor: Colores.azul,
        ),
      ],
    );
  }

  /// Ícono, texto y color según el estado de validación del reporte.
  static ({IconData icono, String texto, Color color}) _estadoVisual(String estado) {
    switch (estado) {
      case 'aprobado':
        return (icono: Icons.verified, texto: 'Aprobado', color: Colores.verde);
      case 'rechazado':
        return (icono: Icons.cancel, texto: 'Rechazado', color: Colors.red.shade600);
      default:
        return (icono: Icons.hourglass_empty, texto: 'Pendiente de validación', color: Colores.ambar);
    }
  }

  List<Widget> _buildMasFotos(BuildContext context, ReporteModel reporte) {
    return [
      SizedBox(height: 16.h),
      Text(
        'MÁS FOTOS:',
        style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12.sp, color: _colorTexto),
      ),
      SizedBox(height: 8.h),
      SizedBox(
        height: 80.h,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          itemCount: reporte.fotos.length - 1,
          separatorBuilder: (_, _) => SizedBox(width: 8.w),
          // Tira de fotos adicionales
          itemBuilder: (context, index) => Semantics(
            button: true,
            label: 'Ampliar foto ${index + 2}',
            excludeSemantics: true,
            onTap: () => _abrirImagenCompleta(context, reporte.fotos[index + 1].url),
            child: GestureDetector(
              onTap: () => _abrirImagenCompleta(context, reporte.fotos[index + 1].url),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(8.r),
                child: Image.network(
                  reporte.fotos[index + 1].url,
                  width: 80.w,
                  height: 80.h,
                  fit: BoxFit.cover,
                ),
              ),
            ),
          ),
        ),
      ),
    ];
  }
}

class _MetricItem extends StatelessWidget {
  final IconData icon;
  final String text;
  final Color iconColor;
  final bool desplazable; // true: una sola línea que se desplaza si no cabe

  const _MetricItem({
    required this.icon,
    required this.text,
    required this.iconColor,
    this.desplazable = false,
  });

  @override
  Widget build(BuildContext context) {
    final TextStyle estilo = TextStyle(fontWeight: FontWeight.bold, fontSize: 13.sp);
    return Row(children: [
      Icon(icon, size: 18.r, color: iconColor),
      SizedBox(width: 8.w),
      if (desplazable)
        Expanded(child: ancho.MarqueeText(text, style: estilo))
      else
        Flexible(
          child: Text(text, maxLines: 2, overflow: TextOverflow.ellipsis, style: estilo),
        ),
    ]);
  }
}
