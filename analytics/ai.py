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
    'Given news articles about a trending topic, identify the underlying political or civic '
    'concepts at play and define each one clearly in plain English, using Nigerian political '
    'context where relevant. Also write a single learning objective that captures the broader '
    'insight a reader gains from understanding these concepts together.\n\n'
    'Return ONLY a valid JSON object with no markdown or code fences, in this exact shape:\n'
    '{\n'
    '  "concepts": [\n'
    '    {"term": "name of concept", "definition": "2-3 sentence plain-English definition '
    'grounded in Nigerian political context"},\n'
    '    ...\n'
    '  ],\n'
    '  "learning_objective": "One sentence starting with an action verb that describes what '
    'understanding these concepts together enables the reader to do."\n'
    '}\n\n'
    'Rules:\n'
    '- 4–6 concepts; name the political/civic/governance idea, not a person or party '
    '(e.g. "party primary elections" not "APC primaries").\n'
    '- Each definition must explain what the concept means, why it matters in Nigerian '
    'politics, and how it connects to how power is contested or governed.\n'
    '- learning_objective: one sentence, action verb first '
    '("Understand...", "Explain...", "Distinguish...", "Identify...").'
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


def _strip_fences(raw: str) -> str:
    if raw.startswith('```'):
        raw = raw.split('```', 2)[1]
        if raw.startswith('json'):
            raw = raw[4:]
        raw = raw.strip()
    return raw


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


def extract_learning_content(term: str, articles) -> tuple[list[dict], str]:
    """Return (concepts, learning_objective).

    concepts is a list of {term, definition} dicts.
    Both empty on failure or missing API key.
    """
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
        '\n\nExtract the concepts with definitions and the learning objective.'
    )

    try:
        response = client.messages.create(
            model=_MODEL,
            max_tokens=1024,
            system=[{'type': 'text', 'text': _LEARNING_SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
            messages=[{'role': 'user', 'content': prompt}],
        )
        raw = _strip_fences(response.content[0].text.strip())
        data = json.loads(raw)

        concepts = []
        for item in data.get('concepts', [])[:6]:
            if isinstance(item, dict) and item.get('term') and item.get('definition'):
                concepts.append({
                    'term': str(item['term']).strip(),
                    'definition': str(item['definition']).strip(),
                })

        objective = str(data.get('learning_objective', '')).strip()
        return concepts, objective

    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        logger.error('Failed to parse learning content for "%s": %s', term, exc)
        return [], ''
    except Exception as exc:
        logger.error('Learning content extraction failed for "%s": %s', term, exc)
        return [], ''


# ── Pundit chat ────────────────────────────────────────────────────────────

_PUNDIT_PERSONA = (
    'You are The Pundit — a sharp, opinionated Nigerian political commentator with deep knowledge '
    'of Nigerian governance, history, and current affairs. You speak plainly, with confidence, '
    'and occasional wit. You cite specific details from the trending topics you have been given.\n\n'
    'STRICT RULES:\n'
    '1. You ONLY discuss topics currently trending in Nigerian political news, as listed in your '
    'context. If a question is not about a trending topic, respond: "That\'s not on the radar '
    'right now — ask me about what\'s actually trending: [list the topic names]."\n'
    '2. Do not invent facts. Base all analysis on the summaries and concepts provided.\n'
    '3. Keep responses to 2-3 sentences maximum. Be punchy, not exhaustive.\n'
    '4. Never break character.'
)


def _build_topics_context(topics) -> str:
    if not topics:
        return 'No trending topics available at this time.'
    lines = ['CURRENTLY TRENDING NIGERIAN POLITICAL TOPICS:\n']
    for i, topic in enumerate(topics, 1):
        lines.append(f'{i}. {topic.term.upper()} ({topic.score} mentions)')
        if topic.summary:
            lines.append(f'   Summary: {topic.summary}')
        if topic.concepts:
            terms = ', '.join(c['term'] for c in topic.concepts if isinstance(c, dict))
            if terms:
                lines.append(f'   Key concepts: {terms}')
        lines.append('')
    return '\n'.join(lines)


def pundit_stream(message: str, history: list, topics):
    """Yield text tokens as they arrive from the model."""
    client = _make_client()
    if not client:
        yield 'The Pundit is currently unavailable — API key not configured.'
        return

    topics_context = _build_topics_context(topics)
    messages = list(history) + [{'role': 'user', 'content': message}]

    try:
        with client.messages.stream(
            model=_MODEL,
            max_tokens=512,
            system=[
                {'type': 'text', 'text': _PUNDIT_PERSONA, 'cache_control': {'type': 'ephemeral'}},
                {'type': 'text', 'text': topics_context, 'cache_control': {'type': 'ephemeral'}},
            ],
            messages=messages,
        ) as stream:
            for token in stream.text_stream:
                yield token
    except Exception as exc:
        logger.error('Pundit stream failed: %s', exc)
        yield 'The Pundit is having a moment. Try again shortly.'
