"""
Análisis de ventas de Tienda 1.0.

Lee el CSV que exporta el programa (o el simulado) y genera:
  - tablas resumen en output/*.csv
  - gráficos en output/*.png

Uso:
    python analisis_ventas.py                      # usa data/ventas_simuladas.csv
    python analisis_ventas.py ruta/a/mis_ventas.csv
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")                      # no necesita ventana
import matplotlib.pyplot as plt
import pandas as pd

RUTA_DEFECTO = "tienda-ventas-analisis/data/ventas_simuladas.csv"
CARPETA_SALIDA = "tienda-ventas-analisis/output"
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
ORDEN_TRAMOS = ["1-5", "6-10", "11-15", "16 o más"]


# ------------------------------------------------------------------
# 1. Carga y limpieza
# ------------------------------------------------------------------
def cargar(ruta: str) -> pd.DataFrame:
    # utf-8-sig quita la marca BOM que añade el programa al exportar
    df = pd.read_csv(ruta, encoding="utf-8-sig", parse_dates=["fecha_hora"])

    # Campos de texto: el programa antepone ' a textos que empiezan con = + - @
    for col in ["modelo", "obsequio", "premio_sorpresa"]:
        df[col] = df[col].fillna("").astype(str).str.strip().str.lstrip("'")

    # Controles de calidad: si algo falla, se detiene con un mensaje claro
    assert df["cantidad"].gt(0).all(), "Hay ventas con cantidad <= 0"
    assert df["vuelto"].ge(-0.005).all(), "Hay ventas con vuelto negativo"
    descuadre = (df["importe_compra"] - df["descuento"] - df["importe_pagar"]).abs()
    assert descuadre.lt(0.015).all(), "Hay ventas donde compra - descuento != a pagar"

    # Variables derivadas
    df["fecha"] = df["fecha_hora"].dt.date
    df["mes"] = df["fecha_hora"].dt.to_period("M").astype(str)
    df["dia_semana"] = df["fecha_hora"].dt.dayofweek.map(dict(enumerate(DIAS)))
    df["hora"] = df["fecha_hora"].dt.hour
    df["tramo"] = pd.cut(
        df["cantidad"], bins=[0, 5, 10, 15, 10**6],
        labels=ORDEN_TRAMOS,
    )
    df["con_obsequio"] = df["obsequio"] != ""
    df["con_premio"] = df["premio_sorpresa"] != ""
    return df


# ------------------------------------------------------------------
# 2. Tablas resumen
# ------------------------------------------------------------------
def por_modelo(df):
    t = df.groupby("modelo").agg(
        ventas=("cliente", "count"),
        paquetes=("cantidad", "sum"),
        ingresos=("importe_pagar", "sum"),
    ).sort_values("ingresos", ascending=False)
    t["participacion_ingresos_pct"] = (t["ingresos"] / t["ingresos"].sum() * 100).round(1)
    return t.round(2)


def por_tramo(df):
    t = df.groupby("tramo", observed=True).agg(
        ventas=("cliente", "count"),
        paquetes=("cantidad", "sum"),
        ingresos=("importe_pagar", "sum"),
        descuento_total=("descuento", "sum"),
        importe_compra=("importe_compra", "sum"),
        ticket_promedio=("importe_pagar", "mean"),
    ).reindex(ORDEN_TRAMOS)
    t["pct_de_ventas"] = (t["ventas"] / t["ventas"].sum() * 100).round(1)
    t["pct_de_ingresos"] = (t["ingresos"] / t["ingresos"].sum() * 100).round(1)
    t["descuento_real_pct"] = (t["descuento_total"] / t["importe_compra"] * 100).round(1)
    return t.drop(columns="importe_compra").round(2)


def por_dia_semana(df):
    # Primero se suma por día calendario y luego se promedia por día de la semana
    diario = df.groupby(["fecha", "dia_semana"]).agg(
        ingresos=("importe_pagar", "sum"), ventas=("cliente", "count")).reset_index()
    t = diario.groupby("dia_semana").agg(
        ingreso_promedio_por_dia=("ingresos", "mean"),
        ventas_promedio_por_dia=("ventas", "mean"),
    ).reindex(DIAS)
    return t.round(2)


def por_hora(df):
    t = df.groupby("hora").agg(ventas=("cliente", "count"),
                               ingresos=("importe_pagar", "sum"))
    t["pct_de_ventas"] = (t["ventas"] / t["ventas"].sum() * 100).round(1)
    return t.round(2)


def por_mes(df):
    t = df.groupby("mes").agg(
        ventas=("cliente", "count"),
        paquetes=("cantidad", "sum"),
        ingresos=("importe_pagar", "sum"),
    )
    t["variacion_ingresos_pct"] = (t["ingresos"].pct_change() * 100).round(1)
    return t.round(2)


def promociones(df):
    return pd.DataFrame({
        "ventas_totales": [len(df)],
        "obsequios_entregados": [int(df["con_obsequio"].sum())],
        "pct_ventas_con_obsequio": [round(df["con_obsequio"].mean() * 100, 1)],
        "premios_sorpresa_entregados": [int(df["con_premio"].sum())],
        "descuento_total_otorgado": [round(df["descuento"].sum(), 2)],
        "descuento_sobre_compra_pct": [round(df["descuento"].sum() / df["importe_compra"].sum() * 100, 1)],
    })


# ------------------------------------------------------------------
# 3. Gráficos
# ------------------------------------------------------------------
def estilo(ax, titulo, xlabel="", ylabel=""):
    ax.set_title(titulo, fontsize=13, fontweight="bold", loc="left")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)


def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(os.path.join(CARPETA_SALIDA, nombre), dpi=140)
    plt.close(fig)


def graficos(tablas):
    azul, naranja = "#2F6DB5", "#E8833A"

    t = tablas["modelo"].sort_values("ingresos")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(t.index, t["ingresos"], color=azul)
    for i, (v, p) in enumerate(zip(t["ingresos"], t["participacion_ingresos_pct"])):
        ax.text(v, i, f"  S/ {v:,.0f} ({p}%)", va="center", fontsize=9)
    ax.set_xlim(0, t["ingresos"].max() * 1.25)
    estilo(ax, "Ingresos por modelo", "Ingresos (S/)")
    ax.grid(axis="x", alpha=0.25); ax.grid(axis="y", visible=False)
    guardar(fig, "1_ingresos_por_modelo.png")

    t = tablas["tramo"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
    x = range(len(t))
    ancho = 0.38
    a1.bar([i - ancho / 2 for i in x], t["pct_de_ventas"], ancho, color=azul, label="% de ventas")
    a1.bar([i + ancho / 2 for i in x], t["pct_de_ingresos"], ancho, color=naranja, label="% de ingresos")
    a1.set_xticks(list(x))
    a1.set_xticklabels(t.index.astype(str))
    a1.legend(frameon=False)
    estilo(a1, "Peso de cada tramo de cantidad", "Paquetes por compra", "%")
    a2.bar(t.index.astype(str), t["ticket_promedio"], color=azul)
    for i, v in enumerate(t["ticket_promedio"]):
        a2.text(i, v, f"S/ {v:,.1f}", ha="center", va="bottom", fontsize=9)
    estilo(a2, "Ticket promedio por tramo", "Paquetes por compra", "S/ por venta")
    guardar(fig, "2_tramos_de_descuento.png")

    t = tablas["dia"]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.bar(t.index, t["ingreso_promedio_por_dia"], color=azul)
    ax.tick_params(axis="x", rotation=30)
    estilo(ax, "Ingreso promedio por día de la semana", "", "S/ por día")
    guardar(fig, "3_ingreso_por_dia_semana.png")

    t = tablas["hora"]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.bar(t.index, t["ventas"], color=azul)
    ax.set_xticks(t.index)
    estilo(ax, "Ventas por hora del día", "Hora", "Número de ventas")
    guardar(fig, "4_ventas_por_hora.png")

    t = tablas["mes"]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.plot(t.index, t["ingresos"], marker="o", color=azul)
    for x, v in zip(t.index, t["ingresos"]):
        ax.text(x, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, t["ingresos"].max() * 1.15)
    estilo(ax, "Ingresos mensuales", "Mes", "Ingresos (S/)")
    guardar(fig, "5_ingresos_mensuales.png")


# ------------------------------------------------------------------
# 4. Programa principal
# ------------------------------------------------------------------
def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else RUTA_DEFECTO
    os.makedirs(CARPETA_SALIDA, exist_ok=True)

    df = cargar(ruta)
    tablas = {
        "modelo": por_modelo(df),
        "tramo": por_tramo(df),
        "dia": por_dia_semana(df),
        "hora": por_hora(df),
        "mes": por_mes(df),
        "promociones": promociones(df),
    }
    nombres = {"modelo": "por_modelo", "tramo": "por_tramo", "dia": "por_dia_semana",
               "hora": "por_hora", "mes": "por_mes", "promociones": "promociones"}
    for clave, tabla in tablas.items():
        tabla.to_csv(os.path.join(CARPETA_SALIDA, f"{nombres[clave]}.csv"),
                     encoding="utf-8-sig")
    graficos(tablas)

    print(f"Archivo: {ruta}")
    print(f"Ventas: {len(df):,} | Jornadas: {df['fecha'].nunique()} | "
          f"Periodo: {df['fecha'].min()} a {df['fecha'].max()}")
    print(f"Ingresos totales: S/ {df['importe_pagar'].sum():,.2f}\n")
    for clave in ["modelo", "tramo", "dia", "mes", "promociones"]:
        print(f"--- {nombres[clave]} ---")
        print(tablas[clave].to_string(), "\n")
    h = tablas["hora"].sort_values("ventas", ascending=False).head(3)
    print("--- horas con más ventas ---")
    print(h[["ventas", "pct_de_ventas"]].to_string())


if __name__ == "__main__":
    main()
