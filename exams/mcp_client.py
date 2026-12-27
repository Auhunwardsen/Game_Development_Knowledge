"""One connection to an editor that the user already has open. It never starts, restarts or closes a program.
A refused connection, a time limit or a lost session is an AppBlocked at once: no retry, ask the user.
Usage: mcp_client.py [URL]     read-only: connects once, prints the server and its number of tools. Default http://127.0.0.1:8000/mcp"""
import json,sys,urllib.error,urllib.request
from app_guard import AppBlocked
URL='http://127.0.0.1:8000/mcp'
class Mcp:
 """Use one object for all calls of a run, so that they share one session."""
 def __init__(s,url=URL,timeout=30):s.url=url;s.timeout=timeout;s.head={};s.n=0;s.dead=None;s.server=None
 def post(s,m):
  if s.dead:raise AppBlocked(s.dead)
  q=urllib.request.Request(s.url,json.dumps(m).encode(),{'Content-Type':'application/json','Accept':'application/json, text/event-stream',**s.head})
  try:
   with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q,timeout=s.timeout) as r:b=r.read().decode('utf-8','replace');sid=r.headers.get('Mcp-Session-Id')
  except (OSError,urllib.error.URLError) as e: # refused, timed out, reset or an HTTP error
   s.dead=f'NOT_CONNECTED {s.url}: {getattr(e,"reason",None) or e}; nothing was started or retried, ask the user';raise AppBlocked(s.dead) from None
  if sid:s.head['Mcp-Session-Id']=sid
  L=[l[5:].strip() for l in b.splitlines() if l.startswith('data:')] or [b];o=[json.loads(x) for x in L if x.strip().startswith('{')];return next((x for x in o if x.get('id')==m.get('id')),None)
 def rpc(s,method,params=None):
  if s.server is None and method!='initialize':
   r=s.rpc('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='mcp-client',version='1')));s.server=r.get('serverInfo',{});s.head['MCP-Protocol-Version']=r['protocolVersion'];s.post(dict(jsonrpc='2.0',method='notifications/initialized'))
  s.n+=1;r=s.post(dict(jsonrpc='2.0',id=s.n,method=method,params=params or {}))
  if r is None or 'result' not in r:raise RuntimeError(f"{method}: {json.dumps((r or {}).get('error','no answer'))[:300]}")
  return r['result']
 def tools(s):return [t['name'] for t in s.rpc('tools/list').get('tools',[])]
 def call(s,tool,arguments=None):return s.rpc('tools/call',dict(name=tool,arguments=arguments or {}))
if __name__=='__main__':
 m=Mcp(*sys.argv[1:2])
 try:n=len(m.tools());print(f"CONNECTED {m.url} {m.server.get('name','')} {m.server.get('version','')}: {n} tools")
 except (AppBlocked,RuntimeError) as e:raise SystemExit(f'STOP {e}')
