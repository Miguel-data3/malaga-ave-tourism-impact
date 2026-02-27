# malaga-ave-tourism-impact
🚄 Málaga AVE Tourism Impact — Análisis de Impacto Económico

Proyecto de Data Analytics para portfolio
Análisis del impacto económico de la interrupción del AVE Madrid–Málaga en las semanas previas a Semana Santa 2026, integrando datos públicos del INE, Renfe y vuelos con destino AGP (Aeropuerto de Málaga).


📌 Contexto del proyecto
En las semanas previas a la Semana Santa de 2026, la línea AVE Madrid–Málaga sufre una interrupción del servicio que afecta directamente al flujo de turistas hacia Málaga. Este proyecto cuantifica el impacto económico de esa interrupción cruzando tres fuentes de datos:

Ocupación hotelera histórica (INE — Encuesta de Ocupación Hotelera)
Viajeros de tren a Málaga en Semanas Santas anteriores (Renfe)
Precios de vuelos alternativos a Málaga durante Semana Santa 2026 (Amadeus API)

La métrica central del análisis es el RevPAR (Revenue Per Available Room), estructurada en un Metric Tree de 4 niveles que conecta la caída de pasajeros de tren con el impacto económico final en el sector hotelero.

🗂️ Estructura del repositorio
malaga-ave-tourism-impact/
│
├── ine_ocupacion_hotelera_malaga.py      # Extracción datos EOH del INE
├── vuelos_semana_santa_malaga.py         # Extracción precios vuelos (Amadeus API)
├── impacto_economico_ave_malaga.py       # Pipeline de impacto económico integrado
├── metric_tree_ave_malaga.py             # Metric Tree con North Star RevPAR
│
├── ocupacion_hotelera_malaga.csv         # Dataset EOH generado (INE)
├── vuelos_semana_santa_malaga.csv        # Dataset precios vuelos generado
│
├── output_impacto/                       # Gráficos y exports del análisis de impacto
│   ├── 01_ocupacion_historica_ss.png
│   ├── 02_comparativa_ss2025_vs_2026.png
│   ├── 03_impacto_economico_total.png
│   ├── 04_precios_vuelos_por_periodo.png
│   └── impacto_economico_ave_malaga.xlsx
│
├── output_metric_tree/                   # Gráficos y exports del Metric Tree
│   ├── metric_tree_ave_malaga.png
│   ├── correlacion_tren_ocupacion.png
│   ├── revpar_historico.png
│   └── metric_tree_malaga.xlsx
│
├── METRIC_TREE.md                        # Documentación técnica del Metric Tree
├── .env                                  # Credenciales API (no incluido en repo)
├── .gitignore
└── README.md

🔗 Fuentes de datos
DatasetFuenteMétodo de extracciónOcupación hotelera (EOH)INE — Operación 2028, Tabla 2074API REST pública del INEViajeros AVE Madrid–MálagaRenfe estadísticas públicasDataset históricoPrecios vuelos sustitutosAmadeus Flight Offers Search APIAPI oficial (plan gratuito)Gasto medio turista MálagaAyto. Málaga / Turismo AndaluzParámetro fijo: 87 €/día

⚙️ Instalación y configuración
1. Clona el repositorio
bashgit clone https://github.com/Miguel-data3/malaga-ave-tourism-impact.git
cd malaga-ave-tourism-impact
2. Instala las dependencias
bashpip install requests pandas numpy scikit-learn matplotlib scipy openpyxl amadeus python-dotenv
3. Configura las credenciales de Amadeus
Regístrate en developers.amadeus.com y crea una app gratuita. Luego crea un archivo .env en la raíz del proyecto:
AMADEUS_API_KEY=TU_CLIENT_ID
AMADEUS_API_SECRET=TU_CLIENT_SECRET

⚠️ El archivo .env está incluido en .gitignore y nunca se sube al repositorio.


🚀 Ejecución — paso a paso
Los scripts están diseñados para ejecutarse en orden. Cada uno genera el dataset que usa el siguiente.
Script 1 — Extracción de ocupación hotelera (INE)
bashpython ine_ocupacion_hotelera_malaga.py
Extrae datos de la Tabla 2074 del INE (Encuesta de Ocupación Hotelera) para Málaga, filtrando los meses de marzo y abril de los últimos 5 años. Genera ocupacion_hotelera_malaga.csv.
Columnas del dataset resultante:
ColumnaDescripciónAñoAño del registroMesNúmero de mes (3 = Marzo, 4 = Abril)Mes_NombreNombre del mesViajeros_NacionalesViajeros residentes en EspañaViajeros_InternacionalesViajeros residentes en el extranjeroPernoctacionesTotal de pernoctaciones

Script 2 — Extracción de precios de vuelos (Amadeus API)
bashpython vuelos_semana_santa_malaga.py
Consulta la Amadeus Flight Offers Search API para obtener el precio mínimo de vuelo hacia Málaga (AGP) desde 15 orígenes (españoles y europeos) durante tres periodos:
PeriodoFechasReferencia mes anterior9–19 marzo 2026Semana Santa 202626 marzo – 6 abril 2026Referencia mes posterior7–17 mayo 2026
Al finalizar genera el análisis comparativo de precios y exporta vuelos_semana_santa_malaga.csv.

