"""End-to-end live test verifying Supabase pgvector and Cloudflare Workers AI."""

import os
import sys
from backend.app.core.config import get_settings
from backend.app.embeddings.cloudflare_embeddings import CloudflareEmbeddings
from backend.app.generation.cloudflare_client import CloudflareWorkersAIClient
from backend.app.schemas.document import DocumentChunk
from backend.app.storage.supabase_pgvector import SupabasePgVectorStorageManager


def verify_live():
    print("=" * 70)
    print("VERIWEAVE LIVE CLOUD END-TO-END VERIFICATION")
    print("Supabase (pgvector) + Cloudflare Workers AI (LLM & Embeddings)")
    print("=" * 70)

    settings = get_settings()
    db_url = settings.resolved_database_url
    print(f"\n[1] Connecting to Supabase pgvector:")
    print(f"  - DB URL: {db_url.split('@')[-1]}")

    storage = SupabasePgVectorStorageManager(database_url=db_url)
    storage.ensure_collection("veriweave_documents", vector_size=384)
    info = storage.get_collection_info("veriweave_documents")
    print(f"  - Collection Info: {info}")

    print(f"\n[2] Cloudflare Workers AI Embeddings:")
    emb = CloudflareEmbeddings(
        account_id=settings.CLOUDFLARE_ACCOUNT_ID,
        api_token=settings.CLOUDFLARE_API_TOKEN,
        model=settings.CLOUDFLARE_EMBEDDING_MODEL,
        dimension=384,
    )
    test_text = "VeriWeave is an industry-grade adaptive retrieval and grounded generation platform."
    vector = emb.embed_query(test_text)
    print(f"  - Generated Vector Dimension: {len(vector)}")
    assert len(vector) == 384, "Vector must be 384 dimensions"

    print(f"\n[3] Upserting Chunk into live Supabase pgvector table:")
    chunk = DocumentChunk(
        chunk_id="live-test-chunk-1",
        doc_id="live-doc-1",
        filename="live_cloud_spec.txt",
        page_number=1,
        chunk_index=0,
        text=test_text,
        char_start=0,
        char_end=len(test_text),
        token_count_estimate=15,
        metadata={"category": "live_cloud_verification", "author": "Balaji Mali"},
    )
    upserted = storage.upsert_chunks(
        collection_name="veriweave_documents",
        chunks=[chunk],
        embeddings=[vector],
    )
    print(f"  - Chunks Upserted to Supabase: {upserted}")
    assert upserted == 1

    print(f"\n[4] Performing Vector Cosine Similarity Search in Supabase:")
    query_vector = emb.embed_query("What is VeriWeave?")
    results = storage.search_similar(
        collection_name="veriweave_documents",
        query_vector=query_vector,
        top_k=2,
    )
    print(f"  - Search Results retrieved: {len(results)}")
    for r in results:
        print(f"    -> [Score: {r.score:.4f}] {r.filename} (ID: {r.chunk_id}): '{r.text}'")
    assert len(results) >= 1
    assert results[0].chunk_id == "live-test-chunk-1"

    print(f"\n[5] Generating Grounded Answer via Cloudflare Workers AI:")
    llm = CloudflareWorkersAIClient(
        account_id=settings.CLOUDFLARE_ACCOUNT_ID,
        api_token=settings.CLOUDFLARE_API_TOKEN,
        model=settings.CLOUDFLARE_LLM_MODEL,
    )
    ans, model, is_fallback = llm.generate(
        prompt="Based on the retrieved context, what is VeriWeave?",
        retrieved_chunks=results,
    )
    print(f"  - Model: {model} (Fallback: {is_fallback})")
    print(f"  - Answer:\n{ans}")
    assert len(ans) > 10

    print(f"\n[6] Cleaning up test chunk from live Supabase table:")
    deleted = storage.delete_document(collection_name="veriweave_documents", doc_id="live-doc-1")
    print(f"  - Deleted Chunks: {deleted}")
    assert deleted >= 1

    print("\n" + "=" * 70)
    print("LIVE CLOUD VERIFICATION SUCCESSFUL: 100% OPERATIONAL!")
    print("=" * 70)


if __name__ == "__main__":
    verify_live()
