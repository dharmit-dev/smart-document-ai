import pymupdf


def make_pdf(filename: str, pages: list[str]) -> None:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((50, 72), text, fontsize=11)
    doc.save(filename)


if __name__ == "__main__":
    make_pdf(
        "acme_remote_work_policy.pdf",
        [
            "ACME CORP REMOTE WORK & HYBRID POLICY (2026)\n"
            "Effective Date: January 15, 2026\n\n"
            "1. Eligibility & Schedule\n"
            "Full-time employees who have completed their 90-day onboarding period may work remotely up to 3 days per week with direct manager approval.\n"
            "Core collaboration hours are 10:00 AM to 3:00 PM IST across all engineering and product teams.\n\n"
            "2. Security & VPN Requirements\n"
            "Employees working outside corporate offices must connect through the WireGuard corporate VPN before accessing staging databases or internal dashboards.",
            "3. Home Office Equipment Stipend\n"
            "Full-time employees receive a one-time home office stipend of $600 USD to purchase an ergonomic chair, external monitor, desk, or noise-canceling headset.\n"
            "Itemized receipts must be submitted via the Expensify portal within 30 calendar days of purchase.\n\n"
            "4. Internet Reimbursement\n"
            "Acme Corp reimburses up to $45 per month for high-speed home fiber internet (minimum 100 Mbps download speed required).",
        ],
    )
    make_pdf(
        "project_apollo_architecture.pdf",
        [
            "PROJECT APOLLO — RAG SYSTEM ARCHITECTURE SPECIFICATION\n"
            "Document Version: 2.4 | Author: Platform AI Team\n\n"
            "1. Ingestion & Chunking Pipeline\n"
            "Incoming PDF documents are parsed page-by-page using PyMuPDF (pymupdf) to preserve exact page numbers.\n"
            "Extracted text is split using a sliding window chunker configured with a chunk_size of 1000 characters and a chunk_overlap of 200 characters, snapping to whitespace boundaries.",
            "2. Vector Embeddings & ChromaDB Storage\n"
            "Each text chunk is embedded using Google's gemini-embedding-001 model with task_type set to RETRIEVAL_DOCUMENT.\n"
            "Vectors and metadata (source filename, page number, chunk_index) are persisted in a local ChromaDB HNSW index configured with cosine distance.\n\n"
            "3. Grounded Generation & Citations\n"
            "At query time, the retriever embeds the query with RETRIEVAL_QUERY, fetches the top-k chunks, and passes them to gemini-3.5-flash-lite at temperature 0.1 with strict [Filename, Page X] citation rules.",
        ],
    )
    print("Sample PDFs generated successfully.")
