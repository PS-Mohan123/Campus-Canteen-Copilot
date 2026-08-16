import os
from pypdf import PdfReader
import docx

def parse_txt(file_path: str) -> str:
    """Reads content of a plain text file."""
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()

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
