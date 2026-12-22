
from pathlib import Path
from pypdf import PdfReader
from docx import Document
import io


def extract_text(filename, data):
    ext = Path(filename).suffix.lower()

    if ext == ".txt":
        return data.decode("utf-8", errors="replace")

    if ext == ".pdf":
        return "\n".join(
            page.extract_text() or ""
            for page in PdfReader(io.BytesIO(data)).pages
        )

    if ext == ".docx":
        document = Document(io.BytesIO(data))
        extracted_content = []

        # Extract normal paragraphs
        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                extracted_content.append(paragraph.text)

        # Extract table contents
        for table in document.tables:
            for row in table.rows:
                row_text = [
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text.strip()
                ]

                if row_text:
                    extracted_content.append(" | ".join(row_text))

        return "\n".join(extracted_content)

    raise ValueError("Upload PDF, DOCX or TXT.")
