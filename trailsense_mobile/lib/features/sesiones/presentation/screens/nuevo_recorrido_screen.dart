import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';

import '../controllers/nuevo_recorrido_controller.dart';
import '../../../../core/constants/colores.dart';

class NuevoRecorridoScreen extends GetView<NuevoRecorridoController> {
  const NuevoRecorridoScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          tooltip: 'Atrás',
          icon: const Icon(Icons.arrow_back, color: Colors.black87),
          onPressed: () {
            if (controller.estado.value == 'inicial' || controller.estado.value == 'finalizada') {
              Get.back();
            } else {
              Get.snackbar('Recorrido en curso', 'Detén el recorrido antes de salir.');
            }
          },
        ),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          child: Padding(
            padding: EdgeInsets.symmetric(horizontal: 24.w),
            child: Column(
              children: [
                ClipOval(
                  child: Image.asset(
                    'assets/images/logo_trailsense.png',
                    width: 50.w,
                    height: 50.h,
                    fit: BoxFit.contain,
                  ),
                ),
                SizedBox(height: 16.h),
                Text('Nuevo Recorrido', style: TextStyle(fontSize: 22.sp, fontWeight: FontWeight.bold, color: const Color(0xFF2D3142))),
                SizedBox(height: 8.h),
                Obx(() {
                  final estado = controller.estado.value;
                  final faltanRequisitos = estado == 'inicial' && !controller.requisitosListos;
                  return _buildEstadoBadge(estado, faltanRequisitos);
                }),
                // Nombre del sendero detectado, si lo hay
                Obx(() {
                  final nombre = controller.sesion.value?.senderoNombre;
                  if (nombre == null) return const SizedBox.shrink();
                  return Padding(
                    padding: EdgeInsets.only(top: 6.h),
                    child: Text('Recorriendo: $nombre', style: TextStyle(fontSize: 13.sp, color: Colores.gris)),
                  );
                }),
                SizedBox(height: 20.h),
                Container(
                  width: 90.w,
                  height: 90.h,
                  decoration: const BoxDecoration(
                    shape: BoxShape.circle,
                    color: Color(0xFFEBF3FE),
                  ),
                  child: ClipOval(
                    child: Padding(
                      padding: EdgeInsets.all(14.w),
                      child: Image.asset(
                        'assets/images/ruta.png',
                        excludeFromSemantics: true,
                        fit: BoxFit.contain,
                      ),
                    ),
                  ),
                ),
                SizedBox(height: 20.h),
                Obx(
                  () => ListView(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    children: [
                      _buildStatRow('Distancia', '${controller.distanciaKm.value.toStringAsFixed(2)} km'),
                      _buildStatRow('Duración', controller.duracionFormateada),
                      _buildStatRow('Velocidad promedio', '${controller.velocidadPromedioKmh.value.toStringAsFixed(1)} km/h'),
                      _buildStatRow('Pasos', '${controller.pasos.value}'),
                    ],
                  ),
                ),
                Obx(() => _buildControles()),
                SizedBox(height: 140.h),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildEstadoBadge(String estado, bool faltanRequisitos) {
    final colores = {'inicial': Colores.grisOscuro, 'grabando': Colores.turquesa, 'pausada': Colores.ambar, 'finalizada': Colores.azul};
    final etiquetas = {'inicial': 'Listo para iniciar', 'grabando': 'Grabando', 'pausada': 'Pausado', 'finalizada': 'Finalizado'};

    return Container(
      padding: EdgeInsets.symmetric(horizontal: 16.w, vertical: 4.h),
      decoration: BoxDecoration(color: colores[estado] ?? Colores.grisOscuro, borderRadius: BorderRadius.circular(4.r)),
      child: Text(faltanRequisitos ? 'Faltan requisitos' : etiquetas[estado] ?? estado, style: TextStyle(fontSize: 13.sp, color: Colors.white, fontWeight: FontWeight.bold)),
    );
  }

  Widget _buildStatRow(String label, String value) {
    return MergeSemantics(
      child: Padding(
        padding: EdgeInsets.symmetric(vertical: 8.h),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(label, style: TextStyle(fontSize: 15.sp, fontWeight: FontWeight.w600, color: const Color(0xFF2D3142))),
            Text(value, style: TextStyle(fontSize: 15.sp, fontWeight: FontWeight.bold, color: const Color(0xFF2D3142))),
          ],
        ),
      ),
    );
  }

  Widget _buildControles() {
    switch (controller.estado.value) {
      case 'inicial':
        return controller.requisitosListos
            ? _BotonObturador(detener: false, onTap: controller.iniciarRecorrido)
            : const _PanelRequisitos();

      case 'grabando':
        return Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            _BotonSecundario(icono: Icons.pause_rounded, onTap: controller.pausarRecorrido),
            SizedBox(width: 28.w),
            _BotonObturador(detener: true, onTap: controller.finalizarRecorrido),
          ],
        );

      case 'pausada':
        return Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            _BotonSecundario(icono: Icons.play_arrow_rounded, onTap: controller.reanudarRecorrido),
            SizedBox(width: 28.w),
            _BotonObturador(detener: true, onTap: controller.finalizarRecorrido),
          ],
        );

      default:
        return SizedBox(
          width: double.infinity,
          height: 50.h,
          child: ElevatedButton(
            onPressed: () => Get.back(),
            style: ElevatedButton.styleFrom(backgroundColor: Colores.azul, elevation: 0, shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10.r))),
            child: Text('Volver', style: TextStyle(fontSize: 16.sp, fontWeight: FontWeight.bold, color: Colors.white)),
          ),
        );
    }
  }
}


