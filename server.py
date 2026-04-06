from http.server import HTTPServer, BaseHTTPRequestHandler
import os
import json
import urllib.parse
import cgi

SERVER_HOST = 'localhost'
SERVER_PORT = 8888
FILES_DIR = 'files'

if not os.path.exists(FILES_DIR):
    os.makedirs(FILES_DIR)

class FileServer(BaseHTTPRequestHandler):

    # === CORS ===
    def _set_headers(self, content_type="text/html; charset=utf-8", status=200):
        self.send_response(status)
        self.send_header('Content-type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers()

    # === GET ===
    def do_GET(self):
        path = urllib.parse.unquote(self.path)
        if path == '/':
            self.send_file('index.html', 'text/html')
        elif path == '/style.css':
            self.send_file('style.css', 'text/css')
        elif path == '/files':
            self.list_files()
        elif path.startswith('/files/'):
            filename = path[7:]
            if '?stats' in filename:
                filename = filename.split('?')[0]
                self.file_stats(filename)
            else:
                self.download_file(filename)
        else:
            self.send_error(404, "Not Found")

    # === POST ===
    def do_POST(self):
        path = urllib.parse.unquote(self.path)
        if path == '/upload':
            self.upload_file()
        else:
            self.send_error(404, "Not Found")

    # === DELETE ===
    def do_DELETE(self):
        path = urllib.parse.unquote(self.path)
        if path.startswith('/files/'):
            filename = path[7:]
            self.delete_file(filename)
        else:
            self.send_error(404, "Not Found")

    # === Общие методы ===
    def send_file(self, filepath, content_type):
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            self._set_headers(content_type)
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_error(404, "File not found")

    def list_files(self):
        try:
            files = os.listdir(FILES_DIR)
            files = [f for f in files if os.path.isfile(os.path.join(FILES_DIR, f))]
            self._set_headers("application/json")
            self.wfile.write(json.dumps(files, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            self.send_error(500, f"Server error: {e}")

    def upload_file(self):
        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={'REQUEST_METHOD':'POST', 'CONTENT_TYPE':self.headers['Content-Type']}
        )
        if 'file' not in form:
            self.send_error(400, "No file provided")
            return
        file_item = form['file']
        filename = os.path.basename(file_item.filename)
        filepath = os.path.join(FILES_DIR, filename)
        with open(filepath, 'wb') as f:
            f.write(file_item.file.read())
        self._set_headers()
        self.wfile.write(b'File uploaded successfully')

    def download_file(self, filename):
        filepath = os.path.join(FILES_DIR, filename)
        if not os.path.exists(filepath):
            self.send_error(404, "File not found")
            return
        self.send_response(200)
        self.send_header('Content-type', 'application/octet-stream')
        # UTF-8 для русских символов в имени файла
        self.send_header('Content-Disposition', f'attachment; filename*=UTF-8\'\'{urllib.parse.quote(filename)}')
        self.end_headers()
        with open(filepath, 'rb') as f:
            self.wfile.write(f.read())

    def file_stats(self, filename):
        filepath = os.path.join(FILES_DIR, filename)
        if not os.path.exists(filepath):
            self.send_error(404, "File not found")
            return
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            stats = {
                'char_count': len(content),
                'word_count': len(content.split()),
                'type': 'text'
            }
            self._set_headers("application/json")
            self.wfile.write(json.dumps(stats, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            self.send_error(500, f"Error reading file: {e}")

    def delete_file(self, filename):
        filepath = os.path.join(FILES_DIR, filename)
        if not os.path.exists(filepath):
            self.send_error(404, "File not found")
            return
        os.remove(filepath)
        self._set_headers()
        self.wfile.write(b'File deleted')

if __name__ == "__main__":
    server = HTTPServer((SERVER_HOST, SERVER_PORT), FileServer)
    print(f"🚀 Сервер запущен на http://{SERVER_HOST}:{SERVER_PORT}")
    server.serve_forever()
