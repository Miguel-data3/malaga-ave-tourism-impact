"""
✈️  Comparativa de precios de vuelos a Málaga (AGP)
    Semana Santa 2026 vs. semanas de referencia (mes antes y mes después)

Fuente: Amadeus Flight Offers Search API (gratuita)
Registro:  https://developers.amadeus.com  →  Self-Service  →  Get API Key
Variables de entorno necesarias:
    AMADEUS_API_KEY     → Client ID
    AMADEUS_API_SECRET  → Client Secret

Instalación de dependencias:
    pip install amadeus pandas python-dotenv
"""

import os
import time
import logging
from datetime import date, timedelta
from itertools import product as iter_product

import pandas as pd
from dotenv import load_dotenv
from amadeus import Client, ResponseError

# ─────────────────────────────────────────────────────────────────
# CONFIGURACIÓN DE LOGGING
# ─────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────
# CREDENCIALES  (lee desde .env o variables de entorno del sistema)
# ─────────────────────────────────────────────────────────────────
load_dotenv()

AMADEUS_KEY    = os.getenv("AMADEUS_API_KEY")
AMADEUS_SECRET = os.getenv("AMADEUS_API_SECRET")

if not AMADEUS_KEY or not AMADEUS_SECRET:
    raise EnvironmentError(
        "\n❌  Faltan credenciales de Amadeus.\n"
        "   1. Regístrate en https://developers.amadeus.com\n"
        "   2. Crea una app y copia el Client ID y Client Secret\n"
        "   3. Crea un archivo .env en la misma carpeta con:\n"
        "         AMADEUS_API_KEY=TU_CLIENT_ID\n"
        "         AMADEUS_API_SECRET=TU_CLIENT_SECRET\n"
    )

# ─────────────────────────────────────────────────────────────────
# PERIODOS DE BÚSQUEDA
# ─────────────────────────────────────────────────────────────────

# Semana Santa 2026: 29 mar (Domingo de Ramos) – 5 abr (Domingo de Resurrección)
SEMANA_SANTA = {
    "label":   "Semana Santa 2026",
    "inicio":  date(2026, 3, 26),   # Jueves previo — inicio reservas típicas
    "fin":     date(2026, 4, 6),    # Lunes de Pascua
}

# Referencia 1: mismo período pero un mes antes (finales de febrero)
REF_ANTES = {
    "label":  "Referencia — mes antes",
    "inicio": date(2026, 2, 26),
    "fin":    date(2026, 3, 8),
}

# Referencia 2: mismo período pero un mes después (finales de abril / mayo)
REF_DESPUES = {
    "label":  "Referencia — mes después",
    "inicio": date(2026, 5, 7),
    "fin":    date(2026, 5, 17),
}

PERIODOS = [REF_ANTES, SEMANA_SANTA, REF_DESPUES]

# ─────────────────────────────────────────────────────────────────
# ORÍGENES  (aeropuertos con vuelos directos habituales a AGP)
# ─────────────────────────────────────────────────────────────────
ORIGENES = [
    # España
    {"iata": "MAD", "ciudad": "Madrid"},
    {"iata": "BCN", "ciudad": "Barcelona"},
    {"iata": "BIO", "ciudad": "Bilbao"},
    {"iata": "VLC", "ciudad": "Valencia"},
    {"iata": "SVQ", "ciudad": "Sevilla"},
    {"iata": "ZAZ", "ciudad": "Zaragoza"},
    # Europa
    {"iata": "LHR", "ciudad": "Londres Heathrow"},
    {"iata": "LGW", "ciudad": "Londres Gatwick"},
    {"iata": "CDG", "ciudad": "París"},
    {"iata": "AMS", "ciudad": "Ámsterdam"},
    {"iata": "FRA", "ciudad": "Frankfurt"},
    {"iata": "DUS", "ciudad": "Düsseldorf"},
    {"iata": "BRU", "ciudad": "Bruselas"},
    {"iata": "MXP", "ciudad": "Milán"},
    {"iata": "ZRH", "ciudad": "Zúrich"},
]

DESTINO = "AGP"   # Aeropuerto de Málaga-Costa del Sol

