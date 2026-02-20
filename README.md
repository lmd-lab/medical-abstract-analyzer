# Abstract Analyzer

A Python tool that fetches medical abstracts from PubMed and analyzes them using an LLM (Mistral or OpenAI). Results are exported as an Excel file.

__LLM API usage may incur costs depending on provider and number of abstracts.__

## Features

- Fetch abstracts from PubMed via Entrez or use a local CSV
- Analyze abstracts with Mistral (default) or OpenAI
- Customize the analysis prompt and PubMed query interactively
- Export structured results to `.xlsx`

## Prerequisites

- Python 3.10+
- At least one LLM API key:
  - [Mistral AI](https://console.mistral.ai/) (recommended, free tier available)
  - [OpenAI](https://platform.openai.com/)
- NCBI Entrez email (free, just requires a valid email address – [NCBI](https://www.ncbi.nlm.nih.gov/))

## File Structure
```text
├── data/                  
│   ├── abstracts.csv           # Input file (auto-generated or manual)
│   └── analysis.xlsx/csv       # Output 
├── input/              
│   ├── prompt.txt              # Default LLM prompt
│   └── topic.txt               # Example PubMed query
├── src/                   
│   ├── analyze_abstracts.py    # Main entry point
│   └── generate_input.py       # PubMed fetch logic
├── .env                        # API keys (not in repo)
├── requirements.txt       
└── README.md              
```

## Setup

1. Create and activate a virtual environment:
```bash
    python3 -m venv .venv
    source .venv/bin/activate      # Linux/Mac
```
```bash
    python3 -m venv .venv
    .venv\Scripts\activate         # Windows
```

2. Install dependencies:
```bash
    pip install -r requirements.txt
```

3. Create a `.env` file:
```text
    OPENAI_API_KEY=your_openai_key_here   # optional
    MISTRAL_API_KEY=your_mistral_key_here
    ENTREZ_EMAIL=your_email@example.com
```

## Usage
```bash
    python3 src/analyze_abstracts.py
```

The tool will guide you through the setup interactively:
- Choose LLM provider (Mistral or OpenAI)
- Use existing abstracts or fetch new ones from PubMed
- Enter a custom PubMed query if fetching new abstracts
- Use the default prompt or enter a custom one

## Customization

An example input file is provided at `data/example_abstracts.csv` 
to test the tool without fetching from PubMed.

**`input/topic.txt`** – Example PubMed query for reference. 
The actual query is entered interactively at runtime.

**`input/prompt.txt`** – Default analysis prompt. The LLM will extract 
fields based on this template. Edit to change what gets extracted.

## Output

An Excel file, CSV, or both – chosen interactively at runtime.
Saved to `data/analysis.xlsx` and/or `data/analysis.csv`.
Columns depend on your prompt – the default extracts:

| PMID | Title | Authors | Year | Journal | Abstract | study_type | population | intervention | main_findings |

## Disclaimer

This tool is intended for educational and research purposes. 
Output must be reviewed by qualified experts before use in any 
clinical or scientific context.

## To-Do / Future Enhancements

- Improve PubMed query filtering (MeSH, title-only, etc.)
- Refine prompt for more accurate results for your topic
- Add logging for error tracking
- Implement caching to avoid duplicate API calls
- Add optional Streamlit dashboard or HTML output
