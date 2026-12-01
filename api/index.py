"""Vercel serverless entry point for GhostTown."""
from ghosttown.app import create_app

app = create_app()
