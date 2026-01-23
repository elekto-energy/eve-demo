# ======================================================================
# LLM Router V14.3 — RAG-Enriched Trinity + CAS Integration
# ======================================================================
# UPGRADE: 2026-01-23 (Session 14)
#   ✔ CAS Integration — Emits signals for all Trinity operations
#   ✔ TRINITY_ESCALATION — Signal when escalating between models
#   ✔ CHAIN_OK — Signal when Trinity succeeds
#   ✔ CHAIN_BREAK — Signal when all models fail
# 
# PREVIOUS: 2026-01-22 (V14.2)
#   ✔ EVE System Prompt — Korrekt kontext för Claude API
#   ✔ SESSION_CONTEXT.md — Dynamisk laddning av aktuell status
#   ✔ trinity_ask_with_rag() — Söker UI-index (186K chunks) före LLM
#   ✔ _search_knowledge() — Söker i kod-chunks
#   ✔ Bakåtkompatibelt — trinity_ask() fungerar som förut
# ======================================================================

import requests

# CAS Integration
try:
    from cas import (
        emit, emit_chain_ok, emit_chain_break, emit_trinity_escalation,
        CASEvent, Chain, Severity
    )
    CAS_AVAILABLE = True
    print("[LLM ROUTER] CAS Integration loaded")
except ImportError:
    CAS_AVAILABLE = False
    print("[LLM ROUTER] Warning: CAS module not found, signals disabled")

# EVE System Prompt för Claude API
try:
    from eve_system_prompt import get_system_prompt, get_minimal_prompt
    EVE_PROMPT_AVAILABLE = True
    print("[LLM ROUTER] EVE System Prompt loaded")
except ImportError:
    EVE_PROMPT_AVAILABLE = False
    print("[LLM ROUTER] Warning: eve_system_prompt.py not found")

