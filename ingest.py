import json
import os
import sys
import requests
import chromadb
from document_parser import parse_document, parse_pdf_to_records

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "embeddinggemma"

CHROMA_DB_DIR = "./chroma_db"
COLLECTION_NAME = "campus_canteen"

MENU_FILE = os.path.join("data", "menu.json")


def get_embedding(text):
    response = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={
            "model": EMBEDDING_MODEL,
            "input": text
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["embeddings"][0]


UPLOADS_DIR = "uploads"


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    """Splits text into chunks with overlap."""
    chunks = []
    if not text.strip():
        return chunks
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end].strip())
        start += (chunk_size - overlap)
    return chunks


def run_ingestion():

    print("Starting ingestion...")

    # Load menu items if menu.json exists
    menu_items = []
    menu_path = MENU_FILE if os.path.exists(MENU_FILE) else os.path.join("data", "menu.json")
    if os.path.exists(menu_path):
        try:
            with open(menu_path, "r", encoding="utf-8") as file:
                menu_items = json.load(file)
            print(f"Menu items found in {menu_path}: {len(menu_items)}")
        except Exception as e:
            print(f"Warning: Failed to load menu file: {e}")
    else:
        print("menu.json not found, skipping menu loading.")

    # Clean persistent database directory if re-ingesting
    if os.path.exists(CHROMA_DB_DIR):
        try:
            import shutil
            shutil.rmtree(CHROMA_DB_DIR)
        except Exception as e:
            print(f"Notice: {e}")

    client = chromadb.PersistentClient(
        path=CHROMA_DB_DIR
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "hnsw:space": "cosine"
        }
    )

    documents = []
    embeddings = []
    metadatas = []
    ids = []

    print()
    print("Creating embeddings...")
    print()

    # Process menu items from menu.json
    for index, item in enumerate(menu_items):
        name = item.get("name", "")
        print(f"Embedding menu item [{index + 1}/{len(menu_items)}]: {name}")

        text = f"""
Item: {item.get('name', '')}
Category: {item.get('category', '')}
Price: ₹{item.get('price', '')}
Rating: {item.get('rating', '')}
Protein: {item.get('protein', 'Not specified')}
Calories: {item.get('calories', 'Not specified')}
Nutrition: {item.get('nutrition', 'Not specified')}
Preparation Time: {item.get('preparation_time', 'Not specified')}
Spice Level: {item.get('spice_level', '')}
Availability: {"Available" if item.get('available', True) else "Out of Stock"}
Diet: {"Vegetarian" if item.get('vegetarian', True) else "Non-Vegetarian"}
Best For: {item.get('best_for', '')}
"""
        embedding = get_embedding(text)
        documents.append(text.strip())
        embeddings.append(embedding)

        veg_val = item.get("vegetarian")
        if isinstance(veg_val, str):
            veg_val = veg_val.lower() == "true"
        else:
            veg_val = bool(veg_val)

        avail_val = item.get("available")
        if isinstance(avail_val, str):
            avail_val = avail_val.lower() == "true"
        else:
            avail_val = bool(avail_val)

        metadatas.append({
            "name": str(item.get("name", "")),
            "price": float(item.get("price", 0)),
            "category": str(item.get("category", "")),
            "vegetarian": veg_val,
            "spice_level": str(item.get("spice_level", "")),
            "preparation_time": str(item.get("preparation_time", "Not specified")),
            "protein": str(item.get("protein", "Not specified")),
            "calories": str(item.get("calories", "Not specified")),
            "nutrition": str(item.get("nutrition", "Not specified")),
            "rating": float(item.get("rating", 0.0)),
            "available": avail_val,
            "best_for": str(item.get("best_for", "")),
            "source": "menu.json"
        })
        ids.append(f"food_{index}")

    # Process uploaded documents
    if os.path.exists(UPLOADS_DIR):
        files = [f for f in os.listdir(UPLOADS_DIR) if os.path.isfile(os.path.join(UPLOADS_DIR, f))]
        print(f"Found {len(files)} files in {UPLOADS_DIR} folder.")
        
        doc_count = 0
        for filename in files:
            file_path = os.path.join(UPLOADS_DIR, filename)
            print(f"Parsing document: {filename}")
            try:
                # First check if the document contains structured menu item records (e.g. PDF tables)
                records = []
                if filename.lower().endswith('.pdf'):
                    records = parse_pdf_to_records(file_path)

                if records:
                    print(f"  Extracted {len(records)} structured item records from {filename}.")
                    for rec_idx, rec in enumerate(records):
                        doc_count += 1
                        rec_name = rec.get("name", "")
                        rec_price = rec.get("price", 0.0)
                        rec_cat = rec.get("category", "Bakery")
                        rec_veg = rec.get("vegetarian", True)
                        rec_spice = rec.get("spice_level", "Not specified")
                        rec_prep = rec.get("preparation_time", "Not specified")
                        rec_rating = rec.get("rating", "Not specified")
                        rec_protein = rec.get("protein", "Not specified")
                        rec_calories = rec.get("calories", "Not specified")
                        rec_nutrition = rec.get("nutrition", "Not specified")
                        rec_avail = rec.get("availability", True)
                        rec_best = rec.get("best_for", f"Bakery item from {filename}")

                        text = f"""
Item: {rec_name}
Category: {rec_cat}
Price: ₹{rec_price}
Rating: {rec_rating}
Protein: {rec_protein}
Calories: {rec_calories}
Nutrition: {rec_nutrition}
Preparation Time: {rec_prep}
Spice Level: {rec_spice}
Availability: {"Available" if rec_avail else "Out of Stock"}
Diet: {"Vegetarian" if rec_veg else "Non-Vegetarian"}
Best For: {rec_best}
"""
                        embedding = get_embedding(text)
                        documents.append(text.strip())
                        embeddings.append(embedding)

                        rating_num = float(rec_rating) if isinstance(rec_rating, (int, float)) else 0.0

                        metadatas.append({
                            "name": str(rec_name),
                            "price": float(rec_price),
                            "category": str(rec_cat),
                            "vegetarian": bool(rec_veg),
                            "spice_level": str(rec_spice),
                            "preparation_time": str(rec_prep),
                            "protein": str(rec_protein),
                            "calories": str(rec_calories),
                            "nutrition": str(rec_nutrition),
                            "rating": rating_num,
                            "available": bool(rec_avail),
                            "best_for": str(rec_best),
                            "source": filename
                        })
                        ids.append(f"doc_item_{filename}_{rec_idx}")
                else:
                    # Fallback for generic narrative documents
                    content = parse_document(file_path)
                    chunks = chunk_text(content)
                    print(f"  Split into {len(chunks)} chunks.")
                    
                    for chunk_idx, chunk in enumerate(chunks):
                        doc_count += 1
                        chunk_text_to_embed = f"Document: {filename} | Chunk {chunk_idx + 1}\nContent: {chunk}"
                        
                        embedding = get_embedding(chunk_text_to_embed)
                        documents.append(chunk_text_to_embed)
                        embeddings.append(embedding)
                        
                        metadatas.append({
                            "name": f"{filename} (Chunk {chunk_idx + 1})",
                            "price": 0.0,
                            "category": "Document Chunk",
                            "vegetarian": True,
                            "spice_level": "N/A",
                            "preparation_time": "N/A",
                            "protein": "N/A",
                            "calories": "N/A",
                            "nutrition": "N/A",
                            "rating": 0.0,
                            "available": True,
                            "best_for": "Document Reference",
                            "source": filename
                        })
                        ids.append(f"doc_{filename}_{chunk_idx}")
            except Exception as e:
                print(f"Error parsing {filename}: {e}")

    if documents:
        # Save persistent JSON vector store for vector similarity search
        os.makedirs(CHROMA_DB_DIR, exist_ok=True)
        vector_data = {
            "ids": ids,
            "documents": documents,
            "embeddings": embeddings,
            "metadatas": metadatas
        }
        with open(os.path.join(CHROMA_DB_DIR, "vector_store.json"), "w", encoding="utf-8") as f:
            json.dump(vector_data, f, ensure_ascii=False, indent=2)
        print("Successfully saved persistent local vector store (vector_store.json)!")

    print()
    print("=" * 40)
    print("INGESTION SUCCESSFUL")
    print("=" * 40)
    print(f"Total items stored: {len(documents)}")
    print(f"Database: {CHROMA_DB_DIR}")
    print(f"Collection: {COLLECTION_NAME}")
    print("=" * 40)


if __name__ == "__main__":
    run_ingestion()