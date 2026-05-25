import logging

logger = logging.getLogger(__name__)

_MODEL = 'claude-haiku-4-5-20251001'

_SYSTEM = (
    'You are a concise political analyst covering Nigerian affairs. '
    'Given a set of news headlines and snippets about a topic, write a '
    'short, plain-English gist of 2–3 sentences. Focus on what is actually '
    'happening, who the key actors are, and why it matters. '
    'Do not use bullet points. Do not start with "According to".'
)


def _get_api_key() -> str:
    from core.models import SiteConfiguration
    return SiteConfiguration.get().anthropic_api_key or ''


def summarise_topic(term: str, articles) -> str:
    api_key = _get_api_key()
    if not api_key:
        logger.warning('Anthropic API key not configured — skipping AI summary')
        return ''

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
    except ImportError:
        logger.error('anthropic package not installed')
        return ''

    lines = []
    for article in articles[:15]:
        line = f'- {article.title}'
        if article.description:
            line += f': {article.description[:200]}'
        lines.append(line)

    if not lines:
        return ''

    user_prompt = (
        f'Topic: {term.title()}\n\n'
        f'Articles:\n' + '\n'.join(lines) +
        '\n\nWrite the gist.'
    )

    try:
        response = client.messages.create(
            model=_MODEL,
            max_tokens=256,
            system=[{
                'type': 'text',
                'text': _SYSTEM,
                'cache_control': {'type': 'ephemeral'},
            }],
            messages=[{'role': 'user', 'content': user_prompt}],
        )
        return response.content[0].text.strip()
    except Exception as exc:
        logger.error('AI summarisation failed for "%s": %s', term, exc)
        return ''