class LLMRouter:

    def __init__(self):
        # Modellnamn exakt matchade med LM Studio UI
        self.MODEL_REASONING = "qwen2.5-coder-7b-instruct"
        self.MODEL_EXPLAIN_CODE = "qwen2.5-coder-32b-instruct"
        self.MODEL_CODEGEN = "qwen2.5-coder-7b-instruct"

        # Default fallback
        self.MODEL_DEFAULT = self.MODEL_REASONING

        # ===============================================================
        # PROVIDERS — Här säger vi åt EVE vilka endpoints som finns
        # ===============================================================
        self.providers = {
            "lmstudio": "http://127.0.0.1:1234/v1",
            "deepseek": "http://127.0.0.1:1234/v1"  # valfri
        }

        # Aktiv provider → ALLT går via LM Studio
        self.active = "lmstudio"

    # ------------------------------------------------------------------
    # Byt aktiv provider
    # ------------------------------------------------------------------
    def set_provider(self, name: str):
        name = name.lower().strip()
        if name in self.providers:
            self.active = name
            print(f"[LLM ROUTER] Provider set → {name}")
            return True
        print(f"[LLM ROUTER] Unknown provider: {name}")
        return False

    # ------------------------------------------------------------------
    # Hämta endpoint baserat på aktiv provider
    # ------------------------------------------------------------------
    def _endpoint(self):
        return self.providers[self.active]

    # ------------------------------------------------------------------
    # Return the correct model for an EVE intent
    # ------------------------------------------------------------------
    def select_model(self, intent_type, value):

        # SAFE MODE - disable LLM during Git / AutoLearn
        t_low = intent_type.lower()
        if t_low in ["git", "auto_learn"]:
            return "none"

        t = intent_type.lower()

        # 1. Explain code / file analysis
        if t in ("explain_code", "explain_file"):
            return self.MODEL_EXPLAIN_CODE

        # 2. Code generation / autodev / patches
        if t in ("autodev", "code", "patch", "build_patch", "apply_patch"):
            return self.MODEL_CODEGEN

        # 3. Evolution
        if "evolve" in t:
            return self.MODEL_CODEGEN

        # 4. Git repo analysis
        if "git" in t:
            return self.MODEL_CODEGEN

        # 5. Reasoning / QA / hybrid-query
        if t in ("hybrid_query", "chat", "academy", "math"):
            return self.MODEL_REASONING

        # Default fallback
        return self.MODEL_DEFAULT

    # ------------------------------------------------------------------
    # Execute call (OpenAI compatible endpoint)
    # ------------------------------------------------------------------
    def ask(self, model_name: str, prompt: str, timeout: int = 60):
        if model_name == "none":
            return {"offline": True}

        base = self._endpoint()
        url = f"{base}/chat/completions"

        try:
            r = requests.post(
                url,
                json={
                    "model": model_name,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2
                },
                timeout=timeout
            )

            if r.status_code != 200:
                return {"error": f"LLM returned {r.status_code}", "body": r.text}

            data = r.json()
            return data["choices"][0]["message"]["content"]

        except requests.exceptions.Timeout:
            return {"error": "timeout", "model": model_name}
        except Exception as e:
            return {"error": str(e)}

    # ------------------------------------------------------------------
    # TRINITY HIERARCHY — Smart Model Escalation with CAS
    # ------------------------------------------------------------------
    def trinity_ask(self, prompt: str, complexity: str = "auto") -> dict:
        """
        Trinity Hierarchy — Intelligent model escalation with CAS signals.
        
        CAS SIGNALS:
        - TRINITY_ESCALATION: When moving from one model tier to another
        - CHAIN_OK: When Trinity completes successfully
        - CHAIN_BREAK: When all models fail
        
        Flow:
        1. 7B (∼3s) - Enkla uppgifter, snabba svar
        2. 32B (∼30s) - Komplex kod, längre generering
        3. Claude API (∼5s) - Arkitektur, om 32B timeout/misslyckas
        
        Args:
            prompt: Användarens fråga/uppgift
            complexity: 'simple', 'medium', 'complex', eller 'auto'
            
        Returns:
            dict med result, model_used, escalation_path
        """
        escalation_path = []
        
        # Detektera komplexitet om auto
        if complexity == "auto":
            complexity = self._detect_complexity(prompt)
        
        print(f"[TRINITY] Detected complexity: {complexity}")
        
        # ============================================================
        # LEVEL 1: 7B Model (∼3s) - Enkla uppgifter
        # ============================================================
        if complexity in ["simple", "auto"]:
            print(f"[TRINITY] Trying 7B ({self.MODEL_REASONING})...")
            escalation_path.append("7B")
            
            result = self.ask(self.MODEL_REASONING, prompt, timeout=15)
            
            if not isinstance(result, dict) or "error" not in result:
                # SUCCESS — Emit CHAIN_OK
                if CAS_AVAILABLE:
                    emit_chain_ok(
                        chain=Chain.TRINITY,
                        emitter="llm_router_v14",
                        reason="7B model completed successfully",
                        details={
                            "model": self.MODEL_REASONING,
                            "level": "7B",
                            "complexity": complexity,
                            "prompt_length": len(prompt)
                        }
                    )
                
                return {
                    "status": "success",
                    "model_used": self.MODEL_REASONING,
                    "level": "7B",
                    "escalation_path": escalation_path,
                    "result": result
                }
            
            # ESCALATION — Emit TRINITY_ESCALATION
            if CAS_AVAILABLE:
                emit_trinity_escalation(
                    emitter="llm_router_v14",
                    from_model="7B",
                    to_model="32B",
                    reason="7B failed or timed out",
                    query_preview=prompt[:100]
                )
            
            print(f"[TRINITY] 7B failed/timeout, escalating to 32B...")
        
        # ============================================================
        # LEVEL 2: 32B Model (∼30s) - Komplex kod
        # ============================================================
        if complexity in ["medium", "complex", "auto", "simple"]:
            print(f"[TRINITY] Trying 32B ({self.MODEL_EXPLAIN_CODE})...")
            escalation_path.append("32B")
            
            result = self.ask(self.MODEL_EXPLAIN_CODE, prompt, timeout=90)
            
            if not isinstance(result, dict) or "error" not in result:
                # SUCCESS — Emit CHAIN_OK
                if CAS_AVAILABLE:
                    emit_chain_ok(
                        chain=Chain.TRINITY,
                        emitter="llm_router_v14",
                        reason="32B model completed successfully",
                        details={
                            "model": self.MODEL_EXPLAIN_CODE,
                            "level": "32B",
                            "complexity": complexity,
                            "escalation_path": escalation_path
                        }
                    )
                
                return {
                    "status": "success",
                    "model_used": self.MODEL_EXPLAIN_CODE,
                    "level": "32B",
                    "escalation_path": escalation_path,
                    "result": result
                }
            
            # ESCALATION — Emit TRINITY_ESCALATION
            if CAS_AVAILABLE:
                emit_trinity_escalation(
                    emitter="llm_router_v14",
                    from_model="32B",
                    to_model="Claude",
                    reason="32B failed or timed out",
                    query_preview=prompt[:100]
                )
            
            print(f"[TRINITY] 32B failed/timeout, escalating to Claude...")
        
        # ============================================================
        # LEVEL 3: Claude API (∼5s) - Arkitektur, fallback
        # ============================================================
        print("[TRINITY] Trying Claude API...")
        escalation_path.append("Claude")
        
        result = self._ask_claude(prompt)
        
        # Check if Claude succeeded
        if not isinstance(result, dict) or "error" not in str(result):
            # SUCCESS — Emit CHAIN_OK
            if CAS_AVAILABLE:
                emit_chain_ok(
                    chain=Chain.TRINITY,
                    emitter="llm_router_v14",
                    reason="Claude completed successfully",
                    details={
                        "model": "claude-sonnet-4-20250514",
                        "level": "Claude",
                        "escalation_path": escalation_path
                    }
                )
        else:
            # ALL FAILED — Emit CHAIN_BREAK
            if CAS_AVAILABLE:
                emit_chain_break(
                    chain=Chain.TRINITY,
                    emitter="llm_router_v14",
                    reason="All Trinity levels failed",
                    details={
                        "escalation_path": escalation_path,
                        "final_error": str(result)[:200]
                    },
                    notes="Complete Trinity failure - all 3 levels exhausted"
                )
        
        return {
            "status": "success" if "error" not in str(result) else "partial",
            "model_used": "claude-sonnet-4-20250514",
            "level": "Claude",
            "escalation_path": escalation_path,
            "result": result
        }
    
    def _detect_complexity(self, prompt: str) -> str:
        """
        Detektera uppgiftens komplexitet baserat på innehåll.
        
        Returns:
            'simple', 'medium', eller 'complex'
        """
        p = prompt.lower()
        
        # COMPLEX: Arkitektur, multipla filer, system design
        COMPLEX_TRIGGERS = [
            "bygg komplett", "skapa system", "arkitektur",
            "refaktorera", "designa", "multipla filer",
            "fullständig", "agent", "engine", "pipeline",
            "integration", "api design", "rest api",
            "komplett api", "med auth", "crud", "authentication",
            "microservice", "backend system", "full stack"
        ]
        
        for trigger in COMPLEX_TRIGGERS:
            if trigger in p:
                return "complex"
        
        # Kolla kombinationer som indikerar komplexitet
        # "bygg" + "api" eller "komplett" + något
        if ("bygg" in p or "skapa" in p) and ("api" in p or "system" in p):
            return "complex"
        
        if "komplett" in p and len(p.split()) > 5:
            return "complex"
        
        # MEDIUM: Funktioner, klasser, moduler
        MEDIUM_TRIGGERS = [
            "funktion", "klass", "modul", "script",
            "beräkna", "implementera", "skapa en",
            "skriv kod", "generera", "component",
            "widget", "parser", "handler"
        ]
        
        for trigger in MEDIUM_TRIGGERS:
            if trigger in p:
                return "medium"
        
        # Token-baserad heuristik
        word_count = len(prompt.split())
        if word_count > 50:
            return "medium"
        if word_count > 30:
            return "medium"  # Längre prompts är ofta mer komplexa
        
        return "simple"
    
    def _ask_claude(self, prompt: str, task_type: str = None) -> str:
        """
        Anropa Claude API som fallback.
        
        UPPGRADERAD: Använder EVE System Prompt för korrekt kontext.
        
        Konfigureras via miljövariabel ANTHROPIC_API_KEY.
        
        Args:
            prompt: Användarens fråga
            task_type: 'code', 'ui', 'compliance', 'trading', 'evolution'
        """
        import os
        
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        
        if not api_key:
            return {
                "error": "ANTHROPIC_API_KEY not configured",
                "hint": "Set environment variable ANTHROPIC_API_KEY"
            }
        
        # Bygg system prompt med EVE-kontext
        if EVE_PROMPT_AVAILABLE:
            system_prompt = get_system_prompt(task_type=task_type, include_session=True)
            print(f"[CLAUDE] Using EVE System Prompt ({len(system_prompt)} chars)")
        else:
            system_prompt = """Du är Claude, integrerad i EVE (Evidence & Verification Engine).
EVE är INTE 'EVE Online'. EVE = AI governance för reglerade industrier.
Projektets sökväg: D:/EVE11/core/V14/
Svara på svenska."""
        
        try:
            r = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json"
                },
                json={
                    "model": "claude-sonnet-4-20250514",
                    "max_tokens": 8192,
                    "system": system_prompt,  # <-- NY: System prompt!
                    "messages": [{"role": "user", "content": prompt}]
                },
                timeout=300
            )
            
            if r.status_code != 200:
                return {"error": f"Claude API returned {r.status_code}", "body": r.text}
            
            data = r.json()
            return data["content"][0]["text"]
            
        except Exception as e:
            return {"error": f"Claude API failed: {e}"}

    # ==================================================================
    # CLAUDE WITH TOOLS — MCP-liknande tool_use för filaccess
    # ==================================================================
    
    def _get_eve_tools(self) -> list:
        """
        Definiera tools som Claude kan använda för att interagera med EVE.
        """
        return [
            {
                "name": "read_file",
                "description": "Läs innehållet i en fil. Använd för att se källkod, konfiguration, eller andra textfiler.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Sökväg till filen, t.ex. D:/EVE11/core/V14/llm_router_v14.py"
                        },
                        "max_lines": {
                            "type": "integer",
                            "description": "Max antal rader att läsa (default: 500)",
                            "default": 500
                        }
                    },
                    "required": ["path"]
                }
            },
            {
                "name": "list_directory",
                "description": "Lista filer och mappar i en katalog.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Sökväg till katalogen, t.ex. D:/EVE11/core/V14"
                        }
                    },
                    "required": ["path"]
                }
            },
            {
                "name": "search_files",
                "description": "Sök efter filer som matchar ett mönster.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "directory": {
                            "type": "string",
                            "description": "Katalog att söka i"
                        },
                        "pattern": {
                            "type": "string",
                            "description": "Filmönster, t.ex. *.py eller *router*.py"
                        }
                    },
                    "required": ["directory", "pattern"]
                }
            },
            {
                "name": "search_code",
                "description": "Sök efter text/kod i filer.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "directory": {
                            "type": "string",
                            "description": "Katalog att söka i"
                        },
                        "query": {
                            "type": "string",
                            "description": "Text att söka efter"
                        },
                        "file_pattern": {
                            "type": "string",
                            "description": "Filtrera på filtyp, t.ex. *.py",
                            "default": "*.py"
                        }
                    },
                    "required": ["directory", "query"]
                }
            },
            {
                "name": "write_file",
                "description": "Skapa en ny fil eller skriv över en befintlig fil. VARNING: Skriver över utan bekräftelse!",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Sökväg till filen som ska skapas/skrivas över"
                        },
                        "content": {
                            "type": "string",
                            "description": "Innehållet som ska skrivas till filen"
                        }
                    },
                    "required": ["path", "content"]
                }
            },
            {
                "name": "edit_file",
                "description": "Redigera en fil genom att ersätta en specifik textsträng med en annan. Strängen som ska ersättas måste vara unik i filen.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Sökväg till filen som ska redigeras"
                        },
                        "old_text": {
                            "type": "string",
                            "description": "Exakt text som ska ersättas (måste vara unik i filen)"
                        },
                        "new_text": {
                            "type": "string",
                            "description": "Ny text som ersätter den gamla"
                        }
                    },
                    "required": ["path", "old_text", "new_text"]
                }
            },
            {
                "name": "create_directory",
                "description": "Skapa en ny katalog (inklusive föräldrakataloger om de saknas).",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Sökväg till katalogen som ska skapas"
                        }
                    },
                    "required": ["path"]
                }
            },
            {
                "name": "delete_file",
                "description": "Ta bort en fil. VARNING: Permanent radering!",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Sökväg till filen som ska tas bort"
                        }
                    },
                    "required": ["path"]
                }
            },
            {
                "name": "run_python",
                "description": "Kör en Python-fil eller ett kort Python-skript. Använd för att testa kod.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Sökväg till Python-filen som ska köras (valfri om 'code' anges)"
                        },
                        "code": {
                            "type": "string",
                            "description": "Python-kod att köra direkt (valfri om 'path' anges)"
                        },
                        "timeout": {
                            "type": "integer",
                            "description": "Max körtid i sekunder (default: 30)",
                            "default": 30
                        }
                    }
                }
            }
        ]
    
    def _execute_tool(self, tool_name: str, tool_input: dict) -> str:
        """
        Exekvera ett tool lokalt och returnera resultatet.
        """
        import os
        import glob
        
        try:
            if tool_name == "read_file":
                path = tool_input.get("path", "")
                max_lines = tool_input.get("max_lines", 500)
                
                if not os.path.exists(path):
                    return f"Error: Filen '{path}' finns inte."
                
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()[:max_lines]
                    content = "".join(lines)
                    
                if len(lines) >= max_lines:
                    content += f"\n... (trunkerad efter {max_lines} rader)"
                    
                return f"Innehåll i {path}:\n```\n{content}\n```"
            
            elif tool_name == "list_directory":
                path = tool_input.get("path", "")
                
                if not os.path.exists(path):
                    return f"Error: Katalogen '{path}' finns inte."
                
                items = os.listdir(path)
                dirs = [f"[DIR]  {d}" for d in items if os.path.isdir(os.path.join(path, d))]
                files = [f"[FILE] {f}" for f in items if os.path.isfile(os.path.join(path, f))]
                
                result = f"Innehåll i {path}:\n"
                result += "\n".join(sorted(dirs) + sorted(files))
                return result
            
            elif tool_name == "search_files":
                directory = tool_input.get("directory", "")
                pattern = tool_input.get("pattern", "*")
                
                search_path = os.path.join(directory, "**", pattern)
                matches = glob.glob(search_path, recursive=True)[:50]  # Max 50 resultat
                
                if not matches:
                    return f"Inga filer hittades som matchar '{pattern}' i {directory}"
                
                return f"Hittade {len(matches)} filer:\n" + "\n".join(matches)
            
            elif tool_name == "search_code":
                directory = tool_input.get("directory", "")
                query = tool_input.get("query", "")
                file_pattern = tool_input.get("file_pattern", "*.py")
                
                search_path = os.path.join(directory, "**", file_pattern)
                files = glob.glob(search_path, recursive=True)
                
                results = []
                for filepath in files[:100]:  # Max 100 filer
                    try:
                        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                            for i, line in enumerate(f, 1):
                                if query.lower() in line.lower():
                                    results.append(f"{filepath}:{i}: {line.strip()[:100]}")
                                    if len(results) >= 30:  # Max 30 träffar
                                        break
                    except:
                        continue
                    
                    if len(results) >= 30:
                        break
                
                if not results:
                    return f"Ingen kod hittades som matchar '{query}'"
                
                return f"Hittade {len(results)} träffar för '{query}':\n" + "\n".join(results)
            
            elif tool_name == "write_file":
                path = tool_input.get("path", "")
                content = tool_input.get("content", "")
                
                # Säkerhetskontroll - endast inom EVE11
                if not path.startswith("D:/EVE11") and not path.startswith("D:\\EVE11"):
                    return f"Error: Kan endast skriva filer inom D:/EVE11/ (säkerhet)"
                
                # Skapa föräldrakataloger om de saknas
                parent_dir = os.path.dirname(path)
                if parent_dir and not os.path.exists(parent_dir):
                    os.makedirs(parent_dir, exist_ok=True)
                
                # Backup om filen finns
                if os.path.exists(path):
                    backup_path = path + ".bak"
                    import shutil
                    shutil.copy2(path, backup_path)
                    backup_msg = f" (backup sparad: {backup_path})"
                else:
                    backup_msg = " (ny fil)"
                
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                
                return f"✅ Fil skriven: {path}{backup_msg}"
            
            elif tool_name == "edit_file":
                path = tool_input.get("path", "")
                old_text = tool_input.get("old_text", "")
                new_text = tool_input.get("new_text", "")
                
                if not os.path.exists(path):
                    return f"Error: Filen '{path}' finns inte."
                
                # Säkerhetskontroll
                if not path.startswith("D:/EVE11") and not path.startswith("D:\\EVE11"):
                    return f"Error: Kan endast redigera filer inom D:/EVE11/ (säkerhet)"
                
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # Kontrollera att old_text finns och är unik
                count = content.count(old_text)
                if count == 0:
                    return f"Error: Texten som ska ersättas hittades inte i filen."
                if count > 1:
                    return f"Error: Texten förekommer {count} gånger - måste vara unik. Var mer specifik."
                
                # Backup
                backup_path = path + ".bak"
                with open(backup_path, "w", encoding="utf-8") as f:
                    f.write(content)
                
                # Ersätt
                new_content = content.replace(old_text, new_text)
                
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new_content)
                
                return f"✅ Fil redigerad: {path} (backup: {backup_path})"
            
            elif tool_name == "create_directory":
                path = tool_input.get("path", "")
                
                # Säkerhetskontroll
                if not path.startswith("D:/EVE11") and not path.startswith("D:\\EVE11"):
                    return f"Error: Kan endast skapa kataloger inom D:/EVE11/ (säkerhet)"
                
                os.makedirs(path, exist_ok=True)
                return f"✅ Katalog skapad: {path}"
            
            elif tool_name == "delete_file":
                path = tool_input.get("path", "")
                
                if not os.path.exists(path):
                    return f"Error: Filen '{path}' finns inte."
                
                # Säkerhetskontroll
                if not path.startswith("D:/EVE11") and not path.startswith("D:\\EVE11"):
                    return f"Error: Kan endast ta bort filer inom D:/EVE11/ (säkerhet)"
                
                # Extra säkerhet - inte ta bort viktiga systemfiler
                protected = ["action_router_v14.py", "intent_parser_v14.py", "llm_router_v14.py", 
                            "eve_terminal_v14.py", "hybrid_query_v14.py"]
                if any(p in path for p in protected):
                    return f"Error: Kan inte ta bort skyddad systemfil: {path}"
                
                os.remove(path)
                return f"✅ Fil borttagen: {path}"
            
            elif tool_name == "run_python":
                import subprocess
                import tempfile
                
                path = tool_input.get("path", "")
                code = tool_input.get("code", "")
                timeout = tool_input.get("timeout", 30)
                
                if not path and not code:
                    return "Error: Ange antingen 'path' eller 'code'"
                
                try:
                    if code:
                        # Kör kod direkt via tempfil
                        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                            f.write(code)
                            temp_path = f.name
                        
                        result = subprocess.run(
                            ['python', temp_path],
                            capture_output=True,
                            text=True,
                            timeout=timeout,
                            cwd="D:/EVE11/core/V14"
                        )
                        os.unlink(temp_path)
                    else:
                        # Kör fil
                        if not os.path.exists(path):
                            return f"Error: Filen '{path}' finns inte."
                        
                        result = subprocess.run(
                            ['python', path],
                            capture_output=True,
                            text=True,
                            timeout=timeout,
                            cwd=os.path.dirname(path) or "D:/EVE11/core/V14"
                        )
                    
                    output = ""
                    if result.stdout:
                        output += f"STDOUT:\n{result.stdout}\n"
                    if result.stderr:
                        output += f"STDERR:\n{result.stderr}\n"
                    output += f"Return code: {result.returncode}"
                    
                    return output if output.strip() else "(Ingen output)"
                    
                except subprocess.TimeoutExpired:
                    return f"Error: Timeout efter {timeout} sekunder"
                except Exception as e:
                    return f"Error: {str(e)}"
            
            else:
                return f"Okänt tool: {tool_name}"
                
        except Exception as e:
            return f"Tool error ({tool_name}): {str(e)}"
    
    def ask_claude_with_tools(self, prompt: str, max_iterations: int = 10) -> str:
        """
        Anropa Claude API med tool_use för filaccess.
        
        Detta ger Claude möjlighet att:
        - Läsa filer
        - Lista kataloger
        - Söka i kod
        
        Args:
            prompt: Användarens fråga
            max_iterations: Max antal tool-anrop (säkerhet)
            
        Returns:
            Claudes slutliga svar
        """
        import os
        
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        
        if not api_key:
            return {
                "error": "ANTHROPIC_API_KEY not configured",
                "hint": "Set environment variable ANTHROPIC_API_KEY"
            }
        
        tools = self._get_eve_tools()
        messages = [{
            "role": "user", 
            "content": prompt
        }]
        
        # Använd EVE System Prompt för korrekt kontext
        if EVE_PROMPT_AVAILABLE:
            system_prompt = get_system_prompt(task_type="code", include_session=True)
            # Lägg till tool-specifika instruktioner
            system_prompt += """\n\n🛠️ TOOLS:
Du har tillgång till EVE:s filsystem via tools.
Använd tools för att läsa och utforska kod när det behövs.
- read_file: Läs filer
- list_directory: Lista mappar
- search_files: Sök filer
- search_code: Sök i kod
- write_file: Skriv filer (endast D:/EVE11/)
- edit_file: Redigera filer
- run_python: Kör Python"""
            print(f"[CLAUDE+TOOLS] Using EVE System Prompt ({len(system_prompt)} chars)")
        else:
            system_prompt = """Du är Claude, integrerad i EVE (Evidence & Verification Engine).
EVE är INTE 'EVE Online'. EVE = AI governance för reglerade industrier.

Du har tillgång till EVE:s filsystem via tools. EVE-projektet finns i D:/EVE11/.
Använd tools för att läsa och utforska kod när det behövs.
Svara på svenska."""
        
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            try:
                r = requests.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json"
                    },
                    json={
                        "model": "claude-sonnet-4-20250514",
                        "max_tokens": 8192,
                        "system": system_prompt,
                        "tools": tools,
                        "messages": messages
                    },
                    timeout=120
                )
                
                if r.status_code != 200:
                    return {"error": f"Claude API returned {r.status_code}", "body": r.text}
                
                data = r.json()
                stop_reason = data.get("stop_reason", "")
                content = data.get("content", [])
                
                # Samla text och tool_use från svaret
                text_parts = []
                tool_uses = []
                
                for block in content:
                    if block.get("type") == "text":
                        text_parts.append(block.get("text", ""))
                    elif block.get("type") == "tool_use":
                        tool_uses.append(block)
                
                # Om inga tool_use - vi är klara
                if stop_reason == "end_turn" or not tool_uses:
                    return "\n".join(text_parts) if text_parts else "(Inget svar)"
                
                # Lägg till assistentens svar i messages
                messages.append({
                    "role": "assistant",
                    "content": content
                })
                
                # Exekvera varje tool och samla resultat
                tool_results = []
                for tool_use in tool_uses:
                    tool_name = tool_use.get("name", "")
                    tool_id = tool_use.get("id", "")
                    tool_input = tool_use.get("input", {})
                    
                    print(f"[CLAUDE TOOL] {tool_name}: {tool_input}")
                    
                    result = self._execute_tool(tool_name, tool_input)
                    
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_id,
                        "content": result
                    })
                
                # Lägg till tool results
                messages.append({
                    "role": "user",
                    "content": tool_results
                })
                
            except Exception as e:
                return {"error": f"Claude API with tools failed: {e}"}
        
        return {"error": f"Max iterations ({max_iterations}) reached"}

    # ==================================================================
    # RAG-ENRICHED TRINITY — Söker kunskap FÖRE LLM-anrop
    # ==================================================================
    
    def _get_semantic_search(self):
        """
        Lazy-load SemanticSearchV14 för RAG-sökning.
        Cachar instansen för återanvändning.
        
        FIX: Hanterar singleton-problem genom att resetta om ui_index saknas.
        """
        if not hasattr(self, '_semantic') or self._semantic is None:
            try:
                import semantic_search_v14
                from semantic_search_v14 import SemanticSearchV14
                
                # Om singleton redan är initierad men ui_index saknas, resetta
                if SemanticSearchV14._initialized:
                    # Kontrollera om det finns en cachad instans med ui_index
                    if semantic_search_v14._UI_INDEX_CACHE is not None:
                        # Skapa ny instans som kommer använda cachen
                        SemanticSearchV14._initialized = False
                
                self._semantic = SemanticSearchV14()
                
                # Verifiera att ui_index finns
                if hasattr(self._semantic, 'ui_index') and self._semantic.ui_index:
                    print(f"[LLM ROUTER] SemanticSearch loaded for RAG ({len(self._semantic.ui_index.get('chunks', []))} chunks)")
                else:
                    print("[LLM ROUTER] Warning: SemanticSearch loaded but ui_index missing")
                    
            except Exception as e:
                print(f"[LLM ROUTER] Failed to load SemanticSearch: {e}")
                self._semantic = None
        return self._semantic
    
    def _search_ui_knowledge(self, query: str, top_k: int = 5) -> list:
        """
        Sök i UI-index (182K chunks) för relevanta React/UI-exempel.
        
        Args:
            query: Sökfråga
            top_k: Antal resultat
            
        Returns:
            Lista med relevanta chunks [{score, text, framework, ...}]
        """
        semantic = self._get_semantic_search()
        if not semantic:
            return []
        
        # Verifiera att ui_index finns
        if not hasattr(semantic, 'ui_index') or semantic.ui_index is None:
            print("[RAG] UI index not available")
            return []
        
        try:
            results = semantic.search_ui(query, top_k=top_k)
            print(f"[RAG] Found {len(results)} UI chunks for: {query[:40]}...")
            return results
        except Exception as e:
            print(f"[RAG] UI search failed: {e}")
            return []
    
    def _search_code_knowledge(self, query: str, top_k: int = 5) -> list:
        """
        Sök i kod-chunks (vector_db, 308+ chunks) för EVE-relaterad kod.
        
        Args:
            query: Sökfråga
            top_k: Antal resultat
            
        Returns:
            Lista med relevanta chunks
        """
        semantic = self._get_semantic_search()
        if not semantic:
            return []
        
        try:
            # Använd quick_index om tillgängligt
            if hasattr(semantic, 'quick_index') and semantic.quick_index:
                # Sök i quick_index
                results = []
                q_emb = semantic.encode(query)
                if q_emb is not None:
                    for item in semantic.quick_index[:100]:  # Begränsa för hastighet
                        score = semantic._cos(q_emb, item.get('embedding', []))
                        results.append({
                            'score': score,
                            'text': item.get('text', '')
                        })
                    results.sort(key=lambda x: x['score'], reverse=True)
                    return results[:top_k]
            return []
        except Exception as e:
            print(f"[RAG] Code search failed: {e}")
            return []
    
    def _build_rag_context(self, query: str, search_ui: bool = True, search_code: bool = True) -> str:
        """
        Bygg RAG-kontext från relevanta kunskapskällor.
        
        Args:
            query: Användarens fråga
            search_ui: Sök i UI-index
            search_code: Sök i kod-index
            
        Returns:
            Formaterad kontext-sträng
        """
        context_parts = []
        
        # Sök UI-kunskap
        if search_ui:
            ui_results = self._search_ui_knowledge(query, top_k=3)
            if ui_results:
                context_parts.append("=== RELEVANTA UI-EXEMPEL ===")
                for i, r in enumerate(ui_results[:3]):
                    text = r.get('text', '')[:800]  # Begränsa längd
                    framework = r.get('framework', 'unknown')
                    score = r.get('score', 0)
                    context_parts.append(f"\n--- Exempel {i+1} ({framework}, score: {score:.2f}) ---")
                    context_parts.append(text)
        
        # Sök kod-kunskap
        if search_code:
            code_results = self._search_code_knowledge(query, top_k=2)
            if code_results:
                context_parts.append("\n=== RELEVANTA KOD-EXEMPEL ===")
                for i, r in enumerate(code_results[:2]):
                    text = r.get('text', '')[:500]
                    context_parts.append(f"\n--- Kod {i+1} ---")
                    context_parts.append(text)
        
        if not context_parts:
            return ""
        
        return "\n".join(context_parts)
    
    def trinity_ask_with_rag(self, prompt: str, complexity: str = "auto",
                             search_ui: bool = True, search_code: bool = True) -> dict:
        """
        RAG-Enriched Trinity — Söker kunskap FÖRE LLM-anrop.
        
        Detta är den UPPGRADERADE versionen av trinity_ask() som:
        1. Söker relevanta exempel i UI-index (269K chunks)
        2. Söker relevanta exempel i kod-index (308+ chunks)
        3. Bygger kontext från funna exempel
        4. Skickar enriched prompt till LLM
        
        Args:
            prompt: Användarens fråga/uppgift
            complexity: 'simple', 'medium', 'complex', eller 'auto'
            search_ui: Sök i UI-index (default: True)
            search_code: Sök i kod-index (default: True)
            
        Returns:
            dict med result, model_used, escalation_path, rag_context_used
        """
        print(f"[TRINITY+RAG] Starting RAG-enriched generation...")
        
        # Steg 1: Bygg RAG-kontext
        rag_context = self._build_rag_context(prompt, search_ui, search_code)
        
        # Steg 2: Skapa enriched prompt
        if rag_context:
            enriched_prompt = f"""{rag_context}

=== DIN UPPGIFT ===
Baserat på exemplen ovan, {prompt}

Använd liknande patterns och best practices från exemplen.
Skriv professionell, produktionsklar kod.
"""
            print(f"[TRINITY+RAG] Added {len(rag_context)} chars of context")
        else:
            enriched_prompt = prompt
            print("[TRINITY+RAG] No RAG context found, using original prompt")
        
        # Steg 3: Anropa vanliga Trinity med enriched prompt
        result = self.trinity_ask(enriched_prompt, complexity)
        
        # Lägg till RAG-metadata
        result['rag_enabled'] = True
        result['rag_context_length'] = len(rag_context)
        result['rag_context_preview'] = rag_context[:200] + "..." if len(rag_context) > 200 else rag_context
        
        return result
    
    def smart_ask(self, prompt: str, use_rag: bool = True) -> dict:
        """
        Smart Ask — Automatisk RAG eller vanlig Trinity baserat på query.
        
        Använder RAG för:
        - UI/React/Dashboard-frågor
        - Kodgenerering
        - Widget-skapande
        
        Hoppar över RAG för:
        - Enkla frågor
        - Förklaringar
        - Icke-kod-relaterat
        
        Args:
            prompt: Användarens fråga
            use_rag: Tvinga RAG on/off (default: auto)
            
        Returns:
            dict med result
        """
        p = prompt.lower()
        
        # Detektera om RAG bör användas
        RAG_TRIGGERS = [
            "widget", "component", "dashboard", "react",
            "chakra", "tailwind", "mui", "shadcn",
            "skapa", "bygg", "generera", "skriv kod",
            "funktion", "klass", "api", "endpoint"
        ]
        
        should_use_rag = use_rag and any(trigger in p for trigger in RAG_TRIGGERS)
        
        if should_use_rag:
            print(f"[SMART ASK] Using RAG-enriched Trinity")
            return self.trinity_ask_with_rag(prompt)
        else:
            print(f"[SMART ASK] Using standard Trinity")
            return self.trinity_ask(prompt)

