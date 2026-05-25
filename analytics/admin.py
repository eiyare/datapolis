from django.contrib import admin
from .models import Source, Article, TrendingTopic


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'tags', 'active', 'last_fetched')
    list_editable = ('active',)
    search_fields = ('name',)


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'source', 'published', 'fetched_at')
    list_filter = ('source',)
    search_fields = ('title',)
    readonly_fields = ('fetched_at',)


@admin.register(TrendingTopic)
class TrendingTopicAdmin(admin.ModelAdmin):
    list_display = ('term', 'score', 'computed_at')
    readonly_fields = ('computed_at',)
