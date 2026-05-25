from django.shortcuts import render, get_object_or_404
from .models import TrendingTopic, Source
from .ai import summarise_topic, extract_learning_content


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

    update_fields = []

    if not topic.summary:
        topic.summary = summarise_topic(topic.term, articles)
        if topic.summary:
            update_fields.append('summary')

    if not topic.concepts and not topic.learning_objective:
        concepts, objective = extract_learning_content(topic.term, articles)
        if concepts:
            topic.concepts = concepts
            update_fields.append('concepts')
        if objective:
            topic.learning_objective = objective
            update_fields.append('learning_objective')

    if update_fields:
        topic.save(update_fields=update_fields)

    return render(request, 'analytics/topic_detail.html', {
        'topic': topic,
        'articles': articles,
    })
