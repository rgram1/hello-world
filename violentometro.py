#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VIOLENTÓMETRO - Sistema de Medición de Niveles de Violencia Poblacional

Este sistema combina indicadores cuantitativos y cualitativos para evaluar
el nivel de violencia de una población específica.

Autor: Sistema de Análisis de Seguridad
Versión: 1.0
"""

import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum


class NivelViolencia(Enum):
    """Niveles de violencia según puntuación total"""
    MUY_PACIFICA = "Muy Pacífica (0-20)"
    PACIFICA = "Pacífica (21-40)"
    MODERADA = "Violencia Moderada (41-60)"
    ALTA = "Violencia Alta (61-80)"
    MUY_ALTA = "Violencia Muy Alta (81-95)"
    EXTREMA = "Violencia Extrema/Brutal (96-100)"


@dataclass
class IndicadorCuantitativo:
    """Indicadores basados en datos numéricos objetivos"""
    nombre: str
    descripcion: str
    valor: float  # Valor crudo (ej: número de incidentes por 100k habitantes)
    peso: float  # Peso en la evaluación (0-1)
    umbral_bajo: float  # Valores abaixo deste são considerados baixos
    umbral_medio: float  # Valores entre baixo e médio
    umbral_alto: float  # Valores acima deste são considerados altos
    unidad: str = ""
    
    def calcular_puntuacion(self) -> float:
        """
        Calcula puntuación normalizada (0-100) basada en umbrales
        """
        if self.valor <= self.umbral_bajo:
            # Escala lineal de 0 a 33
            return min(33, (self.valor / self.umbral_bajo) * 33) if self.umbral_bajo > 0 else 0
        elif self.valor <= self.umbral_medio:
            # Escala lineal de 33 a 66
            rango = self.umbral_medio - self.umbral_bajo
            if rango == 0:
                return 33
            return 33 + min(33, ((self.valor - self.umbral_bajo) / rango) * 33)
        else:
            # Escala lineal de 66 a 100
            if self.valor >= self.umbral_alto:
                return 100
            rango = self.umbral_alto - self.umbral_medio
            if rango == 0:
                return 66
            return 66 + min(34, ((self.valor - self.umbral_medio) / rango) * 34)


@dataclass
class IndicadorCualitativo:
    """Indicadores basados en percepciones y evaluaciones subjetivas"""
    nombre: str
    descripcion: str
    valor: int  # Escala Likert 1-5 o 1-10
    peso: float  # Peso en la evaluación (0-1)
    escala_maxima: int = 5
    direccion: str = "negativa"  # "negativa" (mayor valor = más violencia) o "positiva" (mayor valor = menos violencia)
    
    def calcular_puntuacion(self) -> float:
        """
        Calcula puntuación normalizada (0-100)
        """
        if self.direccion == "positiva":
            # Invertir: mayor valor cualitativo = menor violencia
            puntuacion_base = (1 - (self.valor / self.escala_maxima)) * 100
        else:
            # Normal: mayor valor cualitativo = mayor violencia
            puntuacion_base = (self.valor / self.escala_maxima) * 100
        
        return max(0, min(100, puntuacion_base))


@dataclass
class EvaluacionPoblacion:
    """Evaluación completa de violencia para una población"""
    nombre_poblacion: str
    fecha_evaluacion: str
    poblacion_total: int
    indicadores_cuantitativos: List[IndicadorCuantitativo] = field(default_factory=list)
    indicadores_cualitativos: List[IndicadorCualitativo] = field(default_factory=list)
    
    def calcular_puntuacion_total(self) -> Tuple[float, Dict]:
        """
        Calcula la puntuación total ponderada de violencia
        
        Returns:
            Tuple con (puntuacion_total, desglose_detalle)
        """
        if not self.indicadores_cuantitativos and not self.indicadores_cualitativos:
            return 0.0, {"error": "No hay indicadores para evaluar"}
        
        # Calcular pesos totales
        peso_total_cuantitativo = sum(i.peso for i in self.indicadores_cuantitativos)
        peso_total_cualitativo = sum(i.peso for i in self.indicadores_cualitativos)
        peso_total = peso_total_cuantitativo + peso_total_cualitativo
        
        if peso_total == 0:
            return 0.0, {"error": "La suma de pesos es cero"}
        
        # Calcular puntuaciones ponderadas
        punt_cuantitativa = 0.0
        detalle_cuantitativo = []
        
        for ind in self.indicadores_cuantitativos:
            punt_ind = ind.calcular_puntuacion()
            punt_ponderada = punt_ind * ind.peso
            punt_cuantitativa += punt_ponderada
            detalle_cuantitativo.append({
                "nombre": ind.nombre,
                "valor": ind.valor,
                "puntuacion_normalizada": round(punt_ind, 2),
                "peso": ind.peso,
                "puntuacion_ponderada": round(punt_ponderada, 2)
            })
        
        punt_cualitativa = 0.0
        detalle_cualitativo = []
        
        for ind in self.indicadores_cualitativos:
            punt_ind = ind.calcular_puntuacion()
            punt_ponderada = punt_ind * ind.peso
            punt_cualitativa += punt_ponderada
            detalle_cualitativo.append({
                "nombre": ind.nombre,
                "valor": f"{ind.valor}/{ind.escala_maxima}",
                "puntuacion_normalizada": round(punt_ind, 2),
                "peso": ind.peso,
                "puntuacion_ponderada": round(punt_ponderada, 2)
            })
        
        # Normalizar por el peso total
        punt_total = (punt_cuantitativa + punt_cualitativa) / peso_total
        
        desglose = {
            "puntuacion_cuantitativa": round(punt_cuantitativa / peso_total_cuantitativo if peso_total_cuantitativo > 0 else 0, 2),
            "puntuacion_cualitativa": round(punt_cualitativa / peso_total_cualitativo if peso_total_cualitativo > 0 else 0, 2),
            "peso_cuantitativo": peso_total_cuantitativo,
            "peso_cualitativo": peso_total_cualitativo,
            "detalle_cuantitativo": detalle_cuantitativo,
            "detalle_cualitativo": detalle_cualitativo
        }
        
        return round(punt_total, 2), desglose
    
    def obtener_nivel_violencia(self, puntuacion: float) -> NivelViolencia:
        """Determina el nivel de violencia basado en la puntuación"""
        if puntuacion <= 20:
            return NivelViolencia.MUY_PACIFICA
        elif puntuacion <= 40:
            return NivelViolencia.PACIFICA
        elif puntuacion <= 60:
            return NivelViolencia.MODERADA
        elif puntuacion <= 80:
            return NivelViolencia.ALTA
        elif puntuacion <= 95:
            return NivelViolencia.MUY_ALTA
        else:
            return NivelViolencia.EXTREMA
    
    def generar_reporte(self) -> str:
        """Genera un reporte completo de la evaluación"""
        puntuacion, desglose = self.calcular_puntuacion_total()
        nivel = self.obtener_nivel_violencia(puntuacion)
        
        reporte = []
        reporte.append("=" * 80)
        reporte.append("VIOLENTÓMETRO - REPORTE DE EVALUACIÓN DE VIOLENCIA")
        reporte.append("=" * 80)
        reporte.append(f"\nPoblación evaluada: {self.nombre_poblacion}")
        reporte.append(f"Fecha de evaluación: {self.fecha_evaluacion}")
        reporte.append(f"Población total: {self.poblacion_total:,} habitantes")
        reporte.append("\n" + "-" * 80)
        reporte.append("RESULTADO GENERAL")
        reporte.append("-" * 80)
        reporte.append(f"PUNTUACIÓN TOTAL DE VIOLENCIA: {puntuacion}/100")
        reporte.append(f"NIVEL: {nivel.value}")
        reporte.append("\n" + "-" * 80)
        reporte.append("DESGLOSE POR TIPO DE INDICADOR")
        reporte.append("-" * 80)
        reporte.append(f"Puntuación Cuantitativa: {desglose['puntuacion_cuantitativa']}/100 (Peso: {desglose['peso_cuantitativo']})")
        reporte.append(f"Puntuación Cualitativa: {desglose['puntuacion_cualitativa']}/100 (Peso: {desglose['peso_cualitativo']})")
        
        if desglose['detalle_cuantitativo']:
            reporte.append("\n" + "-" * 80)
            reporte.append("INDICADORES CUANTITATIVOS")
            reporte.append("-" * 80)
            for ind in desglose['detalle_cuantitativo']:
                reporte.append(f"\n• {ind['nombre']}")
                reporte.append(f"  Valor: {ind['valor']}")
                reporte.append(f"  Puntuación: {ind['puntuacion_normalizada']}/100")
                reporte.append(f"  Peso: {ind['peso']}")
                reporte.append(f"  Contribución: {ind['puntuacion_ponderada']}")
        
        if desglose['detalle_cualitativo']:
            reporte.append("\n" + "-" * 80)
            reporte.append("INDICADORES CUALITATIVOS")
            reporte.append("-" * 80)
            for ind in desglose['detalle_cualitativo']:
                reporte.append(f"\n• {ind['nombre']}")
                reporte.append(f"  Valor: {ind['valor']}")
                reporte.append(f"  Puntuación: {ind['puntuacion_normalizada']}/100")
                reporte.append(f"  Peso: {ind['peso']}")
                reporte.append(f"  Contribución: {ind['puntuacion_ponderada']}")
        
        reporte.append("\n" + "=" * 80)
        reporte.append("INTERPRETACIÓN DE RESULTADOS")
        reporte.append("=" * 80)
        reporte.append("""
