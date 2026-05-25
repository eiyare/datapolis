from django.db import models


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
