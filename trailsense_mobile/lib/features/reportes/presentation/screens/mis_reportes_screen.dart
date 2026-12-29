import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';

import '../controllers/mis_reportes_controller.dart';
import '../../data/models/reporte_model.dart';
import '../../../../core/constants/categorias_reporte.dart';

import '../../../../core/widgets/marquee_text.dart';
import '../../../../core/constants/colores.dart';

class MisReportesScreen extends GetView<MisReportesController> {
  const MisReportesScreen({super.key});

  static const Color _azul = Colores.azul;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F5F5),
      appBar: AppBar(
        elevation: 0,
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.transparent,
        leading: Builder(
          builder: (context) => IconButton(
            tooltip: 'Atrás',
            icon: const Icon(Icons.arrow_back, color: Colors.black),
            onPressed: () => _volver(context),
          ),
        ),
        title: MarqueeText(
          text: 'Los Reportes que has Generado',
          style: TextStyle(color: Colors.black, fontSize: 19.sp, fontWeight: FontWeight.bold),
          height: 24.h,
          umbral: 10,
        ),
        actions: [
          IconButton(
            tooltip: 'Buscar reportes',
            icon: const Icon(Icons.search, color: _azul),
            onPressed: controller.toggleBusqueda,
          ),
          IconButton(
            tooltip: 'Crear reporte',
            icon: const Icon(
              Icons.add_circle_outline,
              color: _azul,
            ),
            onPressed: () => Get.toNamed('/crear-reporte'),
          ),
          SizedBox(width: 8.w),
        ],
      ),
      body: Column(
        children: [
          SizedBox(height: 15.h),
          Obx(() => _buildBuscador()),
          Expanded(
            child: Obx(() => _buildLista()),
          ),
        ],
      ),
    );
  }

  void _volver(BuildContext context) {
    if (Navigator.of(context).canPop()) {
      Get.back();
    } else {
      Get.offAllNamed('/main', arguments: 3);
    }
  }

  Widget _buildBuscador() {
    final bool visible = controller.mostrarBusqueda.value;
    return AnimatedContainer(
      duration: const Duration(milliseconds: 200),
      height: visible ? 60.h : 0,
      padding: EdgeInsets.symmetric(horizontal: 20.w),
      child: visible
          ? TextField(
              onChanged: controller.actualizarBusqueda,
              autofocus: true,
              decoration: InputDecoration(
                hintText: 'Buscar por sendero...',
                prefixIcon: const Icon(
                  Icons.search,
                  color: _azul,
                ),
                filled: true,
                fillColor: Colors.white,
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(30.r),
                  borderSide: BorderSide.none,
                ),
              ),
            )
          : null,
    );
  }

  Widget _buildLista() {
    if (controller.isLoading.value) {
      return const Center(child: CircularProgressIndicator());
    }
    final lista = controller.reportesFiltrados;
    if (lista.isEmpty) {
      return const Center(
        child: Text(
          'Aún no has creado ningún reporte.',
          style: TextStyle(color: Colores.grisSobreFondo),
        ),
      );
    }
    return ListView.separated(
      padding: EdgeInsets.all(20.w),
      itemCount: lista.length,
      separatorBuilder: (_, _) => SizedBox(height: 15.h),
      itemBuilder: (context, index) => _buildTarjeta(lista[index]),
    );
  }

  Widget _buildTarjeta(ReporteModel reporte) {
    final CategoriaReporte cat = categoriaPorValor(reporte.categoria);
    return Container(
      padding: EdgeInsets.all(15.w),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(15.r),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.05),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Row(
        children: [
          _buildMiniatura(reporte, cat),
          SizedBox(width: 15.w),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(cat.etiqueta, style: TextStyle(fontSize: 15.sp, fontWeight: FontWeight.bold)),
                Text(reporte.senderoNombre, style: TextStyle(fontSize: 13.sp, color: Colores.grisSobreFondo)),
                SizedBox(height: 2.h),
                MarqueeText(
                  text: reporte.descripcion,
                  style: TextStyle(fontSize: 11.sp, color: Colores.grisSobreFondo),
                  height: 14.h,
                  umbral: 30,
                ),
                if (reporte.estado != 'pendiente') _buildEstado(reporte.estado),
              ],
            ),
          ),
          ElevatedButton(
            onPressed: () => Get.toNamed(
              '/detalle-reporte',
              arguments: reporte.id,
            ),
            style: ElevatedButton.styleFrom(
              backgroundColor: _azul,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(10.r),
              ),
            ),
            child: Text(
              'Detalle',
              semanticsLabel: 'Ver detalle del reporte ${reporte.id}, ${reporte.senderoNombre}',
              style: const TextStyle(color: Colors.white),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMiniatura(ReporteModel reporte, CategoriaReporte cat) {
    final String? portada = reporte.fotoPortadaUrl;
    return ClipRRect(
      borderRadius: BorderRadius.circular(10.r),
      child: portada != null
          ? Image.network(
              portada,
              width: 70.w,
              height: 70.w,
              fit: BoxFit.cover,
            )
          : Container(
              width: 70.w,
              height: 70.w,
              color: cat.color.withValues(alpha: 0.15),
              child: Icon(cat.icono, color: cat.color),
            ),
    );
  }

  Widget _buildEstado(String estado) {
    final bool aprobado = estado == 'aprobado';
    return Padding(
      padding: EdgeInsets.only(top: 4.h),
      child: Text(
        aprobado ? '✓ Aprobado' : '✗ Rechazado',
        style: TextStyle(
          fontSize: 11.sp,
          fontWeight: FontWeight.bold,
          color: aprobado ? Colores.verde : Colors.red[700],
        ),
      ),
    );
  }
}
