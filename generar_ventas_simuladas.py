"""
Genera ventas SIMULADAS de la Tienda 1.0 (6 meses, una jornada por día).

El archivo resultante tiene las mismas columnas que el CSV que exporta el
programa (Ventas > Historial de jornadas > Exportar ventas), por lo que el
análisis funciona igual con datos reales.

Los precios, los tramos de descuento, el obsequio y el premio sorpresa siguen
las reglas por defecto de Tienda 1.0. Los patrones de demanda (días fuertes,
horas pico, modelos más vendidos) son supuestos, NO datos reales.

Uso:
    python generar_ventas_simuladas.py
"""
import math
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

SEMILLA = 2026                    # misma semilla = mismos datos
RUTA_SALIDA = "tienda-ventas-analisis/data/ventas_simuladas.csv"
INICIO = date(2026, 1, 1)
FIN = date(2026, 6, 30)

# --- Reglas por defecto de Tienda 1.0 ---------------------------------
MODELOS = ["Confort", "Secreto", "Carmin", "Pétalo", "Panda"]
PRECIOS = {"Confort": 2.0, "Secreto": 2.8, "Carmin": 3.2, "Pétalo": 4.0, "Panda": 3.6}
DESCUENTOS = [(1, 5, 10.0), (6, 10, 15.0), (11, 15, 20.0), (16, 10**9, 25.0)]
CANTIDAD_MINIMA_OBSEQUIO = 5
OBSEQUIO = "Paquete de pañuelos"
NUMERO_CLIENTE_PREMIO = 8
PREMIO = "Caja de chocolate"

# --- Supuestos de demanda (simulados) ---------------------------------
# Clientes promedio por día de la semana (lunes=0 ... domingo=6)
CLIENTES_POR_DIA = [22, 20, 21, 23, 30, 38, 26]
CRECIMIENTO_MENSUAL = 0.03        # el negocio crece 3 % por mes
PESO_MODELOS = [0.30, 0.22, 0.14, 0.12, 0.22]
HORAS = list(range(8, 21))        # 8:00 a 20:59
PESO_HORAS = [3, 6, 9, 10, 8, 5, 4, 5, 7, 9, 10, 7, 3]
BILLETES = [5, 10, 20, 50, 100, 200]
PESO_BILLETES = [0.20, 0.30, 0.25, 0.15, 0.08, 0.02]


def porcentaje_descuento(cantidad: int) -> float:
    for minimo, maximo, pct in DESCUENTOS:
        if minimo <= cantidad <= maximo:
            return pct
    return 0.0


def cantidad_aleatoria(rng) -> int:
    tramo = rng.choice(4, p=[0.60, 0.28, 0.08, 0.04])
    if tramo == 0:
        return int(rng.integers(1, 6))
    if tramo == 1:
        return int(rng.integers(6, 11))
    if tramo == 2:
        return int(rng.integers(11, 16))
    return int(rng.integers(16, 26))


def generar() -> pd.DataFrame:
    rng = np.random.default_rng(SEMILLA)
    filas = []
    dias_totales = (FIN - INICIO).days + 1
    prob_horas = np.array(PESO_HORAS) / sum(PESO_HORAS)
    prob_billetes = np.array(PESO_BILLETES) / sum(PESO_BILLETES)

    for n in range(dias_totales):
        dia = INICIO + timedelta(days=n)
        jornada = n + 1
        meses = (dia.year - INICIO.year) * 12 + dia.month - INICIO.month
        media = CLIENTES_POR_DIA[dia.weekday()] * (1 + CRECIMIENTO_MENSUAL) ** meses
        if dia.day in (15, 30, 31):          # días de pago
            media *= 1.20
        clientes = max(int(rng.poisson(media)), 1)

        # Horas de cada cliente, en orden cronológico
        horas = rng.choice(HORAS, size=clientes, p=prob_horas)
        momentos = sorted(
            datetime(dia.year, dia.month, dia.day, int(h),
                     int(rng.integers(0, 60)), int(rng.integers(0, 60)))
            for h in horas
        )

        for numero, momento in enumerate(momentos, start=1):
            modelo = str(rng.choice(MODELOS, p=PESO_MODELOS))
            cantidad = cantidad_aleatoria(rng)
            precio = PRECIOS[modelo]
            compra = round(precio * cantidad, 2)
            descuento = round(compra * porcentaje_descuento(cantidad) / 100, 1)
            pagar = round(compra - descuento, 2)

            billete = int(rng.choice(BILLETES, p=prob_billetes))
            efectivo = float(math.ceil(pagar / billete) * billete)
            vuelto = round(efectivo - pagar, 2)

            filas.append({
                "jornada": jornada,
                "fecha_hora": momento.strftime("%Y-%m-%d %H:%M:%S"),
                "cliente": numero,
                "modelo": modelo,
                "cantidad": cantidad,
                "precio_unitario": precio,
                "importe_compra": compra,
                "descuento": descuento,
                "importe_pagar": pagar,
                "efectivo": efectivo,
                "vuelto": vuelto,
                "obsequio": OBSEQUIO if cantidad >= CANTIDAD_MINIMA_OBSEQUIO else "",
                "premio_sorpresa": PREMIO if numero == NUMERO_CLIENTE_PREMIO else "",
            })
    return pd.DataFrame(filas)


if __name__ == "__main__":
    df = generar()
    df.to_csv(RUTA_SALIDA, index=False, encoding="utf-8-sig",
              lineterminator="\r\n", float_format="%.2f")
    print(f"{len(df)} ventas simuladas en {df['jornada'].nunique()} jornadas -> {RUTA_SALIDA}")
