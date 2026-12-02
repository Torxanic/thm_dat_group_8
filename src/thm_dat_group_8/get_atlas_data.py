
import pandas as pd
from zipfile import ZipFile
import os

DATA_DIR = "..\\..\\data"
dir_list = os.listdir(DATA_DIR + "\\zip-files")


for filename in dir_list:
    if filename.lower().endswith(".zip"):
        with ZipFile(os.path.join(DATA_DIR, filename)) as zip_file:
            zip_file.extractall(DATA_DIR + "\\extracted")




#pd.read_csv("data.csv")

