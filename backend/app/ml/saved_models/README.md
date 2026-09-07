# Trained Machine Learning Models Directory

This directory is reserved for holding the trained model weights and preprocessing artifacts for the **AI-NIDPS** system.

---

## Expected Artifacts

When you train your machine learning model (e.g. using scikit-learn, XGBoost, or LightGBM on datasets like **CIC-IDS2017** or **NSL-KDD**), export the following files to this folder:

1. **`model.joblib`** (Required): The trained classification model object.
2. **`scaler.joblib`** (Optional): The fitted `StandardScaler` or `MinMaxScaler` object used to scale numeric features.
3. **`metadata.json`** (Optional): Model version, training date, hyperparameters, and feature importance.

---

## How to Export Your Trained Model

In your Python training notebook/script, export using `joblib`:

```python
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

# 1. Train your model on your dataset (2 attack classes: DoS, PortScan + BENIGN)
clf = RandomForestClassifier(n_estimators=100, random_state=42)
clf.fit(X_train, y_train)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_train)

# 2. Save artifacts into this directory:
joblib.dump(clf, "app/ml/saved_models/model.joblib")
joblib.dump(scaler, "app/ml/saved_models/scaler.joblib")
print("Model artifacts successfully saved!")
```

---

## Automatic Hot-Loading

Upon restarting the FastAPI server (or on application lifespan reload), `ModelLoader` will automatically detect `model.joblib`, load it into memory, and switch off fallback mode.

You can verify the status at any time by calling:

```bash
curl http://localhost:8000/api/v1/health
```

The response will report `model_loaded: true` and the model class name.
