import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';
import '../../../../core/constants/colores.dart';

// ============================================================
// VALIDADORES COMPARTIDOS (registro y recuperación de contraseña)
// ============================================================

final RegExp _regexCorreo = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

String? validarCorreo(String? value) {
  if (value == null || value.trim().isEmpty) {
    return 'Ingresa tu correo';
  }
  if (!_regexCorreo.hasMatch(value.trim())) {
    return 'Ingresa un correo válido';
  }
  return null;
}

String? validarContrasena(String? value) {
  if (value == null || value.isEmpty) {
    return 'Ingresa una contraseña';
  }
  if (value.length < 8) {
    return 'Mínimo 8 caracteres';
  }
  return null;
}

/// Devuelve un validador que compara la confirmación con la contraseña original.
String? Function(String?) validarConfirmacion(TextEditingController original) {
  return (String? value) {
    if (value == null || value.isEmpty) {
      return 'Confirma tu contraseña';
    }
    if (value != original.text) {
      return 'Las contraseñas no coinciden';
    }
    return null;
  };
}

// ============================================================
// CAMPO DE TEXTO SUBRAYADO
// ============================================================

class CampoSubrayado extends StatelessWidget {
  final TextEditingController controller;
  final String hintText;
  final bool obscureText;
  final TextInputType keyboardType;
  final TextInputAction? textInputAction;
  final Widget? suffixIcon;
  final String? Function(String?)? validator;

  const CampoSubrayado({
    super.key,
    required this.controller,
    required this.hintText,
    this.obscureText = false,
    this.keyboardType = TextInputType.text,
    this.textInputAction,
    this.suffixIcon,
    this.validator,
  });

  @override
  Widget build(BuildContext context) {
    return TextFormField(
      controller: controller,
      obscureText: obscureText,
      keyboardType: keyboardType,
      textInputAction: textInputAction,
      validator: validator,
      style: TextStyle(fontSize: 15.sp, color: Colors.black87),
      decoration: InputDecoration(
        // Etiqueta visible: no desaparece al escribir
        labelText: hintText,
        labelStyle: TextStyle(color: Colores.gris, fontSize: 15.sp),
        floatingLabelStyle: const TextStyle(color: Colores.azul),
        contentPadding: EdgeInsets.symmetric(vertical: 10.h),
        suffixIcon: suffixIcon,
        enabledBorder: const UnderlineInputBorder(
          borderSide: BorderSide(color: Color(0xFFE0E0E0)),
        ),
        focusedBorder: const UnderlineInputBorder(
          borderSide: BorderSide(color: Colores.azul),
        ),
        errorBorder: const UnderlineInputBorder(
          borderSide: BorderSide(color: Colors.red),
        ),
        focusedErrorBorder: const UnderlineInputBorder(
          borderSide: BorderSide(color: Colors.red),
        ),
      ),
    );
  }
}

// ============================================================
// CAMPO DE CONTRASEÑA CON BOTÓN PARA MOSTRAR/OCULTAR
// ============================================================

class CampoContrasena extends StatelessWidget {
  final TextEditingController controller;
  final String hintText;
  final RxBool mostrar;
  final VoidCallback alternar;
  final TextInputAction textInputAction;
  final String? Function(String?) validator;

  const CampoContrasena({
    super.key,
    required this.controller,
    required this.hintText,
    required this.mostrar,
    required this.alternar,
    required this.textInputAction,
    required this.validator,
  });

  @override
  Widget build(BuildContext context) {
    return Obx(
      () => CampoSubrayado(
        controller: controller,
        hintText: hintText,
        obscureText: !mostrar.value,
        textInputAction: textInputAction,
        suffixIcon: IconButton(
          tooltip: mostrar.value ? 'Ocultar contraseña' : 'Mostrar contraseña',
          icon: Icon(
            mostrar.value ? Icons.visibility_off : Icons.visibility,
            color: Colores.gris,
          ),
          onPressed: alternar,
        ),
        validator: validator,
      ),
    );
  }
}

// ============================================================
// BOTÓN PRINCIPAL AZUL CON INDICADOR DE CARGA
// ============================================================

class BotonPrincipalCarga extends StatelessWidget {
  final String texto;
  final RxBool cargando;
  final VoidCallback onPressed;

  const BotonPrincipalCarga({
    super.key,
    required this.texto,
    required this.cargando,
    required this.onPressed,
  });

  @override
  Widget build(BuildContext context) {
    return Obx(
      () => SizedBox(
        width: double.infinity,
        height: 52.h,
        child: ElevatedButton(
          onPressed: cargando.value ? null : onPressed,
          style: ElevatedButton.styleFrom(
            backgroundColor: Colores.azul,
            disabledBackgroundColor: const Color(0xFF9DBFFF),
            elevation: 0,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(10.r),
            ),
          ),
          child: cargando.value
              ? SizedBox(
                  width: 24.w,
                  height: 24.h,
                  child: const CircularProgressIndicator(
                    strokeWidth: 2,
                    color: Colors.white,
                  ),
                )
              : Text(
                  texto,
                  style: TextStyle(
                    fontSize: 18.sp,
                    fontWeight: FontWeight.w600,
                    color: Colors.white,
                  ),
                ),
        ),
      ),
    );
  }
}
