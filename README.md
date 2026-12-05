# Gasolineres Baix Empordà

Integració personalitzada de Home Assistant per consultar els preus dels carburants de les estacions de servei del Baix Empordà i de la resta de Catalunya.

## Instal·lació

Instal·la **Gasolineres Baix Empordà** des de HACS i reinicia Home Assistant. Després ves a **Configuració → Dispositius i serveis → Afegeix integració**, cerca *Gasolineres Baix Empordà* i segueix l'assistent.

## Configuració

1. Cerca per marca, municipi, carretera o adreça.
2. Selecciona l'estació de servei dels resultats.
3. Selecciona el carburant disponible.

Per afegir o eliminar sensors més endavant, obre la integració i prem **Configura**. Pots afegir diversos carburants d'una mateixa estació sense duplicar-ne el dispositiu.

## Font de dades

La integració descarrega el fitxer CSV públic de [Gasolina hoy](https://preciosgasolina.es/datos/), que conté les dades comunicades per les estacions al Ministeri per a la Transició Ecològica i el Repte Demogràfic (Geoportal de Gasolineres).

El fitxer inclou totes les estacions de l'Estat i s'actualitza dues vegades al dia, aproximadament a les 08:00 i a les 20:00. La integració el consulta cada hora. No són preus en temps real.

Si una descàrrega falla després d'haver obtingut dades correctament, la integració conserva l'última còpia vàlida i manté els sensors disponibles.

Les dades es publiquen amb llicència CC BY 4.0. Atribució: «Fuente: Gasolina hoy (preciosgasolina.es), con datos del Ministerio para la Transición Ecológica y el Reto Demográfico (Geoportal de Gasolineras).» La integració també exposa aquesta font i l'enllaç als atributs dels sensors.

Els preus s'expressen en euros per litre.

## Migració des de la configuració YAML anterior

Si ja tenies la versió anterior configurada amb el domini gasolineres_baix_emporda i el fitxer stations.yaml, la integració intenta importar automàticament els sensors en iniciar Home Assistant. Els identificadors IDEESS dels sensors es mantenen, de manera que no cal tornar-los a configurar. Comprova que els sensors apareguin després de l'actualització. Quan la migració estigui confirmada, ja podràs retirar la configuració YAML antiga i el fitxer stations.yaml.
