import json
import os
import sys
import urllib.request
import chromadb
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


# ==============================
# CONFIGURATION
# ==============================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CHROMA_DB_DIR = os.path.join(BASE_DIR, "chroma_db")
COLLECTION_NAME = "campus_canteen"

EMBEDDING_MODEL = "embeddinggemma"
LLM_MODEL = "gemma3:1b"


# ==============================
# EMBEDDING
# ==============================

def get_embedding(text: str) -> list[float]:
    """
    Generate an embedding for the given text using Ollama.
    """

    url = "http://localhost:11434/api/embed"

    payload = json.dumps({
        "model": EMBEDDING_MODEL,
        "input": text
    }).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request) as response:
        result = json.loads(
            response.read().decode("utf-8")
        )

    return result["embeddings"][0]


# ==============================
# CHROMA COLLECTION
# ==============================

def get_chroma_collection():
    """
    Connect to the existing ChromaDB collection.
    """

    if not os.path.exists(CHROMA_DB_DIR):
        raise FileNotFoundError(
            "ChromaDB directory not found. "
            "Please run 'python ingest.py' first."
        )

    client = chromadb.PersistentClient(
        path=CHROMA_DB_DIR
    )

    return client.get_collection(
        name=COLLECTION_NAME
    )


# ==============================
# RETRIEVAL
# ==============================

def retrieve_relevant_items(
    query: str,
    top_k: int = 10
) -> list[dict]:
    """
    Retrieve menu items from ChromaDB.

    We retrieve up to 10 items because the current
    campus menu contains only 10 items.
    """

    collection = get_chroma_collection()

    # Convert user question into vector
    query_vector = get_embedding(query)

    # Get ALL available menu items
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k,
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved = []

    if not results:
        return retrieved

    if not results.get("ids"):
        return retrieved

    if len(results["ids"]) == 0:
        return retrieved

    for index in range(len(results["ids"][0])):

        metadata = results["metadatas"][0][index]
        document = results["documents"][0][index]
        distance = results["distances"][0][index]

        similarity = round(
            max(0.0, 1.0 - distance) * 100,
            1
        )

        raw_price = metadata.get("price", 0)
        try:
            price_val = float(raw_price)
        except (ValueError, TypeError):
            price_val = 0.0

        raw_veg = metadata.get("vegetarian", True)
        if isinstance(raw_veg, str):
            veg_val = raw_veg.lower() == "true"
        else:
            veg_val = bool(raw_veg)

        raw_avail = metadata.get("available") if metadata.get("available") is not None else metadata.get("availability", True)
        if isinstance(raw_avail, str):
            avail_val = raw_avail.lower() == "true"
        else:
            avail_val = bool(raw_avail)

        raw_rating = metadata.get("rating", 0)
        try:
            rating_val = float(raw_rating)
        except (ValueError, TypeError):
            rating_val = 0.0

        item = {
            "id": metadata.get("id"),
            "name": metadata.get("name"),
            "price": price_val,
            "category": metadata.get("category"),
            "protein": metadata.get("protein", "Not specified"),
            "calories": metadata.get("calories", "Not specified"),
            "spice_level": metadata.get("spice_level", "Medium"),
            "vegetarian": veg_val,
            "availability": avail_val,
            "rating": rating_val,
            "best_for": metadata.get("best_for", metadata.get("nutrition", "")),
            "document": document,
            "distance": round(distance, 4),
            "similarity_score": f"{similarity}%"
        }

        retrieved.append(item)

    return retrieved


# ==============================
# SIMPLE USER REQUIREMENT FILTER
# ==============================

def filter_menu_items(
    query: str,
    items: list[dict]
) -> list[dict]:
    """
    Apply simple rule-based filtering before
    sending the results to the LLM.

    This prevents obviously incorrect
    recommendations.
    """

    # Separate document chunks from structured canteen menu items
    document_chunks = [item for item in items if item.get("category") == "Document Chunk"]
    menu_items = [item for item in items if item.get("category") != "Document Chunk"]

    query_lower = query.lower()
    filtered = menu_items

    # --------------------------------
    # Vegetarian / Non-Vegetarian
    # --------------------------------

    if (
        "non-veg" in query_lower
        or "non veg" in query_lower
        or "nonvegetarian" in query_lower
    ):
        non_veg_items = [
            item for item in filtered
            if not item["vegetarian"]
        ]
        if non_veg_items:
            filtered = non_veg_items

    elif (
        "veg food" in query_lower
        or "vegetarian" in query_lower
        or "veg snack" in query_lower
        or "spicy veg" in query_lower
        or " veg " in query_lower
        or query_lower.startswith("veg")
    ):
        veg_items = [
            item for item in filtered
            if item["vegetarian"]
        ]
        if veg_items:
            filtered = veg_items

    # --------------------------------
    # Spicy
    # --------------------------------

    if "spicy" in query_lower:

        spicy_items = [
            item for item in filtered
            if str(item["spice_level"]).lower() in ["high", "spicy", "medium"]
        ]

        if spicy_items:
            filtered = spicy_items

    # --------------------------------
    # Budget
    # --------------------------------

    import re

    # Match currency or budget constraints: e.g. "under 50", "under ₹50", "below 80", "₹80", "rs 80"
    budget_matches = re.findall(
        r"(?:under|below|less than|budget|within|above|over|more than|greater than|₹|rs\.?|rupees)\s*(?:₹|rs\.?|rupees)?\s*(\d+)",
        query_lower
    )
    if not budget_matches:
        budget_matches = re.findall(r"(?:<|<=|>|>=)\s*(?:₹|rs\.?|rupees)?\s*(\d+)", query_lower)

    if budget_matches:
        budget = float(budget_matches[0])

        if (
            "above" in query_lower
            or "over" in query_lower
            or "more than" in query_lower
            or "greater than" in query_lower
            or ">" in query_lower
        ):
            budget_filtered = [
                item for item in filtered
                if item["price"] >= budget
            ]
            if budget_filtered:
                filtered = budget_filtered

        elif (
            "under" in query_lower
            or "below" in query_lower
            or "less than" in query_lower
            or "within" in query_lower
            or "<" in query_lower
        ):
            budget_filtered = [
                item for item in filtered
                if item["price"] <= budget
            ]
            if budget_filtered:
                filtered = budget_filtered

    return filtered + document_chunks


