from django.shortcuts import render, redirect
from django.contrib import messages
from .models import SiteConfiguration
from .forms import SiteConfigurationForm


def home(request):
    return render(request, 'core/home.html')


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
