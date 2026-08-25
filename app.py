import os
import streamlit as st

from ingest import run_ingestion, CHROMA_DB_DIR
from rag import run_rag_copilot, get_chroma_collection

# Streamlit Page Setup
st.set_page_config(
    page_title="Campus Canteen Copilot",
    page_icon="🥪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.1rem;
    }
    .sub-title {
        font-size: 1.05rem;
        color: #4B5563;
        margin-bottom: 1.5rem;
    }
    .rec-container {
        background: #F0FDF4;
        border: 1px solid #BBF7D0;
        border-left: 6px solid #16A34A;
        border-radius: 10px;
        padding: 1.5rem;
        margin-top: 1rem;
        margin-bottom: 1.5rem;
    }
    .item-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1.2rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.03);
    }
    .badge {
        display: inline-block;
        padding: 0.2rem 0.55rem;
        font-size: 0.78rem;
        font-weight: 600;
        border-radius: 6px;
        margin-right: 0.35rem;
        margin-bottom: 0.3rem;
    }
    .badge-price { background-color: #DBEAFE; color: #1E40AF; }
    .badge-protein { background-color: #DCFCE7; color: #166534; }
    .badge-sim { background-color: #FEF3C7; color: #92400E; }
    .badge-veg { background-color: #D1FAE5; color: #065F46; }
    .badge-nonveg { background-color: #FEE2E2; color: #991B1B; }
    .badge-avail { background-color: #E0E7FF; color: #3730A3; }
    .badge-out { background-color: #F3F4F6; color: #6B7280; }
</style>
""", unsafe_allow_html=True)


# Sidebar Configuration
with st.sidebar:
    st.image("https://img.icons8.com/color/96/hamburger.png", width=70)
    st.title("Copilot Control")
    st.markdown("---")
    
    st.subheader("📁 Upload Custom Dataset")
    uploaded_files = st.file_uploader(
        "Upload PDF, DOCX, or TXT files",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True
    )
    
    if uploaded_files:
        os.makedirs("uploads", exist_ok=True)
        for uploaded_file in uploaded_files:
            file_path = os.path.join("uploads", uploaded_file.name)
            with open(file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
        st.success(f"Uploaded {len(uploaded_files)} files successfully.")

    if os.path.exists("uploads"):
        files = [f for f in os.listdir("uploads") if os.path.isfile(os.path.join("uploads", f))]
        if files:
            st.caption("Uploaded documents:")
            for f in files:
                col_file, col_del = st.columns([3, 1])
                col_file.markdown(f"- `{f}`")
                if col_del.button("🗑️", key=f"del_{f}", help=f"Delete {f}"):
                    file_to_remove = os.path.join("uploads", f)
                    if os.path.exists(file_to_remove):
                        os.remove(file_to_remove)
                        st.toast(f"Deleted {f}. Click (Re)Ingest to update database.")
                        st.rerun()
            
            if st.button("🗑️ Clear All Uploads", use_container_width=True):
                for f in files:
                    os.remove(os.path.join("uploads", f))
                st.toast("Cleared all uploaded files!")
                st.rerun()

    st.markdown("---")
    st.subheader("🛠️ Vector DB Status")
    db_exists = os.path.exists(CHROMA_DB_DIR) or os.path.exists("./chroma_db")
    item_count = 0
    
    if db_exists:
        try:
            coll = get_chroma_collection()
            item_count = coll.count()
            st.success(f"Vector Store Active ({item_count} items/chunks)")
        except Exception:
            st.warning("Database not initialized yet.")
    else:
        st.warning("Vector database folder missing.")

    if st.button("🔄 (Re)Ingest All Data", use_container_width=True):
        with st.spinner("Ingesting all datasets & embedding with EmbeddingGemma..."):
            try:
                run_ingestion()
                st.success("Ingestion completed successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"Ingestion failed: {e}")

    st.markdown("---")
    st.subheader("🤖 Models in Use")
    st.markdown("- **Embedding Model:** `embeddinggemma` (Ollama)")
    st.markdown("- **LLM Generator:** `gemma3:1b` (Ollama)")
    st.markdown("- **Vector Store:** `Chroma MockDB` (Pure Python/Numpy)")

    st.markdown("---")
    st.caption("Campus Canteen Copilot v2.0 | Educational PoC for Product Squad L1 AI/Data Engineer Task")


# Main Page UI
st.markdown("<div class='main-title'>🥪 Campus Canteen Copilot</div>", unsafe_allow_html=True)
st.markdown(
    "<div class='sub-title'>Smart AI food recommendations grounded strictly in real-time canteen menu vector retrieval (RAG).</div>",
    unsafe_allow_html=True
)

# Auto-ingest warning if database empty
if not db_exists or item_count == 0:
    st.info("💡 **Initial Setup Needed:** ChromaDB vector database is empty. Click below to ingest the menu data.")
    if st.button("🚀 Ingest Menu Data Now"):
        with st.spinner("Embedding menu items into ChromaDB..."):
            run_ingestion()
            st.success("Done! Menu ingested.")
            st.rerun()

# Sample Presets
st.markdown("##### ⚡ Quick Example Questions:")
col1, col2, col3, col4 = st.columns(4)

preset_query = ""
if col1.button("🏋️ Gym in 30m under ₹80", use_container_width=True):
    preset_query = "I have ₹80, I'm hungry, and I have gym in 30 minutes. What should I eat?"
if col2.button("🌶️ Spicy Veg Snack < ₹50", use_container_width=True):
    preset_query = "Looking for a spicy vegetarian snack under ₹50."
if col3.button("🍗 High Protein Meal", use_container_width=True):
    preset_query = "High protein non-vegetarian lunch meal with rating above 4.5."
if col4.button("🥤 Healthy Drink / Shake", use_container_width=True):
    preset_query = "What is a healthy low calorie beverage or high protein smoothie?"

# User Input Form
user_query = st.text_input(
    "Ask Campus Canteen Copilot:",
    value=preset_query if preset_query else "",
    placeholder="e.g., I have ₹80, I'm hungry, and I have gym in 30 minutes. What should I eat?",
    key="query_input"
)

top_k = st.slider("Top RAG Matches to Retrieve (k)", min_value=1, max_value=5, value=3)

if st.button("🔍 Get Recommendation", type="primary", use_container_width=True) or (user_query and preset_query):
    if not user_query.strip():
        st.warning("Please enter a question or select a preset.")
    elif not db_exists or item_count == 0:
        st.error("Please run ingestion from sidebar first!")
    else:
        with st.spinner("1️⃣ Querying EmbeddingGemma → 2️⃣ Searching ChromaDB → 3️⃣ Prompting Gemma 3 1B..."):
            try:
                rag_result = run_rag_copilot(user_query, top_k=top_k)
                
                is_out_of_dataset = rag_result.get("is_out_of_dataset", False)

                # Display AI Recommendation Section
                st.markdown("### 🤖 Gemma 3 1B Recommendation")
                st.markdown(
                    f"<div class='rec-container'>{rag_result['recommendation']}</div>",
                    unsafe_allow_html=True
                )

                if is_out_of_dataset:
                    st.info("ℹ️ **Out-of-Dataset Notice:** The item or topic requested is not available on the Campus Canteen menu.")

                # Display RAG Verification Section
                st.markdown("---")
                if is_out_of_dataset:
                    with st.expander("🔍 RAG Vector Inspector (Nearest Database Matches for Debugging)", expanded=False):
                        st.caption("These nearest vector items were retrieved from ChromaDB but flagged as low similarity / out-of-dataset.")
                        for idx, item in enumerate(rag_result["retrieved_items"], start=1):
                            if item.get("category") == "Document Chunk":
                                st.markdown(
                                    f"""
                                    <div class='item-card'>
                                        <div style='display: flex; justify-content: space-between; align-items: center;'>
                                            <h4 style='margin:0; color:#1F2937;'>#{idx} 📄 {item['name']}</h4>
                                            <div>
                                                <span class='badge badge-sim'>Similarity: {item['similarity_score']}</span>
                                                <span class='badge badge-avail'>Document Reference</span>
                                            </div>
                                        </div>
                                        <details open style='font-size: 0.85rem; color: #374151; margin-top: 0.6rem;'>
                                            <summary>Raw Document Text Sent to Gemma 3 1B</summary>
                                            <pre style='background:#F1F5F9; padding:0.6rem; border-radius:6px; font-size:0.8rem; font-family:monospace; white-space: pre-wrap;'>{item['document']}</pre>
                                        </details>
                                    """,
                                    unsafe_allow_html=True
                                )
                            else:
                                is_veg = bool(item.get("vegetarian"))
                                veg_badge = "<span class='badge badge-veg'>🌱 Vegetarian</span>" if is_veg else "<span class='badge badge-nonveg'>🍗 Non-Veg</span>"
                                is_avail = bool(item.get("availability"))
                                avail_badge = "<span class='badge badge-avail'>✅ In Stock</span>" if is_avail else "<span class='badge badge-out'>❌ Out of Stock</span>"
                                price_num = float(item.get('price', 0))
                                price_display = f"₹{int(price_num)}" if price_num.is_integer() else f"₹{price_num}"
                                rating_val = item.get('rating')
                                rating_display = f"{rating_val}/5" if isinstance(rating_val, (int, float)) and rating_val > 0 else str(rating_val)

                                st.markdown(
                                    f"""
                                    <div class='item-card'>
                                        <div style='display: flex; justify-content: space-between; align-items: center;'>
                                            <h4 style='margin:0; color:#1F2937;'>#{idx} {item['name']}</h4>
                                            <div>
                                                <span class='badge badge-sim'>Similarity: {item['similarity_score']}</span>
                                                <span class='badge badge-price'>{price_display}</span>
                                            </div>
                                        </div>
                                        <div style='margin-top: 0.5rem;'>
                                            <span class='badge badge-protein'>💪 Protein: {item['protein']}</span>
                                            <span class='badge badge-price'>🔥 {item['calories']}</span>
                                            <span class='badge badge-price'>⭐ Rating: {rating_display}</span>
                                            <span class='badge badge-price'>⏱️ Prep: {item.get('preparation_time', 'Not specified')}</span>
                                            <span class='badge badge-price'>🌶️ Spice: {item['spice_level']}</span>
                                            {veg_badge}
                                            {avail_badge}
                                        </div>
                                        <p style='margin-top: 0.6rem; font-size: 0.9rem; color: #4B5563;'>
                                            <b>Best For:</b> {item['best_for']}
                                        </p>
                                    </div>
                                    """,
                                    unsafe_allow_html=True
                                )
                else:
                    st.markdown(f"### 🔍 RAG Verification Panel (Top {len(rag_result['retrieved_items'])} Retrieved Context Items)")
                    st.caption("This panel proves that Gemma 3 1B received ONLY these retrieved items from ChromaDB vector search as context.")

                    for idx, item in enumerate(rag_result["retrieved_items"], start=1):
                        if item.get("category") == "Document Chunk":
                            st.markdown(
                                f"""
                                <div class='item-card'>
                                    <div style='display: flex; justify-content: space-between; align-items: center;'>
                                        <h4 style='margin:0; color:#1F2937;'>#{idx} 📄 {item['name']}</h4>
                                        <div>
                                            <span class='badge badge-sim'>Similarity: {item['similarity_score']}</span>
                                            <span class='badge badge-avail'>Document Reference</span>
                                        </div>
                                    </div>
                                    <details open style='font-size: 0.85rem; color: #374151; margin-top: 0.6rem;'>
                                        <summary>Raw Document Text Sent to Gemma 3 1B</summary>
                                        <pre style='background:#F1F5F9; padding:0.6rem; border-radius:6px; font-size:0.8rem; font-family:monospace; white-space: pre-wrap;'>{item['document']}</pre>
                                    </details>
                                </div>
                                """,
                                unsafe_allow_html=True
                            )
                        else:
                            is_veg = bool(item.get("vegetarian"))
                            veg_badge = (
                                "<span class='badge badge-veg'>🌱 Vegetarian</span>"
                                if is_veg
                                else "<span class='badge badge-nonveg'>🍗 Non-Veg</span>"
                            )
                            is_avail = bool(item.get("availability"))
                            avail_badge = (
                                "<span class='badge badge-avail'>✅ In Stock</span>"
                                if is_avail
                                else "<span class='badge badge-out'>❌ Out of Stock</span>"
                            )
                            price_num = float(item.get('price', 0))
                            price_display = f"₹{int(price_num)}" if price_num.is_integer() else f"₹{price_num}"
                            rating_val = item.get('rating')
                            rating_display = f"{rating_val}/5" if isinstance(rating_val, (int, float)) and rating_val > 0 else str(rating_val)

                            st.markdown(
                                f"""
                                <div class='item-card'>
                                    <div style='display: flex; justify-content: space-between; align-items: center;'>
                                        <h4 style='margin:0; color:#1F2937;'>#{idx} {item['name']}</h4>
                                        <div>
                                            <span class='badge badge-sim'>Similarity: {item['similarity_score']}</span>
                                            <span class='badge badge-price'>{price_display}</span>
                                        </div>
                                    </div>
                                    <div style='margin-top: 0.5rem;'>
                                        <span class='badge badge-protein'>💪 Protein: {item['protein']}</span>
                                        <span class='badge badge-price'>🔥 {item['calories']}</span>
                                        <span class='badge badge-price'>⭐ Rating: {rating_display}</span>
                                        <span class='badge badge-price'>⏱️ Prep: {item.get('preparation_time', 'Not specified')}</span>
                                        <span class='badge badge-price'>🌶️ Spice: {item['spice_level']}</span>
                                        {veg_badge}
                                        {avail_badge}
                                    </div>
                                    <p style='margin-top: 0.6rem; font-size: 0.9rem; color: #4B5563;'>
                                        <b>Best For:</b> {item['best_for']}
                                    </p>
                                    <details style='font-size: 0.82rem; color: #6B7280; margin-top: 0.4rem;'>
                                        <summary>Raw Vector Document Text sent to Gemma 3 1B</summary>
                                        <pre style='background:#F1F5F9; padding:0.5rem; border-radius:6px; font-size:0.78rem; font-family:monospace;'>{item['document']}</pre>
                                    </details>
                                </div>
                                """,
                                unsafe_allow_html=True
                            )

            except Exception as e:
                st.error(f"Error processing RAG query: {e}")


if __name__ == "__main__":
    import sys
    from streamlit.runtime import exists
    if not exists():
        from streamlit.web import cli as stcli
        sys.argv = ["streamlit", "run", sys.argv[0]]
        sys.exit(stcli.main())


