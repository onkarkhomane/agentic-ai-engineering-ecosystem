from http.server import BaseHTTPRequestHandler, HTTPServer

HTML = '''<!doctype html>
<html><head><title>Browser Demo</title></head><body>
<h1>Browser Testing Demo</h1>
<div id="login-panel">
<input id="username" aria-label="Username" />
<input id="password" aria-label="Password" type="password" />
<button id="login">Login</button>
</div>
<div id="status"></div>
<div id="app" hidden>
<input id="todo" aria-label="Todo" />
<button id="add">Add</button>
<ul id="items"></ul>
<button id="logout">Logout</button>
</div>
<script>
const loginPanel=document.querySelector('#login-panel');
const app=document.querySelector('#app');
const status=document.querySelector('#status');
document.querySelector('#login').onclick=()=>{
  const user=document.querySelector('#username').value;
  const pass=document.querySelector('#password').value;
  if(user==='standard_user' && pass==='secret123'){loginPanel.hidden=true; app.hidden=false; status.textContent='Welcome '+user}
  else status.textContent='Invalid credentials';
};
document.querySelector('#add').onclick=()=>{const todo=document.querySelector('#todo'); if(todo.value){const li=document.createElement('li'); // Use textContent so todo input stays text rather than HTML.
li.textContent=todo.value; document.querySelector('#items').appendChild(li); todo.value=''}};
document.querySelector('#logout').onclick=()=>{app.hidden=true; loginPanel.hidden=false; status.textContent=''};
</script></body></html>'''

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Serve only the local demo page and return 404 for other paths."""
        if self.path == '/':
            body = HTML.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)
    def log_message(self, fmt, *args):
        """Keep routine local-demo HTTP logs out of the test output."""
        return


def serve(port=8765):
    HTTPServer(('127.0.0.1', port), Handler).serve_forever()


if __name__ == '__main__':
    serve()
