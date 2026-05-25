from datetime import timedelta
from django.db import models
from django.utils import timezone


class SiteConfiguration(models.Model):
    """Singleton. Always use SiteConfiguration.get() — never create directly."""
    anthropic_api_key = models.CharField(max_length=300, blank=True)

    class Meta:
        verbose_name = 'Site Configuration'

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)


class Visitor(models.Model):
    session_key = models.CharField(max_length=40, unique=True)
    last_seen = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=['last_seen'])]

    @classmethod
    def record(cls, session_key: str):
        cls.objects.update_or_create(
            session_key=session_key,
            defaults={'last_seen': timezone.now()},
        )

    @classmethod
    def active_count(cls, minutes: int = 30) -> int:
        since = timezone.now() - timedelta(minutes=minutes)
        return cls.objects.filter(last_seen__gte=since).count()

    @classmethod
    def total_count(cls) -> int:
        return cls.objects.count()
