"""Rebuild the Qdrant serving index from Postgres chunks.

Postgres is the source of truth; this drops the collection and re-upserts every
document that has chunks, so a fresh or drifted Qdrant can always be repaired.
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ... import vectordb
from ...models import Document


class Command(BaseCommand):
    help = "Rebuild the Qdrant serving index from Postgres chunks."

    def handle(self, *args, **options):
        if not settings.QDRANT_URL:
            raise CommandError("QDRANT_URL is not set; nothing to reindex.")
        client = vectordb.get_client()
        if client.collection_exists(vectordb.COLLECTION):
            client.delete_collection(vectordb.COLLECTION)
        vectordb.ensure_collection()
        docs = Document.objects.filter(chunks__isnull=False).distinct()
        documents = chunks = 0
        for doc in docs:
            vectordb.upsert_document(doc)
            documents += 1
            chunks += doc.chunks.count()
        self.stdout.write(self.style.SUCCESS(
            f"Reindexed {documents} documents, {chunks} chunks into '{vectordb.COLLECTION}'."))
