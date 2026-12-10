import datetime, json, os, re, subprocess, time
from pathlib import Path

root = Path('/home/tororomeshi/github/chat-bot')
out = Path(__file__).with_name('results.jsonl')
key = os.environ.get('GEMINI_API_KEY', '')
if not key:
    for line in (root / '.env.secret').read_text().splitlines():
        match = re.match(r"\s*(?:export\s+)?GEMINI_API_KEY\s*=\s*(.*)", line)
        if match:
            key = match.group(1).strip().strip("'\"")
if not re.fullmatch(r'[A-Za-z0-9_-]+', key):
    raise SystemExit('API key unavailable')
source = (root / 'chat-bot/src/main.rs').read_text()
builder = source.split('fn build_system_instruction(', 1)[1].split('fn build_contents(', 1)[0]
literal = re.search(r'"(\{prompt\}.*?)(?<!\\)"', builder, re.S).group(1)
instruction = json.loads('"' + re.sub(r'\\\n[ \t]+', '', literal) + '"')
instruction = instruction.replace('{prompt}', (root / 'chat-bot/prompt_q.md').read_text(), 1)
question = '富士山の標高を日本語で一文で教えてください。'
def turn(role, text):
    return {'role': role, 'parts': [{'text': text}]}
minimal = {'contents': [turn('user', question)]}
bot = {'systemInstruction': {'parts': [{'text': instruction}]}, 'contents': [
    turn('user', '葵: 日本でいちばん高い山は？\n蓮: 登山の話なら標高も知りたいです。'),
    turn('model', '日本でいちばん高い山は富士山よ。'),
    turn('user', '葵: 都道府県でいうとどこにあるの？'),
    turn('model', '静岡県と山梨県にまたがっているわ。'),
    turn('user', '葵: ありがとう。\n蓮: ' + question)]}
models = ['gemini-2.5-flash-lite', 'gemini-4-hydrogen']
marker = b'\n--METRICS--\n'
with out.open('x') as log:
    for n in range(5):
        for case in ('minimal', 'bot'):
            for model in (models if (n + (case == 'bot')) % 2 == 0 else models[::-1]):
                payload = dict(minimal if case == 'minimal' else bot)
                if model == models[1]:
                    payload['generationConfig'] = {'thinkingConfig': {'thinkingLevel': 'LOW', 'includeThoughts': False}}
                date = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds')
                with os.fdopen(os.memfd_create('headers'), 'w+b') as auth, os.fdopen(os.memfd_create('response'), 'w+b') as headers:
                    auth.write(('x-goog-api-key: ' + key + '\n').encode()); auth.flush(); auth.seek(0)
                    cmd = ['curl', '-q', '-sS', '--max-time', '60', '-H', f'@/proc/self/fd/{auth.fileno()}', '-H', 'Content-Type: application/json', '--dump-header', f'/proc/self/fd/{headers.fileno()}', '--data-binary', '@-', '--write-out', marker.decode() + '%{json}', 'https://generativelanguage.googleapis.com/v1beta/models/' + model + ':generateContent']
                    proc = subprocess.run(cmd, input=json.dumps(payload, ensure_ascii=False).encode(), capture_output=True, pass_fds=(auth.fileno(), headers.fileno()))
                    headers.seek(0); hdr = headers.read().decode(errors='replace')
                body, sep, stats = proc.stdout.rpartition(marker)
                metrics = json.loads(stats) if sep else {}
                try: response = json.loads(body)
                except (ValueError, UnicodeError): response = {}
                candidate = (response.get('candidates') or [{}])[0]
                parts = (candidate.get('content') or {}).get('parts', [])
                answer = ''.join(p.get('text', '') for p in parts if not p.get('thought')).strip()
                error = response.get('error') or {}
                code = metrics.get('response_code') or None
                usage = response.get('usageMetadata') or {}
                safeusage = {k: v for k, v in usage.items() if k in ('promptTokenCount', 'candidatesTokenCount', 'thoughtsTokenCount', 'totalTokenCount', 'cachedContentTokenCount')}
                name, connect, tls = (metrics.get('time_namelookup', 0), metrics.get('time_connect', 0), metrics.get('time_appconnect', 0))
                retry = re.findall(r'(?im)^retry-after:\s*([^\r\n]+)', hdr)
                row = {'datetime': date, 'attempt': n+1, 'condition': case, 'model': model, 'thinking': 'LOW' if model == models[1] else 'default', 'modelVersion': response.get('modelVersion'), 'http': code, 'api_code': error.get('code'), 'api_status': error.get('status'), 'tcp': round(connect-name,6) if connect else None, 'tls': round(tls-connect,6) if tls else None, 'ttfb': metrics.get('time_starttransfer') or None, 'total': metrics.get('time_total'), 'usageMetadata': safeusage, 'finish': candidate.get('finishReason'), 'block': (response.get('promptFeedback') or {}).get('blockReason'), 'answer_present': bool(answer), 'answer_3776': bool(re.search(r'3[,，]?776|三千七百七十六', answer)), 'curl_exit': proc.returncode, 'retry_after': retry[-1] if retry else None}
                log.write(json.dumps(row, ensure_ascii=False) + '\n'); log.flush()
                print(case, model, n+1, code, row['api_status'], row['total'], flush=True)
                if code in (400, 401, 403, 404, 429) or proc.returncode not in (0, 28):
                    print('Stopped due to configuration, access, rate limit, or transport error', flush=True)
                    raise SystemExit()
                time.sleep(5)
