import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:get/get.dart';

import '../../../../core/widgets/app_bar_volver.dart';
import '../controllers/register_controller.dart';
import '../widgets/campos_auth.dart';
import '../../../../core/constants/colores.dart';

class RegisterFormScreen extends GetView<RegisterController> {
  const RegisterFormScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBarVolver(tamanoIcono: 24.sp),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: EdgeInsets.symmetric(horizontal: 24.w),
          child: Form(
            key: controller.formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(height: 10.h),

                // =========================================================
                // FOTO DE PERFIL
                // =========================================================
                Center(
                  child: Obx(() {
                    final File? foto = controller.fotoPerfil.value;

                    return Semantics(
                      button: true,
                      label: foto == null ? 'Agregar foto de perfil' : 'Cambiar foto de perfil',
                      excludeSemantics: true,
                      onTap: controller.seleccionarFoto,
                      child: GestureDetector(
                        onTap: controller.seleccionarFoto,
                        child: Stack(
                          alignment: Alignment.bottomRight,
                          children: [
                            CircleAvatar(
                              radius: 52.r,
                              backgroundColor: const Color(0xFFE9F6FE),
                              backgroundImage: foto != null
                                  ? FileImage(foto)
                                  : null,
                              child: foto == null
                                  ? Icon(
                                      Icons.person,
                                      size: 55.sp,
                                      color: Colores.azul,
                                    )
                                  : null,
                            ),

                            Container(
                              width: 32.w,
                              height: 32.h,
                              decoration: const BoxDecoration(
                                shape: BoxShape.circle,
                                color: Colores.azul,
                              ),
                              child: Icon(
                                Icons.camera_alt,
                                color: Colors.white,
                                size: 18.sp,
                              ),
                            ),
                          ],
                        ),
                      ),
                    );
                  }),
                ),

                SizedBox(height: 12.h),

                Center(
                  child: Text(
                    'Agregar foto de perfil',
                    style: TextStyle(
                      fontSize: 13.sp,
                      color: Colores.gris,
                    ),
                  ),
                ),

                SizedBox(height: 30.h),

                // =========================================================
                // SALUDO
                // =========================================================
                Center(
                  child: RichText(
                    text: TextSpan(
                      text: 'Hola ',
                      style: TextStyle(
                        fontSize: 26.sp,
                        fontWeight: FontWeight.w400,
                        color: Colores.gris,
                      ),
                      children: [
                        TextSpan(
                          text: 'Senderista!',
                          style: TextStyle(
                            fontSize: 26.sp,
                            fontWeight: FontWeight.bold,
                            color: const Color(0xFF1D2A44),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),

                SizedBox(height: 40.h),

                // =========================================================
                // NOMBRE Y APELLIDO
                // =========================================================
                CampoSubrayado(
                  controller: controller.nombreCtrl,
                  hintText: 'Nombre',
                  keyboardType: TextInputType.name,
                  textInputAction: TextInputAction.next,
                  validator: _validarTextoMinimo('nombre'),
                ),

                SizedBox(height: 24.h),

                CampoSubrayado(
                  controller: controller.apellidoCtrl,
                  hintText: 'Apellido',
                  keyboardType: TextInputType.name,
                  textInputAction: TextInputAction.next,
                  validator: _validarTextoMinimo('apellido'),
                ),

                SizedBox(height: 24.h),

                // =========================================================
                // EMAIL
                // =========================================================
                CampoSubrayado(
                  controller: controller.emailCtrl,
                  hintText: 'Correo electrónico',
                  keyboardType: TextInputType.emailAddress,
                  textInputAction: TextInputAction.next,
                  validator: validarCorreo,
                ),

                SizedBox(height: 24.h),

                // =========================================================
                // PASSWORD Y CONFIRMACIÓN
                // =========================================================
                CampoContrasena(
                  controller: controller.passwordCtrl,
                  hintText: 'Contraseña',
                  mostrar: controller.mostrarPassword,
                  alternar: controller.togglePassword,
                  textInputAction: TextInputAction.next,
                  validator: validarContrasena,
                ),

                SizedBox(height: 24.h),

                CampoContrasena(
                  controller: controller.confirmPasswordCtrl,
                  hintText: 'Confirmar Contraseña',
                  mostrar: controller.mostrarConfirmPassword,
                  alternar: controller.toggleConfirmPassword,
                  textInputAction: TextInputAction.done,
                  validator: validarConfirmacion(controller.passwordCtrl),
                ),

                SizedBox(height: 48.h),

                // =========================================================
                // BOTÓN REGISTRARSE
                // =========================================================
                BotonPrincipalCarga(
                  texto: 'Registrarse',
                  cargando: controller.isLoading,
                  onPressed: controller.registrar,
                ),

                SizedBox(height: 32.h),

                // =========================================================
                // LOGIN
                // =========================================================
                Center(
                  child: Wrap(
                    alignment: WrapAlignment.center,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      Text(
                        '¿Ya tienes cuenta? ',
                        style: TextStyle(
                          fontSize: 14.sp,
                          color: Colors.black87,
                        ),
                      ),
                      TextButton(
                        onPressed: () {
                          Get.offAllNamed('/login');
                        },
                        style: TextButton.styleFrom(
                          padding: EdgeInsets.zero,
                          minimumSize: const Size(48, 48),
                        ),
                        child: Text(
                          'Iniciar Sesión',
                          style: TextStyle(
                            fontSize: 14.sp,
                            fontWeight: FontWeight.bold,
                            color: const Color(0xFFCC0000),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),

                SizedBox(height: 24.h),
              ],
            ),
          ),
        ),
      ),
    );
  }

  /// Validador para nombre y apellido: obligatorio y de al menos 2 caracteres.
  String? Function(String?) _validarTextoMinimo(String campo) {
    return (String? value) {
      if (value == null || value.trim().isEmpty) {
        return 'Ingresa tu $campo';
      }
      if (value.trim().length < 2) {
        return 'El $campo es demasiado corto';
      }
      return null;
    };
  }
}
