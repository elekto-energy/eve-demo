# =======================================================================
# INTENT PARSER V15.2 — ULTRA HYBRID MASTER EDITION
# =======================================================================
# Kompatibel med:
#   - ActionRouter V15.2
#   - AutoLearn V1/V2 + AutoLearn V3
#   - HQ14 Ultra Max
#   - Alla befintliga subsystems
#
# Designprinciper:
#   ✔ Ingen duplicerad logik
#   ✔ Rätt prioritetsordning
#   ✔ Extremt stabil
#   ✔ Lätt att felsöka
#   ✔ Kör alla funktioner exakt som ActionRouter förväntar sig
# =======================================================================

import re

# ============================================================
# DETAIL PRESERVING NORMALIZER (NEW - 2025-01-09)
# ============================================================
try:
    from core.V14.utils.detail_preserving_normalizer import get_normalizer, PreservedDetails
    NORMALIZER_AVAILABLE = True
except ImportError:
    NORMALIZER_AVAILABLE = False
    print("[PARSER] WARNING: DetailPreservingNormalizer not available")

# ============================================================
# AIPE — SAFE READ-ONLY PRESENCE IMPORT
# ============================================================
try:
    from core.V14.aipe.aipe_engine import AIPEngine
except Exception:
    AIPEngine = None


