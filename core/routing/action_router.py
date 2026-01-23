# =======================================================================
# ACTION ROUTER v14.3 — ULTRA HYBRID + AUTOLEARN V5
# Full AGI + Smart HQ + Clean Chat + SelfLearning + AutoLearn V5
# =======================================================================

import os
import sys
import traceback
import json
import re
import importlib
from datetime import datetime
from core.V14.autolearn_hq_bridge_v14 import AutoLearnHQBridgeV14

# -----------------------------------------------------------------------
# PATH SETUP
# -----------------------------------------------------------------------
BASE = os.path.abspath(os.path.dirname(__file__))
CORE = os.path.abspath(os.path.join(BASE, ".."))
ROOT = os.path.abspath(os.path.join(CORE, ".."))
PROJECTS = os.path.join(ROOT, "projects")

for p in [ROOT, CORE, BASE]:
    if p not in sys.path:
        sys.path.insert(0, p)

# XVAULT PATCH (GLOBAL)
XVAULT = os.path.join(ROOT, "xvault")
if XVAULT not in sys.path:
    sys.path.insert(0, XVAULT)

print("====================================================")
print("=========  EVE14 ACTION ROUTER ULTRA 14.3  =========")
print("====================================================")

# -----------------------------------------------------------------------
# IMPORTS – CORE SYSTEM COMPONENTS
# -----------------------------------------------------------------------
from core.V14.router_v14.capability_gate import CapabilityGate
from core.V14.engines.hybrid_query_access import get_hq
from core.V14.engines.semantic_access import get_semantic
from core.V14.engines.kg_singleton import get_kg_instance
from core.V14.bootstrap.boot_context import get_boot_context
from core.V14.engines.memory_singleton import get_memory_controller
from core.V14.bootstrap.boot_context import get_boot_context
from core.V14.tools.tool_registry import SYSTEM_TOOLS
from core.routing.intent_parser import IntentParser
from knowledge_graph_v14 import KnowledgeGraphV14
from meta_cognition_v14 import MetaCognitionV14
from memory_controller_v14 import MemoryControllerV14
from semantic_search_v14 import SemanticSearchV14
from hybrid_query_v14 import HybridQueryV14
from autolearn_engine_v14 import AutoLearnEngineV14
from skills_engine_v14 import SkillsEngineV14
from core.V14.router_v14.multi_agent_router_v14 import HybridMultiAgentRouterV14
from pce.pce_engine import ProjectContextEngine
# XVault Security Layer
from xvault.xvault_security_agent import XVaultSecurityAgent

from core.trinity.llm_router import LLMRouter
from routing.dual_mode_router import DualModeRouter, ProjectMode

# ====================================================================
# PATCH: UI AGENT IMPORT (SAFE / NON-DESTRUCTIVE)
# ====================================================================
from core.V14.agents.ui_agent_v14 import UIAgentV14
from core.V14.ui_superbrain_v14 import UISuperBrainV14


# Skills
from skills.self_expansion_skill_v14 import Skill as SelfExpansionSkillV14
from skills.git_skill_v14 import Skill as GitSkillV14
from skills.function_target_skill_v14 import Skill as FunctionTargetSkillV14
from skills.workers_skill_v14 import Skill as WorkerSkillV14
from skills.workers_ultra_skill_v14 import Skill as WorkerUltraSkillV14
# Command System (Global Command List + Command Manual)
from skills.command_list_skill_v14 import Skill as CommandListSkillV14
from skills.command_manual_skill_v14 import Skill as CommandManualSkillV14

# Evolution
from evolution.SelfEvolutionRouter_v14 import SelfEvolutionRouterV14
from engines.reflexion_engine_v14 import ReflexionEngineV14

# Legacy Engines
from build_engine_v11 import BuildEngineV11
from patch_manager_v11 import PatchManagerV11
from model_manager_v11 import ModelManagerV11

# Safe Patch Engine
from tools.safe_patch_engine_v14 import SafePatchEngineV14

# Git Clone Engine
from git_clone_full_engine_v14 import GitCloneFullEngineV14

# Bootstrap
from eve14_bootstrap_knowledge import EVE14_BOOT_KNOWLEDGE

# AutoLearn V5 controller
from autolearn_controller_v14 import AutoLearnControllerV14


