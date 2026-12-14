#!/usr/bin/env python3
import base64
import importlib.util
import json
import pathlib
import subprocess

here = pathlib.Path(__file__).resolve().parent
old = pathlib.Path('/home/tororomeshi/github/chat-bot')
spec = importlib.util.spec_from_file_location('previous', old / 'docs/validation/interactions-api-feasibility/reproduce.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
control = json.loads(pathlib.Path('/tmp/phase321-control.json').read_text())
experiment = json.loads(pathlib.Path('/tmp/phase321-experiment/H00.json').read_text())
assert set(control) == set(experiment)
assert all(control[k] == experiment[k] for k in control if k not in ('input', 'system_instruction'))
assert experiment['input'][0]['content'][0] == control['input'][0]['content'][0]
assert len(control['input']) == len(experiment['input']) == 1
assert len(control['input'][0]['content']) == 1 and len(experiment['input'][0]['content']) == 2
assert experiment['input'][0]['content'][1]['text'] == '[Discord message timestamps]\n1: 2026-12-10T22:00:09+09:00'
assert experiment['system_instruction'].startswith(control['system_instruction'] + '\n\n末尾のuser_input')
key = previous.verified_key()
secret = json.loads(subprocess.check_output(['kubectl', 'get', 'secret', 'chat-bot-secrets', '-n', 'chat-bot', '-o', 'json', '--show-managed-fields']))
assert base64.b64decode(secret['data']['gemini_api_key']).decode() == key
assert max((x.get('time', '') for x in secret['metadata'].get('managedFields', [])), default='') == '2025-05-10T03:12:28Z'
out = here / 'results'
out.mkdir(mode=0o700)
(out / 'requests').mkdir()
(out / 'responses').mkdir()
ids = ('control-1', 'experiment-1', 'control-2', 'experiment-2', 'control-3', 'experiment-3')
payloads = {name: control if name.startswith('control') else experiment for name in ids}
raise SystemExit(previous.run(out, payloads, key, ids))
