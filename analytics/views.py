from django.shortcuts import render, get_object_or_404
from .models import TrendingTopic, Source
from .ai import summarise_topic


def trends(request):
    topics = TrendingTopic.objects.prefetch_related('articles__source')[:20]
    sources = Source.objects.filter(active=True)
    computed_at = topics[0].computed_at if topics else None
    return render(request, 'analytics/trends.html', {
        'topics': topics,
        'sources': sources,
        'computed_at': computed_at,
    })


def topic_detail(request, pk):
    topic = get_object_or_404(TrendingTopic, pk=pk)
    articles = topic.articles.select_related('source').order_by('-published')

    if not topic.summary:
        topic.summary = summarise_topic(topic.term, articles)
        if topic.summary:
            topic.save(update_fields=['summary'])

    return render(request, 'analytics/topic_detail.html', {
        'topic': topic,
        'articles': articles,
    })
