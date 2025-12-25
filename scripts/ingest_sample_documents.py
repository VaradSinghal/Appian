"""
Script to ingest sample documents for testing.
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion import DocumentParser, DocumentChunker, MetadataExtractor
from src.vector_store import EmbeddingGenerator, create_vector_store
from dotenv import load_dotenv

load_dotenv()


def ingest_sample_documents():
    """Ingest all sample documents from tests/sample_documents."""
    
    # Initialize components
    embedding_model_type = os.getenv("EMBEDDING_MODEL", "sentence-transformers")
    embedding_generator = EmbeddingGenerator(model_type=embedding_model_type)
    vector_store = create_vector_store(embedding_generator)
    
    parser = DocumentParser()
    chunk_size = int(os.getenv("CHUNK_SIZE", "500"))
    chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "50"))
    chunker = DocumentChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    metadata_extractor = MetadataExtractor()
    
    # Sample documents directory
    sample_dir = Path(__file__).parent.parent / "tests" / "sample_documents"
    
    if not sample_dir.exists():
        print(f"Sample documents directory not found: {sample_dir}")
        return
    
    # Metadata for each document
    document_metadata = {
        "sample_policy.txt": {
            "jurisdiction": "CA",
            "effective_date": "2023-01-01",
            "document_type": "policy",
            "policy_type": "flood_policy"
        },
        "regulations_ca_2023.txt": {
            "jurisdiction": "CA",
            "effective_date": "2023-03-15",
            "document_type": "regulation"
        },
        "sop_claim_processing.txt": {
            "jurisdiction": "CA",
            "effective_date": "2023-06-01",
            "document_type": "sop"
        }
    }
    
    # Process each document
    for doc_file in sample_dir.glob("*.txt"):
        print(f"\nProcessing: {doc_file.name}")
        
        try:
            # Parse
            pages = parser.parse(str(doc_file))
            print(f"  Parsed {len(pages)} pages")
            
            # Chunk
            chunks = chunker.chunk_pages(pages)
            print(f"  Created {len(chunks)} chunks")
            
            # Extract metadata
            metadata = document_metadata.get(doc_file.name, {})
            enriched_chunks = []
            for chunk in chunks:
                chunk_metadata = metadata_extractor.extract(chunk, metadata)
                enriched_chunk = {**chunk, **chunk_metadata}
                enriched_chunks.append(enriched_chunk)
            
            # Generate embeddings
            print(f"  Generating embeddings...")
            chunk_texts = [chunk['content'] for chunk in enriched_chunks]
            embeddings = embedding_generator.generate(chunk_texts)
            
            # Store
            vector_store.add_chunks(enriched_chunks, embeddings)
            print(f"  [OK] Ingested successfully")
            
        except Exception as e:
            print(f"  [ERROR] Error processing {doc_file.name}: {str(e)}")
    
    # Print stats
    stats = vector_store.get_stats()
    print(f"\n{'='*50}")
    print(f"Total chunks in vector store: {stats['total_chunks']}")
    print(f"Vector store path: {stats['store_path']}")
    print(f"{'='*50}")


if __name__ == "__main__":
    ingest_sample_documents()

