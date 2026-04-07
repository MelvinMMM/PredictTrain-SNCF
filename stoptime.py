import pandas as pd

def creer_referentiel_gares(chemin_frequence, chemin_stops, chemin_export):
    df_freq = pd.read_csv(chemin_frequence)
    df_stops = pd.read_csv(chemin_stops, usecols=['stop_id', 'stop_name'])
    
    df_merged = pd.merge(df_freq, df_stops, on='stop_id', how='left')
    
    df_final = df_merged.groupby('stop_name', as_index=False).agg({'nombre_passages_total': 'sum'})
    df_final = df_final.sort_values(by='nombre_passages_total', ascending=False)
    
    df_final = df_final.rename(columns={'stop_name': 'Gare', 'nombre_passages_total': 'Frequence_Passages'})
    
    df_final.to_csv(chemin_export, index=False)

if __name__ == "__main__":
    creer_referentiel_gares(
        "data/frequence_gares_agregee.csv",
        "data/transilien-gtfs/stops.txt",
        "data/referentiel_gares.csv"
    )