import json
import pandas as pd
from pathlib import Path
from collections import defaultdict
import sys
import yaml

ML_REPO_ROOT = Path(__file__).resolve().parent.parent
MVP_SCRIPTS_DIR = ML_REPO_ROOT.parent / "SLPH-MVP" / "src" / "scripts"

if not MVP_SCRIPTS_DIR.exists():
    print(f"[!] Error: The MVP scripts directory was not found at: {MVP_SCRIPTS_DIR}")
    print("[!] Please ensure the SLPH-MVP repository is a sibling to SLPH-ML-Training.")
    sys.exit(1)

sys.path.insert(0, str(MVP_SCRIPTS_DIR))

from feature_extractor import extract_value_based_features

INPUT_FILE = ML_REPO_ROOT / "data" / "labeled_fields"
OUTPUT_FILE = ML_REPO_ROOT / "data" / "processed" 

TCP_SCHEMA_FILE = INPUT_FILE / "tcp_schema.yml"
TCP_INPUT_FILE = INPUT_FILE / "tcp_fields.jsonl"
TCP_OUTPUT_FILE = OUTPUT_FILE / "tcp_feature_set.csv"


def main():
    """ Loads labeled field data,
        Extracts features for each field type,
        Saves final feature set to a CSV file.
    """

    # 1. load labeled data
    print(f"[*] Loading labeled data from: {TCP_INPUT_FILE}...")
    if not TCP_INPUT_FILE.is_file() or TCP_INPUT_FILE.stat().st_size == 0:
        print(f"[!] Error: The input file is missing or empty at: {TCP_INPUT_FILE}")
        sys.exit(1)
    with open(TCP_INPUT_FILE, 'r') as f:
        labeled_data = [json.loads(line) for line in f]

    # 2. data transformation
    print("[*] Adapting data format to math feature_extractor...")
    for field_data in labeled_data:
        if 'value_hex' in field_data:
            hex_value = field_data.pop('value_hex')
            field_data['value'] = int(hex_value, 16)

    # 2. group all instances by field name
    grouped_fields = defaultdict(list)
    for field in labeled_data:
        grouped_fields[field['field_name']].append(field)
    print(f"[*] Found {len(grouped_fields)} unique field types to process.")
    mock_binary_model = {
        "mnemonic_counts": {
            "mov": 1500,
            "cmp": 300,
            "lea": 500,
            "add": 150,
            "jmp": 400
        }
    }
    context_features = mock_binary_model.get("mnemonic_counts", {})

    # 3. extract features for each group
    feature_list = []
    for field_name, instances in grouped_fields.items():
        if not instances:
            print(f"[!] Warning: Field '{field_name}' has no instances. Skipping.")
            continue

        print(f"    -> Extracting features for '{field_name}'...")

        semantic_class = instances[0]['semantic_class']
        value_features = extract_value_based_features(instances)
        final_features = {
            "field_name": field_name,
            "label": semantic_class,
            **value_features,
            **context_features
        }
        feature_list.append(final_features)

    # 3. convert to df and save as csv
    print("\n [*] Converting feature list to DataFrame...")

    df = pd.DataFrame(feature_list)
    label_col = df.pop("label")
    df.insert(1, "label", label_col)

    # create o/p directory if doesnt exist
    TCP_OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    print(f"[*] Saving final feature set to: {TCP_OUTPUT_FILE}")
    df.to_csv(TCP_OUTPUT_FILE, index=True)

    print("\n[+] Feature engineering complete!")
    print("\n--- Feature set Preview ---")
    print(df.head().to_string())
    print("------------------------------")

if __name__ == "__main__":
    main()
        





