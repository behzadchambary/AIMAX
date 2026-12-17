"""OpenAI-compatible chat provider. Secrets remain server-side."""
import json, os
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

def provider_status():
    return {'provider_configured': bool(os.getenv('AI_API_KEY') and os.getenv('AI_BASE_URL') and os.getenv('AI_MODEL')), 'provider': os.getenv('AI_PROVIDER') or 'openai-compatible', 'message': 'Configure AI_API_KEY, AI_BASE_URL and AI_MODEL on the server.'}

def generate_text(prompt: str, history=None, system_prompt=None):
    key, base, model = os.getenv('AI_API_KEY'), os.getenv('AI_BASE_URL'), os.getenv('AI_MODEL')
    if not (key and base and model):
        raise RuntimeError('AI provider is not configured. Set AI_API_KEY, AI_BASE_URL and AI_MODEL.')
    messages = [{'role':'system','content':system_prompt or 'You are AIMAX, a helpful multilingual AI assistant. Be clear about tools that are not connected.'}]
    for item in (history or [])[-12:]:
        if item.get('role') in ('user','assistant') and isinstance(item.get('content'), str):
            messages.append({'role':item['role'],'content':item['content'][:12000]})
    messages.append({'role':'user','content':prompt[:12000]})
    url = base.rstrip('/')
    if not url.endswith('/chat/completions'):
        url += '/chat/completions'
    payload = json.dumps({'model':model,'messages':messages,'temperature':0.7}).encode()
    req = Request(url, data=payload, headers={'Authorization':f'Bearer {key}','Content-Type':'application/json'}, method='POST')
    try:
        with urlopen(req, timeout=90) as response:
            data = json.loads(response.read().decode('utf-8'))
        return data['choices'][0]['message']['content']
    except HTTPError as exc:
        detail = exc.read(1000).decode('utf-8', 'replace')
        raise RuntimeError(f'AI provider returned HTTP {exc.code}: {detail}') from exc
    except (URLError, TimeoutError, KeyError, ValueError) as exc:
        raise RuntimeError(f'AI provider request failed: {exc}') from exc
