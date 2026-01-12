import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import pearsonr

df = pd.read_csv("donnees_apprentissages.csv")
df.head(21)
df['note'].describe()


moyennes_notes = df.groupby("student_id")["note"].mean()
moyennes_notes

plt.figure()
for student in df['student_id'].unique():
    data = df[df['student_id'] == student]
    plt.plot(data['semaine'], data['note'], marker='o', label=student)

plt.xlabel("Semaine")
plt.ylabel("Note")
plt.title("Évolution des notes par étudiant")
plt.legend()
plt.show()

engagement = df.groupby("student_id")["temps_connexion"].mean()
engagement

absences = df.groupby("student_id")["absences"].sum()
absences

devoirs = df.groupby("student_id")["devoir_rendu"].mean()*100
devoirs

synthese = df.groupby("student_id").agg({
    "note": "mean",
    "temps_connexion": "mean",
    "absences": "sum",
    "devoir_rendu": "mean"
})

synthese.rename(columns={
    "note": "note_moyenne",
    "temps_connexion": "temps_connexion_moyen",
    "absences": "absences_totales",
    "devoir_rendu": "taux_devoirs"
    ""
}, inplace=True)

synthese["taux_devoirs"] *= 100
synthese

corr_temps_note, p_value_temps_note = pearsonr(
    df['temps_connexion'],
    df['note']
)

print(corr_temps_note, p_value_temps_note)

corr_abs_note, p_value_abs_note = pearsonr(
    df['absences'],
    df['note']
)
corr_abs_note, p_value_abs_note 

df['progression_note'] = df.groupby('student_id')['note'].diff()
df[['student_id','progression_note']]

progression_moyenne = df.groupby('student_id')['progression_note'].mean()
progression_moyenne


tableau_final = df.groupby("student_id").agg({
    "note": "mean",
    "temps_connexion": "mean",
    "absences": "sum",
    "devoir_rendu": "mean"
})

tableau_final.rename(columns={
    "note": "note_moyenne",
    "temps_connexion": "temps_connexion_moyen",
    "absences": "absences_totales",
    "devoir_rendu": "taux_devoirs"
    ""
}, inplace=True)

tableau_final['progression_moyenne'] = df.groupby('student_id')['progression_note'].mean()
tableau_final['risque'] = 0

tableau_final.loc[tableau_final['note_moyenne'] < 10, 'risque'] += 1
tableau_final.loc[tableau_final['absences_totales'] >= 3, 'risque'] += 1
tableau_final.loc[tableau_final['temps_connexion_moyen'] < 100, 'risque'] += 1
tableau_final.loc[tableau_final['progression_moyenne'] < 0, 'risque'] += 1

tableau_final