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

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
from sklearn.model_selection import RandomizedSearchCV

# 1. Configuration & Logging Setup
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

# 2. Data Ingestion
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

def clean_data(df):
    initial_shape = df.shape
    df.replace([np.inf, -np.inf], np.nan, inplace=True)
    df.dropna(inplace=True)
    logger.info(f"Cleaned data. Shape changed from {initial_shape} to {df.shape}")
    return df

# 3. Model Evaluation & Plotting
def evaluate_model(model, X_test, y_test, output_dir="plots"):
    os.makedirs(output_dir, exist_ok=True)
    
    logger.info("Evaluating model on test set...")
    y_pred = model.predict(X_test)
    
    acc = accuracy_score(y_test, y_pred)
    logger.info(f"Accuracy: {acc * 100:.2f}%")
    
    report = classification_report(y_test, y_pred)
    logger.info(f"\nClassification Report:\n{report}")
    
    # Plot Confusion Matrix
    cm = confusion_matrix(y_test, y_pred)
    plt.figure(figsize=(10, 8))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=np.unique(y_test), yticklabels=np.unique(y_test))
    plt.title('Confusion Matrix')
    plt.xlabel('Predicted Label')
    plt.ylabel('True Label')
    plt.tight_layout()
    cm_path = os.path.join(output_dir, 'confusion_matrix.png')
    plt.savefig(cm_path)
    logger.info(f"Saved confusion matrix plot to {cm_path}")
    plt.close()
    
    return acc

def plot_feature_importance(model_pipeline, feature_names, output_dir="plots"):
    # Extract the random forest model from the pipeline
    rf_model = model_pipeline.named_steps['classifier']
    importances = rf_model.feature_importances_
    
    # Sort features by importance
    indices = np.argsort(importances)[::-1]
    top_n = 20 # Plot top 20 features
    
    plt.figure(figsize=(12, 8))
    plt.title(f"Top {top_n} Feature Importances")
    plt.bar(range(top_n), importances[indices][:top_n], align="center")
    plt.xticks(range(top_n), [feature_names[i] for i in indices][:top_n], rotation=90)
    plt.xlim([-1, top_n])
    plt.tight_layout()
    
    fi_path = os.path.join(output_dir, 'feature_importance.png')
    plt.savefig(fi_path)
    logger.info(f"Saved feature importance plot to {fi_path}")
    plt.close()

def main(args):
    logger.info("=== Starting Professional Training Pipeline ===")
    
    # --- Data Ingestion ---
    logger.info("Stage 1: Data Ingestion")
    train_df = load_and_combine(args.train_dir)
    test_df = load_and_combine(args.test_dir)
    
    # --- Data Preprocessing ---
    logger.info("Stage 2: Data Preprocessing")
    train_df = clean_data(train_df)
    test_df = clean_data(test_df)
    
    # Standardize labels
    train_df['Label'] = train_df['Label'].str.replace('DrDoS_', '')
    test_df['Label'] = test_df['Label'].str.replace('DrDoS_', '')
    
    y_train = train_df['Label']
    X_train = train_df.drop(columns=['Label'])
    
    y_test = test_df['Label']
    X_test = test_df.drop(columns=['Label'])
    
    # Extract numeric columns
    numeric_cols = X_train.select_dtypes(include=[np.number]).columns
    X_train = X_train[numeric_cols]
    X_test = X_test[numeric_cols]
    
    feature_names = X_train.columns.tolist()
    logger.info(f"Selected {len(feature_names)} numeric features.")
    
    # --- Pipeline Construction ---
    logger.info("Stage 3: Pipeline Construction")
    # Using a Pipeline prevents data leakage and ensures scaling and modeling are tied together
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('classifier', RandomForestClassifier(random_state=args.seed, n_jobs=-1))
    ])
    
    # --- Hyperparameter Tuning (Optional based on args) ---
    if args.tune:
        logger.info("Stage 4: Hyperparameter Tuning (RandomizedSearchCV)")
        param_dist = {
            'classifier__n_estimators': [50, 100, 200],
            'classifier__max_depth': [None, 10, 20, 30],
            'classifier__min_samples_split': [2, 5, 10]
        }
        
        # 3-fold cross-validation
        search = RandomizedSearchCV(
            pipeline, param_distributions=param_dist, 
            n_iter=5, cv=3, scoring='accuracy', 
            n_jobs=-1, random_state=args.seed, verbose=2
        )
        logger.info("Starting hyperparameter search...")
        search.fit(X_train, y_train)
        
        logger.info(f"Best parameters found: {search.best_params_}")
        best_model = search.best_estimator_
    else:
        logger.info("Stage 4: Model Training (Default Parameters)")
        # Manually set default robust parameters
        pipeline.set_params(classifier__n_estimators=100)
        pipeline.fit(X_train, y_train)
        best_model = pipeline
    
    logger.info("Model training completed successfully.")
    
    # --- Evaluation ---
    logger.info("Stage 5: Model Evaluation")
    evaluate_model(best_model, X_test, y_test)
    plot_feature_importance(best_model, feature_names)
    
    # --- Artifact Serialization ---
    logger.info("Stage 6: Artifact Serialization")
    os.makedirs(args.model_dir, exist_ok=True)
    
    # Save the whole pipeline (scaler + model)
    pipeline_path = os.path.join(args.model_dir, 'pipeline_model.joblib')
    joblib.dump(best_model, pipeline_path)
    logger.info(f"Exported full Pipeline to {pipeline_path}")
    
    # For backward compatibility with existing backend, save individual parts
    scaler_path = os.path.join(args.model_dir, 'scaler.joblib')
    joblib.dump(best_model.named_steps['scaler'], scaler_path)
    
    model_path = os.path.join(args.model_dir, 'ipds_model.joblib')
    joblib.dump(best_model.named_steps['classifier'], model_path)
    
    features_path = os.path.join(args.model_dir, 'model_features.joblib')
    joblib.dump(feature_names, features_path)
    
    logger.info("Exported individual model artifacts for backend compatibility.")
    logger.info("=== Professional Training Pipeline Completed ===")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Professional ML Training Pipeline for IPDS")
    parser.add_argument("--train-dir", type=str, default="data/train", help="Directory containing training parquet files")
    parser.add_argument("--test-dir", type=str, default="data/test", help="Directory containing testing parquet files")
    parser.add_argument("--model-dir", type=str, default="models", help="Directory to save exported models")
    parser.add_argument("--tune", action="store_true", help="Enable hyperparameter tuning (can take much longer)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    
    args = parser.parse_args()
    main(args)
