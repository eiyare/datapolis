from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from .models import SiteConfiguration
from .forms import SiteConfigurationForm


def home(request):
    from analytics.models import TrendingTopic, Source, Article

    top_topics = list(TrendingTopic.objects.order_by('-score')[:5])
    source_count = Source.objects.filter(active=True).count()

    since = timezone.now() - timedelta(hours=24)
    article_count = Article.objects.filter(fetched_at__gte=since).count()

    # freshness: did we fetch anything in the last 6 hours?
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
