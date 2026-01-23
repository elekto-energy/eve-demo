# ========================================================================
# COMPLIANCE FACTORY — Deterministisk dokumentgenerering med X-Vault
# ========================================================================
# Version: 1.4.0
# Datum: 2026-01-23 (Session 14)
#
# UPGRADE:
#   ✔ CAS Integration — Emits FACTORY_OUTPUT signals
#
# FACTORY CONTRACT:
#   - CORE_REQUIRED: Måste komma från användare, inga defaults
#   - Preview mode: [Label] tillåts, INGEN X-Vault seal
#   - Production mode: ValidationError om required saknas, X-Vault seal
#
# X-VAULT INTEGRATION:
#   - generate_preview() → Ingen seal
#   - generate_production() → Automatisk X-Vault seal
#   - Endast production-dokument får juridisk status
# ========================================================================

import os
import sys
import yaml
import json
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime, timezone

# CAS Integration
try:
    from core.cas import emit_factory_output, Chain
    CAS_AVAILABLE = True
except ImportError:
    CAS_AVAILABLE = False

# ========================================================================
# IMPORTS
# ========================================================================

# Factory defaults
try:
    sys.path.insert(0, str(Path(__file__).parent / "compliedocs"))
    from factory_defaults import FACTORY_DEFAULTS, resolve_value, is_weak_value
    print("[COMPLIANCE FACTORY] Loaded factory_defaults.py")
except ImportError:
    print("[COMPLIANCE FACTORY] WARNING: factory_defaults.py not found")
    FACTORY_DEFAULTS = {}
    def resolve_value(var_id, user_input, var_info=None):
        if user_input is not None and str(user_input).strip():
            return str(user_input)
        if var_info and var_info.get("preview"):
            preview = str(var_info.get("preview", "")).strip()
            if preview and not preview.startswith("[") and not preview.lower().startswith("enter "):
                return preview
        return ""
    def is_weak_value(value):
        return False

# X-Vault
try:
    sys.path.insert(0, str(Path(__file__).parent / "tools/x_vault"))
    from vault import seal, verify, XVaultReceipt
    XVAULT_AVAILABLE = True
    print("[COMPLIANCE FACTORY] Loaded X-Vault")
except ImportError:
    XVAULT_AVAILABLE = False
    print("[COMPLIANCE FACTORY] WARNING: X-Vault not available")
    def seal(data, source="", artifact_name=""):
        return {"data": data, "xvault": {"sealed": False, "reason": "X-Vault not available"}}

# ========================================================================
# EXCEPTIONS
# ========================================================================

class ValidationError(Exception):
    """Raised when required fields are missing in production mode."""
    def __init__(self, missing_fields: List[str], template_id: str):
        self.missing_fields = missing_fields
        self.template_id = template_id
        super().__init__(
            f"CORE_REQUIRED fields missing for '{template_id}': {', '.join(missing_fields)}"
        )

# ========================================================================
# CONFIGURATION
# ========================================================================

# Dynamic path resolution - works on Windows and Pi
_THIS_FILE = Path(__file__).resolve()

# Try multiple locations for artifacts
_POSSIBLE_PATHS = [
    _THIS_FILE.parent / "branches" / "artifact_factory" / "artifacts",  # Windows dev
    _THIS_FILE.parent / "compliedocs" / "artifacts",                     # Alongside API
    Path("/home/organiq/compliedocs/artifacts"),                         # Pi production
    _THIS_FILE.parent / "artifacts",                                     # Local fallback
]

ARTIFACTS_PATH = None
for _path in _POSSIBLE_PATHS:
    if _path.exists():
        ARTIFACTS_PATH = _path
        print(f"[COMPLIANCE FACTORY] Found artifacts at: {ARTIFACTS_PATH}")
        break

if ARTIFACTS_PATH is None:
    ARTIFACTS_PATH = _POSSIBLE_PATHS[0]  # Fallback to first option
    print(f"[COMPLIANCE FACTORY] WARNING: No artifacts found, using: {ARTIFACTS_PATH}")

