import json
import os
from http.server import BaseHTTPRequestHandler
from engine import Ollama, SCENARIOS, registry, rules, run


class handler(BaseHTTPRequestHandler):
    def reply(self, obj, status=200):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.reply(dict(tools=registry().catalog(), local=not bool(os.getenv('VERCEL'))))

    def do_POST(self):
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if not 0 < n <= 4096 or self.headers.get_content_type() != 'application/json':
                raise ValueError
            body = json.loads(self.rfile.read(n))
            q, mode = body['query'].strip(), body.get('mode', 'rules')
            scenario, reflect = body.get('scenario', ''), body.get('reflection', True)
            if not 0 < len(q) <= 400 or type(reflect) != bool or scenario not in ['', *SCENARIOS]:
                raise ValueError
            if mode == 'cloud':
                key = body.get('key')
                if not isinstance(key, str) or not key.strip() or len(key) > 512:
                    raise ValueError
                planner = Ollama(key.strip())
            elif mode == 'local' and not os.getenv('VERCEL'):
                planner = Ollama()
            elif mode == 'rules':
                planner = rules
            else:
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            return self.reply(dict(error='Check the query and model settings.'), 400)
        self.reply(run(q, planner, reflect, scenario))
