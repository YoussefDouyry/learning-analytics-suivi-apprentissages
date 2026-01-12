import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import pearsonr

# -----------------------------
# CONFIG
# -----------------------------
st.set_page_config(page_title="Learning Analytics - Suivi des Apprentissages", layout="wide")

# st.title("📊 Learning Analytics – Suivi des Apprentissages")
st.markdown(
    """
    <h1 style="
        font-size: 2.4rem;
        line-height: 1.2;
        margin-bottom: 0.2em;
        margin-top: 0.8em;
    ">
        📊 Learning Analytics – Suivi des Apprentissages
    </h1>
    """,
    unsafe_allow_html=True
)


st.caption("Dashboard interactif destiné aux responsables pédagogiques : suivi, alerte précoce et aide à la décision.")

# -----------------------------
# STYLE (petit CSS léger)
# -----------------------------
st.markdown(
    """
    <style>
    .block-container { padding-top: 1rem; padding-bottom: 2rem; }
    div[data-testid="metric-container"] { 
        border: 1px solid rgba(49, 51, 63, 0.2); 
        padding: 12px; border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# -----------------------------
# CHARGEMENT DES DONNÉES
# -----------------------------
@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df.sort_values(["student_id", "semaine"]).reset_index(drop=True)
    return df

df = load_data("donnees_apprentissages_50_etudiants_12_semaines.csv")

# -----------------------------
# SIDEBAR : FILTRES
# -----------------------------
st.sidebar.header("🎛️ Paramètres")

students = sorted(df["student_id"].unique().tolist())
selected_students = st.sidebar.multiselect(
    "Étudiants",
    options=students,
    default=students
)

weeks = sorted(df["semaine"].unique().tolist())
week_min, week_max = st.sidebar.select_slider(
    "Période (semaines)",
    options=weeks,
    value=(weeks[0], weeks[-1])
)

# Seuils (éditables)
st.sidebar.markdown("---")
st.sidebar.subheader("🚦 Seuils de risque (ajustables)")
seuil_note = st.sidebar.number_input("Note moyenne < ", value=10.0, step=0.5)
seuil_abs = st.sidebar.number_input("Absences totales ≥ ", value=10, step=1)
seuil_temps = st.sidebar.number_input("Temps connexion moyen < (minutes)", value=180, step=10)
seuil_devoirs = st.sidebar.number_input("Devoirs rendus moyenne <  % ", value=60, step=5)
# seuil_prog = st.sidebar.number_input("Progression moyenne < ", value=0.0, step=0.5)

# Filtrage
df_f = df[
    (df["student_id"].isin(selected_students)) &
    (df["semaine"] >= week_min) &
    (df["semaine"] <= week_max)
].copy()

# -----------------------------
# CALCULS
# -----------------------------
df_f["progression_note"] = df_f.groupby("student_id")["note"].diff()

tableau = df_f.groupby("student_id").agg({
    "note": "mean",
    "temps_connexion": "mean",
    "absences": "sum",
    "devoir_rendu": "mean",
    "progression_note": "mean"
}).rename(columns={
    "note": "note_moyenne",
    "temps_connexion": "temps_connexion_moyen",
    "absences": "absences_totales",
    "devoir_rendu": "taux_devoirs",
    "progression_note": "progression_moyenne"
})

tableau["taux_devoirs"] = tableau["taux_devoirs"] * 100

# Score de risque
tableau["risque"] = 0
tableau.loc[tableau["note_moyenne"] < seuil_note, "risque"] += 1
tableau.loc[tableau["absences_totales"] >= seuil_abs, "risque"] += 1
tableau.loc[tableau["temps_connexion_moyen"] < seuil_temps, "risque"] += 1
tableau.loc[tableau["taux_devoirs"] < seuil_devoirs, "risque"] += 1
# tableau.loc[tableau["progression_moyenne"] < seuil_prog, "risque"] += 1

def profil(score: int) -> str:
    if score == 4:
        return "🔴 À risque"
    elif score >= 2 and score <= 3:
        return "🟡 Sous surveillance"
    else:
        return "🟢 Faible risque"

tableau["profil"] = tableau["risque"].apply(profil)
st.sidebar.markdown("---")
st.sidebar.subheader("🎯 Filtrer par profil de risque")

profil_options = ["🟢 Faible risque", "🟡 Sous surveillance", "🔴 À risque"]

profil_selection = st.sidebar.multiselect(
    "Profils à afficher",
    options=profil_options,
    default=profil_options
)


# Tri décisionnel
tableau_sorted = tableau.sort_values(["risque", "note_moyenne"], ascending=[False, True])

# Corrélations (classe sur sélection)
def safe_pearson(x, y):
    if len(x) < 3 or x.nunique() < 2 or y.nunique() < 2:
        return None, None
    return pearsonr(x, y)

corr_temps_note, p_temps = safe_pearson(df_f["temps_connexion"], df_f["note"])
corr_abs_note, p_abs = safe_pearson(df_f["absences"], df_f["note"])

# -----------------------------
# SECTION 1 : KPIs
# -----------------------------
st.subheader("🧭 Indicateurs clés (vue d’ensemble)")

col1, col2, col3, col4, col5 = st.columns(5)

note_moy = df_f["note"].mean()
abs_total = df_f["absences"].sum()
temps_moy = df_f["temps_connexion"].mean()
taux_dev = df_f["devoir_rendu"].mean() * 100
nb_risque = (tableau_sorted["profil"] == "🔴 À risque").sum()

col1.metric("📌 Note moyenne", f"{note_moy:.2f}/20")
col2.metric("🧾 Absences totales", f"{abs_total}")
col3.metric("⏱️ Connexion moyenne", f"{temps_moy:.0f} min")
col4.metric("📝 Devoirs rendus", f"{taux_dev:.0f}%")
col5.metric("🚨 Étudiants à risque", f"{nb_risque}")

st.info(
    "Lecture pédagogique : un risque de décrochage est souvent associé à une baisse des notes, "
    "une hausse des absences, une baisse de l’activité sur la plateforme et une progression négative."
)

st.markdown("---")

# -----------------------------
# SECTION 2 : Évolution des notes
# -----------------------------
st.subheader("📈 Suivi des performances (évolution des notes)")

fig1 = plt.figure()
for s in df_f["student_id"].unique():
    data = df_f[df_f["student_id"] == s]
    plt.plot(data["semaine"], data["note"], marker="o", label=s)
plt.xlabel("Semaine")
plt.ylabel("Note")
plt.title("Évolution des notes par étudiant")
plt.legend()
st.pyplot(fig1)

st.caption("Interprétation : une baisse continue ou une chute brutale peut indiquer une difficulté d’apprentissage à traiter rapidement.")

st.markdown("---")

# -----------------------------
# SECTION 3 : Corrélations (expliquées)
# -----------------------------
st.subheader("🔗 Relations entre engagement et performance")

c1, c2 = st.columns(2)

with c1:
    st.markdown("### ⏱️ Temps de connexion ↔ Note")
    if corr_temps_note is None:
        st.warning("Pas assez de données pour calculer la corrélation sur la sélection actuelle.")
    else:
        st.write(f"**Corrélation (r)** : {corr_temps_note:.3f}")
        st.write(f"**p-value** : {p_temps:.2e}")
        st.caption("Interprétation : r proche de +1 signifie que l’engagement numérique est associé à de meilleures notes (relation fiable si p < 0.05).")

with c2:
    st.markdown("### 🧾 Absences ↔ Note")
    if corr_abs_note is None:
        st.warning("Pas assez de données pour calculer la corrélation sur la sélection actuelle.")
    else:
        st.write(f"**Corrélation (r)** : {corr_abs_note:.3f}")
        st.write(f"**p-value** : {p_abs:.2e}")
        st.caption("Interprétation : r proche de -1 signifie que plus il y a d’absences, plus les notes baissent (relation fiable si p < 0.05).")

st.markdown("---")

# -----------------------------
# SECTION 4 : Graphique risque (bar chart)
# -----------------------------
st.subheader("🚦 Niveau de risque par étudiant")
tableau_risque = tableau_sorted[tableau_sorted["risque"] >= 1]

# fig2 = plt.figure(figsize=(12, 5))
# plt.bar(tableau_sorted.index.astype(str),tableau_risque["risque"])
# plt.xlabel("Étudiant")
# plt.ylabel("Score de risque (2 à 4)")
# plt.title("Score de risque par étudiant")
# st.pyplot(fig2)


fig2 = plt.figure(figsize=(12, 5))
plt.bar(tableau_risque.index.astype(str), tableau_risque["risque"])
plt.xlabel("Étudiant")
plt.ylabel("Score de risque (1 à 4)")
plt.title("Score de risque par étudiant ")
plt.xticks(rotation=90)
st.pyplot(fig2)




st.caption("Plus le score est élevé, plus l’étudiant cumule des signaux d’alerte (notes faibles, absences, faible connexion, progression négative).")

st.markdown("---")

# -----------------------------
# SECTION 5 : Tableau décisionnel + Download
# -----------------------------
st.subheader("📋 Tableau décisionnel (pour action pédagogique)")

cols_to_show = [
    "profil", "risque",
    "note_moyenne", "progression_moyenne",
    "absences_totales", "temps_connexion_moyen", "taux_devoirs"
]
tableau_filtre = tableau_sorted[
    tableau_sorted["profil"].isin(profil_selection)
]

# st.dataframe(tableau_sorted[cols_to_show], use_container_width=True)
st.dataframe(
    tableau_filtre[[
        "profil",
        "risque",
        "note_moyenne",
        "progression_moyenne",
        "absences_totales",
        "temps_connexion_moyen",
        "taux_devoirs"
    ]],
    use_container_width=True
)

# Bouton téléchargement CSV
csv_data = tableau_sorted[cols_to_show].to_csv(index=True).encode("utf-8")
st.download_button(
    label="⬇️ Télécharger le tableau décisionnel (CSV)",
    data=csv_data,
    file_name="tableau_decisionnel_learning_analytics.csv",
    mime="text/csv"
)

st.markdown("---")

# -----------------------------
# SECTION 6 : Listes prioritaires
# -----------------------------
st.subheader("🎯 Listes prioritaires (interventions)")

a_risque = tableau_sorted[tableau_sorted["profil"] == "🔴 À risque"]
sous_surv = tableau_sorted[tableau_sorted["profil"] == "🟡 Sous surveillance"]

left, right = st.columns(2)

with left:
    st.markdown("### 🔴 À risque (intervention rapide)")
    if a_risque.empty:
        st.success("Aucun étudiant classé 'À risque' sur la période sélectionnée.")
    else:
        st.dataframe(a_risque[cols_to_show[1:]], use_container_width=True)

with right:
    st.markdown("### 🟡 Sous surveillance (prévention)")
    if sous_surv.empty:
        st.info("Aucun étudiant 'Sous surveillance' sur la période sélectionnée.")
    else:
        st.dataframe(sous_surv[cols_to_show[1:]], use_container_width=True)

st.markdown("---")

# -----------------------------
# SECTION 7 : Recommandations pédagogiques
# -----------------------------
st.subheader("🎓 Recommandations pédagogiques (aide à la décision)")

st.markdown(
    """
**Actions proposées selon le profil :**

- 🟢 **Faible risque** : maintien des pratiques, valorisation, autonomie progressive.
- 🟡 **Sous surveillance** : feedback individualisé, rappel d’organisation, mini-tutorat, suivi ponctuel.
- 🔴 **À risque** : entretien individuel, tutorat renforcé, plan de rattrapage, suivi hebdomadaire, adaptation des activités.

⚖️ **Éthique** : ces indicateurs sont une aide à la décision. Ils ne doivent pas stigmatiser les étudiants et doivent être complétés par un échange pédagogique.
"""
)

st.caption("Dashboard Streamlit – Learning Analytics")
