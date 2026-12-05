# Gasolineres Baix Empordà

Integració personalitzada de Home Assistant per consultar els preus dels carburants de les estacions de servei publicades pel MITECO.

## Instal·lació

Instal·la **Gasolineres Baix Empordà** des de HACS i reinicia Home Assistant. Després ves a **Configuració → Dispositius i serveis → Afegeix integració**, cerca *Gasolineres Baix Empordà* i segueix l'assistent.

## Configuració

1. Cerca per marca, municipi, carretera o adreça.
2. Selecciona l'estació de servei dels resultats.
3. Selecciona el carburant disponible.

Per afegir o eliminar sensors més endavant, obre la integració i prem **Configura**. Pots afegir diversos carburants d'una mateixa estació sense duplicar-ne el dispositiu.

Les dades es consulten al servei oficial del MITECO i s'actualitzen cada 30 minuts. Els preus s'expressen en euros per litre.

## Migració des de la configuració YAML anterior

Si ja tenies la versió anterior configurada amb el domini gasolineres_baix_emporda i el fitxer stations.yaml, la integració intenta importar automàticament els sensors en iniciar Home Assistant. Comprova que els sensors apareguin després de l'actualització. Quan la migració estigui confirmada, ja podràs retirar la configuració YAML antiga i el fitxer stations.yaml.

## Fonts

- [Servei REST de Preus de Carburants del MITECO](https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburantes/PreciosCarburantes/EstacionesTerrestres/)
