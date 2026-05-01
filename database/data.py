import os
import pandas as pd
from dotenv import load_dotenv
from supabase import create_client, Client

dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path=dotenv_path)

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

CSV_FOLDER = os.path.join(os.path.dirname(__file__), "datasets")

def load_csv_to_supabase(file_path: str):
    print(f"Loading {file_path}...")
    df = pd.read_csv(file_path)
    df = df.where(pd.notnull(df), None)

    batch_size = 500
    for i in range(0, len(df), batch_size):
        chunk = df.iloc[i:i+batch_size].to_dict(orient="records")
        try:
            supabase.table("products").insert(chunk).execute()
            print(f"Inserted rows {i} - {i+len(chunk)}")
        except Exception as e:
            print(f"Error inserting rows {i} - {i+len(chunk)}: {e}")

def main():
    for file in os.listdir(CSV_FOLDER):
        if file.endswith(".csv"):
            file_path = os.path.join(CSV_FOLDER, file)
            load_csv_to_supabase(file_path)

if __name__ == "__main__":
    main()