from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from .models import SiteConfiguration, Visitor
from .forms import SiteConfigurationForm


def _format_count(n: int) -> str:
    if n >= 1_000_000:
        return f'{n / 1_000_000:.1f}M'
    if n >= 1_000:
        return f'{n / 1_000:.1f}k'
    return str(n)


def home(request):
    from analytics.models import TrendingTopic, Article, Source

    # Track visitor
    if not request.session.session_key:
        request.session.create()
    Visitor.record(request.session.session_key)

    top_topics = list(TrendingTopic.objects.order_by('-score')[:5])
    source_count = Source.objects.filter(active=True).count()

    since = timezone.now() - timedelta(hours=24)
    article_count = Article.objects.filter(fetched_at__gte=since).count()

    is_live = Article.objects.filter(
        fetched_at__gte=timezone.now() - timedelta(hours=6)
    ).exists()

    max_score = top_topics[0].score if top_topics else 1

    return render(request, 'core/home.html', {
        'top_topics': top_topics,
        'source_count': source_count,
        'article_count': article_count,
        'is_live': is_live,
        'max_score': max_score,
        'active_visitors': Visitor.active_count(),
        'total_visitors': _format_count(Visitor.total_count()),
    })


def settings_page(request):
    config = SiteConfiguration.get()
    if request.method == 'POST':
        form = SiteConfigurationForm(request.POST, instance=config)
        if form.is_valid():
            form.save()
            messages.success(request, 'Settings saved.')
            return redirect('core:settings')
    else:
        form = SiteConfigurationForm(instance=config)
    return render(request, 'core/settings.html', {'form': form})
