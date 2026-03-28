# EVE Core — clean imports, no EVE11 dependencies
from .cas import CASEvent, Chain, Severity, emit

__all__ = ["CASEvent", "Chain", "Severity", "emit"]