NIVELES DE VIOLENCIA:
  • Muy Pacífica (0-20):   Población con índices mínimos de violencia, 
                           alta cohesión social y seguridad.
  
  • Pacífica (21-40):      Niveles bajos de violencia, incidents aislados,
                           buena percepción de seguridad.
  
  • Moderada (41-60):      Violencia presente pero controlada, requiere
                           atención preventiva.
  
  • Alta (61-80):          Niveles preocupantes de violencia, necesita
                           intervención activa.
  
  • Muy Alta (81-95):      Situación crítica de violencia, requiere
                           medidas urgentes.
  
  • Extrema/Brutal (96-100): Violencia generalizada y sistemática,
                             crisis de seguridad.
""")
        reporte.append("=" * 80)
        
        return "\n".join(reporte)
    
    def exportar_json(self, filepath: str) -> None:
        """Exporta la evaluación a formato JSON"""
        puntuacion, desglose = self.calcular_puntuacion_total()
        nivel = self.obtener_nivel_violencia(puntuacion)
        
        data = {
            "metadata": {
                "nombre_poblacion": self.nombre_poblacion,
                "fecha_evaluacion": self.fecha_evaluacion,
                "poblacion_total": self.poblacion_total,
                "version_sistema": "1.0"
            },
            "resultado": {
                "puntuacion_total": puntuacion,
                "nivel": nivel.name,
                "nivel_descripcion": nivel.value
            },
            "desglose": desglose,
            "indicadores_cuantitativos": [asdict(i) for i in self.indicadores_cuantitativos],
            "indicadores_cualitativos": [asdict(i) for i in self.indicadores_cualitativos]
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Evaluación exportada a: {filepath}")


def crear_evaluacion_ejemplo() -> EvaluacionPoblacion:
    """Crea una evaluación de ejemplo con datos ficticios"""
    
    # Datos básicos
    evaluacion = EvaluacionPoblacion(
        nombre_poblacion="Ciudad Ejemplo",
        fecha_evaluacion=datetime.now().strftime("%Y-%m-%d"),
        poblacion_total=500000
    )
    
    # === INDICADORES CUANTITATIVOS ===
    # Basados en tasas por cada 100,000 habitantes
    
    # 1. Tasa de Homicidios
    evaluacion.indicadores_cuantitativos.append(IndicadorCuantitativo(
        nombre="Tasa de Homicidios",
        descripcion="Número de homicidios intencionales por cada 100,000 habitantes",
        valor=25,  # Ejemplo: 25 homicidios por 100k
        peso=0.20,  # 20% del peso total
        umbral_bajo=5,    # < 5: bajo (países seguros)
        umbral_medio=15,  # 5-15: medio
        umbral_alto=30,   # > 30: alto
        unidad="por 100k hab"
    ))
    
    # 2. Tasa de Lesiones por Agresión
    evaluacion.indicadores_cuantitativos.append(IndicadorCuantitativo(
        nombre="Tasa de Lesiones por Agresión",
        descripcion="Lesiones físicas reportadas por agresión por cada 100,000 habitantes",
        valor=120,
        peso=0.15,
        umbral_bajo=50,
        umbral_medio=150,
        umbral_alto=300,
        unidad="por 100k hab"
    ))
    
    # 3. Tasa de Robos con Violencia
    evaluacion.indicadores_cuantitativos.append(IndicadorCuantitativo(
        nombre="Tasa de Robos con Violencia",
        descripcion="Robos cometidos con uso o amenaza de fuerza por cada 100,000 habitantes",
        valor=200,
        peso=0.15,
        umbral_bajo=100,
        umbral_medio=300,
        umbral_alto=500,
        unidad="por 100k hab"
    ))
    
    # 4. Tasa de Violencia Doméstica
    evaluacion.indicadores_cuantitativos.append(IndicadorCuantitativo(
        nombre="Tasa de Violencia Doméstica",
        descripcion="Casos reportados de violencia intrafamiliar por cada 100,000 habitantes",
        valor=80,
        peso=0.15,
        umbral_bajo=30,
        umbral_medio=80,
        umbral_alto=150,
        unidad="por 100k hab"
    ))
    
    # 5. Tasa de Secuestros
    evaluacion.indicadores_cuantitativos.append(IndicadorCuantitativo(
        nombre="Tasa de Secuestros",
        descripcion="Casos de secuestro/extorsión por cada 100,000 habitantes",
        valor=8,
        peso=0.10,
        umbral_bajo=2,
        umbral_medio=10,
        umbral_alto=25,
        unidad="por 100k hab"
    ))
    
    # 6. Tasa de Violencia Sexual
    evaluacion.indicadores_cuantitativos.append(IndicadorCuantitativo(
        nombre="Tasa de Violencia Sexual",
        descripcion="Delitos sexuales reportados por cada 100,000 habitantes",
        valor=35,
        peso=0.10,
        umbral_bajo=15,
        umbral_medio=40,
        umbral_alto=80,
        unidad="por 100k hab"
    ))
    
    # 7. Tasa de Homicidios de Mujeres (Feminicidios)
    evaluacion.indicadores_cuantitativos.append(IndicadorCuantitativo(
        nombre="Tasa de Feminicidios",
        descripcion="Homicidios de mujeres por motivos de género por cada 100,000 mujeres",
        valor=4,
        peso=0.15,
        umbral_bajo=1,
        umbral_medio=3,
        umbral_alto=6,
        unidad="por 100k mujeres"
    ))
    
    # === INDICADORES CUALITATIVOS ===
    # Escala 1-5 donde 5 representa mayor problema (dirección negativa)
    
    # 1. Percepción de Inseguridad
    evaluacion.indicadores_cualitativos.append(IndicadorCualitativo(
        nombre="Percepción de Inseguridad Ciudadana",
        descripcion="Porcentaje de población que se siente insegura en su barrio (escala 1-5)",
        valor=4,  # 4 de 5 = alta percepción de inseguridad
        peso=0.15,
        escala_maxima=5,
        direccion="negativa"
    ))
    
    # 2. Confianza en Instituciones
    evaluacion.indicadores_cualitativos.append(IndicadorCualitativo(
        nombre="Desconfianza en Instituciones de Seguridad",
        descripcion="Nivel de desconfianza hacia policía y sistema judicial (escala 1-5)",
        valor=4,  # Alta desconfianza
        peso=0.12,
        escala_maxima=5,
        direccion="negativa"
    ))
    
    # 3. Cohesión Social
    evaluacion.indicadores_cualitativos.append(IndicadorCualitativo(
        nombre="Baja Cohesión Social",
        descripcion="Nivel de fragmentación y falta de organización comunitaria (escala 1-5)",
        valor=3,
        peso=0.10,
        escala_maxima=5,
        direccion="negativa"
    ))
    
    # 4. Presencia de Grupos Delictivos
    evaluacion.indicadores_cualitativos.append(IndicadorCualitativo(
        nombre="Presencia de Grupos Delictivos Organizados",
        descripcion="Nivel percibido de actividad de grupos criminales (escala 1-5)",
        valor=4,
        peso=0.18,
        escala_maxima=5,
        direccion="negativa"
    ))
    
    # 5. Acceso a Justicia
    evaluacion.indicadores_cualitativos.append(IndicadorCualitativo(
        nombre="Barreras de Acceso a la Justicia",
        descripcion="Dificultad percibida para acceder a sistemas de justicia (escala 1-5)",
        valor=3,
        peso=0.10,
        escala_maxima=5,
        direccion="negativa"
    ))
    
    # 6. Normalización de la Violencia
    evaluacion.indicadores_cualitativos.append(IndicadorCualitativo(
        nombre="Normalización de la Violencia",
        descripcion="Grado en que la violencia es aceptada como método de resolución (escala 1-5)",
        valor=3,
        peso=0.12,
        escala_maxima=5,
        direccion="negativa"
    ))
    
    # 7. Vulnerabilidad Juvenil
    evaluacion.indicadores_cualitativos.append(IndicadorCualitativo(
        nombre="Vulnerabilidad de Jóvenes a la Violencia",
        descripcion="Riesgo percibido de que jóvenes se involucren en violencia (escala 1-5)",
        valor=4,
        peso=0.13,
        escala_maxima=5,
        direccion="negativa"
    ))
    
    # 8. Impunidad Percibida
    evaluacion.indicadores_cualitativos.append(IndicadorCualitativo(
        nombre="Percepción de Impunidad",
        descripcion="Creencia de que los delitos quedan sin castigo (escala 1-5)",
        valor=5,
        peso=0.10,
        escala_maxima=5,
        direccion="negativa"
    ))
    
    return evaluacion


def main():
    """Función principal de demostración"""
    
    print("\n" + "=" * 80)
    print("VIOLENTÓMETRO - Sistema de Medición de Violencia Poblacional")
    print("=" * 80)
    print("\nEste sistema evalúa niveles de violencia combinando:")
    print("  ✓ Indicadores CUANTITATIVOS (datos objetivos)")
    print("  ✓ Indicadores CUALITATIVOS (percepciones y contextos)")
    print("\n" + "-" * 80)
    
    # Crear evaluación de ejemplo
    print("\n📊 Generando evaluación de ejemplo...\n")
    evaluacion = crear_evaluacion_ejemplo()
    
    # Mostrar reporte completo
    reporte = evaluacion.generar_reporte()
    print(reporte)
    
    # Exportar a JSON
    archivo_salida = "violentometro_resultado.json"
    evaluacion.exportar_json(archivo_salida)
    
    print(f"\n✅ Evaluación completada exitosamente.")
    print(f"📁 Resultado guardado en: {archivo_salida}")
    print("\n" + "=" * 80)
    
    # Mostrar guía de uso
    print("\n📖 GUÍA RÁPIDA DE USO:")
    print("-" * 80)
    print("""
