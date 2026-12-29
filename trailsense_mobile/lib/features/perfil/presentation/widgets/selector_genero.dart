import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import '../../../../core/constants/colores.dart';

/// Etiqueta "Genero" y las dos opciones (hombre/mujer) del perfil.
/// Sin [alSeleccionar] solo muestra la opción elegida (pantalla de perfil);
/// con [alSeleccionar] las opciones se pueden tocar (pantalla de edición).
class SelectorGenero extends StatelessWidget {
  static const Color _azul = Colores.azul;

  final String? seleccionado;
  final ValueChanged<String>? alSeleccionar;

  const SelectorGenero({super.key, required this.seleccionado, this.alSeleccionar});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Genero',
          style: TextStyle(
            fontSize: 16.sp,
            fontWeight: FontWeight.bold,
            color: Colors.black87,
          ),
        ),
        SizedBox(height: 8.h),
        Row(
          children: [
            _opcion('M', Icons.man),
            SizedBox(width: 16.w),
            _opcion('F', Icons.woman),
          ],
        ),
      ],
    );
  }

  Widget _opcion(String valor, IconData icono) {
    final activo = seleccionado == valor;
    final caja = Container(
      padding: EdgeInsets.all(alSeleccionar == null ? 8.r : 10.r),
      decoration: BoxDecoration(
        color: activo ? _azul : Colors.transparent,
        borderRadius: BorderRadius.circular(10.r),
        border: Border.all(
          color: activo ? _azul : Colores.gris,
          width: 1.5,
        ),
      ),
      child: Icon(
        icono,
        color: activo ? Colors.white : Colores.gris,
        size: 28.r,
      ),
    );
    final nombre = valor == 'M' ? 'Género masculino' : 'Género femenino';
    if (alSeleccionar == null) {
      return Semantics(label: nombre, selected: activo, child: caja);
    }
    return Semantics(
      button: true,
      selected: activo,
      label: nombre,
      excludeSemantics: true,
      onTap: () => alSeleccionar!(valor),
      child: GestureDetector(onTap: () => alSeleccionar!(valor), child: caja),
    );
  }
}