# ==============================
# LLM RECOMMENDATION
# ==============================

def generate_recommendation(
    query: str,
    retrieved_items: list[dict]
) -> str:
    """
    Send retrieved context information to Gemma
    and generate the final recommendation/answer.
    """

    if not retrieved_items:
        return (
            "I couldn't find any relevant items or documents matching "
            "your request. Please try another query."
        )

    # Check if there are document chunks in the retrieved items
    has_docs = any(item.get("category") == "Document Chunk" for item in retrieved_items)

    context_blocks = []

    if has_docs:
        for index, item in enumerate(retrieved_items, start=1):
            context_blocks.append(
                f"Source Document Chunk {index} (from {item['name']}):\n"
                f"{item['document']}"
            )
        
        context = "\n\n".join(context_blocks)
        
        system_prompt = f"""
You are a helpful AI Assistant.

Answer the user's question using the retrieved document context chunks provided below.

USER QUESTION:
{query}

RELEVANT CONTEXT CHUNKS:
{context}

IMPORTANT RULES:
1. Answer the question strictly using the provided context chunks. If the answer cannot be found in the context, clearly state that the information is not available in the documents.
2. Do not invent any facts, details, or extrapolate beyond the provided text.
3. Be clear, accurate, and direct.
"""
    else:
        for index, item in enumerate(retrieved_items, start=1):
            veg_status = (
                "Vegetarian"
                if item["vegetarian"]
                else "Non-Vegetarian"
            )

            availability = (
                "Available"
                if item["availability"]
                else "Out of Stock"
            )

            context_blocks.append(
                f"Option {index}:\n"
                f"Name: {item['name']}\n"
                f"Price: ₹{item['price']}\n"
                f"Category: {item['category']}\n"
                f"Protein: {item['protein']}\n"
                f"Calories: {item['calories']}\n"
                f"Spice Level: {item['spice_level']}\n"
                f"Diet: {veg_status}\n"
                f"Availability: {availability}\n"
                f"Rating: {item['rating']}/5\n"
                f"Best For: {item['best_for']}"
            )

        context = "\n\n".join(
            context_blocks
        )

        system_prompt = f"""
You are Campus Canteen Copilot.

Your job is to recommend food ONLY from the
menu items provided below.

USER QUESTION:
{query}

AVAILABLE MENU ITEMS:
{context}

IMPORTANT RULES:

1. Recommend only items from the menu.

2. Carefully follow the user's:
   - budget
   - vegetarian/non-vegetarian preference
   - spice preference
   - nutrition requirements
   - availability
   - gym/workout requirements
   - time requirements

3. Never invent food items.

4. Never invent prices.

5. Never invent nutrition information.

6. If the user's requirements cannot be satisfied,
   clearly say that no exact match is available.

7. If there are multiple suitable items,
   show the best 2-3 options.

8. Explain briefly why each option is suitable.

9. Mention:
   - Name
   - Price
   - Protein
   - Calories
   - Spice level
   - Rating

Give a clear and concise answer.
"""

    url = "http://localhost:11434/api/generate"

    payload = json.dumps({
        "model": LLM_MODEL,
        "prompt": system_prompt,
        "stream": False,
        "options": {
            "temperature": 0.2
        }
    }).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json"
        }
    )

    with urllib.request.urlopen(request) as response:

        result = json.loads(
            response.read().decode("utf-8")
        )

    return result.get(
        "response",
        "Unable to generate recommendation."
    ).strip()


# ==============================
# COMPLETE RAG PIPELINE
# ==============================

def run_rag_copilot(
    query: str,
    top_k: int = 10
) -> dict:
    """
    Complete RAG pipeline:

    User Query
        ↓
    Embedding
        ↓
    ChromaDB Retrieval
        ↓
    Requirement Filtering
        ↓
    Context Creation
        ↓
    Gemma LLM
        ↓
    Final Recommendation
    """

    # Step 1: Retrieve menu
    retrieved_items = retrieve_relevant_items(
        query,
        top_k=top_k
    )

    # Step 2: Apply user requirement filters
    filtered_items = filter_menu_items(
        query,
        retrieved_items
    )

    # Step 3: Generate recommendation
    recommendation = generate_recommendation(
        query,
        filtered_items
    )

    return {
        "query": query,
        "recommendation": recommendation,
        "retrieved_items": filtered_items
    }


# ==============================
# TEST
# ==============================

if __name__ == "__main__":

    test_query = (
        "I want spicy non-veg food "
        "above ₹200"
    )

    print(
        "\nTesting Campus Canteen RAG...\n"
    )

    try:

        result = run_rag_copilot(
            test_query
        )

        print(
            "=============================="
        )

        print("RETRIEVED MENU ITEMS")

        print(
            "=============================="
        )

        for item in result[
            "retrieved_items"
        ]:

            print(
                f"{item['name']} "
                f"- ₹{item['price']} "
                f"- {item['similarity_score']}"
            )

        print(
            "\n=============================="
        )

        print(
            "GEMMA RECOMMENDATION"
        )

        print(
            "=============================="
        )

        print(
            result["recommendation"]
        )

    except Exception as error:

        print(
            f"\nError: {error}"
        )