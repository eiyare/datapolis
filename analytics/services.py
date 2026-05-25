import re
import logging
import calendar
from collections import Counter
from datetime import timedelta, timezone as dt_timezone
from datetime import datetime as dt

import feedparser
import requests
from django.conf import settings
from django.utils import timezone

from .models import Article, Source, TrendingTopic

logger = logging.getLogger(__name__)

# ── Stopwords ──────────────────────────────────────────────────────────────

_STOPWORDS = {
    # English function words
    'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
    'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
    'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
    'would', 'could', 'should', 'may', 'might', 'shall', 'can', 'not',
    'no', 'nor', 'so', 'yet', 'both', 'either', 'neither', 'than', 'that',
    'this', 'these', 'those', 'it', 'its', 'he', 'she', 'we', 'they',
    'you', 'i', 'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his',
    'our', 'their', 'who', 'which', 'what', 'how', 'when', 'where', 'why',
    'all', 'each', 'every', 'any', 'some', 'over', 'after', 'before',
    'about', 'into', 'through', 'during', 'against', 'between', 'without',
    'up', 'down', 'out', 'off', 'then', 'more', 'also', 'just', 'only',
    'if', 'while', 'although', 'since', 'until', 'unless', 'because',
    'must', 'amid', 'per', 'says', 'said', 'say', 'new', 'two', 'one',
    'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten',
    # Nigerian news boilerplate
    'nigeria', 'nigerian', 'nigerians', 'lagos', 'abuja',
    'breaking', 'exclusive', 'report', 'reports', 'revealed',
    'week', 'day', 'month', 'year', 'today', 'monday', 'tuesday',
    'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
}

_MIN_TERM_LENGTH = 3
_BIGRAM_GLUE = ' '


def _tokenise(text: str) -> list[str]:
    text = text.lower()
    tokens = re.findall(r"[a-z][a-z\-']*[a-z]|[a-z]{2,}", text)
    return [t for t in tokens if t not in _STOPWORDS and len(t) >= _MIN_TERM_LENGTH]


def _extract_terms(titles: list[str]) -> Counter:
    counter: Counter = Counter()
    for title in titles:
        tokens = _tokenise(title)
        counter.update(tokens)
        # bigrams
        for a, b in zip(tokens, tokens[1:]):
            counter[f'{a}{_BIGRAM_GLUE}{b}'] += 1
    return counter


# ── Source sync ────────────────────────────────────────────────────────────

def sync_sources_from_settings() -> dict:
    created = updated = 0
    for entry in settings.ANALYTICS_SOURCES:
        source, is_new = Source.objects.update_or_create(
            name=entry['name'],
            defaults={
                'url': entry['url'],
                'rss_url': entry['rss'],
                'tags': ','.join(entry.get('tags', [])),
                'active': True,
            },
        )
        if is_new:
            created += 1
        else:
            updated += 1
    return {'created': created, 'updated': updated}


# ── RSS fetch ──────────────────────────────────────────────────────────────

_HEADERS = {'User-Agent': 'Datapolis/1.0 (political trend aggregator; +https://datapolis.local)'}


def _fetch_feed(source: Source) -> list[Article]:
    try:
        resp = requests.get(source.rss_url, headers=_HEADERS, timeout=15)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
    except Exception as exc:
        logger.warning('Failed to fetch %s: %s', source.name, exc)
        return []

    saved = []
    for entry in feed.entries:
        link = entry.get('link', '').strip()
        title = entry.get('title', '').strip()
        if not link or not title:
            continue

        published = None
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            ts = calendar.timegm(entry.published_parsed)
            published = dt.utcfromtimestamp(ts).replace(tzinfo=dt_timezone.utc)

        description = ''
        for field in ('summary', 'description', 'content'):
            raw = entry.get(field, '')
            if isinstance(raw, list):
                raw = raw[0].get('value', '') if raw else ''
            if raw:
                # strip HTML tags from RSS summaries
                description = re.sub(r'<[^>]+>', '', raw).strip()[:800]
                break

        article, created = Article.objects.get_or_create(
            url=link,
            defaults={'source': source, 'title': title, 'published': published, 'description': description},
        )
        if created:
            saved.append(article)

    source.last_fetched = timezone.now()
    source.save(update_fields=['last_fetched'])
    return saved


def fetch_all_sources() -> dict:
    sources = Source.objects.filter(active=True)
    total_new = 0
    results = {}
    for source in sources:
        new_articles = _fetch_feed(source)
        total_new += len(new_articles)
        results[source.name] = len(new_articles)
        logger.info('%s: %d new articles', source.name, len(new_articles))
    return {'per_source': results, 'total_new': total_new}


# ── Trend computation ──────────────────────────────────────────────────────

def compute_trends() -> int:
    window_hours = getattr(settings, 'ANALYTICS_FETCH_WINDOW_HOURS', 24)
    top_n = getattr(settings, 'ANALYTICS_TOP_N_TRENDS', 20)
    since = timezone.now() - timedelta(hours=window_hours)

    articles = Article.objects.filter(fetched_at__gte=since).select_related('source')
    titles = list(articles.values_list('title', flat=True))

    if not titles:
        return 0

    term_counts = _extract_terms(titles)
    top_terms = term_counts.most_common(top_n)

    # wipe previous trends and rewrite
    TrendingTopic.objects.all().delete()
    for term, score in top_terms:
        topic = TrendingTopic.objects.create(term=term, score=score)
        # link articles that contain this term
        matching = articles.filter(title__icontains=term.split()[0])
        topic.articles.set(matching)

    return len(top_terms)
