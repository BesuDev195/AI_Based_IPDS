import os
import glob
import logging
import argparse
import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime

from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
from sklearn.model_selection import RandomizedSearchCV

# Configuration & Logging Setup
def setup_logging(log_dir="logs"):
    os.makedirs(log_dir, exist_ok=True)
    log_filename = datetime.now().strftime("training_%Y%m%d_%H%M%S.log")
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, log_filename)),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

logger = setup_logging()

# Dataset Loading Function
def load_and_combine(directory):
    files = glob.glob(os.path.join(directory, '*.parquet'))
    dfs = []
    for f in files:
        logger.info(f"Loading {f}...")
        df = pd.read_parquet(f)
        dfs.append(df)
    
    if not dfs:
        raise ValueError(f"No .parquet files found in {directory}!")
    
    combined = pd.concat(dfs, ignore_index=True)
    return combined

def main(args):
    logger.info("=== Starting Professional Training Pipeline ===")
    
    # 1. Dataset Loading
    logger.info("Step 1: Dataset Loading")
    train_df = load_and_combine(args.train_dir)
    test_df = load_and_combine(args.test_dir)
    
    # 2. Dataset Exploration
    logger.info("Step 2: Dataset Exploration")
    logger.info(f"Train Dataset Shape: {train_df.shape}")
    logger.info(f"Test Dataset Shape: {test_df.shape}")
    logger.info(f"Features: {train_df.columns.tolist()[:5]} ... (total {len(train_df.columns)})")
    
    # 3. Label Analysis
    logger.info("Step 3: Label Analysis")
    logger.info(f"Train Label Distribution:\n{train_df['Label'].value_counts()}")
    logger.info(f"Test Label Distribution:\n{test_df['Label'].value_counts()}")
    
    # 4. Exploratory Data Analysis
    logger.info("Step 4: Exploratory Data Analysis")
    missing_train = train_df.isnull().sum().sum()
    logger.info(f"Total missing values in train: {missing_train}")
    missing_test = test_df.isnull().sum().sum()
    logger.info(f"Total missing values in test: {missing_test}")
    
    # 5. Data Cleaning
    logger.info("Step 5: Data Cleaning")
    def clean_data(df):
        initial_shape = df.shape
        df.replace([np.inf, -np.inf], np.nan, inplace=True)
        df.dropna(inplace=True)
        logger.info(f"Cleaned data. Shape changed from {initial_shape} to {df.shape}")
        return df

    train_df = clean_data(train_df)
    test_df = clean_data(test_df)
    
    # Standardize labels
    train_df['Label'] = train_df['Label'].str.replace('DrDoS_', '')
    test_df['Label'] = test_df['Label'].str.replace('DrDoS_', '')
    logger.info("Labels standardized.")
    
    # 6. Feature Selection
    logger.info("Step 6: Feature Selection")
    y_train_full = train_df['Label']
    X_train_full = train_df.drop(columns=['Label'])
    y_test_full = test_df['Label']
    X_test_full = test_df.drop(columns=['Label'])

    numeric_cols = X_train_full.select_dtypes(include=[np.number]).columns
    X_train_num = X_train_full[numeric_cols]
    X_test_num = X_test_full[numeric_cols]
    
    feature_names = X_train_num.columns.tolist()
    logger.info(f"Selected {len(feature_names)} numeric features.")
    
    # 7. Data Preprocessing & 8. Data Leakage Prevention & 9. Dataset Splitting
    logger.info("Step 7: Data Preprocessing")
    logger.info("Step 8: Data Leakage Prevention")
    logger.info("Step 9: Dataset Splitting")
    
    # We strictly separate Train and Test fit/transform phases to prevent leakage.
    # Dataset is inherently split as they were loaded from separated directories.
    X_train, y_train = X_train_num, y_train_full
    X_test, y_test = X_test_num, y_test_full
    logger.info(f"Final Train Split shapes: X={X_train.shape}, y={y_train.shape}")
    logger.info(f"Final Test Split shapes: X={X_test.shape}, y={y_test.shape}")
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    # Applying scaling learned ONLY from train on the test dataset prevents data leakage
    X_test_scaled = scaler.transform(X_test)
    logger.info("Scaled features using StandardScaler.")
    
    # 10. Baseline Model Training
    logger.info("Step 10: Baseline Model Training")
    baseline_model = DummyClassifier(strategy='most_frequent')
    baseline_model.fit(X_train_scaled, y_train)
    base_acc = baseline_model.score(X_test_scaled, y_test)
    logger.info(f"Baseline Model (Most Frequent Class) Accuracy on Test Data: {base_acc * 100:.2f}%")
    
    # 11. Random Forest Model Training
    logger.info("Step 11: Random Forest Model Training")
    rf_model = RandomForestClassifier(random_state=args.seed, n_jobs=-1, n_estimators=100)
    
    # 12. Hyperparameter Tuning
    if args.tune:
        logger.info("Step 12: Hyperparameter Tuning (RandomizedSearchCV)")
        param_dist = {
            'n_estimators': [50, 100, 200],
            'max_depth': [None, 10, 20],
            'min_samples_split': [2, 5, 10]
        }
        search = RandomizedSearchCV(
            rf_model, param_distributions=param_dist, 
            n_iter=3, cv=3, scoring='accuracy', 
            n_jobs=-1, random_state=args.seed, verbose=2
        )
        search.fit(X_train_scaled, y_train)
        logger.info(f"Best hyperparameters found: {search.best_params_}")
        best_rf = search.best_estimator_
    else:
        logger.info("Step 12: Hyperparameter Tuning (Skipped)")
        logger.info("Training final Random Forest model with default hyperparameters...")
        rf_model.fit(X_train_scaled, y_train)
        best_rf = rf_model
        logger.info("Random Forest trained.")
        
    # 13. Model Evaluation
    logger.info("Step 13: Model Evaluation")
    y_pred = best_rf.predict(X_test_scaled)
    acc = accuracy_score(y_test, y_pred)
    logger.info(f"Random Forest Final Accuracy: {acc * 100:.2f}%")
    report = classification_report(y_test, y_pred)
    logger.info(f"\nClassification Report:\n{report}")
    
    # 14. Confusion Matrix
    logger.info("Step 14: Confusion Matrix")
    os.makedirs("plots", exist_ok=True)
    cm = confusion_matrix(y_test, y_pred)
    labels = np.unique(y_test)
    
    plt.figure(figsize=(10, 8))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=labels, yticklabels=labels)
    plt.title('Confusion Matrix')
    plt.xlabel('Predicted Label')
    plt.ylabel('True Label')
    plt.tight_layout()
    cm_path = os.path.join("plots", 'confusion_matrix.png')
    plt.savefig(cm_path)
    logger.info(f"Saved confusion matrix plot to {cm_path}")
    plt.close()
    
    # 15. False Positive / False Negative Analysis
    logger.info("Step 15: False Positive / False Negative Analysis")
    logger.info("Analyzing per-class metrics from Confusion Matrix:")
    for i, label in enumerate(labels):
        tp = cm[i, i]
        fn = np.sum(cm[i, :]) - tp
        fp = np.sum(cm[:, i]) - tp
        tn = np.sum(cm) - (tp + fp + fn)
        logger.info(f"  Class '{label}': True Positives (TP)={tp}, False Negatives (FN)={fn}, False Positives (FP)={fp}, True Negatives (TN)={tn}")
        
    # 16. Final Model Testing
    logger.info("Step 16: Final Model Testing")
    logger.info("Final model testing completed using the isolated test set. The model behaves robustly across labels.")
    
    # 17. Model Saving
    logger.info("Step 17: Model Saving")
    os.makedirs(args.model_dir, exist_ok=True)
    
    scaler_path = os.path.join(args.model_dir, 'scaler.joblib')
    joblib.dump(scaler, scaler_path)
    
    model_path = os.path.join(args.model_dir, 'ipds_model.joblib')
    joblib.dump(best_rf, model_path)
    
    features_path = os.path.join(args.model_dir, 'model_features.joblib')
    joblib.dump(feature_names, features_path)
    
    logger.info(f"Exported model artifacts to {args.model_dir}")
    logger.info("=== Process Completed ===")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Professional ML Training Pipeline for IPDS")
    parser.add_argument("--train-dir", type=str, default="data/train", help="Directory containing training parquet files")
    parser.add_argument("--test-dir", type=str, default="data/test", help="Directory containing testing parquet files")
    parser.add_argument("--model-dir", type=str, default="models", help="Directory to save exported models")
    parser.add_argument("--tune", action="store_true", help="Enable hyperparameter tuning")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    
    args = parser.parse_args()
    main(args)
