from datetime import timedelta

DOMAIN = "gasolineres_baix_emporda"
DEFAULT_STATIONS_FILE = "/config/stations.yaml"
UPDATE_INTERVAL = timedelta(hours=1)

# Public CSV maintained by Gasolina hoy, sourced from the MITECO Geoportal.
DATA_URL = "https://preciosgasolina.es/datos/gasolineras-hoy.csv"
DATA_ATTRIBUTION = (
    "Fuente: Gasolina hoy (preciosgasolina.es), con datos del Ministerio "
    "para la Transición Ecológica y el Reto Demográfico (Geoportal de Gasolineras)."
)
DATA_URL_INFO = "https://preciosgasolina.es/datos/"

FUEL_FIELDS = {
    "gasoleo_a": "Precio Gasoleo A",
    "gasolina_95_e5": "Precio Gasolina 95",
}

FUEL_LABELS = {
    "gasoleo_a": "Gasóleo A",
    "gasolina_95_e5": "Gasolina 95",
}
