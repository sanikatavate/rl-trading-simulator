import webbrowser
import http.server
import socketserver

PORT = 8080

print("\n======================================")
print("🚀 Frontend running! Open this link:")
print(f"👉 http://localhost:{PORT}")
print("======================================\n")

# Auto open browser
webbrowser.open(f"http://localhost:{PORT}")

Handler = http.server.SimpleHTTPRequestHandler

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    print(f"Serving at port {PORT}...")
    httpd.serve_forever()
