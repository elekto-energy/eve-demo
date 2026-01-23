# EVE Core Module

# CAS - always available
from .cas import CASEvent, Chain, Severity, emit

# Other modules - may have dependencies
try:
    from .trinity.llm_router import LLMRouter
except ImportError:
    LLMRouter = None

try:
    from .routing.intent_parser import IntentParser
except ImportError:
    IntentParser = None

try:
    from .routing.action_router import ActionRouter
except ImportError:
    ActionRouter = None

try:
    from .factory.code_factory import CodeFactory
except ImportError:
    CodeFactory = None

try:
    from .factory.compliance_factory import ComplianceFactory
except ImportError:
    ComplianceFactory = None

__all__ = [
    "CASEvent", "Chain", "Severity", "emit",
    "LLMRouter", "IntentParser", "ActionRouter",
    "CodeFactory", "ComplianceFactory",
]
