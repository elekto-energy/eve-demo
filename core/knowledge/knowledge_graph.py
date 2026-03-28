# ========================================================================
# KnowledgeGraphV14 — ULTRA MAX AGI KNOWLEDGE GRAPH
# ========================================================================
# STATUS: ACTIVE (LOCKED 2026-01-25)
#
# CLASSIFICATION: DETERMINISTIC
#   - Stores concepts and relations
#   - Fuzzy query matching
#   - POL-017 COMPLIANT
# ========================================================================

import os
import sys
import re
import traceback
import json

# CAS Integration
try:
    sys.path.insert(0, os.path.dirname(__file__))
    from cas import emit, CASEvent, Chain, Severity
    CAS_AVAILABLE = True
except ImportError:
    CAS_AVAILABLE = False


class KnowledgeGraphV14:

    def __init__(self, bootstrap=None):
        print("[KG14] ULTRA MAX KnowledgeGraph ONLINE.")
        
        # CAS: Signal component ready
        if CAS_AVAILABLE:
            emit(
                event=CASEvent.COMPONENT_READY,
                chain=Chain.SYSTEM,
                emitter="knowledge_graph_v14",
                severity=Severity.INFO,
                details={"component": "KnowledgeGraphV14", "mode": "deterministic"}
            )
            print("[KG14] CAS connected ✅")
        
        self.graph = {}
        self.bootstrap = bootstrap or {}

        # Var ska KG sparas?
        self.storage_path = "D:\\EVE11\\core\\V14\\knowledge_graph_storage.json"

        # Seed all modules
        self._seed_base()
        self._seed_eve_core()
        self._seed_ai()
        self._seed_llm()
        self._seed_code()
        self._seed_python()
        self._seed_ast()
        self._seed_repos()
        self._seed_system()
        self._seed_energy()
        self._seed_micro()
        self._seed_video()  # Video AI / Neural Lip Sync

        print("[KG14] Total nodes:", len(self.graph))

    # -------------------------------------------------------------------
    # Missing method added here
    # -------------------------------------------------------------------
    def _seed_code(self):
        return self._seed_base()

    # -------------------------------------------------------------------
    # Add node
    # -------------------------------------------------------------------
    def add(self, concept, relations=None):
        relations = relations or []
        if concept not in self.graph:
            self.graph[concept] = []

        for r in relations:
            if isinstance(r, dict) and "target" in r:
                edge = r
            else:
                edge = {"target": str(r), "relation": "related"}

            self.graph[concept].append(edge)

            t = edge["target"]
            if t not in self.graph:
                self.graph[t] = []
            self.graph[t].append({"target": concept, "relation": "related"})

    # -------------------------------------------------------------------
    # Base bootstrap
    # -------------------------------------------------------------------
    def _seed_base(self):
        base = self.bootstrap.get("concepts", [])
        for c in base:
            self.add(c, [])
        print("[KG14] Loaded bootstrap root:", len(base))

    # -------------------------------------------------------------------
    # EVE14 modules
    # -------------------------------------------------------------------
    def _seed_eve_core(self):
        mods = [
            "eve14", "eve14-core", "eve14-system", "hybrid-reasoning",
            "intent-parser", "skills-engine", "semantic-search",
            "embedding-engine", "memory-controller", "meta-cognition",
            "autolearn", "selfcoder", "evolution-engine",
            "kg14", "bootstrap-engine", "rag-engine", "repo-analyzer"
        ]
        for m in mods:
            self.add(m, ["ai-system", "analysis", "reasoning"])

    # -------------------------------------------------------------------
    # General AI knowledge
    # -------------------------------------------------------------------
    def _seed_ai(self):
        ai = {
            "ai": ["machine-learning", "deep-learning", "nlp", "llm"],
            "machine-learning": ["training", "datasets", "optimization"],
            "deep-learning": ["transformer", "attention", "embeddings"],
            "transformer": ["multi-head-attention", "positional-encoding"],
            "attention": ["query", "key", "value"],
            "embedding": ["semantic-similarity", "vectors"],
            "rag": ["retrieval", "context-fusion"]
        }
        for k, rel in ai.items():
            self.add(k, rel)

    # -------------------------------------------------------------------
    # LLM nodes
    # -------------------------------------------------------------------
    def _seed_llm(self):
        llm_nodes = {
            "llm": ["token", "context-window", "logits", "generation"],
            "gpt": ["gpt2", "gpt3", "gpt4"],
            "deepseek": ["r1", "reasoning", "step-by-step"],
            "qwen": ["qwen2.5", "qwen3", "coder"],
            "shap-e": ["3d-generation"]
        }
        for k, rel in llm_nodes.items():
            self.add(k, rel)

    # -------------------------------------------------------------------
    # Python knowledge
    # -------------------------------------------------------------------
    def _seed_python(self):
        python = {
            "python": ["ast", "syntax", "interpreter", "exec"],
            "function": ["parameters", "return", "signature"],
            "class": ["method", "inheritance", "dataclass"],
            "import": ["module"],
            "debug": ["traceback", "print", "exception"],
            "performance": ["latency", "benchmark", "profiling"]
        }
        for k, rel in python.items():
            self.add(k, rel)

    # -------------------------------------------------------------------
    # AST
    # -------------------------------------------------------------------
    def _seed_ast(self):
        ast_nodes = {
            "ast": ["node", "parse", "syntax-tree", "walk"],
            "syntax-tree": ["expression", "block", "statement"],
            "node": ["functiondef", "classdef", "import"]
        }
        for k, rel in ast_nodes.items():
            self.add(k, rel)

    # -------------------------------------------------------------------
    # Repo knowledge
    # -------------------------------------------------------------------
    def _seed_repos(self):
        repo_nodes = {
            "nanogpt": ["gpt2", "training-loop", "optimizer"],
            "MetaGPT": ["multi-agent", "task-planning", "workflow"],
            "DeepSeek-R1": ["reasoning-model", "rlhf", "analysis"],
            "MemGPT": ["memory-augmentation", "retrieval", "context"],
            "llama-agents": ["autonomous-agents", "tools", "workflows"],
            "AutoGPT": ["autonomous-loop", "plugins"]
        }
        for r, rel in repo_nodes.items():
            self.add(r, rel)

    # -------------------------------------------------------------------
    # System nodes
    # -------------------------------------------------------------------
    def _seed_system(self):
        sys_nodes = {
            "system": ["cpu", "gpu", "latency", "threading"],
            "sandbox": ["safe-mode", "execution", "patch"],
            "file-structure": ["module-tree", "dependencies"],
            "reasoning-engine": ["llm", "rag", "semantic-search"]
        }
        for k, rel in sys_nodes.items():
            self.add(k, rel)

    # -------------------------------------------------------------------
    # Elekto nodes
    # -------------------------------------------------------------------
    def _seed_energy(self):
        ele = {
            "elekto": ["microgrid", "token", "kwh"],
            "battery": ["soc", "capacity", "cycles"],
            "inverter": ["ac", "dc", "conversion"],
            "wind-turbine": ["blade", "rotor", "generator"],
            "solar": ["panel", "mppt", "generation"]
        }
        for k, rel in ele.items():
            self.add(k, rel)

    # -------------------------------------------------------------------
    # Micro nodes
    # -------------------------------------------------------------------
    def _seed_micro(self):
        micros = [
            "flow", "context", "audit", "risk", "query-expansion",
            "similarity", "chunk", "vector", "fallback",
            "offline", "online", "metadata", "analysis",
            "evolution", "semantic", "memory", "knowledge"
        ]
        for m in micros:
            self.add(m, ["concept", "reasoning"])

    # -------------------------------------------------------------------
    # Video AI / Neural Lip Sync nodes
    # -------------------------------------------------------------------
    def _seed_video(self):
        video_nodes = {
            # Core video AI
            "video-ai": ["neural-rendering", "face-animation", "lip-sync", "talking-head"],
            "neural-rendering": ["gan", "diffusion", "deep-learning"],
            
            # SadTalker pipeline
            "sadtalker": ["lip-sync", "3dmm", "face-animation", "audio2exp"],
            "lip-sync": ["viseme", "phoneme", "audio-driven", "neural-rendering"],
            "talking-head": ["portrait", "face-animation", "video-generation"],
            "3dmm": ["face-mesh", "expression", "head-pose"],
            "audio2exp": ["mel-spectrogram", "expression-coefficients"],
            
            # Face processing
            "face-animation": ["blend-shapes", "expression", "eye-blink"],
            "face-detection": ["landmark", "alignment", "crop"],
            "gfpgan": ["face-enhancement", "super-resolution"],
            
            # TTS / Audio
            "tts": ["edge-tts", "bark-tts", "speech-synthesis"],
            "edge-tts": ["azure", "neural-voice", "aria", "jenny", "sofie"],
            "bark-tts": ["ai-voice", "rtx-acceleration"],
            
            # Video encoding
            "ffmpeg": ["video-encoding", "compositing", "audio-merge"],
            "video-encoding": ["h264", "mp4", "resolution"],
            
            # EVE video pipeline
            "eve-video": ["video-expert-agent", "sadtalker", "edge-tts", "eve-portrait"],
            "video-expert-agent": ["neural-lipsync", "video-generation", "tts"],
            "eve-portrait": ["blender", "android-female", "512x512"],
            
            # Quality/Settings
            "video-quality": ["resolution", "expression-scale", "still-mode"],
            "resolution": ["256", "512"],
        }
        for k, rel in video_nodes.items():
            self.add(k, rel)
        print("[KG14] Video AI nodes loaded:", len(video_nodes))

    # -------------------------------------------------------------------
    # Fuzzy scoring
    # -------------------------------------------------------------------
    def _score(self, query, target):
        q = query.lower()
        t = target.lower()
        score = 0.0

        if q == t:
            score = 1.0

        if q in t:
            score += 0.5

        if t.startswith(q):
            score += 0.3

        q_words = set(re.findall(r"[a-z0-9]+", q))
        t_words = set(re.findall(r"[a-z0-9]+", t))
        if q_words & t_words:
            score += 0.25

        return min(score, 1.0)

    # -------------------------------------------------------------------
    # Main query
    # -------------------------------------------------------------------
    def query(self, text, top_k=8):
        try:
            results = []
            for c in self.graph:
                s = self._score(text, c)
                if s > 0:
                    results.append((s, c))
            results.sort(key=lambda x: x[0], reverse=True)
            return results[:top_k]
        except Exception as e:
            print("[KG14] Query ERROR:", e)
            return []

    # -------------------------------------------------------------------
    # Neighbors
    # -------------------------------------------------------------------
    def neighbors(self, concept):
        return self.graph.get(concept, [])

    # -------------------------------------------------------------------
    # TEACH: Add new fact (manual knowledge insertion)
    # -------------------------------------------------------------------
    def add_fact(self, key, value, source="manual"):
        key = key.strip().lower()
        value = value.strip()

        if not key or not value:
            return {"status": "error", "message": "Missing key or value"}

        # store in internal graph
        if key not in self.graph:
            self.graph[key] = {}

        self.graph[key]["definition"] = value
        self.graph[key]["source"] = source

        # autosave to JSON
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(self.graph, f, indent=2, ensure_ascii=False)
        except Exception as e:
            return {"status": "error", "message": str(e)}

        return {"status": "stored", "key": key, "value": value}
