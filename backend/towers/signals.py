"""Keep the Qdrant serving index in step with Postgres deletions.

post_delete fires for every removal path — model.delete(), queryset.delete(),
admin bulk actions, cascade — so this is the one hook that never leaks vectors.
"""
import logging

from django.conf import settings
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Document

log = logging.getLogger(__name__)


@receiver(post_delete, sender=Document)
def remove_document_from_qdrant(sender, instance, **kwargs):
    if not settings.QDRANT_URL:
        return
    from . import vectordb
    try:
        vectordb.delete_document(instance.pk)
    except Exception:
        log.exception("Qdrant delete for document %s failed; run reindex_qdrant to repair", instance.pk)
