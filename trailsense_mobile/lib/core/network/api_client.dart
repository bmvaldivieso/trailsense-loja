import 'dart:io';
import 'package:dio/dio.dart';
import 'package:dio/io.dart';
import 'package:flutter/services.dart' show rootBundle, ByteData;
import 'package:get/get.dart' hide Response, FormData, MultipartFile;
import '../storage/token_storage.dart';
import '../../features/auth/presentation/controllers/login_controller.dart';

class ApiClient {
  /// URL del backend. Por defecto, el servidor local con HTTPS.
  /// Para la nube: --dart-define=API_BASE_URL=https://trailsense-loja.com/api
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'https://192.168.100.42:8000/api',
  );

  final Dio dio = Dio(
    BaseOptions(
      baseUrl: baseUrl,
      headers: {
        'Accept': 'application/json',
      },
    ),
  );

  // Renovación en curso, compartida por todas las instancias: si varias
  // peticiones reciben 401 a la vez, el token se pide una sola vez.
  static Future<bool>? _renovacion;

  ApiClient() {
    _configurarCertificadoLocal();
    _configurarInterceptorToken();
  }

  // Agrega el token JWT automáticamente a cada petición
    void _configurarInterceptorToken() {
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          // Rutas públicas que nunca deben llevar Authorization
          const rutasPublicas = [
            '/auth/login/',
            '/auth/register/',
            '/auth/verify-code/',
            '/auth/resend-code/',
            '/auth/password-reset/request/',
            '/auth/password-reset/confirm/',
            '/auth/refresh/',
          ];

          final esRutaPublica = rutasPublicas.any((ruta) => options.path.contains(ruta));

          if (!esRutaPublica) {
            final token = TokenStorage().accessToken;
            if (token != null && token.isNotEmpty) {
              options.headers['Authorization'] = 'Bearer $token';
            }
          }

          return handler.next(options);
        },
        onError: _alFallar,
      ),
    );
  }

  // Ante un 401 renueva el token de acceso y repite la petición una vez
  Future<void> _alFallar(DioException error, ErrorInterceptorHandler handler) async {
    final peticion = error.requestOptions;
    final enviado = peticion.headers['Authorization'];

    // Solo aplica a peticiones que llevaban token (las públicas no lo llevan)
    if (error.response?.statusCode != 401 ||
        enviado == null ||
        peticion.extra['reintentada'] == true) {
      return handler.next(error);
    }

    final actual = TokenStorage().accessToken;
    if (actual == null) return handler.next(error); // Sesión ya cerrada

    // Si otra petición ya renovó el token, basta con repetir
    if (enviado == 'Bearer $actual') {
      _renovacion ??= _renovarToken().whenComplete(() => _renovacion = null);
      if (!await _renovacion!) return handler.next(error);
    }

    try {
      peticion.extra['reintentada'] = true;
      // Un formulario con archivos solo se puede enviar una vez: se copia
      final datos = peticion.data;
      if (datos is FormData) peticion.data = datos.clone();
      handler.resolve(await dio.fetch(peticion));
    } on DioException catch (e) {
      handler.next(e);
    } catch (_) {
      handler.next(error);
    }
  }

  Future<bool> _renovarToken() async {
    final refresh = TokenStorage().refreshToken;
    if (refresh == null || refresh.isEmpty) {
      _cerrarSesion();
      return false;
    }

    try {
      final respuesta = await dio.post('/auth/refresh/', data: {'refresh': refresh});
      // El usuario pudo cerrar sesión mientras se esperaba la respuesta
      if (TokenStorage().refreshToken != refresh) return false;
      TokenStorage().saveAccessToken(respuesta.data['access'] as String);
      return true;
    } on DioException catch (e) {
      // Solo se cierra la sesión si el servidor rechaza el token.
      // Sin conexión o con un error del servidor, la sesión se conserva.
      if (e.response?.statusCode == 401) _cerrarSesion();
      return false;
    }
  }

  void _cerrarSesion() {
    TokenStorage().clear();

    if (Get.isRegistered<LoginController>()) {
      Get.find<LoginController>().limpiarCampos();
    }

    Get.offAllNamed('/login');
    Get.snackbar('Sesión expirada', 'Vuelve a iniciar sesión.');
  }

  Future<void> _configurarCertificadoLocal() async {
    try {
      final ByteData data = await rootBundle.load('assets/certs/rootCA.pem');
      final SecurityContext context = SecurityContext(withTrustedRoots: true);
      context.setTrustedCertificatesBytes(data.buffer.asUint8List());

      (dio.httpClientAdapter as IOHttpClientAdapter).createHttpClient = () {
        final client = HttpClient(context: context);
        return client;
      };
    } catch (e) {
      // ignore: avoid_print
      print('[WARN] No se pudo cargar el certificado local de desarrollo: $e');
    }
  }

  Future<Response> get(String endpoint) async {
    return await dio.get(endpoint);
  }

  Future<Response> patchMultipart(
    String endpoint, {
    required Map<String, String> fields,
    File? file,
    String? fileFieldName,
  }) async {
    final formData = FormData.fromMap({
      ...fields,
      if (file != null && fileFieldName != null)
        fileFieldName: await MultipartFile.fromFile(
          file.path,
          filename: file.path.split(Platform.pathSeparator).last,
        ),
    });

    return await dio.patch(
      endpoint,
      data: formData,
      options: Options(
        contentType: 'multipart/form-data',
      ),
    );
  }
}