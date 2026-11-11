"""HTTP layer for the AI inference service.

Entry point: ``uvicorn api.app:app --host 127.0.0.1 --port 8010`` (from the
``ai-engine/`` directory). Import submodules directly —
``from api.app import create_app`` — so no application is built as a side effect
of importing the package.
"""
