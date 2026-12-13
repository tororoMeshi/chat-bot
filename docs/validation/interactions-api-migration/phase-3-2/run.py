#!/usr/bin/env python3
"""One-shot Phase 3.2 runner; requires the previously verified local key."""
import base64
import importlib.util
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
OLD_ROOT = Path('/home/tororomeshi/github/chat-bot')
CASES = ('A01', 'A02', 'A03', 'A04', 'A05', 'H00')
GENERATED = Path('/tmp/discord-timestamps-verify.1e2Ltv')
SAVED = HERE.parent / 'phase-3-1' / 'requests'

spec = importlib.util.spec_from_file_location('previous_validation', OLD_ROOT / 'docs/validation/interactions-api-feasibility/reproduce.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
payloads = {}
for case in CASES:
    original = (SAVED / f'{case}.json').read_bytes()
    if original != (GENERATED / f'{case}.json').read_bytes():
        raise SystemExit(f'{case}: regenerated request differs')
    payloads[case] = json.loads(original)
key = previous.verified_key()
secret = json.loads(subprocess.check_output(['kubectl', 'get', 'secret', 'chat-bot-secrets', '-n', 'chat-bot', '-o', 'json', '--show-managed-fields']))
if base64.b64decode(secret['data']['gemini_api_key']).decode() != key:
    raise SystemExit('key mismatch')
if max((x.get('time', '') for x in secret['metadata'].get('managedFields', [])), default='') != '2025-05-10T03:12:28Z':
    raise SystemExit('secret changed since verification')
output = HERE / 'results'
output.mkdir(mode=0o700)
(output / 'requests').mkdir()
(output / 'responses').mkdir()
raise SystemExit(previous.run(output, payloads, key, CASES))
