import streamlit as st
import pandas as pd
import requests
import datetime
import numpy as np
import altair as alt

st.set_page_config(page_title="Mon Trajet, Mon Choix", page_icon="🚆", layout="wide")

@st.cache_data
def charger_donnees_tgv():
    try:
        df = pd.read_csv("data/regularite-mensuelle-tgv-aqst.csv", sep=";")
        gares = sorted(df['Gare de départ'].dropna().unique().tolist())
        return df, gares
    except FileNotFoundError:
        st.error("Fichier regularite-mensuelle-tgv-aqst.csv introuvable.")
        st.stop()

@st.cache_data
def charger_donnees_transilien():
    try:
        df_gares = pd.read_csv("data/referentiel_gares.csv")
        gares = df_gares['Gare'].dropna().unique().tolist()
        gares.sort()
        seuil = np.percentile(df_gares['Frequence_Passages'].dropna(), 75)
        
        df_lignes = pd.read_csv("data/ponctualite-mensuelle-transilien.csv", sep=";")
        lignes = sorted(df_lignes['Nom de la ligne'].dropna().unique().tolist())
        
        return df_gares, gares, seuil, df_lignes, lignes
    except FileNotFoundError:
        st.error("Fichier referentiel_gares.csv ou ponctualite-mensuelle-transilien.csv introuvable.")
        st.stop()

def extraire_ville(nom_gare):
    nom = str(nom_gare).upper().replace("-", " ")
    if "CHARLES DE GAULLE" in nom or "CDG" in nom: return "Roissy-en-France"
    if "ORLY" in nom: return "Orly"
    if "MARNE LA VALLEE" in nom or "CHESSY" in nom: return "Chessy"
    if "MASSY" in nom: return "Massy"
    if nom.startswith("PARIS"): return "Paris"
    if nom.startswith("LYON"): return "Lyon"
    if nom.startswith("MARSEILLE"): return "Marseille"
    if nom.startswith("BORDEAUX"): return "Bordeaux"
    if nom.startswith("LILLE"): return "Lille"
    if nom.startswith("AEROPORT") or nom.startswith("AÉROPORT"): return "Paris"
    mots = nom.split()
    if len(mots) > 1 and mots[0] in ["LE", "LA", "LES", "SAINT", "ST"]:
        return f"{mots[0].capitalize()} {mots[1].capitalize()}"
    return mots[0].capitalize()

def trouver_coordonnees(lieu):
    url = f"https://geocoding-api.open-meteo.com/v1/search?name={lieu}&count=1&language=fr&format=json"
    reponse = requests.get(url)
    if reponse.status_code == 200 and 'results' in reponse.json() and len(reponse.json()['results']) > 0:
        res = reponse.json()['results'][0]
        return res['latitude'], res['longitude'], res['name']
    return None, None, None

def verifier_jour_ferie(date_str, annee):
    url = f"https://calendrier.api.gouv.fr/jours-feries/metropole/{annee}.json"
    reponse = requests.get(url)
    if reponse.status_code == 200:
        return 1 if date_str in reponse.json() else 0
    return 0

def calculer_score_commun(neige, pluie, vent, greve, jour_index):
    score = 0
    if neige > 0: score += 50
    score += int(pluie * 3)
    if vent > 40: score += int((vent - 40) / 2)
    if greve: score += 40
    poids_jours = {0: 10, 1: 20, 2: 5, 3: 15, 4: -10, 5: -20, 6: -30}
    score += poids_jours.get(jour_index, 0)
    return score

def obtenir_label(score):
    if score >= 70: return "🔴 Télétravail Fortement Recommandé"
    if score >= 40: return "🟠 Télétravail Conseillé"
    return "🟢 Allez au Bureau"

mode = st.sidebar.radio("Navigation", ["🚄 TGV (National)", "🚆 Transilien / RER (Île-de-France)"])
st.sidebar.markdown("---")

