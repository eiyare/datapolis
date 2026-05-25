from django.core.management.base import BaseCommand
from analytics.services import fetch_all_sources, compute_trends


class Command(BaseCommand):
    help = 'Fetch RSS feeds from all active sources and recompute trending topics'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fetch-only', action='store_true',
            help='Fetch articles without recomputing trends',
        )
        parser.add_argument(
            '--compute-only', action='store_true',
            help='Recompute trends from existing articles without fetching',
        )

    def handle(self, *args, **options):
        fetch_only = options['fetch_only']
        compute_only = options['compute_only']

        if not compute_only:
            self.stdout.write('Fetching RSS feeds...')
            result = fetch_all_sources()
            for name, count in result['per_source'].items():
                self.stdout.write(f'  {name}: {count} new article(s)')
            self.stdout.write(self.style.SUCCESS(f"Total new articles: {result['total_new']}"))

        if not fetch_only:
            self.stdout.write('Computing trends...')
            n = compute_trends()
            self.stdout.write(self.style.SUCCESS(f'Trending topics computed: {n}'))
