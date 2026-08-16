# 🥪 Campus Canteen Copilot

An educational Proof of Concept (PoC) AI assistant for recommending campus canteen food based on budget, gym/protein requirements, time, dietary preferences, spice tolerance, availability, and ratings.

Built for **Product Squad L1 AI/Data Engineer Task**.

---

## 🎯 Architecture & How RAG Works

Unlike basic prompt engineering where the entire menu is dumped into the context window, **Campus Canteen Copilot implements true Retrieval-Augmented Generation (RAG)**:

```
[menu.json] ──► ingest.py ──► EmbeddingGemma (768d) ──► ChromaDB Vector Store
                                                               │
[User Query] ──► EmbeddingGemma ──► Vector Similarity Search ──┘
                                          │
                                Top 3 Context Items
                                          │
                                          ▼
                            [Gemma 3 1B Prompt] ──► Recommendation
```

### RAG Workflow Steps:
1. **Ingestion (`ingest.py`)**: Menu items from `data/menu.json` are formatted into rich textual descriptions and embedded into 768-dimensional vectors using Ollama's `embeddinggemma:latest`. Embeddings & metadata are stored in a persistent `ChromaDB` vector database (`./chroma_db`).
2. **Retrieval (`rag.py`)**: When a user asks a question (e.g. *"I have ₹80, gym in 30 mins, what should I eat?"*), the query is embedded via `embeddinggemma:latest` and ChromaDB performs a cosine vector similarity search to retrieve the **Top 3** most relevant menu items.
3. **Augmented Prompting**: Only the **3 retrieved menu items** + user question are sent to Ollama's `gemma3:1b` model.
4. **Grounded Generation**: Gemma 3 1B analyzes the retrieved items against the user's constraints and outputs a clear recommendation with food name, price, nutrition, rating, and reasoning.
5. **Transparency Panel**: The Streamlit UI displays a dedicated **RAG Verification Panel** showing the exact 3 items retrieved from ChromaDB alongside their similarity scores.

---

## 📁 Project Directory Structure

```
Campus Canteen Copilot/
├── app.py           # Streamlit Web User Interface & RAG Inspector
├── rag.py           # RAG Engine (Embedding, ChromaDB Retrieval, Gemma 3 1B LLM Prompting)
├── ingest.py        # Menu JSON vector ingestion into ChromaDB
├── data/
│   └── menu.json    # 10 realistic campus canteen food items with metadata
├── chroma_db/       # Persistent ChromaDB vector database (generated upon ingestion)
├── requirements.txt # Minimal Python dependencies (streamlit, chromadb, ollama)
└── README.md        # Technical design, execution guide, and interview walkthrough
```

---

## 🚀 Quickstart Guide

### 1. Prerequisites
Ensure Python 3.10+ and Ollama are installed on your machine.
Ensure the following Ollama models are pulled and available locally:

```bash
ollama pull embeddinggemma:latest
ollama pull gemma3:1b
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run Menu Data Ingestion
Ingest menu items into the ChromaDB vector database:

```bash
python ingest.py
```
*Output confirmation:*
`✅ Ingestion complete! 10 items successfully stored in ChromaDB.`

### 4. Run the Streamlit Web Application
```bash
streamlit run app.py
```
Open your browser at `http://localhost:8501`.

---

## 💡 Example Queries & Demonstration

| Scenario | Example Query | Expected RAG Behaviour |
| :--- | :--- | :--- |
| **Gym & Budget** | *"I have ₹80, I'm hungry, and I have gym in 30 minutes. What should I eat?"* | Retrieves Paneer Tikka Roll (₹80, 18g protein) or Greek Yogurt Parfait (₹75, 15g protein). |
| **Spicy Veg Snack** | *"Looking for a spicy vegetarian snack under ₹50."* | Retrieves Spicy Samosa Chaat (₹40, Spicy, Veg). |
| **High Protein Lunch** | *"High protein non-vegetarian lunch meal with rating above 4.5."* | Retrieves Grilled Chicken & Rice Bowl (35g protein, 4.8 rating, ₹140) or Spicy Chicken Roll (24g protein, ₹100). |
| **Healthy Beverages** | *"What is a healthy low calorie beverage or high protein smoothie?"* | Retrieves Whey Protein Smoothie (28g protein) or Greek Yogurt Parfait. |

---

## 🎓 Key Design Highlights for Interviews

1. **No Hallucinations**: Prompt strictness prevents Gemma 3 1B from inventing items, prices, or details outside the retrieved context.
2. **Minimal & Clean Stack**: Uses local Python libraries without heavy wrapper abstractions (no LangChain, no complex frameworks).
3. **Persistence**: Uses ChromaDB's `PersistentClient` so vector embeddings are calculated once and reused across sessions.
4. **Visual RAG Proof**: Demonstrates RAG mechanics directly in the Streamlit UI with raw document inspection and similarity percentage badges.
