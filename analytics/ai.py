import json
import logging

logger = logging.getLogger(__name__)

_MODEL = 'claude-haiku-4-5-20251001'

_SUMMARY_SYSTEM = (
    'You are a concise political analyst covering Nigerian affairs. '
    'Given a set of news headlines and snippets about a topic, write a '
    'short, plain-English gist of 2–3 sentences. Focus on what is actually '
    'happening, who the key actors are, and why it matters. '
    'Do not use bullet points. Do not start with "According to".'
)

_LEARNING_SYSTEM = (
    'You are a political education specialist focused on Nigerian governance and politics. '
    'Given news articles about a trending topic, extract the underlying political or civic '
    'concepts at play and distil them into a learning objective. '
    'Return ONLY a valid JSON object — no markdown, no extra text — in this exact shape:\n'
    '{\n'
    '  "concepts": ["concept one", "concept two", ...],\n'
    '  "learning_objective": "A single sentence starting with an action verb."\n'
    '}\n'
    'Rules:\n'
    '- concepts: 4–6 items; name the political/civic/governance idea, not the person or party '
    '(e.g. "party primary elections", "coalition building", "electoral integrity").\n'
    '- learning_objective: one sentence, starts with an action verb '
    '("Understand...", "Explain...", "Analyse...", "Identify..."), describes what the reader '
    'will be able to do after engaging with this topic.'
)


def _get_api_key() -> str:
    from core.models import SiteConfiguration
    return SiteConfiguration.get().anthropic_api_key or ''


def _build_article_lines(articles, limit: int = 15) -> list[str]:
    lines = []
    for article in articles[:limit]:
        line = f'- {article.title}'
        if article.description:
            line += f': {article.description[:200]}'
        lines.append(line)
    return lines


def _make_client():
    api_key = _get_api_key()
    if not api_key:
        return None
    try:
        import anthropic
        return anthropic.Anthropic(api_key=api_key)
    except ImportError:
        logger.error('anthropic package not installed')
        return None


def summarise_topic(term: str, articles) -> str:
    client = _make_client()
    if not client:
        logger.warning('Anthropic API key not configured — skipping summary')
        return ''

    lines = _build_article_lines(articles)
    if not lines:
        return ''

    prompt = f'Topic: {term.title()}\n\nArticles:\n' + '\n'.join(lines) + '\n\nWrite the gist.'

    try:
        response = client.messages.create(
            model=_MODEL,
            max_tokens=256,
            system=[{'type': 'text', 'text': _SUMMARY_SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
            messages=[{'role': 'user', 'content': prompt}],
        )
        return response.content[0].text.strip()
    except Exception as exc:
        logger.error('Summarisation failed for "%s": %s', term, exc)
        return ''


def extract_learning_content(term: str, articles) -> tuple[list[str], str]:
    """Return (concepts, learning_objective). Both empty on failure."""
    client = _make_client()
    if not client:
        logger.warning('Anthropic API key not configured — skipping learning content')
        return [], ''

    lines = _build_article_lines(articles)
    if not lines:
        return [], ''

    prompt = (
        f'Topic: {term.title()}\n\n'
        f'Articles:\n' + '\n'.join(lines) +
        '\n\nExtract the concepts and learning objective.'
    )

    try:
        response = client.messages.create(
            model=_MODEL,
            max_tokens=512,
            system=[{'type': 'text', 'text': _LEARNING_SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
            messages=[{'role': 'user', 'content': prompt}],
        )
        raw = response.content[0].text.strip()
        # strip markdown code fences if present
        if raw.startswith('```'):
            raw = raw.split('```', 2)[1]
            if raw.startswith('json'):
                raw = raw[4:]
            raw = raw.strip()
        data = json.loads(raw)
        concepts = [str(c) for c in data.get('concepts', []) if c][:6]
        objective = str(data.get('learning_objective', '')).strip()
        return concepts, objective
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        logger.error('Failed to parse learning content for "%s": %s', term, exc)
        return [], ''
    except Exception as exc:
        logger.error('Learning content extraction failed for "%s": %s', term, exc)
        return [], ''
