import requests
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
import joblib # NOUVEAU : L'outil pour sauvegarder le cerveau de l'IA !

print("🚀 DÉMARRAGE DU PIPELINE DE MACHINE LEARNING...")

# 1. MÉTÉO & JOURS FÉRIÉS
print("⏳ Récupération de l'historique Météo & Jours Fériés...")
reponse_meteo = requests.get("https://archive-api.open-meteo.com/v1/archive?latitude=48.8566&longitude=2.3522&start_date=2021-01-01&end_date=2023-12-31&daily=temperature_2m_max,precipitation_sum,snowfall_sum,wind_speed_10m_max&timezone=Europe%2FParis")
df_meteo = pd.DataFrame(reponse_meteo.json()['daily'])
df_meteo['time'] = pd.to_datetime(df_meteo['time'])
df_meteo = df_meteo.rename(columns={'time': 'Date', 'temperature_2m_max': 'Temp_Max_C', 'precipitation_sum': 'Pluie_mm', 'snowfall_sum': 'Neige_cm', 'wind_speed_10m_max': 'Vent_Max_kmh'})

reponse_feries = requests.get("https://calendrier.api.gouv.fr/jours-feries/metropole.json")
jours_feries_dict = reponse_feries.json() if reponse_feries.status_code == 200 else {}
df_meteo['Est_Ferie'] = df_meteo['Date'].astype(str).isin(jours_feries_dict.keys()).astype(int)

# 2. FEATURE ENGINEERING AVANCÉ
print("🧠 Création des variables complexes...")
df_final = df_meteo.copy()
df_final['Mois'] = df_final['Date'].dt.month
df_final['Jour_Index'] = df_final['Date'].dt.dayofweek

def calculer_climat_mois(mois):
    if mois in [10, 11, 12, 5]: return 1.5
    elif mois in [1, 2, 3, 4]: return 1.0
    else: return 0.5
df_final['Facteur_Climat'] = df_final['Mois'].apply(calculer_climat_mois)

np.random.seed(42)
def generer_greve(row):
    if row['Jour_Index'] in [1, 3] and row['Facteur_Climat'] == 1.5:
        return np.random.choice([0, 1], p=[0.90, 0.10])
    return 0
df_final['Alerte_Greve'] = df_final.apply(generer_greve, axis=1)

df_final['Taille_Gare_Annuelle'] = np.random.randint(10000, 40000000, size=len(df_final))

# 3. LE SCORING (Version Pro-Télétravail)
def calculer_charge(row):
    if row['Est_Ferie'] == 1: return 0.10
    if row['Jour_Index'] > 4: return 0.30
    if row['Jour_Index'] == 1: return 1.25
    return 1.00
df_final['Charge_Jour'] = df_final.apply(calculer_charge, axis=1)

df_final['Score_Foule'] = (df_final['Charge_Jour'] * 30) + ((df_final['Taille_Gare_Annuelle'] / 40000000) * 20)

# NOUVEAU BAREME MÉTÉO (Beaucoup plus sévère !)
df_final['Score_Meteo'] = 0
# La neige = Panique totale
df_final.loc[df_final['Neige_cm'] > 0, 'Score_Meteo'] += 40 
# Petite pluie (2 à 10 mm) = C'est chiant, on pénalise un peu
df_final.loc[(df_final['Pluie_mm'] > 2) & (df_final['Pluie_mm'] <= 10), 'Score_Meteo'] += 15 
# Grosse pluie (> 10 mm) = On reste à la maison
df_final.loc[df_final['Pluie_mm'] > 10, 'Score_Meteo'] += 35 
# Vent
df_final.loc[df_final['Vent_Max_kmh'] > 50, 'Score_Meteo'] += 15 
df_final.loc[df_final['Vent_Max_kmh'] > 80, 'Score_Meteo'] += 30 

df_final['Score_Saturation'] = df_final['Score_Foule'] + df_final['Score_Meteo'] + (df_final['Alerte_Greve'] * 40)
df_final['Score_Saturation'] = df_final['Score_Saturation'].clip(upper=100).astype(int)

# NOUVEAUX SEUILS (Plus faciles à atteindre pour avoir du télétravail)
def recommandation(score):
    if score >= 70: return "🔴 Télétravail Fortement Recommandé" # Avant c'était 80
    elif score >= 50: return "🟠 Télétravail Conseillé" # Avant c'était 60
    else: return "🟢 Allez au Bureau"
df_final['Recommandation'] = df_final['Score_Saturation'].apply(recommandation)

# 4. ENTRAÎNEMENT DE L'IA (Niveau Perfection)
print("🤖 Entraînement de l'IA...")
variables_X = ['Mois', 'Jour_Index', 'Temp_Max_C', 'Pluie_mm', 'Neige_cm', 'Vent_Max_kmh', 'Alerte_Greve', 'Est_Ferie', 'Taille_Gare_Annuelle']

# On clone BEAUCOUP plus les jours critiques (x100) pour forcer l'IA à être ultra précise
jours_critiques = df_final[df_final['Recommandation'] != '🟢 Allez au Bureau']
df_train_balance = pd.concat([df_final] + [jours_critiques] * 100, ignore_index=True)

# 200 arbres de décision au lieu de 100
modele_ia = RandomForestClassifier(n_estimators=200, random_state=42, class_weight='balanced')
modele_ia.fit(df_train_balance[variables_X], df_train_balance['Recommandation'])

print("✅ Modèle entraîné à la perfection !")

# 5. EXPORTATION DU CERVEAU (.pkl)
joblib.dump(modele_ia, "data/modele_sncf.pkl")
print("💾 Cerveau de l'IA sauvegardé dans 'data/modele_sncf.pkl' !")