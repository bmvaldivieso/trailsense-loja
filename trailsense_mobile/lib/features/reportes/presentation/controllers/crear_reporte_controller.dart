import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:get/get.dart';
import 'package:image_picker/image_picker.dart';
import 'package:geolocator/geolocator.dart';

import '../../data/repositories/reportes_repository.dart';
import '../../../senderos/data/models/sendero_model.dart';
import '../../../senderos/data/repositories/senderos_repository.dart';

import 'package:dio/dio.dart';

import '../../../reportes/presentation/controllers/mis_reportes_controller.dart';
import '../../../reportes/presentation/controllers/reportes_controller.dart';

import '../../data/models/reporte_model.dart';
import '../widgets/reporte_similar_dialogs.dart';


class CrearReporteController extends GetxController {
  final ReportesRepository _repository = ReportesRepository();
  final SenderosRepository _senderosRepository = SenderosRepository();

  // Si viene de "Crear Incidencia" en detalle de sendero, ya está fijo.
  final Rx<int?> senderoIdFijo = Rx<int?>(null);
  final RxString senderoNombreFijo = ''.obs;

  // Si NO viene fijo, se muestra un selector con esta lista.
  final RxList<SenderoModel> senderosDisponibles = <SenderoModel>[].obs;
  final Rx<int?> senderoSeleccionado = Rx<int?>(null);

  final RxString categoriaSeleccionada = 'deterioro'.obs;
  final descripcionCtrl = TextEditingController();
  final RxInt caracteresRestantes = 500.obs;

  final RxList<File> fotos = <File>[].obs;
  final RxBool isLoading = false.obs;

  static const int maxCaracteres = 500;
  static const int maxFotos = 5;

  // Configuración de precisión
  static const double _precisionDeseadaM = 9;          // Umbral aceptable en metros
  static const Duration _tiempoMaximoGps = Duration(seconds: 15); // Tope de espera

  final RxString estadoUbicacion = ''.obs; // Para mostrar feedback en la UI

  @override
  void onInit() {
    super.onInit();

    final args = Get.arguments;
    if (args is Map && args['senderoId'] != null) {
      senderoIdFijo.value = args['senderoId'] as int;
      senderoNombreFijo.value = args['senderoNombre'] as String? ?? '';
    } else {
      _cargarSenderosDisponibles();
    }

    descripcionCtrl.addListener(() {
      caracteresRestantes.value = maxCaracteres - descripcionCtrl.text.length;
    });
  }

  // Obtiene la mejor ubicación posible dentro de un tiempo límite
  Future<Position> _obtenerUbicacionPrecisa() async {
    await _verificarUbicacionDisponible();
    return _esperarMejorLectura();
  }

  /// Lanza una excepción si falta el permiso de ubicación o si el GPS está apagado.
  Future<void> _verificarUbicacionDisponible() async {
    final permiso = await Geolocator.checkPermission();
    if (permiso == LocationPermission.denied) {
      final solicitado = await Geolocator.requestPermission();
      if (solicitado == LocationPermission.denied || solicitado == LocationPermission.deniedForever) {
        throw Exception('Permiso de ubicación denegado');
      }
    }
    if (permiso == LocationPermission.deniedForever) {
      throw Exception('Permiso de ubicación denegado permanentemente');
    }

    final servicioActivo = await Geolocator.isLocationServiceEnabled();
    if (!servicioActivo) {
      throw Exception('El GPS del dispositivo está desactivado');
    }
  }

  /// Escucha el GPS hasta alcanzar la precisión deseada o agotar el tiempo, y devuelve la mejor lectura.
  Future<Position> _esperarMejorLectura() {
    Position? mejorLectura;
    final completer = Completer<Position>();
    late StreamSubscription<Position> subscripcion;

    final timer = Timer(_tiempoMaximoGps, () {
      subscripcion.cancel();
      _completarConMejor(completer, mejorLectura);
    });

    subscripcion = Geolocator.getPositionStream(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.best, distanceFilter: 0),
    ).listen((posicion) {
      if (mejorLectura == null || posicion.accuracy < mejorLectura!.accuracy) {
        mejorLectura = posicion;
        estadoUbicacion.value = 'Precisión actual: ${posicion.accuracy.toStringAsFixed(0)} m';
      }

      if (posicion.accuracy <= _precisionDeseadaM) {
        timer.cancel();
        subscripcion.cancel();
        _completar(completer, posicion);
      }
    }, onError: (e) {
      timer.cancel();
      if (!completer.isCompleted) completer.completeError(e);
    });

