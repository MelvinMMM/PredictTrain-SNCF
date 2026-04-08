import os
import pandas as pd
import requests

def telecharger_fichier(url, chemin_destination):
    print(f"Téléchargement de {chemin_destination}...")
    reponse = requests.get(url)
    reponse.raise_for_status()
    with open(chemin_destination, 'wb') as f:
        f.write(reponse.content)
    print("-> Fichier téléchargé avec succès !")

# S'assurer que le dossier data existe
if not os.path.exists("data"):
    os.makedirs("data")

# 1. Téléchargement direct du dataset Transilien
url_transilien = "https://ressources.data.sncf.com/api/explore/v2.1/catalog/datasets/ponctualite-mensuelle-transilien/exports/csv?lang=fr&timezone=Europe%2FParis&use_labels=true&delimiter=%3B"
telecharger_fichier(url_transilien, "data/ponctualite-mensuelle-transilien.csv")

# 2. Reconstitution du référentiel Gares
url_freq = "https://ressources.data.sncf.com/api/explore/v2.1/catalog/datasets/frequentation-gares/exports/csv?lang=fr&timezone=Europe%2FParis&use_labels=true&delimiter=%3B"
fichier_temp = "data/temp_frequentation.csv"
telecharger_fichier(url_freq, fichier_temp)

print("Reconstruction de referentiel_gares.csv...")
df_freq = pd.read_csv(fichier_temp, sep=";")

# On cherche la colonne des voyageurs la plus récente
col_voyageurs = [col for col in df_freq.columns if "Total Voyageurs" in col][-1]

# On crée le fichier exact dont l'application a besoin
df_gares = pd.DataFrame()
df_gares['Gare'] = df_freq['Nom de la gare']
df_gares['Frequence_Passages'] = df_freq[col_voyageurs]

# Nettoyage et sauvegarde
df_gares = df_gares.dropna().drop_duplicates(subset=['Gare'])
df_gares.to_csv("data/referentiel_gares.csv", index=False)

# On supprime le fichier lourd temporaire
os.remove(fichier_temp)
print("-> referentiel_gares.csv recréé avec succès !")
print("\n✅ C'est bon, ton dossier data est réparé. Tu peux relancer app.py !")