import pandas as pd 
import seaborn as sns
import matplotlib.pyplot as plt


df = pd.read_csv("../data/46241-01-04-4_00.csv", encoding="cp1252", sep=";") # encoding="cp1252", da pandas probleme mit Zeichen/Buchstaben 0xdf (ß) hat lol
# Datensatz hat viele NaN daher bereinigen: 
df = df.dropna()

print(df.head())

