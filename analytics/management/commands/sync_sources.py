from django.core.management.base import BaseCommand
from analytics.services import sync_sources_from_settings


class Command(BaseCommand):
    help = 'Sync ANALYTICS_SOURCES from settings into the database'

    def handle(self, *args, **options):
        result = sync_sources_from_settings()
        self.stdout.write(
            self.style.SUCCESS(
                f"Sources synced — created: {result['created']}, updated: {result['updated']}"
            )
        )