Para evaluar TU propia población:

1. Importa las clases necesarias:
   from violentometro import EvaluacionPoblacion, IndicadorCuantitativo, IndicadorCualitativo

2. Crea tu evaluación:
   eval = EvaluacionPoblacion(
       nombre_poblacion="Tu Ciudad",
       fecha_evaluacion="2025-01-01",
       poblacion_total=100000
   )

3. Agrega indicadores cuantitativos (datos duros):
   eval.indicadores_cuantitativos.append(IndicadorCuantitativo(
       nombre="Tasa de Homicidios",
       descripcion="...",
       valor=15,  # Tu dato real
       peso=0.20,
       umbral_bajo=5,
       umbral_medio=15,
       umbral_alto=30
   ))

4. Agrega indicadores cualitativos (percepciones):
   eval.indicadores_cualitativos.append(IndicadorCualitativo(
       nombre="Percepción de Inseguridad",
       descripcion="...",
       valor=3,  # Escala 1-5
       peso=0.15,
       escala_maxima=5,
       direccion="negativa"
   ))

5. Genera el reporte:
   print(eval.generar_reporte())
   eval.exportar_json("mi_evaluacion.json")

⚠️  IMPORTANTE: Los umbrales deben ajustarse según el contexto de tu país/región.
""")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
