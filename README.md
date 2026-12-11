# Vélib' : profils de remplissage bureaux / résidentiel / gares

## Auteurs
- ANDORFER-HIRSCH Yann
- DOUSSET Arthur

## Prérequis
Compte Onyxia (service VSCode-pyspark avec persistance), `kubectl` dans le service, Python 3 (`boto3 requests pandas pyarrow matplotlib`), compte GitHub.

## Dataset
- Nom : flux GBFS Vélib' Métropole (open data), `station_status.json` et `station_information.json`
- URL : https://velib-metropole-opendata.smovengo.cloud/opendata/Velib_Metropole/
- Licence : Open Database License (ODbL)
- Téléchargé du 26/11/2026 au 10/12/2026 (relevé toutes les 15 min, 90 stations, 364 relevés)
- Taille brute : 1,564 Mo

## Problématique
Les stations Vélib' proches de quartiers de bureaux et celles proches de quartiers résidentiels ont-elles des profils de remplissage inversés au cours de la journée ? Quelles stations sont le plus souvent vides ou pleines ? Résultats exploratoires : 364 relevés sur 1 304 attendus (pannes documentées dans le rapport).

## Chemins S3
- Brut : `s3://user-y-andorfer-hirsch-ece/velib_project/raw/`
- Traité : `s3://user-y-andorfer-hirsch-ece/velib_project/processed/` (`clean/`, `hourly_by_zone/`, `station_tension/`)

## Reproduction
1. Service VSCode-pyspark sur Onyxia, cloner ce dépôt dans `~/work`, `pip install --user boto3 requests pandas pyarrow matplotlib`.
2. Coller le bloc « Mon compte > Connexion au stockage » dans `.env` (non versionné), puis : `source .env; unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN; export AWS_PROFILE=default BUCKET=<votre-bucket>`
3. Stations : `python src/select_stations.py` (liste figée dans `src/stations_info.json`, à copier dans `raw/`).
4. Collecte : `./src/refresh_secret.sh && kubectl create configmap velib-collect --from-file=src/collect.py && kubectl apply -f k8s/velib-cronjob.yaml`. Les clés S3 expirent après ~12 h : relancer `refresh_secret.sh`. Arrêt : `kubectl patch cronjob velib-collect -p '{"spec":{"suspend":true}}'`.
5. Suivi : `./src/healthcheck.sh`, `python src/gaps.py`, `python src/quality.py`.
6. Traitement : `python src/process.py` ; vérification : `python src/verify.py` ; mesures : `python src/measure.py`.
7. Sans accès au bucket : `sample/` contient une journée de relevés.
