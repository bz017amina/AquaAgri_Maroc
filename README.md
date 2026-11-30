# 💧 AquaAgri-Maroc : Assistant Analytique IA & Pipeline Data Hydrologique

**AquaAgri-Maroc** est une plateforme data et d'intelligence artificielle dédiée au suivi des ressources hydriques et pluviométriques au Maroc. Le projet combine un pipeline de données moderne sur Google Cloud Platform (GCP) avec un assistant conversationnel propulsé par **Google ADK (`gemini-flash-lite-latest`)** et le protocole **MCP (Model Context Protocol)** pour interroger les données en langage naturel.

![Architecture AquaAgri-Maroc](images/00_capture_architecture_projet.jpg)

---

##  1. Problématique

Face au stress hydrique structurel et à la variabilité climatique au Maroc, le suivi précis du taux de remplissage des barrages et des déficits pluviométriques par station est crucial pour la gestion de l'eau et la planification agricole.

Cependant, les données publiques disponibles sur les portails Open Data sont souvent fragmentées, brutes et difficiles à exploiter rapidement par des décideurs ou des analystes non techniques :
* **Complexité technique** : Nécessité de maîtriser le SQL et la structure des tables pour extraire des indicateurs clés.
* **Manque de synthèse immédiate** : Difficulté à croiser rapidement l'évolution des réserves des barrages et les anomalies pluviométriques régionales.
* **Risque d'hallucination des LLM classiques** : Un modèle de langage généraliste ne dispose pas d'un accès fiable, sécurisé et à jour aux données hydrologiques nationales.

**Solution proposée :** Automatiser l'ingestion et la modélisation des données hydrologiques vers une couche analytique propre (Gold), puis exposer ces indicateurs à un **Agent IA spécialisé** capable de répondre avec précision, sans hallucination et en lecture seule.

---

##  2. Questions Métier (Cas d'Usage)

L'architecture et les modèles analytiques (`aquaagri_marts`) ont été conçus pour répondre directement aux questions opérationnelles suivantes :

###  Suivi des Barrages (`rpt_dam_latest`, `mart_dam_status`)
1. *Quel est l'état actuel des réserves d'eau et le taux de remplissage des principaux barrages du Maroc ?*
2. *Quels sont les barrages en situation critique (taux de remplissage inférieur à un seuil donné) ?*
3. *Quelle est l'évolution des volumes stockés par bassin hydraulique ?*

###  Pluviométrie & Sécheresse (`rpt_station_deficit`)
4. *Quelles stations météorologiques enregistrent les déficits pluviométriques les plus importants par rapport à la normale saisonnière ?*
5. *Comment se répartissent les précipitations cumulées selon les zones agricoles ?*
6. *Quelles régions nécessitent une vigilance accrue pour l'irrigation agricole ?*

---

##  3. Source de Données

Les données proviennent des portails **Open Data Maroc** accessibles via l'**API CKAN** :
* **Format d'origine** : Fichiers structurés (CSV / JSON) exposés via les endpoints API CKAN.
* **Périmètre des données** :
  * Relevés journaliers et périodiques des barrages (capacité normale, réserve actuelle, taux de remplissage, bassin hydraulique).
  * Relevés pluviométriques des stations météorologiques (cumul annuel, moyenne historique, écart/déficit pluviométrique).

---

##  4. Architecture Globale

```text
[ API CKAN (Open Data) ]
          │
          ▼  (Ingestion orchestrée par Cloud Composer / Airflow)
[ Cloud Storage (GCS) ]  ──►  Couche Raw / Landing
          │
          ▼  (Chargement & Transformations dbt)
[ BigQuery (aquaagri_marts - Gold) ]
          │
          ▼  (Accès lecture seule sécurisé)
[ Serveur MCP (Python) ]  ◄──►  [ Agent ADK (gemini-flash-lite-latest) ]
                                            │
                                            ▼
                                 [ Interface Streamlit (Chat) ]
```

---

##  5. Étapes de Réalisation du Projet

### Étape 1 : Ingestion & Orchestration (CKAN API → GCS via Airflow)
* Développement des scripts d'extraction interrogeant l'API CKAN pour récupérer les derniers jeux de données hydrologiques et pluviométriques.
* Stockage brut des fichiers dans **Google Cloud Storage (GCS)**.
* Orchestration et planification des pipelines via **Cloud Composer (Apache Airflow)**.

