"""Start the SandOps digital daily report system.

Run:  python app.py     (same as python webapp.py)
Then open http://127.0.0.1:8000 in the browser.
"""
import os
from http.server import ThreadingHTTPServer
import webapp

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    webapp.db().close()
    print(f"SandOps Digital Reports running at http://127.0.0.1:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), webapp.Handler).serve_forever()
