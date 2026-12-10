import os
from pathlib import Path

original = Path('/tmp/gemini-compare-20261207.cCLGev/probe.py')
source = original.read_text()
assert source.count('gemini-4-hydrogen') == 1
assert source.count("'thinkingLevel': 'LOW'") == 1
source = source.replace('gemini-4-hydrogen', 'gemini-3.5-flash-lite')
source = source.replace("'thinkingLevel': 'LOW'", "'thinkingLevel': 'MINIMAL'")
source = source.replace("'thinking': 'LOW'", "'thinking': 'MINIMAL'")
output_dir = Path(os.environ.get('GEMINI_PROBE_OUTPUT_DIR', '/tmp'))
exec(compile(source, str(original), 'exec'), {'__file__': str(output_dir / 'probe.py'), '__name__': '__main__'})
