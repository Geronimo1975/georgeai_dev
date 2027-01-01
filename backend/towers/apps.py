from django.apps import AppConfig


class TowersConfig(AppConfig):
    name = "towers"
    verbose_name = "Turnuri și cunoștințe"

    def ready(self):
        from . import signals  # noqa: F401  (registers the Document post_delete handler)
