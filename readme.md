# Arbitrage Travail-Région (Hyper-Local)

## Présentation du Projet
Ce projet propose une application d'aide à la décision pour le télétravail en Île-de-France et en régions. 
L'objectif est d'indiquer aux salariés s'il est judicieux de se rendre au bureau ou de privilégier le télétravail en fonction du risque de saturation des transports en commun (météo, affluence de la gare, mouvements sociaux, type de jour).

---

## La Démarche Scientifique : Du Machine Learning à l'Algorithme Déterministe

Le projet a fait l'objet d'un pivot technique majeur durant sa conception pour garantir la fiabilité des prédictions.

**Le blocage des données (Machine Learning) :**
L'approche initiale visait à utiliser un modèle `RandomForestClassifier`. Cependant, les données en Open Data de la SNCF (ponctualité, régularité) ne sont fournies qu'à une échelle **mensuelle**. Il est mathématiquement impossible d'entraîner une IA à prédire des perturbations **journalières** (liées à la météo du jour ou à une grève ponctuelle) avec une cible mensuelle lissée.

**La Solution (Scoring Déterministe) :**
Nous avons remplacé la "boîte noire" de l'IA par un algorithme de scoring transparent et pondéré. Le système attribue des points de "stress" au réseau en temps réel selon des critères précis :
* Volume de précipitations et présence de neige.
* Vitesse du vent.
* Jour de la semaine (pénalisation des mardis/jeudis).
* Annonce de mouvements sociaux.
* Fréquence réelle de passage des trains dans la gare de départ ciblée.

---

## Fonctionnalités Clés
* **Géolocalisation Dynamique :** L'utilisateur saisit sa ville, l'API de Geocoding récupère les coordonnées GPS exactes.
* **Météo Hyper-Locale :** Appel à l'API Open-Meteo pour récupérer les prévisions précises de la zone de départ.
* **Évaluation Instantanée :** Affichage d'un verdict clair (🟢 Bureau, 🟠 Télétravail Conseillé, 🔴 Télétravail Fortement Recommandé).
* **Tableaux de Bord :** Visualisation de la tendance sur les 7 prochains jours et estimation de l'affluence horaire.

---

## Stack Technique
* **Langage :** Python 3
* **Interface Web :** Streamlit
* **Manipulation de données :** Pandas, Numpy
* **APIs externes :** Open-Meteo (Forecast & Geocoding), API Jours Fériés (Gouv.fr)

---

## Architecture du Projet

```text
├── app.py 
├── data/
│   └── referentiel_gares.csv 
└── readme.md

## Comment lancer le projet en local

1. Assurez-vous d'avoir Python installé.
2. Installez les dépendances requises :
   ```bash
   pip install pandas scikit-learn streamlit requests
   ```
3. Lancer l'application :
   ```bash
   py -m streamlit run app.py
   ```