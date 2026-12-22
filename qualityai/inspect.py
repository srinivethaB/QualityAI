from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
def inspect(url):
 p=urlparse(url)
 if p.scheme not in ('http','https') or not p.netloc: raise ValueError('Enter a valid http/https URL')
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True)
  page=browser.new_page()
  page.goto(url,wait_until='domcontentloaded',timeout=30000)
  inventory=page.evaluate("""() => Array.from(document.querySelectorAll('input,button,a,select,textarea,[role]')).slice(0,100).map(e=>({tag:e.tagName.toLowerCase(),type:e.getAttribute('type')||'',text:(e.innerText||e.value||'').trim().slice(0,80),aria:e.getAttribute('aria-label')||'',placeholder:e.getAttribute('placeholder')||'',name:e.getAttribute('name')||'',id:e.id||'',role:e.getAttribute('role')||''}))""")
  result={'title':page.title(),'url':page.url,'elements':inventory}
  browser.close()
 return result
