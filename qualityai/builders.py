import json
from pathlib import Path
ALLOWED={'goto','fill','click','assert_text','assert_url_contains'}
LOCATORS={'role','label','placeholder','text','css'}
def build_ui(data,folder='generated_tests'):
 tests=data.get('ui_tests',[])
 if not tests: raise ValueError('No UI tests returned')
 for t in tests:
  if not t.get('actions'): raise ValueError('Test has no actions')
  for a in t['actions']:
   if a.get('action') not in ALLOWED: raise ValueError('Unsupported action rejected')
   if a['action'] in {'fill','click'} and a.get('locator',{}).get('by') not in LOCATORS: raise ValueError('Unsupported locator rejected')
 out=Path(folder); out.mkdir(exist_ok=True,parents=True)
 (out/'ui_cases.json').write_text(json.dumps(tests,indent=2),encoding='utf-8')
def build_api(data,folder='generated_tests'):
 tests=data.get('api_tests',[])
 for t in tests:
  if t.get('method') not in {'GET','POST','PUT','PATCH','DELETE'} or not str(t.get('path','')).startswith('/') or '://' in t.get('path',''): raise ValueError('Unsafe API definition rejected')
  if not isinstance(t.get('expected_status'),int): raise ValueError('expected_status must be integer')
 out=Path(folder); out.mkdir(exist_ok=True,parents=True)
 (out/'api_cases.json').write_text(json.dumps(tests,indent=2),encoding='utf-8')
