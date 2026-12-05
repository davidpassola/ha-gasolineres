# Gasolineres Baix Empordà

Integració personalitzada de Home Assistant per consultar preus de carburants de les estacions configurades a partir del servei REST públic del Ministeri per a la Transició Ecològica (MITECO).

## Instal·lació amb HACS

1. A HACS, obre **Integracions**.
2. Obre el menú de tres punts i selecciona **Repositoris personalitzats**.
3. Afegeix `davidpassola/ha-gasolineres-baix-emporda` com a integració.
4. Instal·la **Gasolineres Baix Empordà** i reinicia Home Assistant.
5. Copia el fitxer `stations.yaml` del repositori a `/config/stations.yaml`.

## Configuració

Afegeix una plataforma a la secció `sensor:` de `configuration.yaml`:

```yaml
sensor:
  - platform: gasolineres_baix_emporda
    stations_file: /config/stations.yaml
```

Si ja tens altres sensors YAML, integra aquesta plataforma a la llista existent; no creïs una segona clau `sensor:`.

El fitxer `stations.yaml` conté una llista de sensors. Cada entrada necessita:

- `name`: nom de l'entitat a Home Assistant.
- `station_name`: nom comú de la gasolinera (per agrupar els sensors com un únic dispositiu).
- `station_id`: identificador oficial IDEESS de l'estació.
- `fuel`: `gasoleo_a` o `gasolina_95_e5`.

Els tres sensors inicials ja estan definits al fitxer de mostra. Els noms estan preparats perquè Home Assistant generi els identificadors d'entitat sol·licitats. Si ja existeixen entitats amb aquests identificadors, revisa el registre d'entitats per evitar conflictes.

## Dades i actualització

- Font: servei REST públic de preus de carburants del MITECO.
- Consulta cada 30 minuts.
- Preus en euros per litre.
- Si falla una consulta, Home Assistant conserva l'últim valor conegut i marca la plataforma com a no actualitzada fins que la consulta torni a funcionar.

## Releases

Quan es puja un tag amb format `vX.Y.Z`, GitHub Actions crea automàticament una release. HACS pot instal·lar les versions publicades.

Exemple: `v0.1.0`.

## Desenvolupament

Les contribucions es proposen mitjançant Pull Requests cap a `main`. Les comprovacions de Ruff s'executen automàticament a cada PR.
