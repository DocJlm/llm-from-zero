"""Installed, source-bound evidence application."""
__version__ = '0.1.0.dev1'
from .release_identity import verify
RELEASE = verify(__version__)
