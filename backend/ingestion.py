import pymupdf
from docx import Document
from typing import List, Dict, Any


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def _chunk_text(
    text: str,
    filename: str,
    page: int,
    chunk_size: int,
    overlap: int,
    total_pages: int,
) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []
    text = text.strip()
    if not text:
        return chunks

    start = 0
    text_len = len(text)
    chunk_index = 0

    while start < text_len:
        end = start + chunk_size
        if end < text_len:
            last_space = text.rfind(" ", start, end)
            if last_space != -1 and last_space > start:
                end = last_space

        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append(
                {
                    "id": f"{filename}_p{page}_c{chunk_index}",
                    "text": chunk_text,
                    "metadata": {
                        "source": filename,
                        "page": page,
                        "chunk_index": chunk_index,
                        "total_pages": total_pages,
                    },
                }
            )
            chunk_index += 1

        next_start = end - overlap
        if next_start <= start:
            next_start = end
        start = next_start

    return chunks


def extract_and_chunk_pdf(
    file_bytes: bytes,
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> List[Dict[str, Any]]:
    """Extract text page-by-page from a PDF and split into overlapping, word-safe chunks."""
    doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    chunks: List[Dict[str, Any]] = []
    total_pages = len(doc)

    try:
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text").strip()
            if text:
                page_chunks = _chunk_text(
                    text,
                    filename,
                    page_num + 1,
                    chunk_size,
                    overlap,
                    total_pages,
                )
                for local_index, chunk in enumerate(page_chunks):
                    global_index = len(chunks) + local_index
                    chunk["id"] = f"{filename}_p{page_num + 1}_c{global_index}"
                    chunk["metadata"]["chunk_index"] = global_index
                chunks.extend(page_chunks)
    finally:
        doc.close()

    return chunks


def extract_and_chunk_docx(
    file_bytes: bytes,
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> List[Dict[str, Any]]:
    """Extract paragraph and table text from a DOCX document."""
    from io import BytesIO

    document = Document(BytesIO(file_bytes))
    text_blocks: List[str] = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            text_blocks.append(paragraph.text.strip())

    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text:
                text_blocks.append(row_text)

    return _chunk_text(
        "\n".join(text_blocks),
        filename,
        page=1,
        chunk_size=chunk_size,
        overlap=overlap,
        total_pages=1,
    )


def extract_and_chunk_text(
    file_bytes: bytes,
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> List[Dict[str, Any]]:
    """Decode plain text or Markdown and split it into chunks."""
    for encoding in ("utf-8-sig", "utf-8", "utf-16"):
        try:
            text = file_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = file_bytes.decode("latin-1")

    return _chunk_text(
        text,
        filename,
        page=1,
        chunk_size=chunk_size,
        overlap=overlap,
        total_pages=1,
    )


def extract_and_chunk_document(
    file_bytes: bytes,
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> List[Dict[str, Any]]:
    """Dispatch ingestion by file extension."""
    extension = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    extension = f".{extension}"
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file type. Supported formats: {supported}")

    if extension == ".pdf":
        return extract_and_chunk_pdf(file_bytes, filename, chunk_size, overlap)
    if extension == ".docx":
        return extract_and_chunk_docx(file_bytes, filename, chunk_size, overlap)
    return extract_and_chunk_text(file_bytes, filename, chunk_size, overlap)
