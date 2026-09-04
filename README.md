# ⚖️ India Legal AI — RAG System

> Semantic search and retrieval-augmented generation over the Indian legal corpus.  
> Ask any legal question in plain English — get cited, section-level answers backed by statute text.

---

## Scale

| Metric | Value |
|--------|-------|
| Legal acts processed | **133 central government acts** (132 text-producing; 1 scanned/no-text) |
| Statute sections indexed | **69,357 chunks** |
| Section summaries | **13,640 verified section summaries across 27 acts** |
| Extracted text | **~37 MB** of structured legal content |
| Years covered | **1860 – 2025** |
| Domains | Criminal, Civil, Tax, IP, Environment, Labour, Corporate, Constitutional |

The full corpus spans the breadth of Indian central legislation — from the IPC 1860 and Constitution to the BNS 2023, Companies Act 2013, GST Acts, POCSO 2012, NDPS 1985, IT Act 2000, and many more.

> **Note:** Raw PDFs and the vector index are excluded from this repository due to size. See [Reproducing the Vector Store](#reproducing-the-vector-store) to rebuild from your own copies of the documents.

---

## What this project does

Legal research in India means navigating dense, cross-referenced Acts across decades of legislation. This system:

1. **Extracts** 133 Acts from raw PDFs — chunked section-by-section with rich metadata (act name, year, chapter, section number, ministry, doc type, page)
2. **Embeds** every section using Sentence-BERT (`all-MiniLM-L6-v2`)
3. **Indexes** them in a ChromaDB vector store for sub-second semantic retrieval
4. **Routes** queries through a 10-intent classifier (punishment, definition, bail, procedure, elements, scope…)
5. **Retrieves** the most relevant sections via semantic search with a keyword fallback
6. **Summarises** sections using a local LLM (Ollama / Mistral) — 13,640 summaries pre-generated across 27 acts
7. **Answers** questions by grounding LLM output in retrieved statute text (RAG)

---

## Architecture

```
 ┌────────────────────────────────────────────────────────────┐
 │                     DATA PIPELINE                          │
 │                                                            │
 │  133 PDFs  (data/raw/central/)                             │
 │       │                                                    │
 │       ▼  scripts/smart_extractor.py                        │
 │  69,357 chunks  (text + metadata per section)  →  JSONL    │
 │       │                                                    │
 │       ▼  scripts/vectorstore_builder.py                    │
 │  ChromaDB  (data/vectorstore/central/)  cosine distance    │
 │       │  ← Sentence-BERT  all-MiniLM-L6-v2                 │
 │       │                                                    │
 │       ▼  scripts/summarizer.py  (Ollama / Mistral)         │
 │  13,640 section summaries (27 acts)  →  summaries.jsonl    │
 └───────┬────────────────────────────────────────────────────┘
         │
 ┌───────┼────────────────────────────────────────────────────┐
 │       │              QUERY PIPELINE                        │
 │       │                                                    │
 │  User query (natural language)                             │
 │       │                                                    │
 │       ▼  app/backend/intents.py                            │
 │  Intent classification  (10 active intents)                 │
 │       │                                                    │
 │       ▼  app/backend/rag_agent.py                          │
 │  Semantic search → ChromaDB                                │
 │  Keyword fallback  (if no strong semantic match)           │
 │       │                                                    │
 │       ▼  app/backend/chain_retrieval.py  (optional)        │
 │  Chain:  Definition → Punishment → Procedure → Safeguards  │
 │          (4 independent augmented sub-queries)             │
 │       │                                                    │
 │       ▼  app/backend/query_handler.py  (optional)          │
 │  Grounded LLM answer  (Ollama / Mistral, local)            │
 └───────┬────────────────────────────────────────────────────┘
         │
 ┌───────┼────────────────────────────────────────────────────┐
 │       ▼           INTERFACES                               │
 │  streamlit_app.py   — visual demo UI                       │
 │  legal_ai.api.app   — FastAPI REST endpoint                │
 │  legal_ai.cli       — command-line interface               │
 └────────────────────────────────────────────────────────────┘
```

---

## Acts Covered (sample — 133 total)

### Criminal Law
| Code | Act |
|------|-----|
| `bns_2023` | Bharatiya Nyaya Sanhita, 2023 |
| `bnss_2023` | Bharatiya Nagarik Suraksha Sanhita, 2023 |
| `bsa_2023` | Bharatiya Sakshya Adhiniyam, 2023 |
| `ipc_1860` | Indian Penal Code, 1860 |
| `crpc_1973` | Code of Criminal Procedure, 1973 |
| `evidence_act_1860` | Indian Evidence Act, 1860 |
| `ndps_act_1985` | Narcotic Drugs & Psychotropic Substances Act, 1985 |
| `pocso_2012` | Protection of Children from Sexual Offences Act, 2012 |
| `sc_st_act_1989` | SC/ST (Prevention of Atrocities) Act, 1989 |

### Civil & Commercial
| Code | Act |
|------|-----|
| `cpc_1908` | Code of Civil Procedure, 1908 |
| `contract_act_1872` | Indian Contract Act, 1872 |
| `companies_act_2013` | Companies Act, 2013 |
| `insolvency_bankruptcy_2016` | Insolvency and Bankruptcy Code, 2016 |
| `arbi_concil_act_1996` | Arbitration & Conciliation Act, 1996 |
| `mediation_act_2023` | Mediation Act, 2023 |
| `realestate_act_2016` | Real Estate (Regulation & Development) Act, 2016 |
| `consumer_pro_Act_2019` | Consumer Protection Act, 2019 |

### Tax & Finance
| Code | Act |
|------|-----|
| `income_tax_act_1961` | Income Tax Act, 1961 |
| `central_gst_2017` | Central GST Act, 2017 |
| `integrated_gst_2017` | Integrated GST Act, 2017 |
| `fema_act_1999` | Foreign Exchange Management Act, 1999 |
| `preven_moneylau_act_2002` | Prevention of Money Laundering Act, 2002 |

### Labour & Social
| Code | Act |
|------|-----|
| `industrial_disputes_act_1947` | Industrial Disputes Act, 1947 |
| `factories_act_1948` | Factories Act, 1948 |
| `minimum_wages_1948` | Minimum Wages Act, 1948 |
| `epf_act_1952` | Employees' Provident Funds Act, 1952 |
| `maternity_act_1961` | Maternity Benefit Act, 1961 |
| `sexual_har_workplace_2013` | Sexual Harassment of Women at Workplace Act, 2013 |

### IP, Tech & Environment
| Code | Act |
|------|-----|
| `it_act_2000` | Information Technology Act, 2000 |
| `patents_act_1970` | Patents Act, 1970 |
| `copyright_act_1957` | Copyright Act, 1957 |
| `the_trade_marks_act,_1999` | Trade Marks Act, 1999 |
| `the_environment_protection_act,1986` | Environment Protection Act, 1986 |
| `bio_diversity_act_2002` | Biological Diversity Act, 2002 |

### Constitutional
| Code | Act |
|------|-----|
| `constitution` | Constitution of India, 1950 |
| `rti_act_2005` | Right to Information Act, 2005 |
| `right_education_act_2009` | Right to Education Act, 2009 |
| `persons_disabilities_act_2016` | Rights of Persons with Disabilities Act, 2016 |

*…and 100+ more acts spanning Aadhaar, Aviation, Banking, Disaster Management, Drug & Cosmetics, Food Safety, Hindu Marriage, Juvenile Justice, Land Acquisition, and more.*

---

## Supported Query Intents (10 active)

| Example query | Intent |
|---|---|
| "What is the **punishment for** theft?" | `punishment` |
| "**Define** robbery" | `definition` |
| "**What constitutes** defamation?" | `offence_scope` |
| "**Minimum punishment for** murder" | `penalty_min` |
| "**Maximum penalty for** robbery" | `penalty_max` |
| "**How to** file an FIR?" | `procedure` |
| "**Bail for** non-bailable offence" | `bail` |
| "**Elements of** cheating" | `elements` |
| "**Text of section 302** of ipc_1860" | `statute_text` |
| "**Safeguards for** defamation" | `safeguards` |

---

## Quickstart

### Install

```bash
git clone https://github.com/abhisikhwal/india-legal-ai.git
cd india-legal-ai

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
python -m spacy download en_core_web_sm
cp .env.example .env
```

### Build the vector store

Place PDF files in `data/raw/central/`, then run:

```python
from legal_ai.ingestion.indexer import build_vectorstore
build_vectorstore()
```

Or via the scripts pipeline:

```bash
python scripts/smart_extractor.py       # PDF → JSONL (~69k chunks)
python scripts/vectorstore_builder.py   # JSONL → ChromaDB (cosine distance)
```

### Run the Streamlit demo

```bash
streamlit run streamlit_app.py
```

### Run the REST API

```bash
legal-ai serve
# Swagger docs: http://localhost:8000/docs
```

### Query from CLI

```bash
legal-ai demo        # offline sample (no corpus required)
legal-ai evaluate    # run evaluation suite against local vectorstore
```

---

## Sample Output

```
Query: What is the punishment for theft?

Detected intent: punishment  |  Topic: theft

  ipc_1860 § 379 — Punishment of theft          [similarity: 0.912]  🔵 semantic
  "Whoever commits theft shall be punished with imprisonment of either
   description for a term which may extend to three years, or with fine,
   or with both."

  bns_2023 § 303 — Punishment for theft          [similarity: 0.887]  🔵 semantic
  "Whoever commits theft shall be punished with imprisonment..."
```

---

## Evaluation

A ground-truth evaluation suite of 21 labelled queries measures retrieval quality
against the canonical 133-act, 69,357-chunk corpus:

```bash
python scripts/evaluate.py
```

Reports: **Hit@1**, **Hit@3**, **Hit@5**, **Intent Accuracy**, **Mean Rank** (hits only), **Avg Latency** — all computed against real retrieved results, not hardcoded values.

---

## Optional: LLM-Generated Answers

Install [Ollama](https://ollama.com/) and pull a model:

```bash
ollama pull mistral
```

Then use `query_handler.ask_with_context(query)` for grounded, citation-backed answers generated over the retrieved statute text. Pre-generated summaries (`summaries.jsonl`) are used as context for faster, cleaner answers.

For dataset creation with OpenAI:

```bash
# Set OPENAI_API_KEY in .env first
python scripts/create_summarization_dataset_v2.py
```

---

## Project Structure

```
india-legal-ai/
├── app/backend/
│   ├── statutes.py              # PDF chunking + ChromaDB build/load
│   ├── rag_agent.py             # Semantic search + keyword fallback
│   ├── intents.py               # Regex intent classifier (10 active intents)
│   ├── chain_retrieval.py       # Four-stage retrieval chain (def→pun→proc→safe)
│   ├── query_handler.py         # LLM answer generation via Ollama
│   └── api.py                   # FastAPI app
├── src/
│   ├── legal_rag.py             # Orchestrator (wraps app/backend)
│   ├── query_processor.py       # Query routing
│   ├── intent_classifier.py     # Intent classifier
│   ├── data_loader.py           # Data loading utilities
│   ├── cli.py                   # CLI interface
│   └── api.py                   # FastAPI app (src version)
├── scripts/
│   ├── smart_extractor.py       # PDF → JSONL with rich metadata
│   ├── vectorstore_builder.py   # JSONL → ChromaDB
│   ├── summarizer.py            # Section summarisation (Ollama)
│   ├── summarizer_v2.py         # Updated summariser
│   ├── create_summarization_dataset_v2.py
│   ├── validate_summaries.py
│   ├── evaluate.py              # Retrieval eval (Hit@k, intent accuracy)
│   └── run_query.py
├── prompts/                     # Prompt templates
├── data/
│   ├── corpus_manifest.csv      # Audited corpus record (133 PDFs, SHA256, metadata)
│   ├── raw/central/             # Source PDFs  ← not committed (size)
│   ├── parsed_structured/       # Structured JSON (8 core acts shipped)
│   ├── parsed_enriched/         # Enriched JSON with keywords
│   └── vectorstore/central/     # ChromaDB index  ← not committed (size)
├── streamlit_app.py             # Streamlit demo UI
├── legal_ai_demo.clean.ipynb    # Jupyter walkthrough
├── notebooks_archived/          # Exploration notebooks (reference)
├── requirements.txt
├── .env.example
└── LICENSE
```

---

## Reproducing the Vector Store

1. Obtain PDFs of Indian legal acts (publicly available from [India Code](https://www.indiacode.nic.in/))
2. Place them in `data/raw/central/`
3. Run the pipeline:

```bash
python scripts/smart_extractor.py       # extract sections + metadata (~69k chunks)
python scripts/vectorstore_builder.py   # embed + index into ChromaDB (cosine)
python scripts/summarizer.py            # (optional) generate summaries
```

The pipeline is designed to handle the full 133-act corpus. The 8 structured JSON files shipped in `data/parsed_structured/` are included as a reference sample.

---

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes and submit a pull request

**Note on tests:** Backend RAG tests are being rewritten to match the current `answer()` / `retrieve_statutes()` API. Contributions welcome.

---

## License

MIT — see [LICENSE](LICENSE).

---

## Acknowledgments

- [Sentence-BERT](https://www.sbert.net/) for semantic embeddings
- [ChromaDB](https://www.trychroma.com/) for vector storage
- [FastAPI](https://fastapi.tiangolo.com/) for the REST API
- [Streamlit](https://streamlit.io/) for the demo UI
- [Ollama](https://ollama.com/) for local LLM inference
- [India Code](https://www.indiacode.nic.in/) for legal document sources

---

## Author

**Abhinav Sikhwal**  
ML Engineer & Applied Researcher  
[LinkedIn](https://www.linkedin.com/in/abhinav-sikhwal/) | [GitHub](https://github.com/abhisikhwal)
