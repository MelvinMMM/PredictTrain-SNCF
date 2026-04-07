# L'Arbitrage Travail-Région : Prédiction de Saturation SNCF

## Présentation du Projet
Ce projet propose une application d'aide à la décision pour le télétravail. 
L'objectif est d'indiquer aux salariés ou aux DRH s'il est judicieux de se rendre au bureau ou de privilégier le télétravail en fonction du risque de saturation des transports (météo, affluence, mouvements sociaux).

---

## La Démarche Scientifique : Problèmes rencontrés et Solutions apportées

La construction de ce modèle prédictif n'a pas été linéaire. Nous avons dû faire face à la réalité des données Open Data et pivoter plusieurs fois pour obtenir un modèle robuste.

### Problème 1 : Des données SNCF "statiques" ou "annuelles"
**Ce que nous avons essayé :** Utiliser les fichiers bruts Open Data SNCF (fréquentation des gares, liste des chantiers, jours d'absence des agents) pour prédire des galères journalières.
**Le blocage :** Les données de fréquentation étaient des totaux annuels (ex: 1,5 million de voyageurs en 2023). Les chantiers n'avaient pas de date précise, et les absences n'incluaient pas les jours de grève.
**Notre Solution (Désagrégation Temporelle & Proxy) :** Nous avons transformé la donnée annuelle en donnée quotidienne estimée. Nous avons divisé le total annuel par 365, puis appliqué un "Poids Hebdomadaire" (ex: +25% de charge le mardi, -20% le vendredi pour effet télétravail) pour créer une variable de `Pression_Voyageurs`. Pour les grèves, nous avons généré une donnée synthétique basée sur la saisonnalité historique des mouvements sociaux en France (mois tendus + mardis/jeudis).

### Problème 2 : L'absence de données météorologiques
**Ce que nous avons essayé :** Trouver l'historique de la pluie et de la n eige sur le portail SNCF.
**Le blocage :** La SNCF ne fournit que des commentaires textuels ("retard dû à la neige") post-incident, ce qui est inutilisable pour de la prédiction future.
**Notre Solution (Enrichissement via API) :** Nous avons croisé nos données avec une source externe. Nous avons appelé l'API de données historiques `Open-Meteo` pour récupérer la température, la pluie, la neige et le vent au jour le jour pour alimenter notre modèle.

### Problème 3 : Le syndrome de "L'IA Paresseuse" (Classes Déséquilibrées)
**Ce que nous avons essayé :** Entraîner un algorithme *Random Forest* sur nos 1095 jours d'historique.
**Le blocage :** L'IA affichait 98% de précision, mais conseillait **toujours** d'aller au bureau, même les jours de tempête de neige ! Les jours critiques (Rouges/Oranges) étaient tellement rares (15 jours sur 1000) que l'IA refusait de prendre le risque de les prédire.
**Notre Solution (Oversampling) :** Nous avons artificiellement rééquilibré le jeu de données d'entraînement en isolant les jours critiques et en les "clonant" 50 fois. Forcée d'étudier ces cas, l'IA a finalement appris à repérer les combinaisons dangereuses (ex: Neige + Mardi = Télétravail).

### Problème 4 : Une Expérience Utilisateur (UX) trop rigide
**Ce que nous avons essayé :** Une liste déroulante avec les gares SNCF et une météo figée sur Paris.
**Le blocage :** Les gares RER (comme Le Vésinet ou Châtelet) étaient introuvables car gérées par la RATP, et un utilisateur de province recevait la météo parisienne.
**Notre Solution (Géolocalisation Dynamique) :** Nous avons remplacé la liste par un moteur de recherche libre couplé à une API de *Geocoding*. L'utilisateur tape sa ville ("Le Vésinet", "Tarbes"), l'API trouve les coordonnées GPS exactes, puis interroge les satellites météo pour cette zone précise avant de soumettre les chiffres à l'IA.

---

## Stack Technique
* **Langage :** Python
* **Manipulation de données :** Pandas, Numpy
* **Machine Learning :** Scikit-Learn (`RandomForestClassifier`)
* **Interface Web :** Streamlit
* **APIs externes :** Open-Meteo (Historique, Forecast & Geocoding)

---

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