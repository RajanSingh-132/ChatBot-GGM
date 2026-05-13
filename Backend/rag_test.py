import argparse
import json
import os

from rag_engine import RAGEngine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Quick RAG test for PDF ingest + question answering.")
    parser.add_argument(
        "--pdf",
        type=str,
        default=None,
        help="Path to PDF file to ingest (required unless --skip_ingest is used)",
    )
    parser.add_argument(
        "--source",
        type=str,
        default="DSA_Book",
        help="Source label to store and filter (default: DSA_Book)",
    )
    parser.add_argument(
        "--question",
        type=str,
        default="What is the main topic discussed in this document?",
        help="Question to ask after retrieval.",
    )
    parser.add_argument(
        "--skip_ingest",
        action="store_true",
        help="Skip PDF ingest and only run retrieval + answer.",
    )
    parser.add_argument(
        "--top_k",
        type=int,
        default=5,
        help="How many chunks to retrieve (default: 5)",
    )
    return parser


def main():
    args = build_parser().parse_args()
    engine = RAGEngine()

    if not args.skip_ingest:
        if not args.pdf:
            raise ValueError("Please provide --pdf path, or use --skip_ingest.")
        pdf_path = args.pdf
        if not os.path.isabs(pdf_path):
            pdf_path = os.path.join(os.path.dirname(__file__), pdf_path)
        print(f"Ingesting PDF: {pdf_path}")
        inserted = engine.ingest_pdf(pdf_path=pdf_path, source_label=args.source)
        print(f"Inserted chunks: {inserted}")

    print(f"\nQuestion: {args.question}")
    result = engine.ask(question=args.question, source=args.source, top_k=args.top_k)

    print("\nAnswer:")
    print(result["answer"])

    print("\nRetrieved Context Preview:")
    preview = []
    for row in result["contexts"]:
        preview.append(
            {
                "source": row.get("source"),
                "page_number": row.get("page_number"),
                "score": row.get("score"),
                "chunk_index": row.get("chunk_index"),
                "text_preview": (row.get("text", "")[:220] + "...").replace("\n", " "),
            }
        )
    print(json.dumps(preview, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
