import pandas as pd
import numpy as np
import requests
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, ConfusionMatrixDisplay

reponse_meteo = requests.get("https://archive-api.open-meteo.com/v1/archive?latitude=48.8566&longitude=2.3522&start_date=2021-01-01&end_date=2023-12-31&daily=temperature_2m_max,precipitation_sum,snowfall_sum,wind_speed_10m_max&timezone=Europe%2FParis")
df_meteo = pd.DataFrame(reponse_meteo.json()['daily'])
df_meteo['time'] = pd.to_datetime(df_meteo['time'])
df_meteo = df_meteo.rename(columns={'time': 'Date', 'temperature_2m_max': 'Temp_Max_C', 'precipitation_sum': 'Pluie_mm', 'snowfall_sum': 'Neige_cm', 'wind_speed_10m_max': 'Vent_Max_kmh'})

reponse_feries = requests.get("https://calendrier.api.gouv.fr/jours-feries/metropole.json")
jours_feries_dict = reponse_feries.json() if reponse_feries.status_code == 200 else {}
df_meteo['Est_Ferie'] = df_meteo['Date'].astype(str).isin(jours_feries_dict.keys()).astype(int)

df_gares = pd.read_csv("data/referentiel_gares.csv")
frequences_reelles = df_gares['Frequence_Passages'].values

df_final = df_meteo.copy()
df_final['Mois'] = df_final['Date'].dt.month
df_final['Jour_Index'] = df_final['Date'].dt.dayofweek
df_final['Frequence_Passages'] = np.random.choice(frequences_reelles, size=len(df_final))
df_final['Alerte_Greve'] = np.random.choice([0, 1], size=len(df_final), p=[0.95, 0.05])

def definir_label_reel(row):
    score = 0
    if row['Neige_cm'] > 0: score += 50
    if row['Pluie_mm'] > 10: score += 30
    if row['Alerte_Greve'] == 1: score += 40
    if row['Jour_Index'] == 1: score += 20
    if row['Frequence_Passages'] > np.percentile(frequences_reelles, 75): score += 15
    
    if score >= 70: return "🔴"
    if score >= 40: return "🟠"
    return "🟢"

df_final['Target'] = df_final.apply(definir_label_reel, axis=1)

variables_X = ['Mois', 'Jour_Index', 'Temp_Max_C', 'Pluie_mm', 'Neige_cm', 'Vent_Max_kmh', 'Alerte_Greve', 'Est_Ferie', 'Frequence_Passages']

X_train, X_test, y_train, y_test = train_test_split(
    df_final[variables_X], 
    df_final['Target'], 
    test_size=0.2, 
    random_state=42, 
    stratify=df_final['Target']
)

modele_eval = RandomForestClassifier(n_estimators=100, max_depth=10, class_weight='balanced', random_state=42)
modele_eval.fit(X_train, y_train)

y_pred = modele_eval.predict(X_test)

cm = confusion_matrix(y_test, y_pred, labels=["🟢", "🟠", "🔴"])
disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=["🟢", "🟠", "🔴"])

disp.plot(cmap=plt.cm.Blues)
plt.title("Matrice de Confusion sur les données de Test")
plt.show()