### Étape 2 : Modélisation & Transformation Data (BigQuery + dbt)
* Chargement des données brutes dans **BigQuery**.
* Nettoyage, standardisation des schémas et création des modèles analytiques avec **dbt** vers le dataset Gold (`aquaagri_marts`) :
  * `rpt_dam_latest` : Dernier état consolidé de chaque barrage.
  * `rpt_station_deficit` : Calcul des déficits pluviométriques par station.

### Étape 3 : Création du Serveur MCP (Outils Analytiques)
* Développement d'un serveur **Model Context Protocol (MCP)** en Python offrant un accès strictement en **lecture seule** à BigQuery.
* Exposition d'outils dédiés à l'agent :
  * `list_gold_tables` : Lister les tables disponibles dans la couche Gold.
  * `inspect_table_schema` : Inspecter les colonnes et types de données.
  * `run_readonly_query` : Exécuter des requêtes SQL `SELECT` sécurisées.

### Étape 4 : Développement de l'Agent IA (Google ADK)
* Configuration de l'agent analytique avec **Google Agent Development Kit (ADK)** et le modèle **`gemini-flash-lite-latest`**.
* Rédaction des instructions système (guardrails) pour garantir que l'agent :
  * Utilise systématiquement les outils MCP pour fonder ses réponses sur les vraies données.
  * Refuse poliment toute question hors périmètre ou tentative de modification de base de données.

### Étape 5 : Interface Utilisateur (Streamlit)
* Développement d'une interface conversationnelle simple et intuitive avec **Streamlit**.
* Connexion en temps réel entre le chat utilisateur, l'Agent ADK et le serveur MCP.

### Étape 6 : Intégration Continue (GitHub Actions)
* Workflow **AquaAgri CI** exécuté à chaque push sur la branche `main` (contrôle qualité du code avec `ruff`).

---

##  6. Démonstration & Captures d'Écran

### 1. Architecture du Projet
![Architecture AquaAgri-Maroc](images/00_capture_architecture_projet.jpg)

### 2. Orchestration & Ingestion (Cloud Composer / Airflow & GCS)
*Exécution du DAG Airflow d'ingestion depuis l'API CKAN vers Cloud Storage :*

![DAG Airflow Ingestion](images/09_capture_airflow_dag_ingestion.png)

*Fichiers bruts déposés dans le bucket Cloud Storage (GCS), couche Bronze :*

![Bucket GCS](images/08_capture_cloud_storage_bucket_bronze.png)

### 3. Transformation dbt & Couches Raw / Staging / Gold (BigQuery)
*DAG Airflow de transformation (`parse_bronze_to_raw` puis `dbt_build_silver_gold`) :*

![DAG Airflow Transformation](images/10_capture_airflow_dag_transformation.png)

*Dataset `aquaagri_raw` dans BigQuery :*

![BigQuery Raw](images/04_capture_bigquery_dataset_raw.png)

*Dataset `aquaagri_stg` dans BigQuery :*

![BigQuery Staging](images/05_capture_bigquery_dataset_stg.png)

*Tables Gold disponibles dans BigQuery (`aquaagri_marts`) :*

![BigQuery Gold Tables](images/06_capture_bigquery_dataset_marts.png)

*Vérification du nombre de lignes des tables Gold :*

![BigQuery Row Count](images/07_capture_bigquery_requete_row_count.png)

### 4. Interface Utilisateur Streamlit (Assistant IA)
*Exemple de question métier sur les barrages :*

![Chat Streamlit Barrages](images/02_capture_agent_noms_barrages.png)

*Exemple de question sur les bassins hydrologiques et les débits :*

![Chat Streamlit Bassins et Débits](images/01_capture_agent_barrages_bassins_debits.png)

*Test des garde-fous (refus de questions hors sujet) :*

![Test Garde-fous Agent](images/03_capture_agent_questions_hors_sujet.png)

### 5. Intégration Continue (GitHub Actions)
*Workflow AquaAgri CI exécuté avec succès sur `main` :*

![GitHub Actions CI](images/11_capture_github_actions_ci.png)

---

## ⚙️ 7. Installation et Lancement Local

```bash
# 1. Activer l'environnement virtuel
source aquaagri_env/bin/activate

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Configurer les variables d'environnement (.env)
# GOOGLE_API_KEY=...
# GCP_PROJECT_ID=...
# BQ_GOLD_DATASET=aquaagri_marts

# 4. Lancer l'application Streamlit
streamlit run app.py
```