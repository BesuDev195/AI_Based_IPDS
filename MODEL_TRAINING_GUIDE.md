# Training the IPDS AI Model in Google Colab

This guide provides end-to-end instructions for taking your `.parquet` DDoS datasets (like `MSSQL-training.parquet`), training a Machine Learning model in Google Colab, and integrating that trained model into this Red Cloud NIPDS project.

## Step 1: Set up Google Colab

1. Go to [Google Colab](https://colab.research.google.com/) and create a **New Notebook**.
2. Upload your `.parquet` dataset files to Colab:
   - Click the **Folder icon** on the left sidebar.
   - Click the **Upload** button (file with an up arrow) and select `MSSQL-training.parquet` (and any other `.parquet` files you want to combine).

## Step 2: The Training Code

Create a new code cell in your Colab notebook, paste the following code, and run it. This script will load the data, clean it, train a Random Forest Classifier, and save the model.

```python
import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score
from sklearn.preprocessing import StandardScaler

print("1. Loading datasets...")
# If you have multiple files, you can load and combine them:
# df1 = pd.read_parquet("MSSQL-training.parquet")
# df2 = pd.read_parquet("LDAP-training.parquet")
# df = pd.concat([df1, df2], ignore_index=True)

# For this example, we just load one:
df = pd.read_parquet("MSSQL-training.parquet")

print("2. Cleaning data...")
# Replace infinity or extremely large numbers with NaN, then drop NaNs
df.replace([np.inf, -np.inf], np.nan, inplace=True)
df.dropna(inplace=True)

# Separate features (X) and Labels (y)
# Adjust "Label" if your column is named "label" (lowercase)
y = df['Label'] 
X = df.drop(columns=['Label'])

# Some columns might be non-numeric strings (like Flow ID, IP addresses, etc.)
# We must drop non-numeric columns for standard ML models
numeric_cols = X.select_dtypes(include=[np.number]).columns
X = X[numeric_cols]

# Save the list of feature names so the backend knows exactly what order to pass them during inference!
feature_names = X.columns.tolist()
joblib.dump(feature_names, 'model_features.joblib')

print("3. Splitting into Train and Test sets...")
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

print("4. Scaling features...")
# Scale features so large numbers (like byte counts) don't dominate small numbers
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)
joblib.dump(scaler, 'scaler.joblib')

print("5. Training the AI Model (Random Forest)...")
model = RandomForestClassifier(n_estimators=50, random_state=42, n_jobs=-1)
model.fit(X_train_scaled, y_train)

print("6. Evaluating the Model...")
y_pred = model.predict(X_test_scaled)
print(f"Accuracy: {accuracy_score(y_test, y_pred) * 100:.2f}%")
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

print("7. Exporting the Model for the IPDS Backend...")
joblib.dump(model, 'ipds_model.joblib')
print("Done! Download 'ipds_model.joblib', 'scaler.joblib', and 'model_features.joblib' from the Colab sidebar.")
```

## Step 3: Download the Trained Files

After the script finishes successfully:
1. Look at the Colab file explorer on the left.
2. You will see three new files:
   - `ipds_model.joblib` (The actual trained AI model)
   - `scaler.joblib` (Used to scale incoming real-time traffic to match training data scales)
   - `model_features.joblib` (A list of exact column names the model expects)
3. Right-click each one and select **Download**.

## Step 4: Add the Model to Your Project

1. Move the three downloaded `.joblib` files into a dedicated ML directory in your backend, for example: `backend/app/ml_models/`. (Create this folder if it doesn't exist).
2. You will then need to update the AI inference engine in your backend to load this model instead of using dummy data. 

*Currently, your backend relies on a dummy prediction service. If you'd like, I can write the Python code to update your backend's `detection_service.py` so that it automatically loads and uses these `.joblib` files when they are present! Let me know if you want me to do that next.*