class IntentParser:

    def __init__(self):
        print("[PARSER] Intent Parser Ready.")

        # --------------------------------------------------------
        # DETAIL PRESERVING NORMALIZER (NEW)
        # --------------------------------------------------------
        self.normalizer = get_normalizer() if NORMALIZER_AVAILABLE else None
        self.preserved_details = None  # Sparas vid varje parse()
        
        if self.normalizer:
            print("[PARSER] DetailPreservingNormalizer loaded.")

        # --------------------------------------------------------
        # AIPE — Presence Engine (READ-ONLY)
        # --------------------------------------------------------
        self.aipe = AIPEngine() if AIPEngine else None

    # ------------------------------------------------------------
    # CLEAN PREFIX
    # ------------------------------------------------------------
    def _clean(self, text):
        text = text.strip()
        text = re.sub(r"^(eve14>|eve>|v14>|>)+", "", text, flags=re.IGNORECASE)
        return text.strip()

    # ------------------------------------------------------------
    # MAIN PARSE
    # ------------------------------------------------------------
    def parse(self, raw):
        print("[PARSER TRACE] raw =", raw)

        # ============================================================
        # NORMALIZE RAW INPUT (SINGLE SOURCE OF TRUTH)
        # ============================================================
        raw_clean = raw.strip()
        low = raw_clean.lower()
        
        # ============================================================
        # DETAIL PRESERVING NORMALIZATION (NEW - 2025-01-09)
        # Extraherar och bevarar tekniska värden (48V, 200Ah, etc.)
        # ============================================================
        self.preserved_details = None
        if self.normalizer:
            try:
                norm_result = self.normalizer.normalize(raw_clean)
                self.preserved_details = norm_result.details
                if self.preserved_details.has_details():
                    print(f"[PARSER] Preserved details: {self.preserved_details.summary()}")
            except Exception as e:
                print(f"[PARSER] Normalizer error (non-fatal): {e}")

        # =========================================================
        # SYSTEM TOOL DETECTION (PRE-INTENT)
        # =========================================================
        from core.V14.tools.tool_registry import SYSTEM_TOOLS

        if raw_clean in SYSTEM_TOOLS:
            return "system_tool", raw_clean

        # ============================================================
        # HARD SYSTEM COMMAND (ABSOLUTE PRIORITY)
        # Stödjer både:
        #   learn_status
        #   intent debug learn_status
        # ============================================================
        if low == "learn_status" or low.endswith(" learn_status"):
            return ("learn_status", None)

        # ============================================================
        # CLAUDE DIRECT — Bypass Trinity, gå direkt till Claude API
        # Stödjer:
        #   claude: fråga här
        #   claude fråga här
        # ============================================================
        if low.startswith("claude:"):
            return ("claude_direct", raw_clean[7:].strip())
        if low.startswith("claude "):
            return ("claude_direct", raw_clean[7:].strip())

        # ============================================================
        # INTENT DEBUG — STRIP CONSISTENTLY
        # ============================================================
        if low.startswith("intent debug "):
            raw_clean = raw_clean[len("intent debug "):].strip()
            low = low[len("intent debug "):].strip()

        # Cleaned text used everywhere below
        text = self._clean(raw_clean)
        t = text.lower()

        # =========================================================
        # EXPLICIT CLI MODE — "!" (STRIP ONLY, NO ROUTING)
        # =========================================================
        if raw_clean.startswith("!"):
            raw_clean = raw_clean[1:].strip()


        # ============================================================
        # AIPE — READ-ONLY INTENT REFLECTION (SIDE CHANNEL)
        # ============================================================
        if self.aipe:
            try:
                self.aipe.reflect_intent(
                    intent_type="parsing",
                    message=f"Analyserar input: {text}"
                )
            except Exception as e:
                print(f"[AIPE] (non-fatal) {e}")

        # ============================================================
        # TECHNICAL COMMANDS — ALWAYS FIRST (BYPASS AIPE / CHAT)
        # ============================================================
        technical_prefixes = [
            "patch_file",
            "read_file",
            "explain_file",
            "refactor_file",
            "search_code",
            "search_repo",
            "code_search",
        ]

        for prefix in technical_prefixes:
            if t.startswith(prefix + " "):
                value = raw_clean[len(prefix) + 1:].strip()
                return (prefix, value)

        # ============================================================
        # UI OVERRIDE — ALLA "ui ..." MÅSTE ROUTAS TILL UI
        # ============================================================
        if t.startswith("ui "):
            return ("ui", text)

        # ============================================================
        # DIRECT SYSTEM COMMANDS (BYPASS CHAT)
        # ============================================================
        if t in [
            "learn_status", "learn status", "!learn_status",
            "commands", "!commands",
            "skills"
        ]:
            return (t.split()[0], None)

        # =========================================================
        # ENGINE CLI STATUS (A-PLUS — ABSOLUTE PRIORITY)
        # =========================================================
        engine_names = {
            "battery",
            "acdc",
            "microgrid",
            "sensor",
            "elekto",
        }

        parts = t.split()
        if len(parts) == 2 and parts[1] == "status" and parts[0] in engine_names:
            return (parts[0], "status")


        # ============================================================
        # PRODUCTION / BUILD / MANUFACTURE INTENTS (V2 SYSTEM)
        # ============================================================
        prod = t.lstrip()

        if prod.startswith("production "):
            return ("production", prod.split(" ", 1)[1])

        if prod.startswith("production:"):
            return ("production", prod.split(":", 1)[1].strip())

        if prod.startswith("build "):
            return ("production", prod.split(" ", 1)[1])

        if prod.startswith("make "):
            return ("production", prod.split(" ", 1)[1])

        if prod.startswith("manufacture "):
            return ("production", prod.split(" ", 1)[1])

        # =========================================================
        # ENGINE CLI STATUS (A-PLUS — MUST BE EXPLICIT)
        # =========================================================
        engine_names = [
            "battery",
            "acdc",
            "microgrid",
            "sensor",
            "elekto"
        ]

        if (
            len(t.split()) == 2
            and t.split()[1] == "status"
            and t.split()[0] in engine_names
        ):
            engine = t.split()[0]
            return (engine, "status")


        # ============================================================
        # AIPE PRIORITY INTENTS — conversational queries
        # ============================================================
        if not text:
            return ("chat", "")

        if t in ["hej", "hi", "hello", "hallå", "hejsan"]:
            return ("aipe", text)

        if (
            any(w in t for w in ["status", "läge", "hur mår du", "system", "kontext"])
            and " " not in text
        ):
            return ("aipe", text)
        
        if any(w in t for w in ["varför", "explain", "förklara", "hur fungerar", "mening"]):
            return ("aipe", text)

        if t.endswith("?"):
            return ("aipe", text)

        question_starts = ["vad", "hur", "varför", "vem", "vilken", "vilket", "när", "var"]
        for q in question_starts:
            if t.startswith(q + " "):
                return ("aipe", text)

        # ============================================================
        # CHAT-LIKE FALLBACK
        # ============================================================
        chat_like = [
            "help", "hjälp",
            "info", "fråga",
            "system status", "hälsa",
            "progress"
        ]

        if any(w in t for w in chat_like):
            return ("chat", text)
        
        # =========================================================
        # AUTOLEARN V3 SYSTEM COMMANDS (fixar felaktig chat-routing)
        # =========================================================
        if t.startswith("autolearn_"):
            parts = text.split(maxsplit=1)
            intent = parts[0]
            value = parts[1] if len(parts) > 1 else ""
            return (intent, value)

        # =========================================================
        # AUTOLEARN V5 — folder learn (NY PATCH)
        # =========================================================
        if t.startswith("auto_learn_folder"):
            parts = text.split(maxsplit=1)
            value = parts[1] if len(parts) > 1 else ""
            return ("auto_learn_folder", value)

        # ======================================================================
        # XVault — Intent Parser (STATIC TRIGGER)
        # ======================================================================
        if t.startswith("xvault"):
            # Ex: "xvault snapshot create 30"
            remainder = text[len("xvault"):].strip()
            return ("xvault", remainder)

        # =========================================================
        # SEMANTIC ARCHITECTURE INTENT (SMART)
        # =========================================================
        # Detta fångar ALLA frågor som handlar om EVE:s struktur,
        # oavsett ordval. Den använder semantic_search.
        # =========================================================
        try:
            from semantic_search_v14 import SemanticSearchV14
            sem = SemanticSearchV14()

            res = sem.search(text, top_k=1)
            if res and "architecture" in res[0]["file"].lower():
                return ("architecture", text)
        except:
            pass
        # =========================================================
        # ARCHITECTURE / SYSTEM OVERVIEW  (SMART INTENT)
        # =========================================================
        # Detta hanterar frågor om hur EVE är uppbyggd,
        # oavsett formulering.
        # =========================================================
        if (
            "arkitektur" in t
            or "hur fungerar du" in t
            or "hur funkar du" in t
            or "hur är du uppbyggd" in t
            or "vad består du av" in t
            or "struktur" in t
            or "uppbyggnad" in t
            or "förklara ditt system" in t
            or "systemöversikt" in t
            or "system overview" in t
            or "din pipeline" in t
        ):
            return ("architecture", text)

        # =========================================================
        # FILE EXPLANATION (SWEDISH) — "förklara <fil.py>"
        # =========================================================
        # Detta gör att EVE tolkar:
        #   förklara hybrid_query_v14.py
        #   förklara action_router_v14.py
        #   förklara skills_engine_v14.py
        #
        # som "explain_file".
        # =========================================================
        if t.startswith("förklara "):
            filename = text.split(" ", 1)[1].strip()
            return ("explain_file", filename)

        # =========================================================
        # HYBRID QUERY (HQ) — SEMANTIC KNOWLEDGE SEARCH
        # =========================================================
        # Fullt stöd för:
        #   hq: metal
        #   hq metal
        #   HQ metal
        #   hybrid_query metal
        #
        # Detta är den direkta vägen till SemanticSearch + vector_db.
        # =========================================================

        # Format: "hq: <query>"
        if t.startswith("hq:"):
            return ("hybrid_query", text[3:].strip())

        # Format: "hq <query>"
        if t.startswith("hq "):
            return ("hybrid_query", text.split(" ", 1)[1].strip())

        # Format: "HQ <query>"
        if t.startswith("hq "):
            return ("hybrid_query", text.split(" ", 1)[1].strip())

        # Format: "hybrid_query <query>"
        if t.startswith("hybrid_query "):
            return ("hybrid_query", text.split(" ", 1)[1].strip())

        # Format: "sök <query>" → använd HQ i stället för agent-search
        if t.startswith("sök "):
            return ("hybrid_query", text.split(" ", 1)[1].strip())

        # Format: "sok <query>" (utan ö)
        if t.startswith("sok "):
            return ("hybrid_query", text.split(" ", 1)[1].strip())

        # =========================================================
        # SKILL (KÖR VALFRITT SKILL) — "skill <skill_namn> <args>"
        # =========================================================
        # Detta gör att EVE tolkar:
        #   skill pipeline_explainer_skill_v14
        #   skill system_summary_skill_v14
        #   skill module_inspector_skill_v14 hybrid_query_v14.py
        #
        # som "skill_run".
        # =========================================================
        if t.startswith("skill "):
            return ("skill_run", text.split(" ", 1)[1])


        # =========================================================
        # WEBSITE UI SPECIAL FIX  (CRITICAL)
        # =========================================================
        if t.startswith("website ui "):
            return ("ui", text.replace("website ui", "", 1).strip())

        # =========================================================
        # WEBSITE COMMANDS (normal)
        # =========================================================
        if t.startswith("website "):
            return ("website", text[8:].strip())


        # =========================================================
        # SYSTEM FORCE (!cmd)
        # =========================================================
        if text.startswith("!"):
            text2 = text[1:].strip()
            if not text2:
                return ("chat", "")
            parts = text2.split(" ", 1)
            return (parts[0].lower(), parts[1] if len(parts) > 1 else "")

        # =========================================================
        # SKILL (NY STANDARD FÖR EVE14)
        # =========================================================
        if t.startswith("skill "):
            return ("skill_run", text.split(" ", 1)[1])

        # =========================================================
        # SKILL_RUN
        # =========================================================
        if t.startswith("skill_run "):
            return ("skill_run", text.split(" ", 1)[1])

        # =========================================================
        # SKILL_RUN
        # =========================================================
        if t.startswith("skill_run "):
            return ("skill_run", text.split(" ", 1)[1])

        # =========================================================
        # WORKERS
        # =========================================================
        if t == "workers":
            return ("workers", "")
        if t.startswith("workers ultra "):
            return ("workers", "ultra " + text[14:].strip())
        if t.startswith("workers "):
            return ("workers", text[8:].strip())

        # =========================================================
        # GIT COMMANDS
        # =========================================================
        if t.startswith("git clone "):
            return ("git", "clone " + text[10:].strip())
        if t.startswith("git "):
            return ("git", text[4:].strip())
        if t.startswith("gl "):
            return ("git", "learn " + text[3:].strip())
        if t == "gll":
            return ("git", "list")
        if t == "gall":
            return ("git_learn_all_local", None)

        # =========================================================
        # EVE15 — PROJECT CREATION COMMANDS
        # =========================================================
        if t.startswith("create project ") or t.startswith("skapa projekt "):
            return ("project_builder", text.split(" ", 2)[2])

        if t.startswith("build system ") or t.startswith("bygg system "):
            return ("project_builder", text.split(" ", 2)[2])

        if t.startswith("build website ") or t.startswith("bygg hemsida "):
            return ("project_builder", text.split(" ", 2)[2])

        if "dashboard" in t and "elekto" in t:
            return ("project_builder", text)

        if "dashboard" in t and ("cabledna" in t or "signal" in t):
            return ("project_builder", text)

        if "hemsida" in t and ("liknande" in t or "som" in t):
            return ("project_builder", text)

        # EVE15 — COMMAND LIST SYSTEM
        # =========================================================
        if t.startswith("!commands"):
            parts = t.split(" ", 1)
            category = parts[1] if len(parts) > 1 else "all"
            return ("command_list", category)

        # =========================================================
        # EXPLAIN MODES
        # =========================================================
        if t.startswith("explain file "):
            return ("explain_file", text[12:].strip())
        if t.startswith("explain repo "):
            return ("explain_repo", text[12:].strip())
        if t.startswith("explain code "):
            return ("explain_code", text[13:].strip())

        # =========================================================
        # RAW CODE DETECTION
        # =========================================================
        raw_markers = ["def ", "class ", "import ", "return ", "self.", "="]

        if " " not in text and any(m in t for m in raw_markers):
            return ("explain_code", text)

        if text.lstrip().startswith(("self.", "return ", "yield ", "raise ", "pass")):
            return ("explain_code", text)

        if "\n" in raw and any(m in raw for m in raw_markers):
            return ("explain_code", raw)

        # =========================================================
        # EVOLUTION
        # =========================================================
        if t.startswith("evolve_file "):
            return ("evolve_file", text.split(" ", 1)[1])
        if t.startswith("evolve file "):
            return ("evolve_file", text[12:].strip())
        if t in ["evolve project", "project evolve", "evolve all"]:
            return ("evolve_project", None)
        if t in ["evolve next", "next evolve"]:
            return ("evolve_next", None)
        if t.startswith("patch_plan "):
            return ("patch_plan", text.split(" ", 1)[1])
        if t.startswith("build_patch "):
            return ("build_patch", text.split(" ", 1)[1])
        if t.startswith("apply_patch "):
            return ("apply_patch", text.split(" ", 1)[1])

        # =========================================================
        # SELF-EVOLUTION ROUTER V16
        # =========================================================
        if t in ["evolve project", "project evolve"]:
            return ("evolve_project_v16", None)

        if t in ["evolve apply", "apply evolve"]:
            return ("evolve_apply_v16", None)

        # =========================================================
        # OVERRIDE: "skills" ska visa vad EVE LÄRT SIG (AutoLearn)
        # =========================================================
        if t in ["skills", "sl"]:
            return ("learned_repos", "")
        # =========================================================
        # LEARNED KNOWLEDGE (AutoLearn Repos)
        # =========================================================
        if t in ["learned", "learnd", "learn", "knowledge", "kunskap"]:
            return ("learned_repos", "")

        # =========================================================
        # AGENT COMMANDS (Search, Visualizer, Evaluator, Report, Roles)
        # =========================================================
        if t in ["agents", "agent_list"]:
            return ("skill_run", "agent_diagnostic_skill_v14")

        if t.startswith("agent sök") or t.startswith("agent search"):
            phrase = text.split(" ", 2)[2] if " " in text else ""
            return ("skill_run", f"agent_search_skill_v14 {phrase}")

        if t in ["agent visualizer", "agent diagram", "agent graf"]:
            return ("skill_run", "agent_visualizer_skill_v14 B")

        if t in ["agent visualizer a"]:
            return ("skill_run", "agent_visualizer_skill_v14 A")

        if t in ["agent evaluera", "agent evaluator", "testa agenter"]:
            return ("skill_run", "agent_evaluator_skill_v14")

        if t in ["agent report", "agent rapport"]:
            return ("skill_run", "agent_report_skill_v14")

        if t in ["agent roller", "agent roles", "agent improve"]:
            return ("skill_run", "agent_role_enhancer_skill_v14")

        # =========================================================
        # AGENT SEARCH ("agent sök metal" eller "sök metal")
        # =========================================================
        if t.startswith("agent sök ") or t.startswith("agent search "):
            phrase = text.split(" ", 2)[2].strip()
            return ("skill_run", f"agent_search_skill_v14 {phrase}")

        if t.startswith("sök "):
            phrase = text[4:].strip()
            return ("skill_run", f"agent_search_skill_v14 {phrase}")

        # =========================================================
        # SELF EXPANSION
        # =========================================================
        if t.startswith("self expand "):
            return ("self_expand", text[12:].strip())
        if t.startswith("self-expansion "):
            return ("self_expand", text.split(" ", 1)[1])
        if t.startswith("self_expand "):
            return ("self_expand", text[12:].strip())

        # =========================================================
        # AUTOLEARN V1/V2
        # =========================================================
        if t.startswith("autolearn folder "):
            return ("auto_learn_folder", text[17:].strip())
        if t.startswith("autolearn project "):
            return ("auto_learn_project", text[18:].strip())
        if t == "autolearn repos":
            return ("auto_learn_repos", None)

        # =========================================================
        # AUTOLEARN V3
        # =========================================================
        if t.startswith("autolearn repo "):
            return ("autolearn_repo", text[15:].strip())

        if t == "autolearn next":
            return ("autolearn_next", None)

        if t.startswith("autolearn full "):
            return ("autolearn_full", text[15:].strip())

        if t == "autolearn status":
            return ("autolearn_status", None)

        # =========================================================
        # AUTOLEARN TEST (ULTRA MAX VERIFIERARE)
        # =========================================================
        if t.startswith("autolearn test ") or t.startswith("auto_learn_test "):
            return ("autolearn_test", text.split(" ", 2)[2].strip())

        if t == "autolearn test":
            return ("autolearn_test", None)

        # =========================================================
        # AUTO_LEARN_FOLDER COMMAND
        # =========================================================
        if t.startswith("auto_learn_folder "):
            folder = text[18:].strip()
            return ("auto_learn_folder", folder)

        # =========================================================
        # AUTODEV
        # =========================================================
        if t.startswith("autodev ") or t.startswith("auto_dev "):
            return ("autodev", text)
        if t.startswith("autodev"):
            return ("autodev", text)
        if (
            any(w in t for w in ["frontend", "backend", "react", "vite", "api"])
            or ("elekto" in t and "dashboard" in t)
        ):
            return ("autodev", text)

        # ====================================================================
        # PATCH — DO NOT TRIGGER AUTODEV FOR FASTAPI QUESTIONS
        # ====================================================================
        # Om användaren skriver om "fastapi" så är det en teknisk fråga,
        # inte en begäran att generera ett projekt → route till chat.
        if "fastapi" in t and ".py" not in t:
            return ("chat", text)


        # =========================================================
        # EVE16 — AGI MODE (Multi-Agent Reasoning)
        # =========================================================
        if t.startswith("agi "):
            return ("agi", text[4:].strip())

        # =========================================================
        # EVE16 — AGI SELF-IMPROVEMENT
        # =========================================================
        if t in ["agi improve", "agi evolve", "agi förbättra", "agi förbättra dig själv"]:
            return ("agi_self_evolve", None)

        # =========================================================
        # MEMORY
        # =========================================================
        if t.startswith("memory_add "):
            return ("memory_add", text.split(" ", 1)[1])
        if t.startswith("memory_recall "):
            return ("memory_recall", text.split(" ", 1)[1])

        # =========================================================
        # SAFE PATCH
        # =========================================================
        if t.startswith("safe_patch "):
            parts = text.split(" ", 2)
            if len(parts) < 3:
                return ("safe_patch", text[11:].strip())
            return ("safe_patch", parts[1] + " " + parts[2])

        # =========================================================
        # FUNCTION TARGET
        # =========================================================
        if t == "function_target":
            return ("function_target", "")
        if t.startswith("function_target "):
            return ("function_target", text[15:].strip())
        if t.startswith("ft "):
            return ("function_target", text[3:].strip())

        # =========================================================
        # TEACH KG
        # =========================================================
        if t.startswith("teach "):
            return ("teach_kg", text.split(" ", 1)[1])
        if t.startswith("teach_kg "):
            return ("teach_kg", text.split(" ", 1)[1])
        if t.startswith("hq teach "):
            return ("teach_kg", text.split(" ", 1)[1])

        # =========================================================
        # ACADEMY
        # =========================================================
        if t.startswith("lär mig") or "undervisa" in t:
            return ("academy", text)

        # =========================================================
        # MATH
        # =========================================================
        if any(c.isdigit() for c in t) and any(op in t for op in ["+", "-", "*", "/", "^"]):
            return ("math", text)

        # =========================================================
        # SYSTEM OPS (STRICT – no domain-prefixed commands)
        # =========================================================
        if t in ["status", "health", "restart", "shutdown"] and " " not in text:
            return (t, None)
        if t == "disable-llm":
            return ("disable_llm", None)
        if t == "enable-llm":
            return ("enable_llm", None)
        if t in ["llm status", "llm_status"]:
            return ("llm_status", None)
        if t.startswith("build_confirm "):
            return ("build_confirm", t.split(" ", 1)[1])

        # =========================================================
        # LEARNED / DOWNLOADED REPOS — NEW COMMANDS
        # =========================================================
        if t == "learned_repos":
            return ("learned_repos", None)

        if t == "downloaded_repos":
            return ("downloaded_repos", None)
        # =========================================================
        # AUTOLEARN V14 MIGRATION COMMANDS
        # =========================================================
        if t.startswith("migrate_autolearn_v14 "):
            return ("migrate_autolearn_v14", t.split(" ", 1)[1])

        if t == "migrate_all_autolearn":
            return ("migrate_all_autolearn", None)

        # =========================================================
        # STATUS & PROGRESS COMMANDS (NEW)
        # =========================================================

        if t == "migration_status":
            return ("migration_status", None)

        if t == "progress":
            return ("progress", None)

        if t.startswith("!commands"):
            parts = t.split(" ", 1)
            category = parts[1] if len(parts) > 1 else None
            return ("commands", category)
        # =========================================================
        # DEFAULT → CHAT
        # =========================================================
        return ("chat", text)