# ========================================================================
# DATA STRUCTURES
# ========================================================================

@dataclass
class InputField:
    """Ett input-fält i schema"""
    id: str
    label: str
    type: str
    required: bool
    placeholder: str
    options: List[str] = None
    default: str = ""
    description: str = ""
    regulatory_reference: str = ""
    gap_weight: int = 3

@dataclass
class InputSchema:
    """Input Schema för en template"""
    template_id: str
    template_name: str
    category: str
    fields: List[InputField]
    total_fields: int
    required_fields: int

@dataclass
class GeneratedDocument:
    """Genererat dokument"""
    template_id: str
    content: str
    format: str
    inputs_used: Dict[str, Any]
    generated_at: str
    generation_time_ms: float
    mode: str
    missing_required: List[str]
    # X-Vault fields (only in production mode)
    xvault_sealed: bool = False
    xvault_hash: str = ""
    xvault_timestamp: str = ""
    xvault_receipt: Dict = None

# ========================================================================
# COMPLIANCE FACTORY
# ========================================================================

class ComplianceFactory:
    """
    Compliance Factory v1.3.0 — Deterministisk dokumentgenerering med X-Vault.
    
    FACTORY CONTRACT:
    ─────────────────
    CORE_REQUIRED fields:
    - Must be provided by user
    - No factory defaults
    - No neutral fallbacks
    
    Generation modes:
    - Preview: [Label] shown, NO X-Vault seal
    - Production: ValidationError if missing, X-Vault seal included
    
    X-Vault integration:
    - Only production documents are sealed
    - Preview documents have NO legal status
    - Hash proves document integrity
    """
    
    VERSION = "1.0.0"
    
    def __init__(self):
        self.templates_path = ARTIFACTS_PATH
        self.template_cache = {}
        self.schema_cache = {}
        self._load_all_templates()
        print(f"[COMPLIANCE FACTORY] Initialized v{self.VERSION} with {len(self.template_cache)} templates")
        print(f"[COMPLIANCE FACTORY] Factory defaults: {len(FACTORY_DEFAULTS)} entries")
        print(f"[COMPLIANCE FACTORY] X-Vault: {'✅ Available' if XVAULT_AVAILABLE else '❌ Not available'}")
    
    def _load_all_templates(self):
        """Ladda alla templates från artifacts-mappen"""
        if not self.templates_path.exists():
            print(f"[COMPLIANCE FACTORY] WARNING: {self.templates_path} does not exist")
            return
        
        for template_dir in self.templates_path.iterdir():
            if template_dir.is_dir():
                self._load_template(template_dir.name)
    
    def _load_template(self, template_id: str) -> bool:
        """Ladda en specifik template"""
        template_dir = self.templates_path / template_id
        if not template_dir.exists():
            return False
        
        template_data = {
            "id": template_id,
            "name": template_id.replace("_", " ").title(),
            "category": "",
            "meta": {},
            "variables": {},
            "content": ""
        }
        
        # Load files
        for filename, key in [("meta.yml", "meta"), ("variables.yml", "variables"), ("content.md", "content")]:
            filepath = template_dir / filename
            if filepath.exists():
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        if filename.endswith('.yml'):
                            data = yaml.safe_load(f)
                            if key == "variables":
                                template_data[key] = data.get("variables", {})
                            else:
                                template_data[key] = data
                                template_data["name"] = data.get("artifact", {}).get("name", template_data["name"])
                                template_data["category"] = data.get("artifact", {}).get("category", "")
                        else:
                            template_data[key] = f.read()
                except Exception as e:
                    print(f"[COMPLIANCE FACTORY] Error loading {filename} for {template_id}: {e}")
        
        self.template_cache[template_id] = template_data
        return True
    
    def list_templates(self) -> List[Dict]:
        """Lista alla tillgängliga templates"""
        return sorted([
            {"id": tid, "name": data["name"], "category": data["category"], 
             "fields_count": len(data.get("variables", {}))}
            for tid, data in self.template_cache.items()
        ], key=lambda x: (x["category"], x["name"]))
    
    def get_schema(self, template_id: str) -> Optional[InputSchema]:
        """Hämta Input Schema för en template"""
        if template_id not in self.template_cache:
            return None
        
        if template_id in self.schema_cache:
            return self.schema_cache[template_id]
        
        template_data = self.template_cache[template_id]
        variables = template_data.get("variables", {})
        
        fields = [
            InputField(
                id=var_id,
                label=var_info.get("label", var_id.replace("_", " ").title()),
                type=var_info.get("type", "string"),
                required=var_info.get("required", False),
                placeholder=str(var_info.get("placeholder", "")),
                options=var_info.get("options", []),
                default=str(var_info.get("preview", "")),
                description=var_info.get("description", ""),
                regulatory_reference=var_info.get("regulatory_reference", {}).get("article", "") 
                    if isinstance(var_info.get("regulatory_reference"), dict) else "",
                gap_weight=var_info.get("gap_weight", 3)
            )
            for var_id, var_info in variables.items()
        ]
        
        schema = InputSchema(
            template_id=template_id,
            template_name=template_data["name"],
            category=template_data["category"],
            fields=fields,
            total_fields=len(fields),
            required_fields=sum(1 for f in fields if f.required)
        )
        
        self.schema_cache[template_id] = schema
        return schema
    
    def generate(
        self, 
        template_id: str, 
        inputs: Dict[str, Any],
        mode: str = "preview"
    ) -> Optional[GeneratedDocument]:
        """
        Generera dokument från template + inputs.
        
        Args:
            template_id: Template ID
            inputs: Dict med variabelvärden
            mode: "preview" eller "production"
        
        Returns:
            GeneratedDocument med X-Vault metadata (om production)
        
        Raises:
            ValidationError: Om mode="production" och required fält saknas
        """
        import time
        start = time.perf_counter()
        
        if template_id not in self.template_cache:
            return None
        
        template_data = self.template_cache[template_id]
        content = template_data.get("content", "")
        if not content:
            return None
        
        variables = template_data.get("variables", {})
        resolved_inputs = {}
        missing_required = []
        
        # Identify missing CORE_REQUIRED fields
        for var_id, var_info in variables.items():
            if var_info.get("required", False):
                user_value = inputs.get(var_id)
                if user_value is None or str(user_value).strip() == "":
                    if var_id not in FACTORY_DEFAULTS:
                        missing_required.append(var_id)
        
        # Production mode: block if any required missing
        if mode == "production" and missing_required:
            raise ValidationError(missing_required, template_id)
        
        # Resolve all variables
        for var_id, var_info in variables.items():
            user_value = inputs.get(var_id)
            resolved_value = resolve_value(var_id, user_value, var_info)
            resolved_inputs[var_id] = resolved_value
            
            if resolved_value:
                content = content.replace(f"{{{{{var_id}}}}}", resolved_value)
            else:
                label = var_info.get("label", var_id.replace("_", " ").title())
                content = content.replace(f"{{{{{var_id}}}}}", f"[{label}]")
        
        # Handle date variables
        current_date = datetime.now().strftime("%Y-%m-%d")
        content = content.replace("{{date}}", inputs.get("date", current_date))
        content = content.replace("{{current_date}}", current_date)
        
        elapsed = (time.perf_counter() - start) * 1000
        
        # Create document
        doc = GeneratedDocument(
            template_id=template_id,
            content=content,
            format="md",
            inputs_used=resolved_inputs,
            generated_at=datetime.now(timezone.utc).isoformat(),
            generation_time_ms=round(elapsed, 2),
            mode=mode,
            missing_required=missing_required,
            xvault_sealed=False,
            xvault_hash="",
            xvault_timestamp="",
            xvault_receipt=None
        )
        
        # X-Vault seal for production mode only
        if mode == "production" and XVAULT_AVAILABLE:
            sealed = seal(
                data=content,
                source="compliance_factory",
                artifact_name=f"{template_id}_document"
            )
            
            receipt = sealed.get("xvault", {}).get("receipt", {})
            doc.xvault_sealed = True
            doc.xvault_hash = receipt.get("sha256", "")
            doc.xvault_timestamp = receipt.get("timestamp_utc", "")
            doc.xvault_receipt = receipt
        
        # Emit CAS signal for traceability
        if CAS_AVAILABLE:
            emit_factory_output(
                emitter="compliance_factory_v14",
                factory_type="compliance",
                template_id=template_id,
                output_type="document",
                details={
                    "mode": mode,
                    "generation_time_ms": elapsed,
                    "xvault_sealed": doc.xvault_sealed,
                    "missing_required": len(missing_required),
                    "content_length": len(content)
                }
            )
        
        return doc
    
    def generate_production(self, template_id: str, inputs: Dict[str, Any]) -> GeneratedDocument:
        """
        Generera dokument i production mode med X-Vault seal.
        
        Raises ValidationError om required fält saknas.
        Returnerar dokument med X-Vault hash och timestamp.
        """
        return self.generate(template_id, inputs, mode="production")
    
    def generate_preview(self, template_id: str, inputs: Dict[str, Any]) -> GeneratedDocument:
        """
        Generera dokument i preview mode utan X-Vault seal.
        
        Tillåter [Label] för saknade required fält.
        Ingen X-Vault seal = ingen juridisk status.
        """
        return self.generate(template_id, inputs, mode="preview")
    
    def validate_inputs(self, template_id: str, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Validera inputs utan att generera dokument."""
        if template_id not in self.template_cache:
            return {"valid": False, "error": "Template not found"}
        
        variables = self.template_cache[template_id].get("variables", {})
        missing, provided, total_required = [], [], 0
        
        for var_id, var_info in variables.items():
            if var_info.get("required", False):
                total_required += 1
                user_value = inputs.get(var_id)
                if user_value is not None and str(user_value).strip():
                    provided.append(var_id)
                elif var_id not in FACTORY_DEFAULTS:
                    missing.append(var_id)
        
        return {
            "valid": len(missing) == 0,
            "missing_required": missing,
            "provided": provided,
            "total_required": total_required,
            "completion_percent": round(len(provided) / total_required * 100) if total_required > 0 else 100,
            "ready_for_production": len(missing) == 0
        }
    
    def verify_document(self, content: str, expected_hash: str) -> Dict[str, Any]:
        """
        Verifiera dokument mot X-Vault hash.
        
        Args:
            content: Dokumentinnehåll
            expected_hash: Förväntat SHA-256 hash från X-Vault receipt
        
        Returns:
            Verifieringsresultat
        """
        actual_hash = hashlib.sha256(content.encode('utf-8')).hexdigest().upper()
        is_valid = actual_hash == expected_hash.upper()
        
        return {
            "valid": is_valid,
            "expected_hash": expected_hash.upper(),
            "actual_hash": actual_hash,
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "status": "VERIFIED ✅" if is_valid else "TAMPERED ❌"
        }
    
    def get_template_info(self, template_id: str) -> Optional[Dict]:
        """Hämta full info om en template"""
        if template_id not in self.template_cache:
            return None
        
        data = self.template_cache[template_id]
        schema = self.get_schema(template_id)
        
        return {
            "id": template_id,
            "name": data["name"],
            "category": data["category"],
            "category_label": data.get("meta", {}).get("artifact", {}).get("category_label", ""),
            "description": data.get("meta", {}).get("seo", {}).get("description", ""),
            "regulations": data.get("meta", {}).get("regulatory_coverage", {}).get("primary", []),
            "regions": data.get("meta", {}).get("applicability", {}).get("regions", []),
            "schema": asdict(schema) if schema else None,
            "pricing": data.get("meta", {}).get("pricing", {})
        }
    
    def search_templates(self, query: str, category: str = None) -> List[Dict]:
        """Sök templates"""
        query_lower = query.lower()
        results = []
        
        for template_id, data in self.template_cache.items():
            if category and data.get("category", "").lower() != category.lower():
                continue
            
            score = 0
            if query_lower in data.get("name", "").lower():
                score += 3
            if query_lower in data.get("meta", {}).get("seo", {}).get("description", "").lower():
                score += 2
            if query_lower in template_id.lower():
                score += 2
            
            if score > 0:
                results.append({
                    "id": template_id, "name": data["name"], 
                    "category": data["category"], "score": score,
                    "fields_count": len(data.get("variables", {}))
                })
        
        return sorted(results, key=lambda x: -x["score"])


# ========================================================================
# SINGLETON
# ========================================================================

_factory_instance = None

def get_compliance_factory() -> ComplianceFactory:
    """Get singleton instance"""
    global _factory_instance
    if _factory_instance is None:
        _factory_instance = ComplianceFactory()
    return _factory_instance


# ========================================================================
# TEST
# ========================================================================

if __name__ == "__main__":
    factory = get_compliance_factory()
    
    print(f"\n{'='*60}")
    print(f"COMPLIANCE FACTORY TEST v{factory.VERSION}")
    print(f"{'='*60}")
    
    # Test 1: Preview (no seal)
    print(f"\n{'='*60}")
    print("TEST 1: PREVIEW MODE (no X-Vault)")
    print(f"{'='*60}")
    doc = factory.generate_preview("privacy_policy_saas_eu", {})
    print(f"✅ Mode: {doc.mode}")
    print(f"   X-Vault sealed: {doc.xvault_sealed}")
    print(f"   Missing required: {doc.missing_required}")
    
    # Test 2: Production with complete inputs (sealed)
    print(f"\n{'='*60}")
    print("TEST 2: PRODUCTION MODE (with X-Vault)")
    print(f"{'='*60}")
    try:
        doc = factory.generate_production("privacy_policy_saas_eu", {
            "contact_information": "privacy@acme.example.com",
            "contact_role": "Data Protection Officer",
            "date": "2026-01-16"
        })
        print(f"✅ Mode: {doc.mode}")
        print(f"   X-Vault sealed: {doc.xvault_sealed}")
        print(f"   X-Vault hash: {doc.xvault_hash[:32]}..." if doc.xvault_hash else "   X-Vault hash: N/A")
        print(f"   X-Vault timestamp: {doc.xvault_timestamp}")
        
        # Verify
        if doc.xvault_sealed:
            result = factory.verify_document(doc.content, doc.xvault_hash)
            print(f"   Verification: {result['status']}")
    except ValidationError as e:
        print(f"❌ ValidationError: {e}")
    
    # Test 3: Production blocked
    print(f"\n{'='*60}")
    print("TEST 3: PRODUCTION MODE (blocked - missing required)")
    print(f"{'='*60}")
    try:
        doc = factory.generate_production("privacy_policy_saas_eu", {})
        print(f"❌ Should have raised ValidationError!")
    except ValidationError as e:
        print(f"✅ Correctly blocked: {e.missing_fields}")
    
    # Test 4: Tampering detection
    print(f"\n{'='*60}")
    print("TEST 4: TAMPERING DETECTION")
    print(f"{'='*60}")
    try:
        doc = factory.generate_production("privacy_policy_saas_eu", {
            "contact_information": "test@example.com",
            "contact_role": "DPO",
            "date": "2026-01-16"
        })
        if doc.xvault_sealed:
            # Verify original
            result = factory.verify_document(doc.content, doc.xvault_hash)
            print(f"   Original: {result['status']}")
            
            # Verify tampered
            tampered = doc.content.replace("test@example.com", "hacker@evil.com")
            result = factory.verify_document(tampered, doc.xvault_hash)
            print(f"   Tampered: {result['status']}")
    except ValidationError as e:
        print(f"❌ Error: {e}")
    
    print(f"\n{'='*60}")
    print("ALL TESTS COMPLETE")
    print(f"{'='*60}")
