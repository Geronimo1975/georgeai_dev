"""The Qdrant store: the serving index the avatar reads from under AGENT_BACKEND=qdrant_n8n.

Postgres `Chunk` stays the source of truth; this mirrors its vectors + a small payload into
Qdrant so an n8n-driven agent can read them. Point id == Chunk id, so re-indexing a document
(delete-by-doc_id, then upsert) never leaves stale points. Embeddings are the same 384-dim
fastembed vectors already stored on each Chunk — nothing is re-embedded here.
"""
import numpy as np
from django.conf import settings
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, FieldCondition, Filter, MatchValue, PointStruct, VectorParams

DIM = 384
COLLECTION = settings.QDRANT_COLLECTION
_client = None


def get_client():
    """The Qdrant client, built from settings. ``:memory:`` gives an in-process store (tests/dev)."""
    global _client
    if _client is None:
        if not settings.QDRANT_URL:
            raise RuntimeError("QDRANT_URL is not set")
        _client = QdrantClient(":memory:") if settings.QDRANT_URL == ":memory:" else QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY or None)
    return _client


def ensure_collection():
    """Create the collection (384-dim cosine) if it does not exist. Idempotent."""
    c = get_client()
    if not c.collection_exists(COLLECTION):
        c.create_collection(COLLECTION, vectors_config=VectorParams(size=DIM, distance=Distance.COSINE))


def _by_doc(doc_id):
    return Filter(must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))])


def upsert_document(doc):
    """Replace this document's points: delete the old ones, then upsert one per chunk."""
    c = get_client()
    c.delete(COLLECTION, points_selector=_by_doc(doc.pk))
    points = [
        PointStruct(id=chunk.id, vector=np.frombuffer(bytes(chunk.vector), dtype=np.float32).tolist(),
                    payload={"chunk_id": chunk.id, "doc_id": doc.pk, "tower_id": doc.tower_id,
                             "floor_id": doc.floor_id, "page": chunk.page, "title": doc.title, "text": chunk.text})
        for chunk in doc.chunks.all()
    ]
    if points:
        c.upsert(COLLECTION, points=points)


def delete_document(doc_id):
    """Remove all points for a document (e.g. when it is deleted)."""
    get_client().delete(COLLECTION, points_selector=_by_doc(doc_id))


def query(vector, limit, floor_id=None):
    """Nearest points to ``vector`` (optionally restricted to one floor). -> [(score, payload)]."""
    flt = Filter(must=[FieldCondition(key="floor_id", match=MatchValue(value=floor_id))]) if floor_id is not None else None
    res = get_client().query_points(COLLECTION, query=np.asarray(vector, dtype=np.float32).tolist(), limit=limit, query_filter=flt, with_payload=True)
    return [(p.score, p.payload) for p in res.points]
