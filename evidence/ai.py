import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from django.conf import settings


class LocalAIError(Exception):
    pass


class LocalAIUnavailable(LocalAIError):
    pass


def generate_local_text(prompt):
    base_url = settings.OLLAMA_BASE_URL.rstrip('/')
    parsed_url = urlsplit(base_url)
    if (
        parsed_url.scheme != 'http'
        or parsed_url.hostname not in {'localhost', '127.0.0.1', '::1'}
        or parsed_url.username
        or parsed_url.password
        or parsed_url.query
        or parsed_url.fragment
    ):
        raise LocalAIUnavailable(
            'AI is restricted to an Ollama service on this computer.'
        )

    request = Request(
        f'{base_url}/api/generate',
        data=json.dumps({
            'model': settings.OLLAMA_MODEL,
            'prompt': prompt,
            'stream': False,
            'options': {'num_predict': 500},
        }).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )

    try:
        with urlopen(request, timeout=settings.OLLAMA_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read())
    except HTTPError as exc:
        if exc.code == 404:
            raise LocalAIUnavailable(
                f'The local Ollama model "{settings.OLLAMA_MODEL}" is not available. '
                'Install it with ollama pull <model-name>.'
            ) from exc
        raise LocalAIUnavailable(
            'Ollama returned an error. Check that the local Ollama service is running.'
        ) from exc
    except TimeoutError as exc:
        raise LocalAIUnavailable(
            'The local model took too long to respond. Keep Ollama running and try again.'
        ) from exc
    except (URLError, OSError) as exc:
        raise LocalAIUnavailable(
            'Cannot reach Ollama at the configured localhost address. Start Ollama '
            'and try again.'
        ) from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise LocalAIError(
            'Ollama returned an unreadable response. Check the local Ollama service.'
        ) from exc

    if not isinstance(payload, dict) or not isinstance(payload.get('response'), str):
        raise LocalAIError(
            'Ollama did not return generated text. Check the selected model.'
        )

    result = payload['response'].strip()
    if not result:
        raise LocalAIError('Ollama returned an empty response. Try again.')

    return result[:12000]
