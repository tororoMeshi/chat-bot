import json
import time
import urllib.error
import urllib.request
from pathlib import Path

src = Path('/tmp/gemini-compare-20261207.cCLGev/probe.py').read_text()
prefix = src.split("with out.open('x')", 1)[0]
assert len(prefix) < len(src)
scope = {'__file__': __file__}
exec(compile(prefix, 'prior-probe', 'exec'), scope)
turn, instruction, key = scope['turn'], scope['instruction'], scope['key']
cases = {
    'persona': [turn('user', '葵: 最近仕事を頑張ってるんだ。私を励ましてくれる？')],
    'chat': [turn('user', '葵: 雨の日って眠くなるよね。温かい飲み物でも飲もうかな。')],
    'context': [turn('user', '葵: 今度の土曜日に京都へ行くよ。抹茶が好きなんだ。'),
                turn('model', '京都へ行くのね。抹茶のお店も楽しみね。'),
                turn('user', '葵: 旅行の日にちと、私が好きなものを覚えてる？')],
}
out = Path('/tmp/gemini-35-quality-candidate-results.jsonl')
with out.open('x') as f:
    for case, contents in cases.items():
        for model in ['gemini-3.5-flash-lite']:
            body = {'systemInstruction': {'parts': [{'text': instruction}]}, 'contents': contents}
            if model == 'gemini-3.5-flash-lite':
                body['generationConfig'] = {'thinkingConfig': {'thinkingLevel': 'MINIMAL', 'includeThoughts': False}}
            req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/' + model + ':generateContent', data=json.dumps(body, ensure_ascii=False).encode(), headers={'x-goog-api-key': key, 'Content-Type': 'application/json'})
            start = time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    status, data = resp.status, json.load(resp)
            except urllib.error.HTTPError as e:
                status, data = e.code, json.load(e)
            except (OSError, TimeoutError) as e:
                status, data = None, {'error': {'status': type(e).__name__}}
            candidate = (data.get('candidates') or [{}])[0]
            answer = ''.join(p.get('text', '') for p in candidate.get('content', {}).get('parts', []) if not p.get('thought'))
            row = {'case': case, 'model': model, 'http': status, 'seconds': round(time.monotonic()-start, 3), 'modelVersion': data.get('modelVersion'), 'usageMetadata': data.get('usageMetadata'), 'finish': candidate.get('finishReason'), 'answer': answer, 'error': data.get('error', {}).get('status')}
            f.write(json.dumps(row, ensure_ascii=False) + '\n'); f.flush()
            print(case, model, status, row['seconds'], flush=True)
            if status in (400, 401, 403, 404, 429) or status is None:
                raise SystemExit('Stopped on configuration, access, rate limit or transport error')
            time.sleep(5)