Nota: El script usa hostname="test" con el plan gratuito de Amadeus. Para producción, solicita acceso en el portal de desarrolladores y cambia a hostname="production".


Script 3 — Pipeline de impacto económico integrado
bashpython impacto_economico_ave_malaga.py
Integra los tres datasets y calcula:

Proyección de ocupación hotelera SS2026 mediante regresión polinómica sobre el histórico INE
Pérdida estimada de viajeros por la interrupción del AVE
Sobrecosto del transporte aéreo sustituto
Impacto económico total en euros

Genera 4 gráficos PNG y un Excel con múltiples hojas en /output_impacto/.

Script 4 — Metric Tree (North Star: RevPAR)
bashpython metric_tree_ave_malaga.py
Construye el árbol de métricas completo. Ver documentación detallada en METRIC_TREE.md.

🌳 Metric Tree — Estructura
RevPAR (North Star) ══╦══▶  ADR (Average Daily Rate)
                       ║         └─▶ Tarifa media habitación
                       ║         └─▶ Mix segmento nacional/internacional
                       ╚══▶  Ocupación (%)
                                 └─▶ Viajeros totales hoteleros
                                         └─▶ 🚂 Viajeros AVE  ← LEVER PRINCIPAL
                                         └─▶ ✈️  Viajeros aéreos
                                         └─▶ 🚗 Viajeros carretera
                                 └─▶ Habitaciones disponibles
                                 └─▶ Estancia media
Fórmulas clave
RevPAR     = ADR × Ocupación(%) / 100

Ocupación  = Viajeros_Hotel / (Habitaciones × Días) × 100

ΔImpacto   = ΔRevPAR × Habitaciones_Disponibles × Días_SS
           + Viajeros_Perdidos × Gasto_Medio_Día × Estancia_Media
           + Viajeros_Sustituidos_Avión × Sobrecosto_Transporte
           + Viajeros_Perdidos × Precio_Medio_Billete_AVE
Escenarios para viajeros tren perdidos
EscenarioTasaImpacto económico🔄 Se pasan al avión40%Sobrecosto de ~62€/viajero vs AVE🔄 Se pasan al coche20%Impacto menor en alojamiento❌ Desisten del viaje40%Impacto máximo: no pernoctan ni gastan

📐 Correlación estadística: Tren → Ocupación hotelera
La correlación entre pasajeros AVE y ocupación hotelera en Semana Santa se calcula con:

Pearson r sobre la serie histórica INE/Renfe (excluyendo 2020–2021 por COVID)
Regresión OLS para predecir ocupación con 0 viajeros AVE
Elasticidad = %ΔOcupación / %ΔViajeros_Tren

Ocupación_estimada(%) = β₀ + β₁ × Viajeros_Tren
El punto donde Viajeros_Tren = 0 responde la pregunta central del análisis:

¿Cuál sería la ocupación hotelera de Málaga en Semana Santa 2026 con servicio AVE completamente interrumpido?


📊 Outputs generados
/output_impacto/
ArchivoDescripción01_ocupacion_historica_ss.pngHistórico EOH + proyección 202602_comparativa_ss2025_vs_2026.pngSS2025 real vs SS2026 previsto con/sin corte03_impacto_economico_total.pngDesglose del impacto por categoría04_precios_vuelos_por_periodo.pngDistribución de precios por periodoimpacto_economico_ave_malaga.xlsxExcel con todas las métricas
/output_metric_tree/
ArchivoDescripciónmetric_tree_ave_malaga.pngDiagrama visual completo del árbolcorrelacion_tren_ocupacion.pngScatter con regresión OLS y punto SS2026revpar_historico.pngEvolución histórica RevPAR, ADR y Ocupaciónmetric_tree_malaga.xlsxKPIs históricos e impacto económico

🛠️ Stack tecnológico
LibreríaUsopandasManipulación y limpieza de datosnumpyCálculos numéricos y vectorizaciónscikit-learnRegresión polinómica para proyección 2026scipyCorrelación Pearson y regresión OLSmatplotlibVisualizaciones y gráficosrequestsLlamadas a la API REST del INEamadeusSDK oficial Amadeus para precios de vuelospython-dotenvGestión segura de credencialesopenpyxlExportación a Excel

📝 Notas metodológicas

Los datos de ocupación hotelera del INE se obtienen de la Tabla 2074 usando el endpoint DATOS_TABLA de la API REST pública, que no requiere autenticación.
La proyección de ocupación 2026 usa regresión polinómica de grado 2 excluyendo los años 2020 y 2021 por su carácter atípico (COVID-19).
Los parámetros económicos (gasto medio turista, estancia media, precio AVE) están basados en estadísticas públicas del Ayuntamiento de Málaga, Turismo Andaluz y Renfe.
Las tasas de sustitución modal (40% avión / 20% coche / 40% desisten) son estimaciones conservadoras basadas en estudios de elasticidad de la demanda turística.


👤 Autor
Miguel Soler
Data Analyst | GitHub

📄 Licencia
Datos públicos proporcionados por el INE bajo los términos de reutilización de la información del sector público. Datos de vuelos proporcionados por Amadeus bajo su plan gratuito de uso.