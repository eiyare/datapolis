from django.shortcuts import render
from .models import TrendingTopic, Source


def trends(request):
    topics = TrendingTopic.objects.prefetch_related('articles__source')[:20]
    sources = Source.objects.filter(active=True)
    computed_at = topics[0].computed_at if topics else None
    return render(request, 'analytics/trends.html', {
        'topics': topics,
        'sources': sources,
        'computed_at': computed_at,
    })
