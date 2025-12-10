from qdrant_client import QdrantClient

def test_vector_dim():
    client = QdrantClient(url="http://localhost:6333")
    collection_info = client.get_collection("physioai_docs_384")
    assert collection_info.vector_size == 384, f"Expected 384, got {collection_info.vector_size}"
