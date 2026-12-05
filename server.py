import http.server
import os
import ssl

HOST = os.environ.get("VR_HOST", "127.0.0.1")
PORT = int(os.environ.get("VR_PORT", "8000"))
CORS_ORIGIN = os.environ.get("VR_CORS_ORIGIN", f"https://{HOST}:{PORT}")


class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", CORS_ORIGIN)
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


if __name__ == "__main__":
    httpd = http.server.HTTPServer((HOST, PORT), CustomHandler)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(certfile="server.pem", keyfile="key.pem")
    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)

    print(f"Serving Secure Pittsburgh VR on https://{HOST}:{PORT} ...")
    httpd.serve_forever()
