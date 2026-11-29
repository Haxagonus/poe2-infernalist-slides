#!/usr/bin/env python3
"""Serve the slide deck on localhost. Usage: python serve.py [port]"""
import http.server
import os
import sys
import webbrowser

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8772
os.chdir(os.path.dirname(os.path.abspath(__file__)))


class Handler(http.server.SimpleHTTPRequestHandler):
    # the deck fires several fetches at once, so keep-alive + threading matter
    protocol_version = "HTTP/1.1"
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map)
    extensions_map.update({".webp": "image/webp", ".woff": "font/woff",
                           ".ttf": "font/ttf", ".json": "application/json"})

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        if not any("200" == str(a) for a in args):
            super().log_message(fmt, *args)


http.server.ThreadingHTTPServer.allow_reuse_address = True
with http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as httpd:
    url = "http://localhost:%d/" % PORT
    print("Infernalist slides ->", url)
    print("Ctrl+C to stop.")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