/// Botón principal estilo "obturador de cámara": aro blanco con una
/// forma roja interior que cambia entre círculo (iniciar) y cuadrado
/// redondeado (detener), con animación de escala al presionar.
class _BotonObturador extends StatefulWidget {
  final bool detener;
  final VoidCallback onTap;

  const _BotonObturador({required this.detener, required this.onTap});

  @override
  State<_BotonObturador> createState() => _BotonObturadorState();
}

class _BotonObturadorState extends State<_BotonObturador> with SingleTickerProviderStateMixin {
  late final AnimationController _controllerAnim;
  late final Animation<double> _escala;

  @override
  void initState() {
    super.initState();
    _controllerAnim = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 120),
    );
    _escala = Tween<double>(begin: 1.0, end: 0.88).animate(
      CurvedAnimation(parent: _controllerAnim, curve: Curves.easeOut),
    );
  }

  @override
  void dispose() {
    _controllerAnim.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: widget.detener ? 'Finalizar recorrido' : 'Iniciar recorrido',
      excludeSemantics: true,
      onTap: widget.onTap,
      child: GestureDetector(
        onTapDown: (_) => _controllerAnim.forward(),
        onTapUp: (_) {
          _controllerAnim.reverse();
          widget.onTap();
        },
        onTapCancel: () => _controllerAnim.reverse(),
        child: AnimatedBuilder(
          animation: _escala,
          builder: (context, child) => Transform.scale(scale: _escala.value, child: child),
          child: Container(
            width: 76.w,
            height: 76.h,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: Colors.black.withValues(alpha: 0.06),
              border: Border.all(color: Colors.white, width: 4.w),
              boxShadow: [
                BoxShadow(color: Colors.black.withValues(alpha: 0.15), blurRadius: 8, offset: const Offset(0, 2)),
              ],
            ),
            child: Center(
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 220),
                curve: Curves.easeInOut,
                width: widget.detener ? 30.w : 54.w,
                height: widget.detener ? 30.h : 54.h,
                decoration: BoxDecoration(
                  color: const Color(0xFFFF3B30),
                  borderRadius: BorderRadius.circular(widget.detener ? 8.r : 27.r),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Botón secundario circular (pausar / reanudar), con aro claro y
/// transición animada entre íconos.
class _BotonSecundario extends StatelessWidget {
  final IconData icono;
  final VoidCallback onTap;

  const _BotonSecundario({required this.icono, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: icono == Icons.pause_rounded ? 'Pausar recorrido' : 'Reanudar recorrido',
      excludeSemantics: true,
      onTap: onTap,
      child: GestureDetector(
        onTap: onTap,
        child: Container(
          width: 56.w,
          height: 56.h,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: const Color(0xFFEBF3FE),
            border: Border.all(color: const Color(0xFFD0E2FF), width: 2.w),
          ),
          child: Center(
            child: AnimatedSwitcher(
              duration: const Duration(milliseconds: 200),
              transitionBuilder: (child, animation) => ScaleTransition(scale: animation, child: child),
              child: Icon(icono, key: ValueKey(icono), color: const Color(0xFF2D3142), size: 26.sp),
            ),
          ),
        ),
      ),
    );
  }
}


/// Lista de requisitos obligatorios. Ocupa el lugar del botón de inicio mientras falte alguno.
class _PanelRequisitos extends GetView<NuevoRecorridoController> {
  const _PanelRequisitos();

  @override
  Widget build(BuildContext context) {
    return Obx(() => Container(
          width: double.infinity,
          padding: EdgeInsets.all(16.r),
          decoration: BoxDecoration(
            color: const Color(0xFFFFF7ED),
            borderRadius: BorderRadius.circular(14.r),
            border: Border.all(color: const Color(0xFFFDBA74)),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(children: [
                Icon(Icons.warning_amber_rounded, color: Colores.naranja, size: 22.r),
                SizedBox(width: 8.w),
                Expanded(
                  child: Text('Antes de iniciar el recorrido',
                      style: TextStyle(fontSize: 15.sp, fontWeight: FontWeight.bold, color: const Color(0xFF2D3142))),
                ),
              ]),
              SizedBox(height: 4.h),
              Text(
                'Estos requisitos son obligatorios. El botón de inicio aparecerá cuando todo esté listo.',
                style: TextStyle(fontSize: 12.sp, color: Colors.black54),
              ),
              SizedBox(height: 12.h),
              ..._filasRequisitos(),
              _botonComprobar(),
            ],
          ),
        ));
  }

  List<Widget> _filasRequisitos() {
    final bool habilitado = !controller.resolviendo.value;
    final bool ubicacionBloqueada = controller.ubicacionBloqueada.value;
    final bool actividadBloqueada = controller.actividadBloqueada.value;
    return [
      _FilaRequisito(
        ok: controller.gpsActivo.value,
        titulo: 'GPS del teléfono',
        detalle: 'Activa el GPS: es obligatorio para grabar un recorrido.',
        accion: 'Activar GPS',
        onTap: controller.resolverGps,
        habilitado: habilitado,
      ),
      _FilaRequisito(
        ok: controller.permisoUbicacion.value,
        titulo: 'Permiso de ubicación',
        detalle: ubicacionBloqueada
            ? 'Fue negado antes. Actívalo en Ajustes > Permisos > Ubicación.'
            : 'Permite que TrailSense use tu ubicación mientras usas la app.',
        accion: ubicacionBloqueada ? 'Abrir ajustes' : 'Permitir',
        onTap: controller.resolverUbicacion,
        habilitado: habilitado,
      ),
      if (controller.permisoUbicacion.value)
        _FilaRequisito(
          ok: controller.ubicacionPrecisa.value,
          titulo: 'Ubicación precisa',
          detalle: 'Elige "Ubicación precisa": la aproximada desvía el recorrido cientos de metros.',
          accion: 'Activar',
          onTap: controller.resolverPrecision,
          habilitado: habilitado,
        ),
      _FilaRequisito(
        ok: controller.permisoActividad.value,
        titulo: 'Actividad física',
        detalle: actividadBloqueada
            ? 'Fue negado antes. Actívalo en Ajustes > Permisos > Actividad física.'
            : 'Necesario para contar tus pasos durante el recorrido.',
        accion: actividadBloqueada ? 'Abrir ajustes' : 'Permitir',
        onTap: controller.resolverActividad,
        habilitado: habilitado,
      ),
    ];
  }

  Widget _botonComprobar() {
    final bool comprobando = controller.comprobando.value;
    return Align(
      alignment: Alignment.centerRight,
      child: TextButton.icon(
        onPressed: comprobando || controller.resolviendo.value ? null : controller.comprobarManualmente,
        icon: comprobando
            ? SizedBox(width: 16.r, height: 16.r, child: const CircularProgressIndicator(strokeWidth: 2))
            : const Icon(Icons.refresh_rounded),
        label: Text(comprobando ? 'Comprobando…' : 'Volver a comprobar'),
      ),
    );
  }
}

class _FilaRequisito extends StatelessWidget {
  final bool ok;
  final String titulo;
  final String detalle;
  final String accion;
  final Future<void> Function() onTap;
  final bool habilitado;

  const _FilaRequisito({
    required this.ok,
    required this.titulo,
    required this.detalle,
    required this.accion,
    required this.onTap,
    this.habilitado = true,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(bottom: 10.h),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            ok ? Icons.check_circle_rounded : Icons.cancel_rounded,
            color: ok ? Colores.turquesa : const Color(0xFFDC2626),
            size: 22.r,
          ),
          SizedBox(width: 10.w),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(titulo, style: TextStyle(fontSize: 14.sp, fontWeight: FontWeight.w700, color: const Color(0xFF2D3142))),
                if (!ok)
                  Text(detalle, style: TextStyle(fontSize: 12.sp, color: Colors.black54)),
              ],
            ),
          ),
          if (!ok)
            TextButton(
              onPressed: habilitado ? onTap : null,
              style: TextButton.styleFrom(
                foregroundColor: Colores.azul,
              ),
              child: Text(accion, style: TextStyle(fontSize: 13.sp, fontWeight: FontWeight.bold)),
            ),
        ],
      ),
    );
  }
}