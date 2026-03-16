import streamlit as st
import pandas as pd
import requests
import datetime
import joblib

st.set_page_config(page_title="Mon Trajet, Mon Choix", page_icon="🚆", layout="centered")
st.title("🚆 Arbitrage Travail-Région (Hyper-Local)")

# ==========================================
# 1. CHARGEMENT DE L'IA ET DES GARES
# ==========================================
@st.cache_resource
def charger_ia_et_donnees():
    try:
        modele = joblib.load("data/modele_sncf.pkl")
    except FileNotFoundError:
        st.error("❌ Fichier 'modele_sncf.pkl' introuvable. Lance main.py d'abord !")
        st.stop()
        
    try:
        df_gares = pd.read_csv("data/frequentation-gares.csv", sep=';')
        liste_gares = df_gares['Nom de la gare'].dropna().unique().tolist()
        liste_gares.sort()
    except:
        df_gares = None
        liste_gares = ["Paris Gare de Lyon", "Paris Gare du Nord"]
        
    return modele, df_gares, liste_gares

modele_ia, df_gares, liste_gares = charger_ia_et_donnees()

# ==========================================
# APIs : GÉOLOCALISATION ET FÉRIÉS
# ==========================================
def trouver_coordonnees(lieu):
    url = f"https://geocoding-api.open-meteo.com/v1/search?name={lieu}&count=1&language=fr&format=json"
    reponse = requests.get(url)
    if reponse.status_code == 200 and 'results' in reponse.json() and len(reponse.json()['results']) > 0:
        res = reponse.json()['results'][0]
        return res['latitude'], res['longitude'], res['name'], res.get('admin1', '')
    return None, None, None, None

def verifier_jour_ferie(date_str, annee):
    url = f"https://calendrier.api.gouv.fr/jours-feries/metropole/{annee}.json"
    reponse = requests.get(url)
    if reponse.status_code == 200:
        return 1 if date_str in reponse.json() else 0
    return 0

# ==========================================
# INTERFACE UTILISATEUR
# ==========================================
st.sidebar.header("📍 Ma Localisation")
ville_saisie = st.sidebar.text_input("1. Ville (pour la météo) :", value="Paris")
gare_saisie = st.sidebar.selectbox("2. Gare SNCF de départ :", options=liste_gares)

st.sidebar.markdown("---")
st.sidebar.header("📅 Planification")
aujourd_hui = datetime.date.today()

# NOUVEAU : On débloque le calendrier jusqu'à 1 an à l'avance !
date_max = aujourd_hui + datetime.timedelta(days=365)
date_choisie = st.sidebar.date_input("Date du trajet :", value=aujourd_hui, min_value=aujourd_hui, max_value=date_max)

greve = st.sidebar.checkbox("⚠️ Un mouvement social est-il annoncé ?")

# ==========================================
# ANALYSE ET VERDICT
# ==========================================
if st.button("Lancer l'analyse hyper-locale 🚀", use_container_width=True):
    date_str = date_choisie.strftime("%Y-%m-%d")
    
    with st.spinner(f"Analyse en cours pour {gare_saisie}..."):
        
        # 1. Check Taille de la GARE
        taille_gare = 5000000
        if df_gares is not None:
            data_gare = df_gares[df_gares['Nom de la gare'] == gare_saisie]
            if not data_gare.empty:
                taille_gare = data_gare['Total Voyageurs 2023'].values[0]

        # 2. Check Jour Férié
        est_ferie = verifier_jour_ferie(date_str, date_choisie.year)
        if est_ferie == 1:
            st.info("🎉 **Bonne nouvelle :** C'est un jour férié ! Les transports seront globalement vides.")
        
        # 3. Check Météo avec SÉCURITÉ LONG TERME
        lat, lon, nom_officiel, region = trouver_coordonnees(ville_saisie)
        if lat is None:
            st.error(f"❌ Impossible de trouver la ville '{ville_saisie}' sur le GPS.")
            st.stop()
            
        url_meteo = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=temperature_2m_max,precipitation_sum,snowfall_sum,wind_speed_10m_max&timezone=Europe%2FParis&start_date={date_str}&end_date={date_str}&models=meteofrance_seamless"
        reponse_meteo = requests.get(url_meteo).json()

        # LE SYSTÈME DE SECOURS (Si la météo est introuvable ou trop lointaine)
        if 'daily' in reponse_meteo and 'temperature_2m_max' in reponse_meteo['daily'] and len(reponse_meteo['daily']['temperature_2m_max']) > 0:
            temp_max = reponse_meteo['daily']['temperature_2m_max'][0]
            pluie = reponse_meteo['daily']['precipitation_sum'][0]
            neige = reponse_meteo['daily']['snowfall_sum'][0]
            vent = reponse_meteo['daily']['wind_speed_10m_max'][0]
            source_meteo = "Météo-France"
        else:
            # Paramètres neutres pour forcer l'IA à juger uniquement sur l'affluence/grève
            temp_max = 15.0
            pluie = 0.0
            neige = 0.0
            vent = 10.0
            source_meteo = "Météo Standard (Prévision trop lointaine)"
            st.warning("⚠️ **Date lointaine :** Aucune météo précise disponible. L'IA évalue le risque uniquement sur la base de l'affluence historique et des éventuelles grèves.")

        st.markdown(f"**📍 Météo :** {nom_officiel} ({source_meteo}) | **🚉 Gare :** {gare_saisie} *(~{int(taille_gare):,} voyageurs/an)*")
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Temp. Max", f"{temp_max} °C")
        col2.metric("Pluie Cumulée", f"{pluie} mm")
        col3.metric("Neige", f"{neige} cm")
        col4.metric("Vent", f"{vent} km/h")

        # 4. PRÉDICTION IA
        input_data = pd.DataFrame([[date_choisie.month, date_choisie.weekday(), temp_max, pluie, neige, vent, int(greve), est_ferie, taille_gare]], 
                                  columns=['Mois', 'Jour_Index', 'Temp_Max_C', 'Pluie_mm', 'Neige_cm', 'Vent_Max_kmh', 'Alerte_Greve', 'Est_Ferie', 'Taille_Gare_Annuelle'])
        
        prediction = modele_ia.predict(input_data)[0]
        
        st.markdown("---")
        if "🔴" in prediction:
            st.error(f"### {prediction}\nLa taille de cette gare combinée aux conditions prévues annonce une saturation certaine.")
        elif "🟠" in prediction:
            st.warning(f"### {prediction}\nDes perturbations sont probables. Privilégiez le télétravail si possible.")
        else:
            st.success(f"### {prediction}\nLes indicateurs sont au vert. Bon trajet !")