"""Page builders for the FYOA app. Each returns a full shell-wrapped page."""

from reflex_perplexica.pages.chat import chat
from reflex_perplexica.pages.discover import discover
from reflex_perplexica.pages.graph import graph
from reflex_perplexica.pages.home import home
from reflex_perplexica.pages.library import library
from reflex_perplexica.pages.login import login
from reflex_perplexica.pages.settings import settings
from reflex_perplexica.pages.shared import shared
from reflex_perplexica.pages.showcase import showcase

__all__ = [
    "chat",
    "discover",
    "graph",
    "home",
    "library",
    "login",
    "settings",
    "shared",
    "showcase",
]
