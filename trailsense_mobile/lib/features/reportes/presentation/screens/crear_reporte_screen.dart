import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';

import '../controllers/crear_reporte_controller.dart';
import '../../../../core/constants/categorias_reporte.dart';
import '../../../../core/constants/colores.dart';

class CrearReporteScreen extends GetView<CrearReporteController> {
  const CrearReporteScreen({super.key});

  static const Color _colorPrincipal = Colores.azul;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF6F6FA),
      appBar: AppBar(
        elevation: 0,
        scrolledUnderElevation: 0,
        backgroundColor: const Color(0xFFF6F6FA),
        leading: IconButton(tooltip: 'Atrás', icon: const Icon(Icons.arrow_back, color: Color(0xFF0D1724)), onPressed: () => Get.back()),
        title: Text('Crear Reporte', style: TextStyle(color: const Color(0xFF0D1724), fontSize: 20.sp, fontWeight: FontWeight.bold)),
      ),
      body: SingleChildScrollView(
        padding: EdgeInsets.all(20.w),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Sendero: fijo o seleccionable
            Obx(() => _buildSendero()),

            SizedBox(height: 20.h),
            Text('Agregar fotos (1 a 5):', style: TextStyle(fontSize: 16.sp, fontWeight: FontWeight.bold)),
            SizedBox(height: 10.h),
            Obx(() => _buildFotos(context)),

            SizedBox(height: 20.h),
            Text('Detalle del incidente:', style: TextStyle(fontSize: 16.sp, fontWeight: FontWeight.bold)),
            SizedBox(height: 10.h),
            _buildDescripcion(),

            SizedBox(height: 20.h),
            Text('Selecciona el tipo de incidente:', style: TextStyle(fontSize: 16.sp, fontWeight: FontWeight.bold)),
            SizedBox(height: 10.h),
            _buildCategorias(),

            SizedBox(height: 30.h),
            Obx(() => _buildBotonCrear()),
            SizedBox(height: 20.h),
          ],
        ),
      ),
    );
  }

  Widget _buildSendero() {
    if (controller.senderoIdFijo.value != null) {
      return Container(
        padding: EdgeInsets.all(15.w),
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(15.r)),
        child: Row(
          children: [
            const Icon(Icons.location_on, color: Colores.naranja),
            SizedBox(width: 10.w),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Ubicación', style: TextStyle(fontSize: 12.sp, color: Colores.naranja, fontWeight: FontWeight.bold)),
                  Text(controller.senderoNombreFijo.value, style: TextStyle(fontSize: 16.sp, fontWeight: FontWeight.bold)),
                ],
              ),
            ),
          ],
        ),
      );
    }

    return Container(
      padding: EdgeInsets.all(15.w),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(15.r)),
      child: DropdownButtonFormField<int>(
        // Ocupa todo el ancho disponible: los nombres largos se recortan en lugar de desbordar
        isExpanded: true,
        decoration: const InputDecoration(border: InputBorder.none, labelText: 'Selecciona el sendero'),
        initialValue: controller.senderoSeleccionado.value,
        // Opciones de la lista desplegable: hasta 2 líneas por nombre
        items: controller.senderosDisponibles
            .map((s) => DropdownMenuItem(
                  value: s.id,
                  child: Text(s.nombre, maxLines: 2, overflow: TextOverflow.ellipsis),
                ))
            .toList(),
        // Sendero elegido, mostrado en el campo cerrado: una sola línea
        selectedItemBuilder: (context) => controller.senderosDisponibles
            .map((s) => Text(s.nombre, maxLines: 1, overflow: TextOverflow.ellipsis))
            .toList(),
        onChanged: (valor) => controller.senderoSeleccionado.value = valor,
      ),
    );
  }

  Widget _buildFotos(BuildContext context) {
    return Wrap(
      spacing: 10.w,
      runSpacing: 10.h,
      children: [
        ...controller.fotos.asMap().entries.map((entry) => _buildMiniatura(entry.key, entry.value)),
        if (controller.fotos.length < CrearReporteController.maxFotos)
          Semantics(
            button: true,
            label: 'Agregar foto',
            excludeSemantics: true,
            onTap: () => _mostrarOpcionesFoto(context),
            child: GestureDetector(
              onTap: () => _mostrarOpcionesFoto(context),
              child: Container(
                width: 90.w, height: 90.w,
                decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(10.r), border: Border.all(color: Colors.grey.shade300)),
                child: Icon(Icons.add_a_photo_outlined, color: const Color(0xFF00796B), size: 28.sp),
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildMiniatura(int indice, File foto) {
    return Stack(
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(10.r),
          child: Image.file(foto, width: 90.w, height: 90.w, fit: BoxFit.cover),
        ),
        Positioned(
          top: 0, right: 0,
          child: Semantics(
            button: true,
            label: 'Quitar foto ${indice + 1}',
            excludeSemantics: true,
            onTap: () => controller.quitarFoto(indice),
            child: GestureDetector(
              behavior: HitTestBehavior.opaque,
              onTap: () => controller.quitarFoto(indice),
              // Zona táctil de 48 dp; el círculo queda en el mismo lugar
              child: Container(
                width: 48,
                height: 48,
                alignment: Alignment.topRight,
                padding: const EdgeInsets.all(2),
                child: const CircleAvatar(radius: 10, backgroundColor: Colors.black54, child: Icon(Icons.close, size: 12, color: Colors.white)),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildDescripcion() {
    return Container(
      padding: EdgeInsets.all(15.w),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(15.r)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          TextField(
            controller: controller.descripcionCtrl,
            maxLength: CrearReporteController.maxCaracteres,
            maxLines: 4,
            decoration: const InputDecoration(border: InputBorder.none, hintText: 'Qué está ocurriendo, explica...', counterText: ''),
          ),
          Align(
            alignment: Alignment.bottomRight,
            child: Obx(() => Text('*Quedan ${controller.caracteresRestantes.value} caracteres', style: TextStyle(fontSize: 10.sp, color: Colores.grisSobreFondo))),
          ),
        ],
      ),
    );
  }

  Widget _buildCategorias() {
    return Container(
      padding: EdgeInsets.symmetric(horizontal: 15.w, vertical: 6.h),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(15.r)),
      child: Column(
        children: categoriasReporte.map((cat) => Obx(() => _buildOpcionCategoria(cat))).toList(),
      ),
    );
  }

  Widget _buildOpcionCategoria(CategoriaReporte cat) {
    final bool seleccionada = controller.categoriaSeleccionada.value == cat.valor;
    // Fila de al menos 48 dp; el lector la anuncia como opción marcada o no marcada
    return Semantics(
      checked: seleccionada,
      inMutuallyExclusiveGroup: true,
      label: cat.etiqueta,
      excludeSemantics: true,
      onTap: () => controller.seleccionarCategoria(cat.valor),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: () => controller.seleccionarCategoria(cat.valor),
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 48),
            child: Row(
              children: [
                Icon(cat.icono, color: cat.color, size: 20.r),
                SizedBox(width: 10.w),
                Expanded(child: Text(cat.etiqueta, style: TextStyle(fontSize: 14.sp))),
                Container(
                  width: 20.w, height: 20.w,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    border: Border.all(color: seleccionada ? _colorPrincipal : Colores.grisSobreFondo, width: 2),
                  ),
                  child: seleccionada
                      ? Center(child: Container(width: 10.w, height: 10.w, decoration: const BoxDecoration(shape: BoxShape.circle, color: _colorPrincipal)))
                      : null,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildBotonCrear() {
    final bool cargando = controller.isLoading.value;
    return SizedBox(
      width: double.infinity, height: 50.h,
      child: ElevatedButton(
        onPressed: cargando ? null : controller.enviarReporte,
        style: ElevatedButton.styleFrom(backgroundColor: _colorPrincipal, shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10.r))),
        child: cargando
            ? Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const SizedBox(height: 4, width: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2)),
                  SizedBox(height: 6.h),
                  Obx(() => Text(
                        controller.estadoUbicacion.value.isEmpty ? 'Enviando...' : controller.estadoUbicacion.value,
                        style: TextStyle(color: Colors.white, fontSize: 11.sp),
                      )),
                ],
              )
            : Text('Crear', style: TextStyle(fontSize: 18.sp, fontWeight: FontWeight.bold, color: Colors.white)),
      ),
    );
  }

  void _mostrarOpcionesFoto(BuildContext context) {
    Get.bottomSheet(
      Container(
        padding: EdgeInsets.all(20.r),
        decoration: const BoxDecoration(color: Colors.white, borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(leading: const Icon(Icons.camera_alt), title: const Text('Tomar foto'), onTap: () { Get.back(); controller.agregarFotoDesdeCamara(); }),
            ListTile(leading: const Icon(Icons.photo_library), title: const Text('Elegir de galería'), onTap: () { Get.back(); controller.agregarFotoDesdeGaleria(); }),
          ],
        ),
      ),
    );
  }
}