# ─────────────────────────────────────────────────────────────────
# PARÁMETROS DE BÚSQUEDA
# ─────────────────────────────────────────────────────────────────
ADULTOS           = 1
CLASE_CABINA      = "ECONOMY"
MAX_RESULTADOS    = 5    # ofertas por búsqueda (1-250, cuanto menor más rápido)
PAUSA_ENTRE_CALLS = 0.5  # segundos entre llamadas (respeta rate limit gratuito)


# ─────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────

def fechas_en_periodo(inicio: date, fin: date) -> list[date]:
    """Genera todas las fechas entre inicio y fin (inclusive)."""
    delta = (fin - inicio).days
    return [inicio + timedelta(days=i) for i in range(delta + 1)]


def buscar_precio_minimo(
    amadeus: Client,
    origen: str,
    fecha: date,
) -> dict | None:
    """
    Llama a Flight Offers Search y devuelve el vuelo más barato
    para la ruta origen→AGP en la fecha dada.

    Returns:
        dict con precio, moneda, duración y escalas, o None si no hay resultados.
    """
    try:
        response = amadeus.shopping.flight_offers_search.get(
            originLocationCode=origen,
            destinationLocationCode=DESTINO,
            departureDate=fecha.isoformat(),
            adults=ADULTOS,
            travelClass=CLASE_CABINA,
            max=MAX_RESULTADOS,
            currencyCode="EUR",
            nonStop=False,
        )

        ofertas = response.data
        if not ofertas:
            return None

        # La API ya devuelve ordenado por precio ascendente
        mejor = ofertas[0]
        precio   = float(mejor["price"]["grandTotal"])
        moneda   = mejor["price"]["currency"]
        itinerario = mejor["itineraries"][0]
        duracion   = itinerario["duration"]           # ISO 8601 ej: "PT2H10M"
        escalas    = len(itinerario["segments"]) - 1  # 0 = vuelo directo

        return {
            "precio_eur":  precio,
            "moneda":      moneda,
            "duracion":    duracion,
            "escalas":     escalas,
        }

    except ResponseError as e:
        log.warning(f"   ⚠️  API error [{origen} → {DESTINO} {fecha}]: {e}")
        return None


# ─────────────────────────────────────────────────────────────────
# PIPELINE PRINCIPAL
# ─────────────────────────────────────────────────────────────────

def extraer_precios_vuelos() -> pd.DataFrame:
    """
    Itera sobre todos los orígenes y fechas de cada periodo,
    consulta la API de Amadeus y acumula los resultados.

    Returns:
        DataFrame con columnas:
        Periodo, Fecha, Origen_IATA, Origen_Ciudad,
        Destino, Precio_EUR, Duracion, Escalas
    """
    amadeus = Client(
        client_id=AMADEUS_KEY,
        client_secret=AMADEUS_SECRET,
        hostname="test",
        # hostname="test"  # ← descomenta si usas el entorno de pruebas
    )

    registros = []
    total_llamadas = sum(
        len(fechas_en_periodo(p["inicio"], p["fin"])) * len(ORIGENES)
        for p in PERIODOS
    )
    log.info(f"Total de búsquedas planificadas: {total_llamadas}")
    log.info("(Esto puede tardar varios minutos por el rate limit de la API gratuita)\n")

    llamada_n = 0
    for periodo in PERIODOS:
        fechas = fechas_en_periodo(periodo["inicio"], periodo["fin"])
        log.info(f"📅  Periodo: {periodo['label']}  ({fechas[0]} → {fechas[-1]})")

        for fecha, origen_info in iter_product(fechas, ORIGENES):
            llamada_n += 1
            origen_iata   = origen_info["iata"]
            origen_ciudad = origen_info["ciudad"]

            log.info(
                f"  [{llamada_n}/{total_llamadas}]  "
                f"{origen_iata} → {DESTINO}  {fecha}"
            )

            resultado = buscar_precio_minimo(amadeus, origen_iata, fecha)

            if resultado:
                registros.append({
                    "Periodo":       periodo["label"],
                    "Fecha":         fecha.isoformat(),
                    "Origen_IATA":   origen_iata,
                    "Origen_Ciudad": origen_ciudad,
                    "Destino":       DESTINO,
                    "Precio_EUR":    resultado["precio_eur"],
                    "Duracion":      resultado["duracion"],
                    "Escalas":       resultado["escalas"],
                })
            else:
                registros.append({
                    "Periodo":       periodo["label"],
                    "Fecha":         fecha.isoformat(),
                    "Origen_IATA":   origen_iata,
                    "Origen_Ciudad": origen_ciudad,
                    "Destino":       DESTINO,
                    "Precio_EUR":    None,
                    "Duracion":      None,
                    "Escalas":       None,
                })

            time.sleep(PAUSA_ENTRE_CALLS)

    df = pd.DataFrame(registros)
    df["Fecha"]      = pd.to_datetime(df["Fecha"])
    df["Precio_EUR"] = pd.to_numeric(df["Precio_EUR"], errors="coerce")
    df["Escalas"]    = pd.to_numeric(df["Escalas"],    errors="coerce")

    return df


