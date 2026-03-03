# app/backend/chain_retrieval.py

from app.backend.rag_agent import retrieve_statutes
import pandas as pd

def chain_retrieve_legal_info(question: str, top_k: int = 5) -> dict:
    """
    Perform structured multi-hop retrieval:
    Definitions → Punishments → Procedures → Safeguards
    """

    structured_response = {
        "definition": [],
        "punishment": [],
        "procedure": [],
        "safeguards": [],
    }

    # Internal safe retrieve with fallback
    def safe_retrieve(query, fallback_query=None):
        try:
            df = retrieve_statutes(query, top_k=top_k)
            if isinstance(df, pd.DataFrame) and not df.empty:
                return df.to_dict(orient="records")
            elif fallback_query:
                df_fallback = retrieve_statutes(fallback_query, top_k=top_k)
                if isinstance(df_fallback, pd.DataFrame) and not df_fallback.empty:
                    return df_fallback.to_dict(orient="records")
        except Exception:
            pass
        return []

    # Step 1: Find Definitions (else fallback to general info)
    structured_response["definition"] = safe_retrieve(
        f"{question} definition",
        fallback_query=question
    )

    # Step 2: Find Punishment / Penalty (fallback: general)
    structured_response["punishment"] = safe_retrieve(
        f"{question} punishment OR penalty OR offence",
        fallback_query=question
    )

    # Step 3: Find Procedures (fallback: general)
    structured_response["procedure"] = safe_retrieve(
        f"{question} procedure OR complaint OR trial OR investigation",
        fallback_query=question
    )

    # Step 4: Find Safeguards (fallback: general)
    structured_response["safeguards"] = safe_retrieve(
        f"{question} safeguard OR exception OR defence",
        fallback_query=question
    )

    return structured_response
