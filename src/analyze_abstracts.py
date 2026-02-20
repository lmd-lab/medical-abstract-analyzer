from pathlib import Path
import json
import re
import os
import time
import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / '.env')


# Client --------------------------------------------------------------------------
def get_client(provider: str) -> tuple[OpenAI, str]:
    """Returns (client, model_name) for the chosen provider."""
    if provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in .env")
        return OpenAI(api_key=api_key), "gpt-4o-mini"

    elif provider == "mistral":
        api_key = os.getenv("MISTRAL_API_KEY")
        if not api_key:
            raise ValueError("MISTRAL_API_KEY not found in .env")
        return OpenAI(
            api_key=api_key,
            base_url="https://api.mistral.ai/v1"
        ), "mistral-small-latest"

    else:
        raise ValueError(f"Unknown provider '{provider}'. Choose 'openai' or 'mistral'.")


# API Call --------------------------------------------------------------------------
def call_api(abstract: str, prompt_template: str, 
             provider_config: dict,
             retries: int = 3, wait: int = 10) -> str:
    """
    Sends an abstract to the LLM API and returns the raw response string.
    Retries up to `retries` times on failure.
    """
    prompt = f"{prompt_template.strip()}\n\n{abstract}"
    client = provider_config["client"]
    model = provider_config["model"]

    for attempt in range(1, retries + 1):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0 #reduce randomness for more consistent output
            )
            return response.choices[0].message.content

        except Exception as e:
            print(f"  !! API error (attempt {attempt}/{retries}): {e}")
            if attempt < retries:
                print(f"  Waiting {wait}s before retry...")
                time.sleep(wait)
            else:
                print("  !! All retries failed. Storing empty result.")
                return ""

# JSON Cleaning and Parsing --------------------------------------------------------------
def clean_and_parse_json(response_text: str) -> dict:
    """Extracts first valid JSON object from model response."""
    if not response_text:
        return {}

    # Remove markdown fences
    cleaned = re.sub(r"```json|```", "", response_text).strip()

    # Extract JSON block between first { and last }
    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start == -1 or end == -1:
        print("  !! No JSON object found")
        print(cleaned[:300])
        return {}

    json_str = cleaned[start:end+1]

    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        print(f"  !! JSON parse error: {e}")
        print(f"  Extracted JSON was:\n{json_str[:300]}")
        return {}

# Abstract Processing -----------------------------------------------------------------------
def process_abstracts(df: pd.DataFrame, 
                      prompt_template: str, 
                      provider_config: dict) -> pd.DataFrame:
    """Sends each abstract to the LLM and returns a DataFrame with results."""
    all_results = []

    for idx, row in df.iterrows():
        print(f"- Processing PMID {row['PMID']} ({idx + 1}/{len(df)})...")

        raw_response = call_api(
            row["Abstract"], 
            prompt_template, 
            provider_config)
        parsed = clean_and_parse_json(raw_response)

        result = {
            "PMID": row["PMID"],
            "Title": row["Title"],
            "Authors": row["Authors"],
            "Year": row["Year"],
            "Journal": row["Journal"],
            "raw_response": raw_response,
        }
        result.update(parsed)
        all_results.append(result)

    return pd.DataFrame(all_results)

# File Loading --------------------------------------------------------------------------
def load_file(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

# Format Validation --------------------------------------------------------------------
def validate_abstract_dataframe(df: pd.DataFrame):
    required_cols = {"PMID", "Title", "Authors", "Year", "Journal", "Abstract"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    
# Choice Prompting ----------------------------------------------------------------------
def ask_choice(prompt: str, options: tuple[str, ...], default: str):
    while True:
        choice = input(prompt).strip() or default
        if choice in options:
            return choice
        print(f"Invalid selection. Please choose from {options}.\n")

# Main ----------------------------------------------------------------------------------
def main():
    print("\n=== Abstract Analyzer ===\n")

    # Provider
    print("LLM Provider:\n  [1] Mistral\n  [2] OpenAI")
    choice = ask_choice("Enter 1 or 2 (default: 1): ", ("1", "2"), "1")
    provider = "mistral" if choice == "1" else "openai"
    client, model = get_client(provider)

    provider_config = {
            "name": provider,
            "client": client,
            "model": model,
        }

    # Abstract source
    input_csv = BASE_DIR / "data/abstracts.csv"
    print("\nAbstract source:\n  [1] Fetch from PubMed\n  [2] Use existing abstracts.csv")
    choice = ask_choice("Enter 1 or 2 (default: 1): ", ("1", "2"), "1")

    # PubMed query and number of abstracts
    if choice == "1":
        print("\nPubMed search query:\n  [1] Use default (input/topic.txt):\n  [2] Enter custom query")
        topic_choice = ask_choice("Enter 1 or 2 (default: 1): ", ("1", "2"), "1")

        if topic_choice == "2":
            while True:
                topic = input("\nEnter query\n> ").strip()
                if topic:
                    break
                print("Query cannot be empty. Please enter a valid query.")
        else:
            topic = load_file(BASE_DIR / "input/topic.txt").strip()
            print(f"Using query: {topic}")

        while True:
            n = input("\nHow many abstracts? (default: 10): ").strip()
            max_results = int(n) if n.isdigit() else 10
            if 1 <= max_results <= 200:
                break
            print("Please choose between 1 and 200.")

        print("\nFetching abstracts from PubMed...")
        from generate_input import fetch_pubmed_abstracts
        df = fetch_pubmed_abstracts(topic, max_results=max_results)
        validate_abstract_dataframe(df)
        df.to_csv(input_csv, index=False)
        print(f"Saved {len(df)} abstracts.")
    else:
        if not input_csv.exists() or input_csv.stat().st_size == 0:
            raise FileNotFoundError("abstracts.csv is missing or empty. Run with fetch option first.")
        df = pd.read_csv(input_csv)
        validate_abstract_dataframe(df)
        print(f"Loaded {len(df)} abstracts from CSV.")

    # Prompt
    print("\nPrompt:\n  [1] Use default (input/prompt.txt)\n  [2] Enter custom prompt")
    choice = ask_choice("Enter 1 or 2 (default: 1): ", ("1", "2"), "1")
    if choice == "2":
        print("Enter prompt (empty line to finish):")
        lines = []
        while True:
            line = input()
            if line == "":
                break
            lines.append(line)
        prompt_template = "\n".join(lines)
    else:
        prompt_template = load_file(BASE_DIR / "input/prompt.txt")

    print(f"\nAnalyzing {len(df)} abstracts with  {provider_config['name']}...")
    results_df = process_abstracts(df, prompt_template, provider_config)

    # Output format
    print("\nOutput format:\n  [1] Excel (default)\n  [2] CSV\n  [3] Both")
    fmt = ask_choice("Enter 1, 2 or 3 (default: 1): ", ("1", "2", "3"), "1")

    if fmt in ("1", "3"):
        output_excel = BASE_DIR / "data/analysis.xlsx"
        results_df.to_excel(output_excel, index=False)
        print(f"Excel saved to: {output_excel}")

    if fmt in ("2", "3"):
        output_csv = BASE_DIR / "data/analysis.csv"
        results_df.to_csv(output_csv, index=False)
        print(f"CSV saved to: {output_csv}")

    print("\nDone!")

if __name__ == "__main__":
    main()