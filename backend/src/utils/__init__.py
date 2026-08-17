"""
Shared/common logic used across the application: logging setup, custom
exceptions, and constants that don't belong to any single feature module.

Everything here is deliberately dependency-light (no FastAPI, no LangChain)
so it can be imported from anywhere without pulling in heavy packages.
"""
