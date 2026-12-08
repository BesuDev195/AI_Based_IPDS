import json

with open("Train_Model.ipynb", "r") as f:
    nb = json.load(f)

for cell in nb["cells"]:
    if cell["cell_type"] == "code" and "print(\"2. Cleaning data...\")\n" in cell["source"]:
        source = cell["source"]
        
        # Find where to insert label fixing
        for i, line in enumerate(source):
            if line.startswith("# Separate features and labels"):
                insert_idx = i
                break
        
        lines_to_insert = [
            "# --- CRITICAL FIX: Standardize Labels ---\n",
            "# The testing dataset uses 'DrDoS_' prefixes (e.g., 'DrDoS_MSSQL') while training doesn't.\n",
            "# We must remove this prefix so the model evaluates correctly.\n",
            "train_df['Label'] = train_df['Label'].str.replace('DrDoS_', '')\n",
            "test_df['Label'] = test_df['Label'].str.replace('DrDoS_', '')\n",
            "print(\"Labels standardized successfully.\\n\")\n",
            "\n"
        ]
        
        new_source = source[:insert_idx] + lines_to_insert + source[insert_idx:]
        cell["source"] = new_source
        break

with open("Train_Model.ipynb", "w") as f:
    json.dump(nb, f, indent=1)

print("Notebook updated.")
