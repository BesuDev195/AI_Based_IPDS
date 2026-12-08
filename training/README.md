# Local Model Training

This directory contains the files and folder structure needed to train the AI model locally using Jupyter Notebook, instead of using Google Colab.

## Directory Structure

*   `data/train/`: Place your training `.parquet` files here.
*   `data/test/`: (Optional) Place explicit testing `.parquet` files here.
*   `models/`: The trained `.joblib` models (actual model, scaler, and features) will be saved here.
*   `Train_Model.ipynb`: The Jupyter Notebook containing the training code.
*   `requirements.txt`: Contains all Python dependencies required for training.

## Getting Started

1.  **Install dependencies:**
    Ensure you have Python installed, then install the required packages:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Start Jupyter Notebook:**
    Launch Jupyter in this directory:
    ```bash
    jupyter notebook
    ```
    This will open the Jupyter interface in your browser.

3.  **Prepare your data:**
    Put your dataset files (e.g., `MSSQL-training.parquet`) into the `data/` folder.

4.  **Run the Notebook:**
    Open `Train_Model.ipynb` in the Jupyter interface. Uncomment the code inside the cells as needed, update the dataset filename, and run all cells sequentially to train the model.

5.  **Export the Models:**
    After training, the `.joblib` files will be saved in the `models/` directory. You can then copy them to your backend's `ml_models` folder (e.g., `../backend/app/ml_models/`) for inference.
