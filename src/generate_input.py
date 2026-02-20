from Bio import Entrez
import os
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
import time


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / '.env')

def fetch_pubmed_abstracts(query: str, max_results: int = 10,
                           email: str | None = None) -> pd.DataFrame:
    """
    Fetch abstracts from PubMed using Biopython Entrez API.
    Returns a DataFrame with PMID, Title, Authors, Year, Journal, Abstract.
    """
    if email is None:
        email = os.getenv("ENTREZ_EMAIL")

    if not email:
        raise ValueError("ENTREZ_EMAIL not set.")

    Entrez.email = email
    
    try:
        search_handle = Entrez.esearch(
            db="pubmed",
            term=query,
            retmax=max_results
        )
        record = Entrez.read(search_handle)
        ids = record["IdList"]
        search_handle.close()

    except Exception as e:
        print(f"Error during PubMed search: {e}")
        return pd.DataFrame()

    abstracts = []

    for pmid in ids:
        try:
            fetch_handle = Entrez.efetch(
                db="pubmed",
                id=pmid,
                rettype="medline",
                retmode="xml"
            )
            records = Entrez.read(fetch_handle, validate=False)
            fetch_handle.close()

            article = records["PubmedArticle"][0]["MedlineCitation"]["Article"]

            # Titel
            title = article.get("ArticleTitle", "unknown")

            # Autors
            author_list = article.get("AuthorList", [])
            authors = ", ".join(
                f"{a.get('LastName', '')} {a.get('Initials', '')}".strip()
                for a in author_list
                if "LastName" in a
            )

            # Year
            pub_date = article.get("Journal", {}).get("JournalIssue", {}).get("PubDate", {})
            year = pub_date.get("Year") or pub_date.get("MedlineDate", "unknown")

            # Journal
            journal = article.get("Journal", {}).get("Title", "unknown")

            # Abstract
            abstract_texts = article.get("Abstract", {}).get("AbstractText", [])
            if isinstance(abstract_texts, list):
                abstract = " ".join(str(a) for a in abstract_texts)
            else:
                abstract = str(abstract_texts)

            abstracts.append({
                "PMID":     pmid,
                "Title":    title,
                "Authors":  authors,
                "Year":     year,
                "Journal":  journal,
                "Abstract": abstract
            })
            time.sleep(0.34)

        except Exception as e:
            print(f"Error fetching PMID {pmid}: {e}")
            continue

    return pd.DataFrame(abstracts)