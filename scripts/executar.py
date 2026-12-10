import json
import os
import re
import sys
import unicodedata
import wave
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / 'inputs'
OUTPUT = ROOT / 'output'
FEATURES = ('SentimentAnalysis', 'KeyPhraseExtraction')
LANGUAGE_VERSION = '2024-11-01'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, url):
        return None


def credentials(prefix):
    endpoint = os.environ.get(prefix + '_ENDPOINT', '').rstrip('/')
    key = os.environ.get(prefix + '_KEY', '')
    url = urlsplit(endpoint)
    custom = re.fullmatch(r'https://[a-z0-9-]+\.cognitiveservices\.azure\.com', endpoint)
    regional = prefix == 'SPEECH' and re.fullmatch(r'https://[a-z0-9-]+\.stt\.speech\.microsoft\.com', endpoint)
    if not key or not (custom or regional):
        raise ValueError(f'Configure {prefix}_ENDPOINT e {prefix}_KEY no ambiente da sessão.')
    return url.geturl(), key


def request_json(url, key, data, content_type):
    request = Request(url, data=data, method='POST', headers={
        'Ocp-Apim-Subscription-Key': key,
        'Content-Type': content_type,
        'Accept': 'application/json',
    })
    try:
        with build_opener(NoRedirect()).open(request, timeout=45) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        raise RuntimeError(f'O Azure retornou HTTP {error.code} para {urlsplit(url).path}.') from None


def save_json(name, value):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def tokenize(text):
    return re.findall(r'[^\W_]+', unicodedata.normalize('NFC', text).casefold())


def distance(reference, hypothesis):
    previous = list(range(len(hypothesis) + 1))
    for i, expected in enumerate(reference, 1):
        current = [i]
        for j, observed in enumerate(hypothesis, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (expected != observed)))
        previous = current
    return previous[-1]


def speech(cases):
    endpoint, key = credentials('SPEECH')
    query = urlencode({'language': 'pt-BR', 'format': 'detailed'})
    base = endpoint if endpoint.endswith('.stt.speech.microsoft.com') else endpoint + '/stt'
    url = base + '/speech/recognition/conversation/cognitiveservices/v1?' + query
    report = []
    for case in cases:
        case_id = case['id']
        wav = INPUTS / (case_id + '.wav')
        with wave.open(str(wav)) as file:
            duration = file.getnframes() / file.getframerate()
            if (file.getnchannels(), file.getsampwidth(), file.getframerate()) != (1, 2, 16000) or not 0 < duration <= 60:
                raise ValueError(f'Formato inesperado em {wav.name}.')
        status, raw = request_json(url, key, wav.read_bytes(), 'audio/wav; codecs=audio/pcm; samplerate=16000')
        save_json(f'speech-{case_id}.json', raw)
        if raw.get('RecognitionStatus') != 'Success' or not raw.get('NBest'):
            raise RuntimeError(f'Speech não retornou uma transcrição para {case_id}.')
        transcript = raw['NBest'][0]['Display']
        reference = tokenize(case['texto'])
        errors = distance(reference, tokenize(transcript))
        report.append({'id': case_id, 'http': status, 'duracao_segundos': round(duration, 3),
                       'texto': transcript, 'palavras_referencia': len(reference), 'erros_palavra': errors,
                       'wer': errors / len(reference)})
        print(f'Speech | {case_id} | HTTP {status} | {errors}/{len(reference)} edições | {transcript}')
    save_json('transcricoes.json', report)
    return report


def language(cases, transcripts):
    endpoint, key = credentials('LANGUAGE')
    documents = [{'id': 'referencia-' + c['id'], 'language': 'pt', 'text': c['texto']} for c in cases]
    documents.extend({'id': 'transcricao-' + item['id'], 'language': 'pt', 'text': item['texto']} for item in transcripts)
    for kind in FEATURES:
        payload = {'kind': kind, 'analysisInput': {'documents': documents}}
        status, raw = request_json(endpoint + '/language/:analyze-text?api-version=' + LANGUAGE_VERSION,
                                   key, json.dumps(payload, ensure_ascii=False).encode('utf-8'), 'application/json')
        save_json(f'language-{kind}.json', raw)
        results = raw.get('results', {})
        if status != 200 or results.get('errors') or {d['id'] for d in results.get('documents', [])} != {d['id'] for d in documents}:
            raise RuntimeError(f'Azure Language retornou resultados incompletos em {kind}.')
        print(f'Language | {kind} | HTTP {status} | {len(documents)} documentos')


def main():
    cases = json.loads((INPUTS / 'casos.json').read_text(encoding='utf-8'))
    mode = sys.argv[1] if len(sys.argv) == 2 else 'tudo'
    if mode == 'speech':
        speech(cases)
    elif mode == 'language':
        transcripts = json.loads((OUTPUT / 'transcricoes.json').read_text(encoding='utf-8'))
        language(cases, transcripts)
    elif mode == 'tudo':
        language(cases, speech(cases))
    else:
        raise ValueError('Use speech, language ou tudo.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        raise SystemExit(str(error)) from None
