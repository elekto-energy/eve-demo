# =====================================================================
# MEMORY CONTROLLER v14 — FULL SEMANTIC MEMORY ENGINE
# =====================================================================
# STATUS: ACTIVE (LOCKED 2026-01-25)
#
# CLASSIFICATION: DETERMINISTIC
#   - Stores and retrieves memories
#   - Uses semantic search (no LLM)
#   - POL-017 COMPLIANT
# =====================================================================

import os
import sys
import json
import time
import traceback

from semantic_search_v14 import SemanticSearchV14

# CAS Integration
try:
    sys.path.insert(0, os.path.dirname(__file__))
    from cas import emit, CASEvent, Chain, Severity
    CAS_AVAILABLE = True
except ImportError:
    CAS_AVAILABLE = False


class MemoryControllerV14:

    def __init__(self, base="D:\\EVE11\\memory_v14"):
        print("[MEM14] FULL SEMANTIC MODE enabled.")
        
        # CAS: Signal component ready
        if CAS_AVAILABLE:
            emit(
                event=CASEvent.COMPONENT_READY,
                chain=Chain.SYSTEM,
                emitter="memory_controller_v14",
                severity=Severity.INFO,
                details={"component": "MemoryControllerV14", "mode": "deterministic"}
            )
            print("[MEM14] CAS connected ✅")

        self.base = base
        os.makedirs(self.base, exist_ok=True)

        self.mem_file = os.path.join(base, "memory.json")

        # Semantic search engine (FULL V14 MODE)
        self.search = SemanticSearchV14()

        # Load memory
        if os.path.exists(self.mem_file):
            try:
                with open(self.mem_file, "r", encoding="utf-8") as f:
                    self.memory = json.load(f)
            except:
                print("[MEM14] ERROR reading memory.json → new file created.")
                self.memory = []
        else:
            self.memory = []

        print(f"[MEM14] INIT — loaded {len(self.memory)} entries.")

    # =================================================================
    # ADD MEMORY
    # =================================================================
    def remember(self, text, importance=0.5, meta=None):
        entry = {
            "text": text,
            "importance": float(importance),
            "meta": meta or {},
            "timestamp": time.time()
        }
        self.memory.append(entry)
        self._save()

        return {"status": "stored", "text": text}

    # =================================================================
    # SEMANTIC RECALL
    # =================================================================
    def recall(self, query, top_k=5):

        try:
            results = self.search.search_custom(self.memory, query, "text", top_k)
            return {
                "mode": "semantic",
                "query": query,
                "results": results
            }

        except Exception as e:
            print("[MEM14] Semantic recall ERROR:", e)
            traceback.print_exc()

            # fallback keyword mode
            out = []
            q = query.lower()
            for m in self.memory:
                if q in m["text"].lower():
                    out.append({**m, "score": 1.0})

            return {
                "mode": "keyword",
                "query": query,
                "results": out[:top_k]
            }

    # =================================================================
    # MEMORY COMPRESSION
    # =================================================================
    def compress(self):
        self.memory = sorted(
            self.memory,
            key=lambda m: m["importance"],
            reverse=True
        )[:50]

        self._save()
        return {
            "status": "compressed",
            "remaining": len(self.memory)
        }

    # =================================================================
    # IMPORT / EXPORT
    # =================================================================
    def export(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.memory, f, indent=2, ensure_ascii=False)
        return {"status": "exported", "file": path}

    def import_file(self, path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.memory.extend(data)
        self._save()
        return {"status": "imported", "entries": len(data)}

    # =================================================================
    # SAVE
    # =================================================================
    def _save(self):
        with open(self.mem_file, "w", encoding="utf-8") as f:
            json.dump(self.memory, f, indent=2, ensure_ascii=False)
