# Análisis de ventas de Tienda 1.0

Flujo de análisis de datos sobre las ventas de [Tienda 1.0](https://github.com/carloshuaman25/tienda-papel-java), un sistema de ventas de escritorio que desarrollé en Java con SQLite. El proyecto toma las ventas exportadas por la aplicación, las valida con Python y las presenta en tablas, gráficos y un dashboard de Power BI.

> **⚠️ Los datos de este repositorio son simulados.** Las ventas de `data/ventas_simuladas.csv` las genera el script `generar_ventas_simuladas.py`. Los precios, descuentos y promociones siguen las reglas reales de la tienda, pero los patrones de demanda (días fuertes, horas pico, modelos más vendidos) son supuestos míos. Por eso los resultados **sirven para validar el flujo de análisis, no para sacar conclusiones sobre un negocio real**. Los scripts funcionan igual con un CSV real exportado desde la aplicación.

## Dashboard en Power BI

![Dashboard en Power BI](docs/dashboard.png)

El dashboard se conecta a `data/ventas_simuladas.csv` y muestra:

- **Tarjetas:** ingresos, ventas, paquetes, ticket promedio y descuento total.
- **Ingresos por modelo.**
- **Peso de cada tramo de cantidad:** % de ventas y % de ingresos.
- **Ticket promedio por tramo.**
- **Ingreso promedio por día de la semana.**
- **Ventas por hora.**
- **Ingresos por mes.**
- **Segmentadores:** mes y modelo.

Se construyó con columnas calculadas (fecha, hora, mes, día de la semana, tramo) y medidas DAX como estas:

```DAX
Ingresos = SUM(ventas[importe_pagar])
Ticket promedio = DIVIDE([Ingresos], [Ventas])
Ingreso promedio por día = AVERAGEX(VALUES(ventas[fecha]), [Ingresos])
```

📁 Archivo: [`docs/dashboard_tienda.pbix`](docs/dashboard_tienda.pbix) (requiere Power BI Desktop).
La fuente de datos apunta a una ruta de mi computadora. Para actualizarlo en otra: *Transformar datos > Configuración de origen de datos > Cambiar origen*, y elegir `data/ventas_simuladas.csv`. Los datos ya cargados se ven sin hacer ese cambio.

## Objetivo

Construir un flujo completo de análisis: **exportar → validar y limpiar → resumir → visualizar**, y responder preguntas de negocio típicas de una tienda:

- ¿Qué modelos generan más ingresos?
- ¿Cuánto pesan los descuentos por cantidad, y qué tramos aportan más?
- ¿Qué días y horas concentran las ventas?
- ¿Cómo evolucionan los ingresos mes a mes?
- ¿Con qué frecuencia se entregan el obsequio y el premio sorpresa?

## Flujo

```
Tienda 1.0 (SQLite) ──exportar CSV──▶ data/*.csv ──▶ analisis_ventas.py ──▶ output/ (tablas y gráficos)
                                          │
                                          └──────────────▶ Power BI (dashboard)
                                          ▲
                       generar_ventas_simuladas.py (si no hay datos reales)
```

1. **Datos:** el CSV exportado desde *Ventas > Historial de jornadas > Exportar ventas (.csv)*, o el simulado.
2. **Validación y limpieza (pandas):** codificación UTF-8 con BOM, textos vacíos, campos con apóstrofo de seguridad, y comprobaciones automáticas (cantidad positiva, vuelto no negativo, `compra − descuento = importe a pagar`).
3. **Variables derivadas:** tramo de cantidad, día de la semana, hora, mes, indicadores de obsequio y premio.
4. **Resumen y gráficos:** tablas CSV y gráficos PNG en `output/`.
5. **Dashboard:** Power BI conectado al CSV de ventas.

## Cómo ejecutarlo

Requiere Python 3.9 o superior.

```bash
pip install -r requirements.txt

python generar_ventas_simuladas.py      # crea data/ventas_simuladas.csv
python analisis_ventas.py               # analiza y genera output/
```

Con datos reales:

```bash
python analisis_ventas.py data/ventas_reales.csv
```

## Estructura

```
├── generar_ventas_simuladas.py   Genera ventas simuladas con las reglas de la tienda
├── analisis_ventas.py            Carga, valida, resume y grafica
├── requirements.txt
├── data/
│   └── ventas_simuladas.csv      Ventas simuladas (ene–jun 2026)
├── output/                       Tablas (.csv) y gráficos (.png)
└── docs/
    ├── dashboard.png             Captura del dashboard
    ├── fondo.png                 Imagen del fondo del dashboard
    └── dashboard_tienda.pbix     Dashboard de Power BI
```

## Resultados con los datos simulados

5 014 ventas en 181 jornadas (del 01/01/2026 al 30/06/2026), con ingresos totales de S/ 73 228.6.

| Indicador | Resultado |
|---|---|
| Modelo con más ingresos | Panda (27 %) |
| Tramo de 1–5 paquetes | 59.05 % de las ventas, pero solo 32.33 % de los ingresos |
| Tramo de 16 o más paquetes | 3.85 % de las ventas y 11.96 % de los ingresos |
| Descuento otorgado | S/ 13 634.2, equivalente al 15.8 % del importe bruto de compras |
| Obsequio | Entregado en el 52.7 % de las ventas |
| Día más fuerte | Sábado: ingreso promedio de S/ 595.05, frente a S/ 296.13 del Martes |
| Horas pico | 11:00 (11.97 % de las ventas), 18:00 (11.01 %) y 10:00 (10.35 %) |

![Ingresos por modelo](output/1_ingresos_por_modelo.png)
![Tramos de descuento](output/2_tramos_de_descuento.png)
![Ingreso por día de la semana](output/3_ingreso_por_dia_semana.png)
![Ventas por hora](output/4_ventas_por_hora.png)
![Ingresos mensuales](output/5_ingresos_mensuales.png)

### Qué mostrarían estos datos (y qué no)

- Comparar meses por ingreso total puede confundir: febrero tiene menos días. Es mejor comparar el ingreso promedio por día.
- Como los datos son simulados, un patrón como "el sábado se vende más" refleja lo que supuse al generarlos, no un descubrimiento. Lo que sí demuestra el proyecto es que el flujo calcula y presenta correctamente esos indicadores.

## Herramientas

Python (pandas, NumPy, Matplotlib), Power BI (DAX), SQLite, Git y GitHub.

## Mejoras posibles

- Probar el análisis con ventas reales de la tienda cuando existan.
- Leer directamente de `tienda.db` en lugar de pasar por el CSV.
- Agregar costos por modelo para medir margen y no solo ingresos.
- Automatizar la exportación y el análisis semanal.

## Licencia
Distribuido bajo la licencia MIT. Consulta el archivo [LICENSE](LICENSE).

## Autor

**Carlos Antonio Huaman Pomiano** — estudiante de Ingeniería de Sistemas  
[LinkedIn](https://www.linkedin.com/in/carlosantonioh) · [GitHub](https://github.com/carloshuaman25)