# =======================================================================
# ROUTER CLASS
# =======================================================================
class ActionRouter:

    def __init__(self):
        print("[ROUTER] Initializing Ultra Hybrid…")

        self.start_time = datetime.now()
        self.request_count = 0
        self.error_log = []

        # --------------------------------------------------------------
        # INIT CORE SYSTEM (KG, Semantic, HQ, Memory, AutoLearn)
        # --------------------------------------------------------------
        self._init_core()
        self.cap_gate = CapabilityGate()

        # -----------------------------------------------------------
        # PROJECT CONTEXT ENGINE (PCE) — REQUIRED FOR AIPE
        # -----------------------------------------------------------
        self.pce = ProjectContextEngine(self)
        print("[ROUTER] ProjectContextEngine loaded.")

        # --------------------------------------------------------------
        # INIT REMAINING SUBSYSTEMS (MÅSTE KOMMA FÖRE UI AGENT)
        # --------------------------------------------------------------
        self._init_skills()
        self._init_evolution()
        self._init_git()
        self._init_legacy()
        self._init_llm_router()

        # --------------------------------------------------------------
        # PATCH: UI AGENT INITIALIZATION (EFTER LLM ROUTER)
        # --------------------------------------------------------------
        try:
            from core.V14.agents.ui_agent_v14 import UIAgentV14
            self.ui_agent = UIAgentV14(
                semantic=self.semantic,
                llm_router=self.llm_router
            )
            print("[ROUTER/UI] UIAgentV14 loaded successfully (with UIIndexLoader).")
        except Exception as e:
            print(f"[ROUTER/UI] ERROR initializing UIAgentV14: {e}")
            self.ui_agent = None

        # SafePatchEngine – lazy init (self.safe_patch sätts först vid första safe_patch–anrop)
        self.safe_patch = None

        # --------------------------------------------------------------
        # DUAL MODE ROUTER — Användaren styr deterministisk/kreativ
        # --------------------------------------------------------------
        self._init_dual_mode()

    # ===================================================================
    # INIT SUBSYSTEMS
    # ===================================================================
    def _init_core(self):
        self.intent = IntentParser()

        boot = get_boot_context()

        self.kg = get_kg_instance(
            factory=lambda: KnowledgeGraphV14(bootstrap=EVE14_BOOT_KNOWLEDGE),
            phase=boot.current_phase if boot else None
        )

        self.mcog = MetaCognitionV14()

        self.mem = get_memory_controller(
            factory=lambda: MemoryControllerV14(),
            phase=boot.current_phase if boot else None
        )

        self.semantic = get_semantic()
        self.autolearn = AutoLearnEngineV14()  # Legacy AutoLearn v1/v2

        self.hq = get_hq(
            factory_args={
                "kg": self.kg,
                "mcog": self.mcog,
                "memory": self.mem,
                "semantic": self.semantic,
                "bootstrap": self,
                "llm_router": None
            }
        )

        # =========================================================
        # MEMORY ALIAS — REQUIRED BY AUTOLEARN CONTROLLER
        # =========================================================
        self.memory = self.mem
        print("[ROUTER] Memory alias set (self.memory -> self.mem)")

        # ==============================================================  #
        # REFLEXION ENGINE — SELF-ANALYSIS + SELF-IMPROVEMENT CORE        #
        # ==============================================================  #
        self.reflexion = ReflexionEngineV14(
            kg=self.kg,
            semantic=self.semantic,
            memory=self.mem,
            hq=self.hq
        )
        print("[REFLEXION] ReflexionEngineV14 initialized.")

        # AutoLearn V5 – komplett pipeline (scanner + planner + synth + insight)
        self.autolearn_v5 = AutoLearnControllerV14(
            kg=self.kg,
            semantic=self.semantic,
            memory=self.mem,
            llm=self.hq
        )

        self.autolearn_bridge = AutoLearnHQBridgeV14("D:/EVE11/vector_db")

        print("[ROUTER] Core systems OK.")

    def _init_skills(self):
        skills_dir = os.path.join(BASE, "skills")
        self.skills = SkillsEngineV14(skills_dir)  # <-- RÄTT: sökväg, inte dict
        self.skills.load_all()

        # Manuellt lägg till website skill efter load_all (om den inte redan finns)
        try:
            # Kontrollera om website skill redan finns
            if "website_builder_skill_v14" not in self.skills.skills:
                # Om den finns som fil, ladda den
                website_skill_path = os.path.join(skills_dir, "website_builder_skill_v14.py")
                if os.path.exists(website_skill_path):
                    print("[ROUTER] Loading website_builder_skill_v14...")
                    # Importera och registrera skillen
                    from skills.website_builder_skill_v14 import Skill as WebsiteBuilderSkillV14
                    self.skills.skills["website_builder_skill_v14"] = WebsiteBuilderSkillV14()
                else:
                    print("[ROUTER] WARNING: website_builder_skill_v14.py not found")
        except Exception as e:
            print(f"[ROUTER] Website skill load error: {e}")

        # Self-expansion skill
        self.selfexp = SelfExpansionSkillV14()

        # Function Target–skill (för intent_type == "function_target")
        try:
            self.function_target = FunctionTargetSkillV14()
        except Exception as e:
            print(f"[ROUTER] FunctionTarget skill init error: {e}")
            self.function_target = None

        print("[ROUTER] Skills loaded.")

    def _init_evolution(self):
        self.evo_router = SelfEvolutionRouterV14()
        print("[ROUTER] Evolution OK.")

    def _init_git(self):
        git_engine = GitCloneFullEngineV14(self.autolearn, self.mcog, self.kg)
        self.git = GitSkillV14()
        self.git.bind(engine=git_engine, autolearn=self.autolearn, kg=self.kg, mcog=self.mcog)
        print("[ROUTER] Git OK.")

    def _init_legacy(self):
        self.builder = BuildEngineV11()
        self.patch_mgr = PatchManagerV11()
        self.modelmgr = ModelManagerV11()
        print("[ROUTER] Legacy OK.")

    def _init_llm_router(self):
        self.llm_router = LLMRouter()
        print("[ROUTER] LLM Router OK.")

    def _init_dual_mode(self):
        """
        Initiera Dual Mode Router som huvuddirigent.
        
        Lägen:
        - DETERMINISTIC: Code Factory (100% korrekt, ingen LLM)
        - CREATIVE: Trinity LLM (7B → 32B → Claude)
        - HYBRID: Fråga per uppgift
        """
        try:
            self.dual_mode = DualModeRouter()
            
            # Registrera handlers
            self.dual_mode.register_deterministic_handler(self._handle_deterministic_task)
            self.dual_mode.register_creative_handler(self._handle_creative_task)
            
            print("[ROUTER] Dual Mode Router OK.")
        except Exception as e:
            print(f"[ROUTER] Dual Mode Router FAILED: {e}")
            self.dual_mode = None

    def _handle_deterministic_task(self, task: str) -> dict:
        """
        Deterministisk path — Code Factory, ingen LLM.
        Används för: El-beräkningar, formler, säkerhetskritiskt.
        """
        try:
            from code_factory.factory import CodeFactory
            factory = CodeFactory()
            result = factory.build(task, write_files=False)
            return {
                "mode": "deterministic",
                "engine": "code_factory",
                "result": result
            }
        except Exception as e:
            # Fallback: Använd 7B-modellen istället
            print(f"[DUAL MODE] Code Factory unavailable: {e}, using 7B fallback")
            try:
                result = self.llm_router.ask("qwen2.5-coder-7b-instruct", task, timeout=30)
                return {
                    "mode": "deterministic_fallback",
                    "engine": "7B_llm",
                    "result": result
                }
            except Exception as e2:
                return {
                    "mode": "deterministic",
                    "error": str(e),
                    "fallback_error": str(e2)
                }

    def _handle_creative_task(self, task: str) -> dict:
        """
        Kreativ path — RAG-Enriched Trinity LLM eskalering.
        1. Söker relevanta exempel i UI-index (269K chunks)
        2. Bygger kontext från funna exempel
        3. 7B (∼3s) → 32B (∼30s) → Claude (∼5s om timeout)
        """
        try:
            # Använd RAG-enriched Trinity (ny funktion)
            if hasattr(self.llm_router, 'trinity_ask_with_rag'):
                result = self.llm_router.trinity_ask_with_rag(task)
                return {
                    "mode": "creative",
                    "engine": "trinity_llm_rag",
                    "rag_enabled": result.get('rag_enabled', False),
                    "rag_context_length": result.get('rag_context_length', 0),
                    "result": result
                }
            else:
                # Fallback till vanlig Trinity om RAG inte finns
                result = self.llm_router.trinity_ask(task)
                return {
                    "mode": "creative",
                    "engine": "trinity_llm",
                    "result": result
                }
        except Exception as e:
            return {
                "mode": "creative",
                "error": str(e)
            }

    def _should_use_dual_mode(self, intent_type: str, intent_value) -> bool:
        """
        Avgör om Dual Mode Router ska användas.
        
        Dual Mode används för:
        - Kodgenerering (skriv funktion, skapa engine, bygg agent)
        - El-beräkningar (kWh, volt, ampere, effekt)
        - Säkerhetskritiska uppgifter (el, batteri, laddning)
        
        Dual Mode används INTE för:
        - System-kommandon (!commands, status, etc.)
        - UI/Website routing
        - Git/AutoLearn operationer
        """
        # Skip system intents
        SKIP_INTENTS = {
            "commands", "skills", "skill_run", "llm_source",
            "website", "ui", "git", "auto_learn", "autolearn",
            "patch_file", "xvault", "production", "aipe",
            "learn_status", "learned_repos", "hybrid_query"
        }
        
        if intent_type.lower() in SKIP_INTENTS:
            return False
        
        # Kolla query-text
        q = str(intent_value).lower().strip()
        
        # Skip system commands
        if q.startswith(("!", "status", "restart", "migrate")):
            return False
        
        # TRIGGER: Kodgenerering
        CODE_TRIGGERS = [
            "skriv en", "skapa en", "bygg en", "generera",
            "skriv kod", "skapa kod", "bygg kod",
            "funktion", "klass", "engine", "agent",
            "script", "modul", "component"
        ]
        
        # TRIGGER: El-beräkningar
        ELEKTO_TRIGGERS = [
            "kwh", "volt", "ampere", "watt", "effekt",
            "beräkna", "calculate", "formel",
            "batteri", "laddning", "soc", "inverter"
        ]
        
        # Kolla triggers
        for trigger in CODE_TRIGGERS + ELEKTO_TRIGGERS:
            if trigger in q:
                return True
        
        # Intent-baserad trigger
        DUAL_MODE_INTENTS = {"code", "autodev", "math", "build"}
        if intent_type.lower() in DUAL_MODE_INTENTS:
            return True
        
        return False

    # ===================================================================
    # HQ QUESTION FILTER V2 — SMART & SAFE
    # ===================================================================
    def _is_real_question(self, text):
        t = text.lower().strip()

        if len(t) < 4:
            return False

        greetings = ["hej", "hejj", "hello", "hi", "yo", "tjena", "hallå", "tja"]
        if t in greetings:
            return False

        simple = ["ok", "okej", "ja", "nej", "bra", "tack", "thanks"]
        if t in simple:
            return False

        # Regex-based question detection
        question_patterns = [
            r'^vad\s+', r'^hur\s+', r'^varför\s+', r'^när\s+',
            r'^vilken\s+', r'^vilket\s+', r'^vem\s+', r'^var\s+'
        ]
        for pattern in question_patterns:
            if re.search(pattern, t):
                return True

        # Ends with question mark
        if t.endswith("?"):
            return True

        # Contains deeper question words
        question_words = ["skillnad", "förklara", "fungerar", "betyder", "mening"]
        if any(word in t for word in question_words):
            return True

        return False

    # ===================================================================
    # ROUTING ENGINE
    # ===================================================================
    def route(self, intent_type, intent_value):

        # ============================================================
        # DUAL MODE ROUTER — Huvuddirigent för kod/beräkningsuppgifter
        # ============================================================
        if self.dual_mode and self._should_use_dual_mode(intent_type, intent_value):
            try:
                result, mode_used = self.dual_mode.route(str(intent_value))
                print(f"[DUAL MODE] Executed in {mode_used.value} mode")
                return {
                    "via": "dual_mode_router",
                    "mode": mode_used.value,
                    "result": result
                }
            except Exception as e:
                print(f"[DUAL MODE] Error: {e}, falling back to normal routing")
                # Fall through to normal routing

        # ============================================================
        # DIRECT TECHNICAL ROUTE — PATCH_FILE (SKIP HYBRID-AGI)
        # ============================================================
        if intent_type == "patch_file":
            from core.V14.agents.code_review_agent_v14 import CodeReviewAgentV14

            agent = CodeReviewAgentV14(semantic=self.semantic)

            # Viktigt: skicka hela kommandot, inte bara filväg
            command = f"patch_file {intent_value}"

            return agent.run(
                command,
                {"source": command}
            )
        # =========================================================
        # SYSTEM TOOL ROUTE — DIRECT EXECUTION (NO AGI, NO SKILLS)
        # =========================================================
        normalized = str(intent_value).strip()

        if normalized in SYSTEM_TOOLS:

            spec = SYSTEM_TOOLS[normalized]

            # ---------------------------------------------
            # CAPABILITY GATE (NEW — STEP 10.2.4)
            # ---------------------------------------------
            allowed, reason = self.cap_gate.check(spec)

            if not allowed:
                return {
                    "error": "Capability gate blocked system tool",
                    "tool": normalized,
                    "reason": reason,
                    "required_capabilities": spec.get("capabilities", [])
                }

            # ---------------------------------------------
            # EXECUTE SYSTEM TOOL
            # ---------------------------------------------
            try:
                mod = importlib.import_module(spec["module"])
                fn_name = spec.get("callable", "run")
                fn = getattr(mod, fn_name)
                return fn()
            except Exception as e:
                return {
                    "error": "System tool execution failed",
                    "tool": normalized,
                    "details": str(e)
                }


        # ============================================================
        # CLAUDE DIRECT — Bypass Trinity, gå direkt till Claude API
        # ============================================================
        if intent_type == "claude_direct":
            print("[ROUTER] Claude Direct mode activated (with tools)")
            result = self.llm_router.ask_claude_with_tools(intent_value)
            return {
                "via": "claude_direct",
                "model": "claude-sonnet-4-20250514",
                "tools": ["read_file", "list_directory", "search_files", "search_code", 
                          "write_file", "edit_file", "create_directory", "delete_file", "run_python"],
                "result": result
            }

        # ============================================================
        # AIPE HANDOFF — Intercept AIPE Intent Before Regular Routing
        # ============================================================
        if intent_type == "aipe":
            try:
                msg = self.pce.aipe.get_presence_message()
                print(msg)
                return {"domain": "aipe", "message": msg}
            except Exception as e:
                print("[ROUTER/AIPE] ERROR:", e)
                # fallback: treat as normal chat
                intent_type = "chat"

        # =========================================================
        # DIRECT TECHNICAL ROUTE — PATCH_FILE (SKIP HYBRID-AGI)
        # =========================================================
        if intent_type == "patch_file":
            from core.V14.agents.code_review_agent_v14 import CodeReviewAgentV14

            agent = CodeReviewAgentV14(semantic=self.semantic)

            # Viktigt: skicka HELA kommandot, inte bara filvägen
            command = f"patch_file {intent_value}"

            return agent.run(
                command,
                {"source": command}
            )

        # =========================================================
        # NORMAL ROUTING CONTINUES
        # =========================================================
        self.request_count += 1
        print(f"[ROUTER] ROUTE #{self.request_count}: {intent_type} -> {intent_value}")

        # ============================================================
        # DIRECT ENGINE DISPATCH (ELEKTO CORE)
        # ============================================================
        ENGINE_MAP = {
            "battery": "battery_engine",
            "acdc": "acdc_engine",
            "microgrid": "microgrid_engine",
            "sensor": "sensor_engine",
        }

        if intent_type in ENGINE_MAP:
            try:
                engine_name = ENGINE_MAP[intent_type]

                # lazy import för att inte bryta boot
                module = importlib.import_module(f"core.V14.engines.{engine_name}")
                engine_class = getattr(module, engine_name.replace("_engine", "").title() + "Engine")
                engine = engine_class()

                print(f"[ROUTER/ENGINE] Dispatch -> {engine_name}.run({intent_value})")
                result = engine.run(intent_value)

                # 🔒 Om engine svarar, STOPPA här
                if result is not None:
                    return result

            except Exception as e:
                return {
                    "error": True,
                    "engine": intent_type,
                    "message": f"Engine dispatch failed: {e}"
                }


        # ============================================================
        # SEARCH_CODE — MUST BE HANDLED BEFORE HV / UI / AGI ROUTING
        # ============================================================
        if intent_type in ["search_code", "search_repo", "code_search"]:
            from core.V14.autolearn_controller_v14 import AutoLearnControllerV14
            controller = AutoLearnControllerV14(self.semantic, self.kg, self.memory, self.llm_router)
            return controller.search_code(intent_value)

        # ============================================================
        # AUTOLEARN V5 — PRIORITY ROUTING (RUNS BEFORE HV/UI/AGI)
        # ============================================================
        if intent_type in [
            "auto_learn_folder",
            "auto_learn_project",
            "auto_learn_repos",
            "autolearn_repo",
            "autolearn_next",
            "autolearn_full",
            "autolearn_status",
        ]:
            return self._handle_learning(intent_type, intent_value)

        # ============================================================
        # AUTOLEARN V5 — PRIORITY BLOCK
        # ============================================================
        if isinstance(intent_value, str):
            text = intent_value.strip().lower()

            # auto_learn_folder
            if text.startswith("auto_learn_folder "):
                folder = intent_value.split(" ", 1)[1].strip()
                try:
                    scan = self.autolearn_v5.scan(folder)
                    if self.autolearn_v5.last_scan:
                        self.autolearn_bridge.sync(
                            repo_path=folder,
                            last_scan=self.autolearn_v5.last_scan,
                            hq=self.hq
                        )
                    return {"status": "ok", "scan": scan}
                except Exception as e:
                    return {"error": True, "message": str(e)}

            # autolearn_repo
            if text.startswith("autolearn_repo "):
                repo = intent_value.split(" ", 1)[1].strip()
                return {"status": "ok", "scan": self.autolearn_v5.scan_repo(repo)}

            # autolearn_next
            if text == "autolearn_next":
                return self.autolearn_v5.learn_next()

            # autolearn_full
            if text == "autolearn_full":
                return self.autolearn_v5.learn_full()

            # autolearn_status
            if text == "autolearn_status":
                return self.autolearn_v5.status()

        # ============================================================
        # RELOAD VECTOR_DB (manual refresh)
        # ============================================================
        if intent_type == "reload_vector_db":
            try:
                self.hq._load_vector_db_index()
                return {"status": "ok", "message": "vector_db reloaded"}
            except Exception as e:
                return {"status": "error", "message": str(e)}

        # ================================================================
        # WEBSITE BUILDER ROUTE
        # ================================================================
        if intent_type == "website":
            # WEBSITE UI COMMANDS
            if isinstance(intent_value, str) and intent_value.startswith("ui"):
                return self.skills.run(("website_builder_skill_v14", intent_value, intent_type))

            # intent_value skickas som kommandot utan prefixet
            return self.skills.run(("website_builder_skill_v14", intent_value, intent_type))

        # ======================================================================
        #  X-VAULT SECURITY LAYER ROUTE (SAFE MODE — security_enabled=False)
        # ======================================================================
        if intent_type == "xvault":

            from xvault.xvault_security_agent import XVaultSecurityAgent
            agent = XVaultSecurityAgent()

            # intent_value exempel: "snapshot create 30"
            parts = str(intent_value).split()

            if len(parts) < 2:
                return {
                    "error": True,
                    "message": (
                        "Usage: xvault <domain> <command> [args]\n"
                        "Exempel: xvault snapshot create 30"
                    )
                }

            domain = parts[0]      # snapshot, worm, attestation, token osv
            command = parts[1]     # create, append, attest, validate osv
            args = parts[2:]       # resterande argumenten

            # Kör genom XVault-agenten
            result = agent.secure_route(domain, command, *args)

            # DEMO-LÄGE: security_enabled=False -> kör modulen direkt
            if isinstance(result, dict) and result.get("pass_through"):
                try:
                    module = __import__(
                        f"xvault.{domain}_module",
                        fromlist=['run']
                    )
                    return module.run(command, *args)
                except Exception as e:
                    return {
                        "error": True,
                        "message": f"[XVAULT-DEMO] Modulfel i '{domain}_module': {e}"
                    }

            # Annars (future full security mode + enforcement)
            return result

        # ============================================================
        # FORCE UI ROUTING — any input starting with "ui "
        # ============================================================
        if isinstance(intent_value, str) and intent_value.lower().startswith("ui "):
            clean = intent_value[3:].strip()  # remove leading "ui "
            print("[ROUTER/UI] Forced UI intent routing -> UIAgentV14")
            return self.ui_agent.run("ui", clean)

        # ================================================================
        # UI BUILDER ROUTE (critical)
        # ================================================================
        if intent_type == "ui":
            return self.skills.run(("website_builder_skill_v14", intent_value, intent_type))

        # (duplicerad check behålls för bakåtkomp, men är egentligen redundant)
        if intent_type == "ui":
            return self.skills.run(("website_builder_skill_v14", intent_value, intent_type))

        # ====================================================================
        # PATCH: UI AGENT ROUTING (SAFE / NON-DESTRUCTIVE)
        # ====================================================================
        UI_INTENTS = [
            "ui", "build_ui", "ui_build", "ui_design",
            "ui_component", "component", "make_component", "create_component",
            "ui_dashboard", "dashboard", "build_dashboard",
            "ui_figma", "figma", "figma_to_react"
        ]

        if intent_type.lower() in UI_INTENTS:
            print("[ROUTER/UI] Routing -> UIAgentV14 (intent match)")
            return self.ui_agent.run(intent_type, intent_value)

        low_query = str(intent_value).lower()
        if low_query.startswith(("ui ", "component ", "figma ", "dashboard ", "build ui ")):
            print("[ROUTER/UI] Routing -> UIAgentV14 (query pattern)")
            return self.ui_agent.run(intent_type, intent_value)

        # ============================================================
        # V2 PRODUCTION PIPELINE (coil -> cad -> sim -> pcb -> zip)
        # ============================================================
        if intent_type == "production":
            try:
                from core.V14.production.sensor_pipeline_v2 import SensorPipelineV2
                from core.V14.production.manufacturing_pipeline_v2 import ManufacturingPipelineV2

                text = str(intent_value).lower()

                # M1: Extract mode=v1/v2 if user provided it
                mode = "v2"
                if "mode=v1" in text:
                    mode = "v1"
                elif "mode=v2" in text:
                    mode = "v2"

                # M2: Run coil specification through full V2 pipeline
                if mode == "v2":
                    print("[ROUTER/V2] Coil -> CAD -> SIM -> PCB -> ZIP (Production Pipeline V2)")

                    sensor = SensorPipelineV2()
                    bundle = sensor.run("production", {"task": intent_value})

                    # If pipeline failed early:
                    if isinstance(bundle, dict) and bundle.get("status") == "error":
                        return {
                            "status": "error",
                            "stage": "sensor_pipeline_v2",
                            "detail": bundle
                        }

                    # M3: Manufacturing export (ZIP + project folder)
                    manuf = ManufacturingPipelineV2()
                    final = manuf.run("production", bundle)

                    return {
                        "status": "success",
                        "engine": "production_pipeline_v2",
                        "bundle": bundle,
                        "export": final,
                        "message": "EVE14: Full Production Pipeline V2 completed."
                    }

                # M4: If mode=v1 selected — fallback to HV/legacy
                if mode == "v1":
                    print("[ROUTER/V2] mode=v1 -> using V1 engines")
                    return {
                        "status": "ok",
                        "message": "V1 mode selected (analytical engines only).",
                        "note": "No production pipeline executed."
                    }

            except Exception as e:
                return {
                    "status": "error",
                    "message": f"Production pipeline V2 failed: {e}"
                }

        # ============================================================
        # HV DEFAULT ROUTER — ELEKTO / CAD / METAL / SAFETY / BACKEND
        # (måste köras innan chat)
        # ============================================================

        hv_triggers = [
            "battery", "batteri", "inverter", "acdc", "hv", "dc bus",
            "microgrid", "ems", "pv", "wind", "v2h", "v2g", "ev",
            "coil", "metal", "phi", "radar", "spectrum",
            "cad", "pcb", "modell", "ritning", "geometry",
            "sensor", "amp", "volt", "dashboard"
        ]

        q = str(intent_value).lower().strip()

        # System-INTENT — dessa ska INTE routas till HV-router
        SYSTEM_INTENTS = (
            "commands",
            "skills",
            "skill_run",
            "llm_source",
            "website",
            "ui"
        )

        # HV ska endast triggas om q matchar tekniska triggers
        is_hv_query = any(t in q for t in hv_triggers)

        # Om teknisk fråga OCH inte systemkommando -> route till HV
        if is_hv_query and intent_type not in SYSTEM_INTENTS:
            try:
                from core.V14.router_v14.multi_agent_router_v14 import HybridMultiAgentRouterV14
                hybrid = HybridMultiAgentRouterV14(
                    semantic=self.semantic,
                    llm_router=self.llm_router,
                    kg=self.kg
                )
                print("[ROUTER/HV] Routing -> HybridMultiAgentRouterV14")
                return hybrid.route(q)
            except Exception as e:
                print("[ROUTER/HV ERROR]", e)
                # fallthrough till normal routing

        # ============================================================
        # SKILLS -> Global Command List
        # ============================================================
        if intent_type == "skills":
            return self.skills.run(("command_list_skill_v14", "all"))

        # =========================================================
        # CAPABILITY-AWARE SKILL ROUTING (STEP 10.2.6.3)
        # =========================================================
        if intent_type == "skill":

            skill_name = intent_value.split()[0]

            required = self.skills.get_required_capabilities(skill_name)

            allowed, reason = self.cap_gate.check_capabilities(required)

            if not allowed:
                return {
                    "error": "Capability gate blocked skill execution",
                    "skill": skill_name,
                    "required_capabilities": required,
                    "reason": reason
                }

        # -----------------------------------------------------------
        # SKILL RUN
        # -----------------------------------------------------------
        if intent_type == "skill_run":
            return self.skills.run(intent_value)

        # -----------------------------------------------------------
        # LLM SOURCE SWITCH
        # -----------------------------------------------------------
        if intent_type == "llm_source":
            ok = self.llm_router.set_provider(str(intent_value))
            return {"status": "ok" if ok else "error"}

        # -----------------------------------------------------------
        # TRY LLM AUTO SELECTION (HQ model hint)
        # -----------------------------------------------------------
        try:
            model_name = self.llm_router.select_model(intent_type, intent_value)
            if hasattr(self.hq, "set_model"):
                self.hq.set_model(model_name)
                print(f"[ROUTER] Model set: {model_name}")
        except Exception as e:
            print(f"[ROUTER] LLM selection failed: {e}")
            if hasattr(self.hq, "set_model"):
                self.hq.set_model("hermes-2-pro-llama-3-8b")

        # -----------------------------------------------------------
        # SYSTEM HANDLERS
        # -----------------------------------------------------------
        if intent_type in ["self_expand", "self-expansion", "self expansion"]:
            return self.selfexp.run(intent_value)

        # -----------------------------------------------------------
        # ARCHITECTURE DESCRIPTION
        # -----------------------------------------------------------
        if intent_type in ["architecture", "describe_architecture", "system_overview"]:
            # Kör vår nya skill
            return self.skills.run(("architecture_skill_v14", intent_value))

        # ===============================================================
        #  EVE15 — PROJECT BUILDER ROUTE
        # ===============================================================
        if intent_type == "project_builder":
            from skills.project_builder_skill_v14 import Skill as PBSkill
            skill = PBSkill()
            return skill.run(intent_value, intent_type)

        # ===============================================================
        #  EVE16 — GLOBAL SELF-EVOLUTION ANALYSIS
        # ===============================================================
        if intent_type == "evolve_project_v14":
            from evolution.evolutionengine_v14 import EvolutionEnginev14
            evo = EvolutionEnginev14()
            return evo.evolve_project()

        # ===============================================================
        #  EVE16 — APPLY GENERATED PATCH PLAN
        # ===============================================================
        if intent_type == "evolve_apply_v14":
            from pathlib import Path
            from evolution.evolutionengine_v14 import EvolutionEnginev14

            last_plan_path = Path("D:/EVE11/core/V14/evolution/last_patch_plan.json")
            if not last_plan_path.exists():
                return {"error": True, "message": "Ingen patch-plan hittades. Kör 'evolve project' först."}

            patch_plan = json.load(open(last_plan_path, "r", encoding="utf-8"))
            evo = EvolutionEnginev14()
            return evo.evolve_apply(patch_plan)

        if intent_type in ["autodev", "auto_dev", "create_project"]:
            return self._handle_autodev(intent_value)

        if intent_type.startswith("evolve"):
            return self._handle_evolution(intent_type, intent_value)

        if intent_type.startswith("patch"):
            return self._handle_patch(intent_type, intent_value)

        if intent_type.startswith("git"):
            return self._handle_git(intent_type, intent_value)

        if intent_type == "workers":
            if isinstance(intent_value, str) and intent_value.startswith("ultra"):
                return self.skills.run(("workers_ultra_skill_v14", intent_value.replace("ultra ", "", 1)))
            return self.skills.run(("workers_skill_v14", intent_value))

        if intent_type.startswith("skill"):
            return self._handle_skills(intent_type, intent_value)

        if intent_type.startswith("memory"):
            return self._handle_memory(intent_type, intent_value)

        if intent_type.startswith("explain"):
            return self._handle_explain(intent_type, intent_value)

        if intent_type.startswith("auto_learn"):
            return self._handle_learning(intent_type, intent_value)

        if intent_type in ["disable_llm", "enable_llm", "llm_status"]:
            return self._handle_llm(intent_type)

        if intent_type == "function_target":
            if getattr(self, "function_target", None) is None:
                return {"error": True, "message": "FunctionTarget-skill är inte tillgänglig i denna build."}
            return self.function_target.run(intent_value)

        if intent_type.startswith("safe_patch"):
            parts = str(intent_value).split(" ", 1)
            if len(parts) != 2:
                return {"error": "Usage: safe_patch <file> <patch_def>"}

            # Lazy-init SafePatchEngine så att routern startar även om engine är trasig
            try:
                if getattr(self, "safe_patch", None) is None:
                    try:
                        # Först utan argument (om engine har default-basdir)
                        self.safe_patch = SafePatchEngineV14()
                    except Exception:
                        # Backup: försök med BASE som root
                        try:
                            self.safe_patch = SafePatchEngineV14(BASE)
                        except Exception as e2:
                            return {
                                "error": True,
                                "message": f"SafePatchEngineV14 init failed: {e2}"
                            }

                return self.safe_patch.run(parts[0], parts[1])
            except Exception as e:
                return {
                    "error": True,
                    "message": f"safe_patch failed: {e}"
                }

        # ============================================================
        # VIDEO EXPORT (PIKA + MOONVALLEY)
        # ============================================================
        if intent_type == "export_video":
            try:
                from skills.video_export_skill_v2 import VideoExportSkillV2
                skill = VideoExportSkillV2()

                # format:  "pika projekt_namn"  eller  "moonvalley projekt_namn"
                parts = str(intent_value).split(" ", 1)
                if len(parts) < 2:
                    return {
                        'error': True,
                        'message': 'Usage: export_video <engine> <project>'
                    }

                engine = parts[0]
                project = parts[1]
                return skill.run(engine, project)

            except Exception as e:
                return {
                    'error': True,
                    'message': f'export_video failed: {e}'
                }

        # ============================================================
        # FULL VIDEO EXPORT PIPELINE (Director v4.2, FIXED + WORKING)
        # ============================================================
        if isinstance(intent_value, str) and intent_value.startswith("export_full"):
            try:
                # Format:
                #   export_full <engine> <project>
                parts = intent_value.split()
                if len(parts) < 3:
                    return {
                        "error": True,
                        "message": "Usage: export_full <engine> <project>"
                    }

                engine = parts[1]          # pika / moonvalley
                project = parts[2]         # projekt_namn

                # === 1. GENERATE FULL FILM PIPELINE VIA MULTI-AGENT ===
                from router_v14.multi_agent_router_v14 import MultiAgentRouterV14
                mar = MultiAgentRouterV14()

                # Director Mode prompt
                film = mar.route(
                    f"skapa en komplett reklamfilm för projektet {project}"
                )

                agents_output = film.get("agents_output", {})

                scenes = agents_output.get("scene_composer_agent", {}).get("scenes", [])
                characters = agents_output.get("ai_character_agent", {}).get("character_design", {})
                environment = agents_output.get("ai_environment_agent", {}).get("scene", {})
                vfx = agents_output.get("vfx_agent", {}).get("effects", {})
                motion_graphics = agents_output.get("motion_graphics_agent", {}).get("motion_graphics", {})

                extra = {
                    "characters": characters,
                    "environment": environment,
                    "vfx": vfx,
                    "motion_graphics": motion_graphics
                }

                # === 2. RUN THE NEW VIDEO EXPORT SKILL v2 ===
                from skills.video_export_skill_v2 import VideoExportSkillV2
                export_skill = VideoExportSkillV2()

                return export_skill.run(engine, project, scenes, extra)

            except Exception as e:
                return {
                    "error": True,
                    "message": f"export_full failed: {e}"
                }

        # ===============================================================
        #  EVE15 — PROJECT BUILD CONFIRMATION
        # ===============================================================
        if intent_type == "build_confirm":
            from skills.project_build_confirm_skill_v14 import Skill as BuildConfirm
            skill = BuildConfirm()
            return skill.run(intent_value)

        # -----------------------------------------------------------
        # AUTOLEARN V5 — NEW INTENTS (FULL HQ14 INTEGRATION)
        # -----------------------------------------------------------

        # ================================================================
        # AUTOLEARN_TEST — Full pipeline sane-check (Ultra Max)
        # ================================================================
        if intent_type == "autolearn_test":
            try:
                test_path = intent_value.strip()
                print("[AUTO14-TEST] ===== AutoLearn Full Pipeline Test =====")
                print(f"[AUTO14-TEST] Test path: {test_path}")

                # -------------------------------------------------------
                # 1) RUN AUTOLEARN ULTRA MAX
                # -------------------------------------------------------
                try:
                    autolearn_result = self.autolearn.learn_folder(test_path)
                    print("[AUTO14-TEST] Phase 1: AutoLearn OK")
                except Exception as e:
                    return {
                        "error": True,
                        "phase": 1,
                        "message": f"AutoLearn failed: {e}"
                    }

                # -------------------------------------------------------
                # 2) RUN HQ14 SEMANTIC QUERY + GPU
                # -------------------------------------------------------
                try:
                    hq_test = self.hq.hybrid_query(
                        "autolearn pipeline test",
                        max_results=5
                    )
                    print("[AUTO14-TEST] Phase 2: HQ14 SEM/GPU OK")
                except Exception as e:
                    return {
                        "error": True,
                        "phase": 2,
                        "message": f"HQ14 failed: {e}"
                    }

                # -------------------------------------------------------
                # 3) SELFCODER – sanity test (om den finns)
                # -------------------------------------------------------
                try:
                    if hasattr(self, "selfcoder") and self.selfcoder is not None:
                        sc = self.selfcoder.run("analysera autolearn pipeline")
                        print("[AUTO14-TEST] Phase 3: SelfCoder OK")
                        selfcoder_status = "OK"
                    else:
                        print("[AUTO14-TEST] Phase 3: SelfCoder saknas, hoppar över.")
                        sc = None
                        selfcoder_status = "missing"
                except Exception as e:
                    return {
                        "error": True,
                        "phase": 3,
                        "message": f"SelfCoder failed: {e}"
                    }

                # -------------------------------------------------------
                # 4) REFLEXION ENGINE
                # -------------------------------------------------------
                try:
                    self.reflexion.audit("autolearn test", "OK")
                    print("[AUTO14-TEST] Phase 4: Reflexion OK")
                except Exception as e:
                    return {
                        "error": True,
                        "phase": 4,
                        "message": f"ReflexionEngine failed: {e}"
                    }

                # -------------------------------------------------------
                # SUCCESS
                # -------------------------------------------------------
                return {
                    "status": "ok",
                    "message": "AutoLearn ULTRA MAX Pipeline successfully passed all stages.",
                    "autolearn": autolearn_result,
                    "hq14": hq_test,
                    "selfcoder": selfcoder_status,
                    "reflexion": "OK"
                }

            except Exception as e:
                return {"error": True, "message": f"autolearn_test failed: {e}"}

        # -------------------------------------------------------------------
        # 1) REPO SCAN (AutoLearn V5 — Full AGI Chunk Pipeline)
        # -------------------------------------------------------------------
        if intent_type == "autolearn_repo":
            scan_status = self.autolearn_v5.scan_repo(intent_value)

            # HQ14 reload after new chunk ingestion
            try:
                self.hq._load_vector_db_index()
            except Exception:
                pass

            return {
                "status": "ok",
                "scan": scan_status,
                "chunks": scan_status.get("chunks", 0)
            }

        # ================
        # 2) NEXT LEARNING STEP (AutoLearn V5)
        # ================
        if intent_type == "autolearn_next":
            nxt = self.autolearn_v5.learn_next()

            # HQ14 reload (safe + V5 compatible)
            try:
                self.hq._load_vector_db_index()
            except Exception:
                pass

            return nxt

        # ============================================================
        # 3) FULL LEARNING CYCLE (AutoLearn V5 — AGI Mode)
        # ============================================================
        if intent_type == "autolearn_full":
            result = self.autolearn_v5.learn_full()

            # Safe HQ14 reload (no V5 .last_scan used)
            try:
                self.hq._load_vector_db_index()
            except Exception:
                pass

            return result

        # ================
        # 4) STATUS
        # ================
        if intent_type == "autolearn_status":
            return self.autolearn_v5.status()

        # ================================================================
        # AUTO_LEARN_FOLDER -> AutoLearn V5 + HQ Bridge + vector_db sync
        # ================================================================
        if intent_type == "auto_learn_folder":
            try:
                folder = intent_value.strip()

                # 1) Kör AutoLearn V5 scan
                scan_result = self.autolearn_v5.scan(folder)

                # 2) Bridge sync (skriver chunks.json + meta.json + RAM-injicerar)
                if self.autolearn_v5.last_scan:
                    self.autolearn_bridge.sync(
                        repo_path=folder,
                        last_scan=self.autolearn_v5.last_scan,
                        hq=self.hq
                    )

                return {
                    "status": "ok",
                    "action": "auto_learn_folder",
                    "scan": scan_result
                }

            except Exception as e:
                return {"status": "error", "message": str(e)}

        # ================================================================
        # BACKUP CATCH — if parser failed but user typed "website …"
        # ================================================================
        msg = str(intent_value).lower()
        if isinstance(intent_value, str) and intent_value.lower().startswith("website "):
            fixed = intent_value[8:].strip()
            return self.skills.run(("website_builder_skill_v14", fixed))

        # ===============================================================
        # EVE16 — AGI MODE (MultiAgent -> Orchestrator)
        # ===============================================================
        if intent_type == "agi":
            try:
                from router_v14.multi_agent_router_v14 import MultiAgentRouterV14
                from router_v14.agent_orchestrator_v14 import AgentOrchestratorV14

                mar = MultiAgentRouterV14()
                orch = AgentOrchestratorV14()

                # multi-agent output
                multi = mar.route(intent_value)

                # orchestrated AGI output
                final = orch.orchestrate(multi)

                return {
                    "status": "agi_complete",
                    "multi": multi,
                    "final": final
                }

            except Exception as e:
                return {"error": True, "message": f"AGI mode failed: {e}"}

        # ===============================================================
        # EVE16 — AGI SELF-EVOLUTION MODE
        # ===============================================================
        if intent_type == "agi_self_evolve":
            try:
                from router_v14.multi_agent_router_v14 import MultiAgentRouterV14
                from router_v14.agent_orchestrator_v14 import AgentOrchestratorV14
                from evolution.self_evolution_router_v14 import SelfEvolutionRouterV14

                mar = MultiAgentRouterV14()
                orch = AgentOrchestratorV14()
                evo = SelfEvolutionRouterV14()

                # Multi-agent reasoning to identify improvements
                multi = mar.route("improve eve code and architecture")
                orchestrated = orch.orchestrate(multi)

                # Generate evolution suggestions from agent output
                result = evo.evolve(multi["agents_output"])

                return {
                    "status": "agi_self_evolution_ready",
                    "multi_agent": multi,
                    "orchestrated": orchestrated,
                    "evolution": result
                }

            except Exception as e:
                return {"error": True, "message": f'AGI self-evolution failed: {e}'}

        # ===============================================================
        # AGI -> HYBRID CAD / STL / PROJECT BUILDER PIPELINE (SAFE MODE)
        # ===============================================================
        if intent_type == "agi_hybrid":
            try:
                # 1) MultiAgent Reasoning
                from router_v14.multi_agent_router_v14 import MultiAgentRouterV14
                from router_v14.agent_orchestrator_v14 import AgentOrchestratorV14
                mar = MultiAgentRouterV14()
                orch = AgentOrchestratorV14()

                multi = mar.route(intent_value)
                final_output = orch.orchestrate(multi)

                # ---- HYBRID AUTONOMI ----
                query_low = intent_value.lower()

                # 2) AUTO-CAD HTML (alltid OK)
                if "cad" in query_low or "ritning" in query_low or "coil" in query_low:
                    from projects.metal_agent.backend.coil_phi_cad import build_coil_phi_html
                    cad_res = build_coil_phi_html("D:/EVE11/exports/cad_preview")
                    final_output["cad_html"] = cad_res

                # 3) STL kräver bekräftelse (HYBRID MODE)
                if "stl" in query_low or "3d" in query_low or "modell" in query_low:
                    final_output["stl_pending"] = {
                        "message": "Vill du generera STL modellen? (skriv: agi_stl J eller N)",
                        "params": intent_value
                    }

                # 4) Project generation kräver bekräftelse
                if "projekt" in query_low or "program" in query_low:
                    final_output["project_pending"] = {
                        "message": "Vill du skapa hela projektet? (agi_project J / N)",
                        "params": intent_value
                    }

                return {
                    "status": "agi_hybrid_done",
                    "query": intent_value,
                    "multi_agent": multi,
                    "final": final_output
                }

            except Exception as e:
                return {"error": True, "message": f"Hybrid-AGI failed: {e}"}

        # ===================================================================
        # COMMAND STABILIZER — ALWAYS ROUTE SYSTEM COMMANDS
        # (Required for UI -> Backend -> EVE14 front-end integration)
        # ===================================================================

        raw_cmd = ""
        try:
            raw_cmd = str(original_message).lower().strip()
        except Exception:
            raw_cmd = str(intent_value).lower().strip()

        # Global "!commands"
        if raw_cmd.startswith("!commands"):
            category = raw_cmd.replace("!commands", "", 1).strip()
            return self.skills.run(("command_list_skill_v14", category or "all"))

        # Global "!learn_status"
        if raw_cmd == "!learn_status":
            return self.skills.run("learn_status_v2_skill")
        
        # Global "!skills"
        if raw_cmd == "!skills":
            return self.skills.run(("learned_repo_skill_v14", "run"))

        # RAW API MODE — used by frontend
        if intent_type == "api_command":
            q = str(intent_value).strip()
            try:
                result = self.hq.ask(q)
                return {"ok": True, "query": q, "result": result}
            except Exception as e:
                return {"error": True, "query": q, "message": str(e)}

        # ============================================================
        # GLOBAL COMMAND SYSTEM (command list + manual + help)
        # ============================================================
        COMMAND_ALIASES = [
            "commands", "!commands", "command_list",
            "help", "!help",
            "manual", "!manual",
            "cmd", "cmds"
        ]

        # raw user text
        raw = str(intent_value).strip().lower()

        # If user typed a command directly (!commands, help xyz, etc.)
        if intent_type.lower() in COMMAND_ALIASES or raw in COMMAND_ALIASES:

            # LISTA ALLA KOMMANDON
            if raw in ["commands", "!commands", "command_list", "cmd", "cmds", ""]:
                return self.skills.run(("command_list_skill_v14", "all"))

            # SPECIFIK MANUAL (help/manual)
            if (
                raw.startswith("help ") or raw.startswith("!help ") or
                raw.startswith("manual ") or raw.startswith("!manual ")
            ):
                topic = (
                    raw.replace("help", "")
                       .replace("!help", "")
                       .replace("manual", "")
                       .replace("!manual", "")
                       .strip()
                )
                return self.skills.run(("command_manual_skill_v14", topic))

            # fallback
            return self.skills.run(("command_list_skill_v14", raw))

        # =========================================================
        # LEARN STATUS — FULL CAPABILITY VIEW (TERMINAL)
        # =========================================================
        if intent_type == "learn_status":
            return self.skills.run("learn_status_v2_skill")

        # ============================================================
        # LEARNED / DOWNLOADED REPOS
        # ============================================================
        if intent_type == "learned_repos":
            return self.skills.run(("learned_repo_skill_v14", "run"))

        if intent_type == "downloaded_repos":
            return self.skills.run(("learned_repo_skill_v14", "run_downloaded"))

        # ============================================================
        # MIGRATE OLD AUTOLEARN V14 REPOS
        # ============================================================
        if intent_type == "migrate_autolearn_v14":
            return self.skills.run(("migration_skill_v14", intent_value))

        if intent_type == "migrate_all_autolearn":
            return self.skills.run(("migration_skill_v14", "run_all"))

        # ============================================================
        # HV DEFAULT ROUTER — FÖRE CHAT MODE (backup-path)
        # ============================================================
        system_prefixes = (
            "!", "migrate_", "hq ", "hybrid_query ",
            "downloaded_repos", "learned_repos", "status", "restart",
            "auto_learn", "autolearn"
)

        u = str(intent_value).lower().strip()

        # FÅNGA ALLA VANLIGA FRÅGOR -> SKICKA TILL HYBRID ROUTER V14
        if not u.startswith(system_prefixes):

            try:
                from core.V14.router_v14.multi_agent_router_v14 import HybridMultiAgentRouterV14

                hybrid = HybridMultiAgentRouterV14(
                    semantic=self.semantic,
                    llm_router=self.llm_router,
                    kg=self.kg
                )

                print("[ACTION ROUTER HV] -> HybridMultiAgentRouterV14")
                return hybrid.route(u)

            except Exception as e:
                print("[ACTION ROUTER HV ERROR]", e)
                # fallthrough -> chat mode

        # ===================================================================
        # PATCH 3B — CHAT -> MULTI-AGENT ROUTER (STOP HQ14 FOR CHAT)
        # ===================================================================
        if intent_type == "chat":

            # Specialfall: frågor om vad EVE lärt sig
            clean = str(intent_value).strip().lower()
            if clean in ["status learnd", "status learned", "learnd", "learned"]:
                print("[ROUTER/PATCH3C] Chat -> learned_repos")
                return self.skills.run(("learned_repo_skill_v14", "run"))

            # Standard chat -> Multi-Agent Router
            try:
                from core.V14.router_v14.multi_agent_router_v14 import HybridMultiAgentRouterV14
                hybrid = HybridMultiAgentRouterV14(
                    semantic=self.semantic,
                    llm_router=self.llm_router,
                    kg=self.kg
                )
                print("[ROUTER/CHAT] Routing chat -> HybridMultiAgentRouterV14 (patched)")
                return hybrid.route(clean)

            except Exception as e:
                print("[ROUTER/CHAT ERROR]", e)
                return {"error": True, "message": str(e)}

        # ===================================================================
        # HYBRID QUERY — MANUAL ("hq:")
        # ===================================================================
        if intent_type == "hybrid_query":
            result = self.hq.ask(intent_value)
            if isinstance(result, dict) and result.get("knowledge_gap"):
                print("[ROUTER] KNOWLEDGE GAP -> Expansion")
                return self.skills.run(("knowledge_expansion_skill_v14", result["query"]))
            return result

        # ===================================================================
        # HQ MANUAL UI-AGENT INJECTION (load full UI Agent file into RAM)
        # ===================================================================
        if intent_type == "hq" and str(intent_value).startswith("inject ui_agent"):
            try:
                full_path = "D:/EVE11/core/V14/agents/ui_agent_v14.py"

                with open(full_path, "r", encoding="utf-8") as f:
                    txt = f.read()

                # injicera i HQ RAM
                self.hq.inject_manual_chunk(
                    txt,
                    repo="ui_agent_v14_full",
                    file="ui_agent_v14.py"
                )

                return {
                    "status": "ok",
                    "message": "UI Agent FULL injicerad i HQ14 RAM"
                }

            except Exception as e:
                return {
                    "status": "error",
                    "message": f"Kunde inte injicera UI-agenten: {e}"
                }

        # ===================================================================
        # DEFAULT FALLBACK -> HQ (NOT echo)
        # ===================================================================
        result = self.hq.ask(intent_value)
        if isinstance(result, dict) and result.get("knowledge_gap"):
            print("[ROUTER] KNOWLEDGE GAP -> Expansion")
            return self.skills.run(("knowledge_expansion_skill_v14", result["query"]))
        return result

    # ===================================================================
    # RUN METHOD WITH FINAL FAIL-SAFE
    # ===================================================================
    def run(self, original_message):
        try:
            # Parse intent
            intent_type, intent_value = self.intent.parse(original_message)

            # ================================================================
            # FINAL FAIL-SAFE: direct prefix detection
            # ================================================================
            if isinstance(original_message, str) and original_message.lower().strip().startswith("website "):
                cmd = original_message.strip()[8:].strip()
                return self.skills.run(("website_builder_skill_v14", cmd))

            # Route normally
            return self.route(intent_type, intent_value)

        except Exception as e:
            traceback.print_exc()
            return {"error": str(e)}

    # ===================================================================
    # CHAT HELPERS
    # ===================================================================
    def _chat_what_i_learned(self):
        if not hasattr(self, "mem") or self.mem is None:
            return "Memory system not available."

        items = []
        try:
            for entry in self.mem.memory:
                txt = entry.get("text", "")
                if "lärde sig repo" in txt.lower() or "Lärt:" in txt:
                    items.append(txt)
        except Exception:
            pass

        if not items:
            return "Jag har inte registrerat några lärda repos eller koncept ännu."

        reply = "Jag har lärt mig följande (ur minnet):\n"
        for r in items[:20]:
            reply += f"- {r}\n"
        return reply

    # ===================================================================
    # HANDLERS
    # ===================================================================
    def _handle_autodev(self, value):
        v = value.lower()
        if any(k in v for k in ["backend", "api", "server"]):
            return self.selfexp.run(f"project backend {value}")
        if any(k in v for k in ["frontend", "ui", "vite", "react"]):
            return self.selfexp.run(f"project frontend {value}")
        if "elekto" in v:
            return self.selfexp.run(f"project elekto {value}")
        return self.selfexp.run(f"project new {value}")

    def _handle_evolution(self, t, value):
        if t == "evolve_file":
            return self.evo_router.evolve_file(value)
        if t == "evolve_project":
            return self.evo_router.evolve_project()
        if t == "evolve_next":
            target = self.evo_router.engine.next_target()
            if not target:
                return {"status": "no target"}
            return self.evo_router.evolve_file(target["file"])

    def _handle_patch(self, t, value):
        if t == "patch_plan":
            return self.evo_router.make_plan(value)
        if t == "build_patch":
            return self.evo_router.build_patch(value)
        if t == "apply_patch":
            return self.evo_router.apply_patch(value)

    def _handle_git(self, t, value):
        if t == "git":
            return self.git.run(value)
        if t == "git_learn_all_local":
            return self.git.learn_all_local()

    def _handle_skills(self, t, value):
        if t == "skill":
            return self.skills.run(value)
        if t == "skills_list":
            return self.skills.list_skills()
        if t == "skill_help":
            return self.skills.help(value)

    def _handle_memory(self, t, value):
        if t == "memory_add":
            self.mem.remember(value)
            return {"status": "stored"}
        if t == "memory_recall":
            return self.mem.recall(value)

    def _handle_explain(self, t, value):
        if t == "explain_file":
            return self.skills.run(("explain_file_skill_v14", value))
        if t == "explain_repo":
            return self.skills.run(("explain_repo_skill_v14", value))
        if t == "explain_code":
            return self.skills.run(("code_understanding_skill_v14", value))

    def _handle_learning(self, t, value):
        if t == "auto_learn_folder":
            return self.autolearn.learn_folder(value)
        if t == "auto_learn_project":
            return self.autolearn.learn_project("project", value)
        if t == "auto_learn_repos":
            return self.autolearn.learn_repos()

    def _handle_llm(self, t):
        if t == "disable_llm":
            self.hq.use_llm = False
            return {"llm": "disabled"}
        if t == "enable_llm":
            self.hq.use_llm = True
            return {"llm": "enabled"}
        if t in ["llm_status", "llm status"]:
            return {"llm": "enabled" if self.hq.use_llm else "disabled"}


# =======================================================================
# SINGLETON INSTANCE
# =======================================================================
_router_cache = None


def get_action_router():
    global _router_cache
    if _router_cache is None:
        _router_cache = ActionRouter()
    return _router_cache


def route_command(intent_type, intent_value):
    return get_action_router().route(intent_type, intent_value)

