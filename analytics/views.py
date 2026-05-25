import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.http import require_POST
from .models import TrendingTopic, Source
from .ai import summarise_topic, extract_learning_content, pundit_stream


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


@require_POST
def pundit_chat(request):
    try:
        body = json.loads(request.body)
        message = body.get('message', '').strip()
        raw_history = body.get('history', [])
    except (json.JSONDecodeError, AttributeError):
        return JsonResponse({'error': 'Invalid request.'}, status=400)

    if not message:
        return JsonResponse({'error': 'No message provided.'}, status=400)

    history = [
        {'role': h['role'], 'content': h['content']}
        for h in raw_history[-12:]
        if isinstance(h, dict)
        and h.get('role') in ('user', 'assistant')
        and h.get('content')
    ]

    topics = TrendingTopic.objects.order_by('-score')[:20]

    def sse():
        for token in pundit_stream(message, history, topics):
            escaped = token.replace('\n', '\\n')
            yield f'data: {escaped}\n\n'
        yield 'data: [DONE]\n\n'

    response = StreamingHttpResponse(sse(), content_type='text/event-stream')
    response['Cache-Control'] = 'no-cache'
    response['X-Accel-Buffering'] = 'no'
    return response