if mode == "🚄 TGV (National)":
    st.title("Arbitrage Télétravail : Réseau TGV")
    df_tgv, gares_tgv = charger_donnees_tgv()
    
    gare_depart = st.sidebar.selectbox("Gare de départ :", options=gares_tgv)
    gares_arrivee = sorted(df_tgv[df_tgv['Gare de départ'] == gare_depart]["Gare d'arrivée"].dropna().unique().tolist())
    gare_arrivee = st.sidebar.selectbox("Gare d'arrivée :", options=gares_arrivee)
    
    ville_saisie = st.sidebar.text_input("Ville pour météo :", value=extraire_ville(gare_depart))
    date_choisie = st.sidebar.date_input("Date du trajet :", value=datetime.date.today())
    greve = st.sidebar.checkbox("Mouvement social annoncé ?")
    
    if st.button("Analyser le trajet TGV", use_container_width=True):
        lat, lon, nom = trouver_coordonnees(ville_saisie)
        if not lat:
            st.error("Ville introuvable.")
            st.stop()
            
        date_str = date_choisie.strftime("%Y-%m-%d")
        url_meteo = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=temperature_2m_max,precipitation_sum,snowfall_sum,wind_speed_10m_max&timezone=Europe%2FParis&start_date={date_str}&end_date={date_str}&models=meteofrance_seamless"
        resp = requests.get(url_meteo).json()
        
        if 'daily' in resp and 'temperature_2m_max' in resp['daily'] and len(resp['daily']['temperature_2m_max']) > 0:
            temp = resp['daily']['temperature_2m_max'][0] or 15.0
            pluie = resp['daily']['precipitation_sum'][0] or 0.0
            neige = resp['daily']['snowfall_sum'][0] or 0.0
            vent = resp['daily']['wind_speed_10m_max'][0] or 10.0
            source = "Météo-France"
            aff_temp, aff_pluie, aff_neige, aff_vent = f"{temp} °C", f"{pluie} mm", f"{neige} cm", f"{vent} km/h"
        else:
            temp, pluie, neige, vent = 15.0, 0.0, 0.0, 10.0
            source = "Indisponible (> 14 jours)"
            aff_temp, aff_pluie, aff_neige, aff_vent = "N/A", "N/A", "N/A", "N/A"
            st.warning("Météo hors délai. Calcul basé sur l'historique, calendrier et grèves.")

        st.markdown(f"**Lieu :** {nom} ({source})")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Temp. Max", aff_temp)
        c2.metric("Pluie", aff_pluie)
        c3.metric("Neige", aff_neige)
        c4.metric("Vent", aff_vent)

        score = calculer_score_commun(neige, pluie, vent, greve, date_choisie.weekday())
        st.markdown("---")
        res = obtenir_label(max(0, score))
        if "🔴" in res: st.error(res)
        elif "🟠" in res: st.warning(res)
        else: st.success(res)
        
        df_t = df_tgv[(df_tgv['Gare de départ'] == gare_depart) & (df_tgv["Gare d'arrivée"] == gare_arrivee)]
        if not df_t.empty:
            st.markdown("---")
            st.subheader("📊 Profil de Risque Historique")
            t_prevus = df_t['Nombre de circulations prévues'].sum()
            t_annules = df_t['Nombre de trains annulés'].sum()
            tx_ann = (t_annules / t_prevus * 100) if t_prevus > 0 else 0
            
            t_retardes = df_t["Nombre de trains en retard à l'arrivée"].sum()
            t_ayant_circule = t_prevus - t_annules
            ponctualite = ((t_ayant_circule - t_retardes) / t_ayant_circule * 100) if t_ayant_circule > 0 else 0
            
            retard = df_t["Retard moyen de tous les trains à l'arrivée"].mean()
            
            ca, cb, cc, cd = st.columns(4)
            ca.metric("Trains annulés", f"{t_annules}")
            cb.metric("Taux d'annulation", f"{tx_ann:.2f} %")
            cc.metric("Ponctualité", f"{ponctualite:.2f} %")
            cd.metric("Retard moyen", f"{retard:.1f} min")
            
            causes = {
                "Causes externes": df_t['Prct retard pour causes externes'].mean(),
                "Infrastructure": df_t['Prct retard pour cause infrastructure'].mean(),
                "Gestion trafic": df_t['Prct retard pour cause gestion trafic'].mean(),
                "Matériel roulant": df_t['Prct retard pour cause matériel roulant'].mean(),
                "Gestion en gare": df_t['Prct retard pour cause gestion en gare et réutilisation de matériel'].mean(),
                "Affluence": df_t['Prct retard pour cause prise en compte voyageurs (affluence, gestions PSH, correspondances)'].mean()
            }
            
            df_causes = pd.DataFrame(list(causes.items()), columns=["Cause", "Pourcentage"])
            
            graphique = alt.Chart(df_causes).mark_bar(color='#7EC8E3').encode(
                x=alt.X('Cause:N', axis=alt.Axis(labelAngle=0), title=None),
                y=alt.Y('Pourcentage:Q', title=None)
            ).properties(height=350)
            
            st.altair_chart(graphique, use_container_width=True)

