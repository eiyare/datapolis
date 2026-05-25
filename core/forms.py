from django import forms
from .models import SiteConfiguration


class SiteConfigurationForm(forms.ModelForm):
    anthropic_api_key = forms.CharField(
        required=False,
        widget=forms.PasswordInput(render_value=True, attrs={'placeholder': 'sk-ant-...', 'autocomplete': 'off'}),
        label='Anthropic API Key',
        help_text='Used for AI-generated topic summaries.',
    )

    class Meta:
        model = SiteConfiguration
        fields = ['anthropic_api_key']
