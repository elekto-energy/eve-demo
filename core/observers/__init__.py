# EVE Observers Module — Read-only components
# Note: Full observer imports may fail if dependencies aren't present

try:
    from .aipe_engine import AIPEngine
except ImportError:
    AIPEngine = None

try:
    from .meta_cognition import MetaCognition
except ImportError:
    MetaCognition = None

__all__ = ["AIPEngine", "MetaCognition"]
