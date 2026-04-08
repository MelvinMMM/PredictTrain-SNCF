# Arbitrage Télétravail

Une application web interactive développée avec Streamlit pour aider les navetteurs quotidiens et les travailleurs longue distance à prendre la meilleure décision : **aller au bureau ou poser une journée de télétravail / RTT.**

L'outil croise des données historiques de la SNCF avec des prévisions météorologiques en temps réel pour fournir une recommandation fiable et hyper-locale.

---

## Fonctionnalités

* **Double Environnement :** Prise en charge des trajets longue distance (TGV National) et des trajets pendulaires franciliens (Transilien & RER).
* **Algorithme de Recommandation :** Calcul d'un "score de saturation" qui évalue le risque du trajet (🔴 Télétravail Fortement Recommandé, 🟠 Télétravail Conseillé, 🟢 Allez au Bureau).
* **Météo Intelligente et Géolocalisée :** Déduction automatique de la ville à partir du nom de la gare de départ et récupération des conditions météo (pluie, neige, vent) via l'API Open-Meteo.
* **Tableau de Bord Analytique :** * TGV : Taux d'annulation, ponctualité moyenne, et graphique de répartition historique des causes de retard.
  * Transilien/RER : Courbe d'évolution temporelle de la ponctualité selon la ligne empruntée.
* **Gestion des Aléas :** Pondération spécifique pour les mouvements sociaux (grèves), les jours fériés, et l'affluence inhérente au jour de la semaine (lundi vs vendredi).

---

## Prérequis et Installation

**1. Cloner ou télécharger le dépôt**

**2. Installer les dépendances Python**
L'application requiert les bibliothèques suivantes :
```bash
pip install streamlit pandas requests numpy altair
```

**3. Récupérer les jeux de données**
Le projet nécessite les données historiques de la SNCF. Si le dossier data/ est vide, lancez simplement le script de récupération automatique qui se connectera aux API Open Data de la SNCF :

```bash
python recuperation.py
```

**4. Lancer l'application**
```bash
streamlit run app.py
```

---

## Arborescence du Projet

```text
C:\Users\melvi\Documents\DECODE\Machine Learning\Projet
├── app.py                  
├── recuperation.py         
├── data/                   
│   ├── ponctualite-mensuelle-transilien.csv
│   ├── referentiel_gares.csv
│   └── regularite-mensuelle-tgv-aqst.csv
└── readme.md
```
## Sources de Données

L'application repose sur le croisement de données publiques et d'API en temps réel :

### 1. SNCF Open Data (Fichiers CSV)

* **Régularité mensuelle TGV par liaisons (AQST) :** Analyse historique des retards, annulations et causes de retards sur les axes nationaux.
* **Ponctualité mensuelle Transilien :** Historique de performance par ligne (RER et trains de banlieue) depuis 2013.
* **Fréquentation en gares :** Utilisée pour calculer le score de saturation en fonction de l'affluence habituelle de la gare de départ.

### 2. API Externes (Temps Réel)

* **Open-Meteo API :** `Geocoding` : Conversion du nom de la gare en coordonnées GPS.
* **API Jours Fériés (Gouvernement) :** Identification automatique des jours fériés en France métropolitaine pour ajuster les prédictions d'affluence.