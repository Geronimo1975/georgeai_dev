from django.core.management.base import BaseCommand

from towers.models import Video
from towers.video import convert


class Command(BaseCommand):
    help = "Prepare an uploaded film for the site (started by the panel)"

    def add_arguments(self, parser):
        parser.add_argument("id", type=int)

    def handle(self, id, **options):
        convert(Video.objects.get(pk=id))
