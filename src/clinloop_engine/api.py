"""Default-deny authorized research server. No legacy runtime composition.

Trusted policy/verifier binding is explicit via authorized_api.create_app.
Unconfigured startup exposes fixed health/UI only; no jobs or credentials.
"""
from .authorized_api import create_app
app = create_app()

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8124, access_log=False)
