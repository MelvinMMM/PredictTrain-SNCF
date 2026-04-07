import streamlit as st
import pandas as pd
import requests
import datetime
import numpy as np

st.set_page_config(page_title="Mon Trajet, Mon Choix", page_icon="🚆", layout="centered")
st.title("Arbitrage Travail-Région (Hyper-Local)")

@st.cache_resource
def charger_donnees():
    try:
        df_gares = pd.read_csv("data/referentiel_gares.csv")
        liste_gares = df_gares['Gare'].dropna().unique().tolist()
        liste_gares.sort()
        seuil_frequence = np.percentile(df_gares['Frequence_Passages'].dropna(), 75)
    except FileNotFoundError:
        st.error("Fichier referentiel_gares.csv introuvable.")
        st.stop()
    return df_gares, liste_gares, seuil_frequence

df_gares, liste_gares, seuil_frequence = charger_donnees()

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

def calculer_score_saturation(neige, pluie, vent, greve, jour_index, freq_gare, seuil_freq):
    score = 0
    
    if neige > 0: 
        score += 50
        
    score += int(pluie * 3)
    
    if vent > 40: 
        score += int((vent - 40) / 2)
        
    if greve: 
        score += 40
        
    poids_jours = {0: 10, 1: 20, 2: 5, 3: 15, 4: -10, 5: -20, 6: -30}
    score += poids_jours.get(jour_index, 0)
    
    if freq_gare > seuil_freq: 
        score += 15
        
    return max(0, score)

def obtenir_label(score):
    if score >= 70: return "🔴 Télétravail Fortement Recommandé"
    if score >= 40: return "🟠 Télétravail Conseillé"
    return "🟢 Allez au Bureau"

st.sidebar.header("Ma Localisation")
ville_saisie = st.sidebar.text_input("1. Ville :", value="Paris")
gare_saisie = st.sidebar.selectbox("2. Gare SNCF :", options=liste_gares)

st.sidebar.markdown("---")
st.sidebar.header("Planification")
aujourd_hui = datetime.date.today()
date_max = aujourd_hui + datetime.timedelta(days=365)
date_choisie = st.sidebar.date_input("Date du trajet :", value=aujourd_hui, min_value=aujourd_hui, max_value=date_max)
greve = st.sidebar.checkbox("Mouvement social annoncé ?")

if st.button("Lancer l'analyse", use_container_width=True):
    date_str = date_choisie.strftime("%Y-%m-%d")
    date_fin_str = (date_choisie + datetime.timedelta(days=6)).strftime("%Y-%m-%d")
    jour_index = date_choisie.weekday()
    
    with st.spinner(f"Analyse pour {gare_saisie}..."):
        data_gare = df_gares[df_gares['Gare'] == gare_saisie]
        freq_gare = data_gare['Frequence_Passages'].values[0] if not data_gare.empty else 0

        est_ferie = verifier_jour_ferie(date_str, date_choisie.year)
        if est_ferie == 1:
            st.info("Jour férié : transports globalement vides.")
        
        lat, lon, nom_officiel, region = trouver_coordonnees(ville_saisie)
        if lat is None:
            st.error(f"Impossible de trouver '{ville_saisie}'.")
            st.stop()
            
        url_meteo = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=temperature_2m_max,precipitation_sum,snowfall_sum,wind_speed_10m_max&timezone=Europe%2FParis&start_date={date_str}&end_date={date_fin_str}&models=meteofrance_seamless"
        reponse_meteo = requests.get(url_meteo).json()

        if 'daily' in reponse_meteo and 'temperature_2m_max' in reponse_meteo['daily'] and len(reponse_meteo['daily']['temperature_2m_max']) > 0:
            temp_max = reponse_meteo['daily']['temperature_2m_max'][0]
            temp_max = temp_max if temp_max is not None else 15.0
            
            pluie = reponse_meteo['daily']['precipitation_sum'][0]
            pluie = pluie if pluie is not None else 0.0
            
            neige = reponse_meteo['daily']['snowfall_sum'][0]
            neige = neige if neige is not None else 0.0
            
            vent = reponse_meteo['daily']['wind_speed_10m_max'][0]
            vent = vent if vent is not None else 10.0
            
            source_meteo = "Météo-France"
            
            dates_prev = reponse_meteo['daily']['time']
            pluies_prev = [p if p is not None else 0 for p in reponse_meteo['daily']['precipitation_sum']]
            neiges_prev = [n if n is not None else 0 for n in reponse_meteo['daily']['snowfall_sum']]
            vents_prev = [v if v is not None else 10 for v in reponse_meteo['daily']['wind_speed_10m_max']]
        else:
            temp_max = 15.0
            pluie = 0.0
            neige = 0.0
            vent = 10.0
            source_meteo = "Défaut"
            dates_prev = [(date_choisie + datetime.timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
            pluies_prev = [0] * 7
            neiges_prev = [0] * 7
            vents_prev = [10] * 7
            st.warning("Météo introuvable. Évaluation basée sur l'affluence et les grèves.")

        st.markdown(f"**Météo :** {nom_officiel} ({source_meteo}) | **🚉 Gare :** {gare_saisie} *(Fréquence : {int(freq_gare)} passages)*")
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Temp. Max", f"{temp_max} °C")
        col2.metric("Pluie Cumulée", f"{pluie} mm")
        col3.metric("Neige", f"{neige} cm")
        col4.metric("Vent", f"{vent} km/h")

        score_jour = calculer_score_saturation(neige, pluie, vent, greve, jour_index, freq_gare, seuil_frequence)
        prediction = obtenir_label(score_jour)
        
        st.markdown("---")
        if "🔴" in prediction:
            st.error(f"### {prediction}")
        elif "🟠" in prediction:
            st.warning(f"### {prediction}")
        else:
            st.success(f"### {prediction}")

        st.markdown("---")
        st.subheader("📊 Tableau de bord d'affluence")
        
        scores_semaine = []
        jours_semaine = []
        for i, date_p in enumerate(dates_prev):
            date_obj = datetime.datetime.strptime(date_p, "%Y-%m-%d").date()
            j_index = date_obj.weekday()
            n = neiges_prev[i] if i < len(neiges_prev) else 0
            p = pluies_prev[i] if i < len(pluies_prev) else 0
            v = vents_prev[i] if i < len(vents_prev) else 10
            g = greve if i == 0 else False 
            s = calculer_score_saturation(n, p, v, g, j_index, freq_gare, seuil_frequence)
            scores_semaine.append(s)
            jours_semaine.append(date_obj.strftime("%d/%m"))
            
        df_semaine = pd.DataFrame({"Niveau de Risque": scores_semaine}, index=jours_semaine)
        
        heures = list(range(5, 24))
        base_frequentation = [5, 10, 30, 85, 70, 40, 30, 25, 20, 25, 35, 60, 90, 80, 50, 30, 20, 15, 5]
        facteur_gare = max(1, freq_gare / 1000)
        frequentation_lisse = [int(val * facteur_gare * (1 + score_jour/100)) for val in base_frequentation]
        
        df_heures = pd.DataFrame({"Affluence estimée": frequentation_lisse}, index=[f"{h}h" for h in heures])

        col_g, col_d = st.columns(2)
        with col_g:
            st.markdown("**Prévision sur 7 jours**")
            st.bar_chart(df_semaine)
        with col_d:
            st.markdown("**Courbe de saturation horaire (Jour J)**")
            st.line_chart(df_heures)