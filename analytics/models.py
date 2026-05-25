from django.db import models


class Source(models.Model):
    name = models.CharField(max_length=120, unique=True)
    url = models.URLField()
    rss_url = models.URLField()
    tags = models.CharField(max_length=200, blank=True)
    active = models.BooleanField(default=True)
    last_fetched = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class Article(models.Model):
    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name='articles')
    title = models.CharField(max_length=500)
    description = models.TextField(blank=True)
    url = models.URLField(unique=True)
    published = models.DateTimeField(null=True, blank=True)
    fetched_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-published']


class TrendingTopic(models.Model):
    term = models.CharField(max_length=200, unique=True)
    score = models.PositiveIntegerField(default=0)
    summary = models.TextField(blank=True)
    concepts = models.JSONField(default=list, blank=True)
    learning_objective = models.TextField(blank=True)
    articles = models.ManyToManyField(Article, blank=True, related_name='topics')
    computed_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.term} ({self.score})'

    class Meta:
        ordering = ['-score']