# ─────────────────────────────────────────────────────────────────
# ANÁLISIS COMPARATIVO
# ─────────────────────────────────────────────────────────────────

def analisis_comparativo(df: pd.DataFrame) -> None:
    """Imprime un resumen estadístico por periodo y por origen."""

    print("\n" + "═" * 65)
    print("  COMPARATIVA DE PRECIOS  ✈️  → Málaga (AGP)")
    print("═" * 65)

    # 1. Resumen global por periodo
    resumen = (
        df.dropna(subset=["Precio_EUR"])
        .groupby("Periodo")["Precio_EUR"]
        .agg(
            Vuelos="count",
            Precio_Min="min",
            Precio_Medio="mean",
            Precio_Mediana="median",
            Precio_Max="max",
        )
        .round(2)
    )
    print("\n📊  Resumen por periodo:\n")
    print(resumen.to_string())

    # 2. Incremento Semana Santa vs referencias
    periodos_precios = (
        df.dropna(subset=["Precio_EUR"])
        .groupby("Periodo")["Precio_EUR"]
        .median()
    )

    ss_label     = SEMANA_SANTA["label"]
    antes_label  = REF_ANTES["label"]
    despues_label= REF_DESPUES["label"]

    if ss_label in periodos_precios and antes_label in periodos_precios:
        inc_antes = (
            (periodos_precios[ss_label] - periodos_precios[antes_label])
            / periodos_precios[antes_label] * 100
        )
        print(f"\n📈  Incremento SS vs mes anterior:  {inc_antes:+.1f}%")

    if ss_label in periodos_precios and despues_label in periodos_precios:
        inc_despues = (
            (periodos_precios[ss_label] - periodos_precios[despues_label])
            / periodos_precios[despues_label] * 100
        )
        print(f"📈  Incremento SS vs mes posterior: {inc_despues:+.1f}%")

    # 3. Top 5 rutas más caras en Semana Santa
    print("\n🔴  Top 5 rutas más caras en Semana Santa:\n")
    top_caras = (
        df[df["Periodo"] == ss_label]
        .dropna(subset=["Precio_EUR"])
        .groupby(["Origen_IATA", "Origen_Ciudad"])["Precio_EUR"]
        .median()
        .sort_values(ascending=False)
        .head(5)
        .reset_index()
    )
    print(top_caras.to_string(index=False))

    # 4. Top 5 rutas más baratas en Semana Santa
    print("\n🟢  Top 5 rutas más baratas en Semana Santa:\n")
    top_baratas = (
        df[df["Periodo"] == ss_label]
        .dropna(subset=["Precio_EUR"])
        .groupby(["Origen_IATA", "Origen_Ciudad"])["Precio_EUR"]
        .median()
        .sort_values(ascending=True)
        .head(5)
        .reset_index()
    )
    print(top_baratas.to_string(index=False))

    print("\n" + "═" * 65)


# ─────────────────────────────────────────────────────────────────
# EJECUCIÓN
# ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    log.info("🚀  Iniciando extracción de precios de vuelos a Málaga...")

    df = extraer_precios_vuelos()

    # Informe de nulos
    nulos = df["Precio_EUR"].isna().sum()
    total = len(df)
    log.info(f"\n✅  Extracción completada: {total} registros ({nulos} sin precio)")

    # Análisis comparativo
    analisis_comparativo(df)

    # Exportar CSV
    output = "vuelos_semana_santa_malaga.csv"
    df.to_csv(output, index=False, encoding="utf-8-sig")
    log.info(f"💾  Datos exportados a: {output}")

    # Vista previa del DataFrame
    pd.set_option("display.float_format", "{:,.2f}".format)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 120)
    print("\n📋  Vista previa del DataFrame:\n")
    print(df.head(20).to_string(index=False))