elif mode == "🚆 Transilien / RER (Île-de-France)":
    st.title("Arbitrage Télétravail : Transilien & RER")
    df_trans, gares_trans, seuil_freq, df_lignes, lignes_trans = charger_donnees_transilien()
    
    gare_saisie = st.sidebar.selectbox("1. Gare de départ :", options=gares_trans)
    ligne_saisie = st.sidebar.selectbox("2. Ligne empruntée :", options=lignes_trans)
    ville_saisie = st.sidebar.text_input("3. Ville pour la météo :", value=extraire_ville(gare_saisie))
    
    date_choisie = st.sidebar.date_input("Date du trajet :", value=datetime.date.today())
    greve = st.sidebar.checkbox("Mouvement social annoncé ?")
    
    if st.button("Analyser le trajet", use_container_width=True):
        lat, lon, nom = trouver_coordonnees(ville_saisie)
        if not lat:
            st.error("Ville introuvable.")
            st.stop()
            
        freq_gare = df_trans[df_trans['Gare'] == gare_saisie]['Frequence_Passages'].values[0] if not df_trans[df_trans['Gare'] == gare_saisie].empty else 0
        date_str = date_choisie.strftime("%Y-%m-%d")
        
        if verifier_jour_ferie(date_str, date_choisie.year):
            st.info("Jour férié : transports globalement vides.")
            
        url_meteo = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=temperature_2m_max,precipitation_sum,snowfall_sum,wind_speed_10m_max&timezone=Europe%2FParis&start_date={date_str}&end_date={date_str}&models=meteofrance_seamless"
        resp = requests.get(url_meteo).json()
        
        if 'daily' in resp and 'temperature_2m_max' in resp['daily'] and len(resp['daily']['temperature_2m_max']) > 0:
            temp = resp['daily']['temperature_2m_max'][0] or 15.0
            pluie = resp['daily']['precipitation_sum'][0] or 0.0
            neige = resp['daily']['snowfall_sum'][0] or 0.0
            vent = resp['daily']['wind_speed_10m_max'][0] or 10.0
            source = "Météo-France"
            aff_temp, aff_pluie, aff_neige, aff_vent = f"{temp} °C", f"{pluie} mm", f"{neige} cm", f"{vent} km/h"
        else:
            temp, pluie, neige, vent = 15.0, 0.0, 0.0, 10.0
            source = "Indisponible (> 14 jours)"
            aff_temp, aff_pluie, aff_neige, aff_vent = "N/A", "N/A", "N/A", "N/A"
            st.warning("Météo hors délai. Calcul basé sur l'affluence de la gare, calendrier et grèves.")

        st.markdown(f"**Lieu :** {nom} ({source}) | **Gare :** {gare_saisie} | **Ligne :** {ligne_saisie}")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Temp. Max", aff_temp)
        c2.metric("Pluie", aff_pluie)
        c3.metric("Neige", aff_neige)
        c4.metric("Vent", aff_vent)

        score = calculer_score_commun(neige, pluie, vent, greve, date_choisie.weekday())
        if freq_gare > seuil_freq: score += 15
        
        st.markdown("---")
        res = obtenir_label(max(0, score))
        if "🔴" in res: st.error(res)
        elif "🟠" in res: st.warning(res)
        else: st.success(res)

        df_l = df_lignes[df_lignes['Nom de la ligne'] == ligne_saisie].copy()
        if not df_l.empty:
            st.markdown("---")
            st.subheader(f"📊 Historique de la {ligne_saisie}")
            
            df_l['Date'] = pd.to_datetime(df_l['Date'])
            df_l = df_l.sort_values('Date')
            
            ponctualite_moyenne = df_l['Taux de ponctualité'].mean()
            st.metric("Ponctualité moyenne historique", f"{ponctualite_moyenne:.2f} %")
            
            df_graph = df_l.set_index('Date')['Taux de ponctualité']
            st.line_chart(df_graph)