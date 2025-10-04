from http.server import BaseHTTPRequestHandler, HTTPServer
import ssl, os

class OneShotHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        fname='bigfile.bin'
        if os.path.exists(fname):
            data = open(fname, 'rb').read()
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_error(404, 'Not Found')

if __name__ == '__main__':
    httpd = HTTPServer(('127.0.0.1', 8443), OneShotHandler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile='server.crt', keyfile='server.key')
    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
    print("Serving HTTPS on 127.0.0.1:8443 (single write)")
    httpd.serve_forever()