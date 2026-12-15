import pandas as pd 
import seaborn as sns
import matplotlib.pyplot as plt

sns.set_theme(style="whitegrid", palette="deep")

# Was ist in den daten enthalten? Head ausgeben lassen und bisschen schauen
df = pd.read_csv("../data/Unfallschwerpunkte_Mannheim_2026-12-02.csv")
print(df.head())

# Man sieht die Daten sind in Cluster eingeteilt, was sind diese Cluster, bzw. wo liegen die, welches Gebiet grenzen sie ein? 



# Ausgeben der Top 10 Unfallhotspots 
plt.figure(figsize=(12, 6))

top10 = df.nlargest(10, "Unfaelle")

sns.barplot(
    data=top10,
    x="Unfälle",
    y=top10["cluster"].astype(str),
    hue="Unfaelle",
    palette="Reds",
    legend=False
)

plt.title("Top 10 Unfallhotspots")
plt.xlabel("Anzahl der Unfälle")
plt.ylabel("Cluster")
plt.tight_layout()
plt.show()


# Die Daten sagen nicht viel aus - sind sehr mager; Daher schauen woher diese Daten stammen
# Daten stammen von: destatis - https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Verkehrsunfaelle/_inhalt.html#sprg475750
# Nun suche nach umfangreicheren Datensatz; 
# Auf destatis gibt es eine Kategorie "Verkehrsunfälle": https://genesis.destatis.de/datenbank/online/statistic/46241/details 
# Gibt hauptsächlich nur Bundes- und Bundesländerebene
# https://www.statistikportal.de/de/datenbanken - Übersicht Datenbanken der statistischen Ämter Deutschlands
# regionalstatistik.de sieht geeigneter aus 
# Seite scheint nicht gut zu fuktionieren, ChatGPT findet aber folgende Tabelle welche geeignet sein soll: ../data/46241-01-04-4_00.csv
# weiter auf destatis.py