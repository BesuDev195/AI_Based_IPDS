import os
import glob
import pandas as pd
import numpy as np

def load_and_combine(directory):
    files = glob.glob(os.path.join(directory, '*.parquet'))
    dfs = []
    for f in files:
        df = pd.read_parquet(f)
        dfs.append(df)
    return pd.concat(dfs, ignore_index=True)

train_df = load_and_combine("data/train")
test_df = load_and_combine("data/test")

print("Train shape before cleaning:", train_df.shape)
print("Test shape before cleaning:", test_df.shape)

train_df.replace([np.inf, -np.inf], np.nan, inplace=True)
test_df.replace([np.inf, -np.inf], np.nan, inplace=True)

train_df.dropna(inplace=True)
test_df.dropna(inplace=True)

print("Train shape after cleaning:", train_df.shape)
print("Test shape after cleaning:", test_df.shape)

print("Train label distribution:")
print(train_df['Label'].value_counts())

print("Test label distribution:")
print(test_df['Label'].value_counts())
