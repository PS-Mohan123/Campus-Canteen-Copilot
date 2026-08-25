import os
import re
from collections import defaultdict
from pypdf import PdfReader
import docx

def parse_txt(file_path: str) -> str:
    """Reads content of a plain text file."""
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()

def parse_pdf_to_records(file_path: str) -> list[dict]:
    """
    Extracts structured menu records from tabular or line-based PDF files
    by grouping text elements by Y coordinate.
    """
    reader = PdfReader(file_path)
    records = []
    filename = os.path.basename(file_path)

    for page in reader.pages:
        text_blocks = []
        def visitor(text, cm, tm, font_dict, font_size):
            t = text.strip()
            if t:
                # tm[5] is y (top to bottom), tm[4] is x (left to right)
                # Round Y to group cells on the same horizontal line
                text_blocks.append((round(tm[5] / 3.5) * 3.5, round(tm[4], 1), t))

        page.extract_text(visitor_text=visitor)

        rows_by_y = defaultdict(list)
        for y, x, t in text_blocks:
            rows_by_y[y].append((x, t))

        sorted_y = sorted(rows_by_y.keys(), reverse=True)

        for y in sorted_y:
            row_items = sorted(rows_by_y[y], key=lambda item: item[0])
            cell_texts = [item[1] for item in row_items]
            row_str = " ".join(cell_texts).lower()

            # Skip page headers / title / note footers
            if "bakery menu" in row_str or "sample menu" in row_str or "note:" in row_str or "actual bakery" in row_str:
                continue

            # Skip header row if it contains column titles
            if ("item" in row_str or "food" in row_str or "dish" in row_str) and ("price" in row_str or "category" in row_str or "cost" in row_str or "prep" in row_str):
                continue

            if len(cell_texts) >= 2:
                item_name = cell_texts[0]
                category = "Bakery"
                if len(cell_texts) > 1 and not re.search(r'^\d+$', cell_texts[1]):
                    category = cell_texts[1]

                price = 0.0
                spice_level = "Not specified"
                prep_time = "Not specified"
                rating = "Not specified"
                protein = "Not specified"
                calories = "Not specified"
                nutrition = "Not specified"
                availability = True

                for cell in cell_texts:
                    cl = cell.lower()
                    # Price extraction
                    price_match = re.search(r'^\d+(?:\.\d+)?$', cell.replace('₹', '').replace('rs', '').strip())
                    if price_match and price == 0.0:
                        try:
                            price = float(price_match.group(0))
                        except ValueError:
                            pass

                    # Spice level extraction
                    if any(s in cl for s in ['mild', 'medium', 'high', 'spicy', 'none', 'low']):
                        spice_level = cell.capitalize()

                    # Prep time extraction
                    elif any(t in cl for t in ['min', 'sec', 'hr', 'hour']):
                        prep_time = cell

                if item_name and item_name.lower() not in ["item", "name", "food", "total", "category", "price", "prep time", "spice level"]:
                    name_lower = item_name.lower()
                    is_veg = not any(non_veg_kw in name_lower for non_veg_kw in ["chicken", "egg", "mutton", "fish", "pork", "beef", "prawn", "crab"])

                    records.append({
                        "name": item_name,
                        "item": item_name,
                        "category": category,
                        "price": price,
                        "spice_level": spice_level,
                        "preparation_time": prep_time,
                        "vegetarian": is_veg,
                        "availability": availability,
                        "rating": rating,
                        "protein": protein,
                        "calories": calories,
                        "nutrition": nutrition,
                        "best_for": f"Bakery item from {filename}",
                        "source": filename
                    })

    return records

def parse_pdf(file_path: str) -> str:
    """Extracts text from a PDF file using pypdf."""
    reader = PdfReader(file_path)
    text_parts = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            text_parts.append(text)
    return "\n".join(text_parts)

def parse_docx(file_path: str) -> str:
    """Extracts text from a DOCX file using python-docx."""
    doc = docx.Document(file_path)
    text_parts = []
    for paragraph in doc.paragraphs:
        if paragraph.text:
            text_parts.append(paragraph.text)
    for table in doc.tables:
        for row in table.rows:
            row_text = [cell.text for cell in row.cells if cell.text]
            if row_text:
                text_parts.append(" | ".join(row_text))
    return "\n".join(text_parts)

def parse_document(file_path: str) -> str:
    """Parses a document based on its extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.txt':
        return parse_txt(file_path)
    elif ext == '.pdf':
        return parse_pdf(file_path)
    elif ext == '.docx':
        return parse_docx(file_path)
    else:
        raise ValueError(f"Unsupported file format: {ext}")

