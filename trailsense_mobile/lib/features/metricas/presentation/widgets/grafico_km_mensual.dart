import 'dart:math';

import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import '../../../../core/constants/colores.dart';
import '../../data/models/metricas_model.dart'; // ajusta la ruta donde está MesKm

class GraficoKmMensual extends StatelessWidget {
  final List<MesKm> mensuales;
  final bool expandido;

  const GraficoKmMensual({super.key, required this.mensuales, this.expandido = false});

  @override
  Widget build(BuildContext context) {
    if (mensuales.isEmpty) {
      return Center(child: Text('Sin datos aún', style: TextStyle(color: Colores.gris, fontSize: 13.sp)));
    }
    final spots = mensuales.asMap().entries
        .map((e) => FlSpot(e.key.toDouble(), e.value.km))
        .toList();
    const verde = Colores.turquesa;
    final fuente = expandido ? 12.0 : 10.0;
    // Los ejes crecen con el tamaño de letra del teléfono
    final letra = MediaQuery.textScalerOf(context).scale(fuente);

    // Escala vertical en pasos "redondos": números sin repetir ni encimar
    final maxKm = mensuales.fold<double>(0, (mayor, m) => max(mayor, m.km));
    final paso = _pasoRedondo((maxKm <= 0 ? 1 : maxKm) / 4);
    final maxY = paso * max(1, (maxKm / paso).ceil());
    final decimales = paso >= 1 ? 0 : (-(log(paso) / ln10)).ceil();

    return LineChart(LineChartData(
      minY: 0,
      maxY: maxY,
      gridData: FlGridData(show: true, drawVerticalLine: false, horizontalInterval: paso),
      titlesData: FlTitlesData(
        leftTitles: AxisTitles(
          sideTitles: SideTitles(
            showTitles: true,
            reservedSize: letra * 2.6 + 8,
            interval: paso,
            getTitlesWidget: (v, meta) => Text(
              v.toStringAsFixed(decimales),
              style: TextStyle(fontSize: fuente, color: Colors.grey[700]),
            ),
          ),
        ),
        rightTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
        topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
        bottomTitles: AxisTitles(
          sideTitles: SideTitles(
            showTitles: true,
            interval: 1,
            reservedSize: letra * 1.4 + 10,
            getTitlesWidget: (value, meta) {
              final i = value.toInt();
              if (value != i.toDouble() || i < 0 || i >= mensuales.length) {
                return const SizedBox.shrink();
              }
              return Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(mensuales[i].mes, style: TextStyle(fontSize: fuente)),
              );
            },
          ),
        ),
      ),
      borderData: FlBorderData(show: false),
      // Al tocar un punto muestra los km (solo útil en la versión ampliada)
      lineTouchData: LineTouchData(
        enabled: expandido,
        touchTooltipData: LineTouchTooltipData(
          getTooltipItems: (puntos) => puntos.map((p) {
            final mes = mensuales[p.x.toInt()].mes;
            return LineTooltipItem(
              '$mes\n${p.y.toStringAsFixed(3)} km',
              const TextStyle(color: Colors.white, fontWeight: FontWeight.w600),
            );
          }).toList(),
        ),
      ),
      lineBarsData: [
        LineChartBarData(
          spots: spots,
          isCurved: true,
          preventCurveOverShooting: true, // la curva no baja de cero
          color: verde,
          barWidth: expandido ? 4 : 3,
          dotData: const FlDotData(show: true),
          belowBarData: BarAreaData(show: true, color: verde.withOpacity(0.1)),
        ),
      ],
    ));
  }

  /// Redondea hacia arriba a 1, 2, 5 o 10 (por la potencia de 10 que corresponda).
  static double _pasoRedondo(double valor) {
    final base = pow(10, (log(valor) / ln10).floor()).toDouble();
    for (final factor in const [1, 2, 5]) {
      if (valor <= base * factor) return base * factor;
    }
    return base * 10;
  }
}