    return completer.future;
  }

  static void _completar(Completer<Position> completer, Position posicion) {
    if (!completer.isCompleted) completer.complete(posicion);
  }

  /// Al agotarse el tiempo: entrega la mejor lectura obtenida o un error si no hubo ninguna.
  static void _completarConMejor(Completer<Position> completer, Position? mejor) {
    if (completer.isCompleted) return;
    if (mejor != null) {
      completer.complete(mejor);
    } else {
      completer.completeError(Exception('No se pudo obtener la ubicación'));
    }
  }

  Future<void> _cargarSenderosDisponibles() async {
    try {
      senderosDisponibles.value = await _senderosRepository.listarSenderos();
    } catch (e) {
      Get.snackbar('Error', 'No se pudieron cargar los senderos');
    }
  }

  void seleccionarCategoria(String valor) => categoriaSeleccionada.value = valor;

  Future<void> agregarFotoDesdeCamara() async {
    if (fotos.length >= maxFotos) {
      Get.snackbar('Límite alcanzado', 'Puedes adjuntar máximo $maxFotos fotos.');
      return;
    }
    final picker = ImagePicker();
    final foto = await picker.pickImage(source: ImageSource.camera, imageQuality: 80);
    if (foto != null) fotos.add(File(foto.path));
  }

  Future<void> agregarFotoDesdeGaleria() async {
    if (fotos.length >= maxFotos) {
      Get.snackbar('Límite alcanzado', 'Puedes adjuntar máximo $maxFotos fotos.');
      return;
    }
    final picker = ImagePicker();
    final foto = await picker.pickImage(source: ImageSource.gallery, imageQuality: 80);
    if (foto != null) fotos.add(File(foto.path));
  }

  void quitarFoto(int index) => fotos.removeAt(index);

  /// Devuelve el mensaje del primer dato que falta, o null si el formulario está completo.
  String? _mensajeValidacion(int? senderoId) {
    if (senderoId == null) return 'Selecciona el sendero relacionado.';
    if (fotos.isEmpty) return 'Debes adjuntar al menos una foto.';
    if (descripcionCtrl.text.trim().isEmpty) return 'Describe el incidente.';
    return null;
  }

  Future<void> enviarReporte() async {
    final senderoId = senderoIdFijo.value ?? senderoSeleccionado.value;
    final mensaje = _mensajeValidacion(senderoId);
    if (mensaje != null) {
      Get.snackbar('Falta información', mensaje);
      return;
    }
    await _enviar(senderoId!);
  }

  Future<void> _enviar(int senderoId) async {
    try {
      isLoading.value = true;
      estadoUbicacion.value = 'Obteniendo ubicación precisa...';

      final posicion = await _obtenerUbicacionPrecisa();

      final similares = await _buscarSimilares(senderoId, posicion);
      if (similares.isNotEmpty) {
        final terminado = await _resolverSimilares(similares, posicion);
        if (terminado) return; // votó o canceló; el finally restablece el botón
      }

      await _repository.crearReporte(
        senderoId: senderoId,
        lat: posicion.latitude,
        lon: posicion.longitude,
        altitud: posicion.altitude,
        categoria: categoriaSeleccionada.value,
        descripcion: descripcionCtrl.text.trim(),
        fotos: fotos,
      );

      // Refresca ambos listados de reportes, igual que ya se hace con SesionesController
      _refrescarListados();

      Get.offNamed('/reporte-enviado');
    } catch (e) {
      _mostrarErrorEnvio(e);
    } finally {
      isLoading.value = false;
      estadoUbicacion.value = '';
    }
  }

  /// ¿Ya existe esta incidencia? Si el chequeo falla, no bloquea el reporte.
  Future<List<ReporteModel>> _buscarSimilares(int senderoId, Position posicion) async {
    try {
      return await _repository.buscarSimilares(
        senderoId: senderoId,
        categoria: categoriaSeleccionada.value,
        lat: posicion.latitude,
        lon: posicion.longitude,
      );
    } catch (_) {
      return <ReporteModel>[];
    }
  }

  void _mostrarErrorEnvio(Object e) {
    if (e is DioException) {
      final data = e.response?.data;
      if (data is Map<String, dynamic> && data['message'] != null) {
        Get.snackbar('No se pudo enviar el reporte', data['message']);
        return;
      }
    }
    Get.snackbar('Error', 'No se pudo enviar el reporte. Intenta nuevamente.');
  }

  void _refrescarListados() {
    if (Get.isRegistered<MisReportesController>()) {
      Get.find<MisReportesController>().cargarMisReportes();
    }
    if (Get.isRegistered<ReportesController>()) {
      Get.find<ReportesController>().cargarReportes();
    }
  }

  /// true = el flujo terminó aquí (votó o canceló); false = seguir y crear el reporte nuevo.
  Future<bool> _resolverSimilares(List<ReporteModel> similares, Position posicion) async {
    while (true) {
      final decision = await ReporteSimilarDialogs.preguntar(similares);
      if (decision == null) return true;

      final elegido = decision.votarPor;
      if (elegido != null) {
        if (!await ReporteSimilarDialogs.confirmarVoto(elegido)) continue;

        estadoUbicacion.value = 'Registrando tu voto...';
        await _repository.votarReporte(
          reporteId: elegido.id,
          lat: posicion.latitude,
          lon: posicion.longitude,
        );
        _refrescarListados();
        Get.offNamed('/reporte-enviado', arguments: {'esVoto': true});
        return true;
      }

      if (await ReporteSimilarDialogs.confirmarNoEsLaMisma()) return false;
    }
  }

  @override
  void onClose() {
    descripcionCtrl.dispose();
    super.onClose();
  }
}