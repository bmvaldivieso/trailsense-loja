import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';

import '../../../../core/widgets/app_bar_volver.dart';
import '../controllers/forgot_password_controller.dart';
import '../widgets/campos_auth.dart';
import '../../../../core/constants/colores.dart';

class ForgotPasswordScreen extends GetView<ForgotPasswordController> {
  const ForgotPasswordScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBarVolver(tamanoIcono: 24.sp),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: EdgeInsets.symmetric(horizontal: 24.w),
          child: Obx(
            () => controller.codigoSolicitado.value
                ? _buildFormRestablecer()
                : _buildFormEmail(),
          ),
        ),
      ),
    );
  }

  // ============================================================
  // FASE 1: PEDIR CORREO
  // ============================================================

  Widget _buildFormEmail() {
    return Form(
      key: controller.formKeyEmail,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ..._encabezado(
            '¿Olvidaste tu\ncontraseña?',
            'Ingresa el correo con el que te registraste y te enviaremos un código de recuperación.',
          ),

          SizedBox(height: 40.h),

          CampoSubrayado(
            controller: controller.emailCtrl,
            hintText: 'Correo electrónico',
            keyboardType: TextInputType.emailAddress,
            textInputAction: TextInputAction.done,
            validator: validarCorreo,
          ),

          SizedBox(height: 48.h),

          BotonPrincipalCarga(
            texto: 'Enviar código',
            cargando: controller.isLoading,
            onPressed: controller.solicitarCodigo,
          ),

          SizedBox(height: 24.h),
        ],
      ),
    );
  }

  // ============================================================
  // FASE 2: CÓDIGO + NUEVA CONTRASEÑA
  // ============================================================

  Widget _buildFormRestablecer() {
    return Form(
      key: controller.formKeyReset,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ..._encabezado(
            'Restablece tu\ncontraseña',
            'Ingresa el código de 4 dígitos enviado a ${controller.emailCtrl.text.trim()} y tu nueva contraseña.',
          ),

          SizedBox(height: 32.h),

          CampoSubrayado(
            controller: controller.codigoCtrl,
            hintText: 'Código de 4 dígitos',
            keyboardType: TextInputType.number,
            textInputAction: TextInputAction.next,
            validator: (value) {
              if (value == null || value.trim().length != 4) {
                return 'Ingresa el código completo de 4 dígitos';
              }
              return null;
            },
          ),

          SizedBox(height: 24.h),

          CampoContrasena(
            controller: controller.passwordCtrl,
            hintText: 'Nueva contraseña',
            mostrar: controller.mostrarPassword,
            alternar: controller.togglePassword,
            textInputAction: TextInputAction.next,
            validator: validarContrasena,
          ),

          SizedBox(height: 24.h),

          CampoContrasena(
            controller: controller.confirmPasswordCtrl,
            hintText: 'Confirmar nueva contraseña',
            mostrar: controller.mostrarConfirmPassword,
            alternar: controller.toggleConfirmPassword,
            textInputAction: TextInputAction.done,
            validator: validarConfirmacion(controller.passwordCtrl),
          ),

          SizedBox(height: 16.h),

          Obx(
            () {
              final puedeReenviar = controller.segundosParaReenviar.value <= 0;
              return Center(
                child: TextButton(
                  onPressed: puedeReenviar ? controller.reenviarCodigo : null,
                  child: Text(
                    puedeReenviar
                        ? 'Reenviar código'
                        : 'Reenviar en ${controller.segundosParaReenviar.value}s',
                    style: TextStyle(
                      fontSize: 14.sp,
                      fontWeight: FontWeight.w600,
                      color: puedeReenviar
                          ? Colores.azul
                          : Colores.gris,
                    ),
                  ),
                ),
              );
            },
          ),

          SizedBox(height: 32.h),

          BotonPrincipalCarga(
            texto: 'Restablecer contraseña',
            cargando: controller.isLoading,
            onPressed: controller.restablecerContrasena,
          ),

          SizedBox(height: 24.h),
        ],
      ),
    );
  }

  // Título grande y texto explicativo de cada fase
  List<Widget> _encabezado(String titulo, String descripcion) {
    return [
      SizedBox(height: 30.h),
      Text(
        titulo,
        style: TextStyle(
          fontSize: 26.sp,
          fontWeight: FontWeight.w500,
          color: const Color(0xFF2B2B2B),
          height: 1.2,
        ),
      ),
      SizedBox(height: 12.h),
      Text(
        descripcion,
        style: TextStyle(fontSize: 14.sp, color: Colores.gris),
      ),
    ];
  }
}
