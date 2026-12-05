from datetime import timedelta

DOMAIN = "gasolineres_baix_emporda"
DEFAULT_STATIONS_FILE = "/config/stations.yaml"
UPDATE_INTERVAL = timedelta(minutes=30)

API_URL = (
    "https://sedeaplicaciones.minetur.gob.es/"
    "ServiciosRESTCarburantes/PreciosCarburantes/EstacionesTerrestres/"
)

FUEL_FIELDS = {
    "gasoleo_a": "Precio Gasoleo A",
    "gasolina_95_e5": "Precio Gasolina 95 E5",
}
