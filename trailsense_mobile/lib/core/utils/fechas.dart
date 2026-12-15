/// Formatos de fecha y hora usados en Ecuador (dd/mm/aaaa y 24 horas) y de duración de recorridos.
/// Las fechas del servidor llegan en UTC; aquí se convierten a la hora local del teléfono,
/// igual que en ReporteModel.fechaTexto y SesionModel.diaSemana.
library;

String _dosDigitos(int valor) => valor.toString().padLeft(2, '0');

/// 15/12/2026
String fechaEcuador(DateTime fecha) {
  final DateTime f = fecha.toLocal();
  return '${_dosDigitos(f.day)}/${_dosDigitos(f.month)}/${f.year}';
}

/// 07:30
String horaEcuador(DateTime fecha) {
  final DateTime f = fecha.toLocal();
  return '${_dosDigitos(f.hour)}:${_dosDigitos(f.minute)}';
}

/// 15/12/2026 · 07:30
String fechaHoraEcuador(DateTime fecha) => '${fechaEcuador(fecha)} · ${horaEcuador(fecha)}';

/// Duración de un recorrido: "1h 05" si pasa de una hora; si no, "mm:ss" (por ejemplo, "42:10").
String formatearDuracion(int segundos) {
  final Duration d = Duration(seconds: segundos);
  final int horas = d.inHours;
  final String minutos = _dosDigitos(d.inMinutes % 60);
  final String segs = _dosDigitos(d.inSeconds % 60);
  return horas > 0 ? '${horas}h $minutos' : '$minutos:$segs';
}
