# ========================================================================
# POL-018: CLEAN FILE NAMING CONVENTION
# ========================================================================
# Status: LOCKED
# Created: 2026-01-23 (Session 14)
# Author: Joakim Norberg (Architect)
# ========================================================================

## PRINCIP (LÅST)

> I `D:\EVE` finns inga versionsnummer i filnamn.
> Versionering sker via Git / tags / manifest — inte i koden.

Detta är en del av **Clean EVE-kontraktet**.

---

## MOTIVERING

### 1. `v14` hör hemma i evolution, inte i sanning

| Kontext | Mening |
|---------|--------|
| `EVE11/core/V14` | Utvecklingshistoria |
| `D:\EVE` | Verifierad verklighet |

I verkligheten finns bara:
```
llm_router.py
cas/emitter.py
intent_parser.py
```

Inte:
```
llm_router_v14.py
intent_parser_v14.py
```

### 2. Version i filnamn förstör governance

**Med versionsnamn i kod:**
- Imports blir sköra
- Policy-referenser blir otydliga
- "Vad kör vi egentligen?" blir svårare att svara på

**I Clean EVE:**
- Filnamn = roll
- Version = release

### 3. Detta möjliggör verklig långsiktig stabilitet

I framtiden kan du:
- Ändra implementation
- Förbättra prestanda
- Lägga till CAS-fält

...utan att:
- Döpa om halva systemet
- Bryta imports
- Skapa parallella versioner

---

## REGLER

### Filnamnsregler

| EVE11 (historik) | D:\EVE (sanning) |
|------------------|------------------|
| `llm_router_v14.py` | `llm_router.py` |
| `intent_parser_v14.py` | `intent_parser.py` |
| `action_router_v14.py` | `action_router.py` |
| `meta_cognition_v14.py` | `meta_cognition.py` |
| `reflexion_engine_v14.py` | `reflexion_engine.py` |
| `aipe_engine_v2.py` | `aipe_engine.py` |
| `code_factory_v14.py` | `code_factory.py` |
| `compliance_factory_v14.py` | `compliance_factory.py` |
| `semantic_search_v14.py` | `semantic_search.py` |
| `hybrid_query_v14.py` | `hybrid_query.py` |
| `knowledge_graph_v14.py` | `knowledge_graph.py` |
| `memory_controller_v14.py` | `memory_controller.py` |

### Versionering sker via

1. **Git tag:** `eve-clean-v1.0.0`
2. **`EVE_VERSION`** i `__init__.py`
3. **`manifest.json`** (release metadata)
4. **Audit logs** (witness_store)

---

## MIGRERINGSPROTOKOLL

### ❌ GÖR INTE

- Flytta filer "in place"
- Ändra namn i EVE11
- Blanda importvägar

### ✅ GÖR SÅ HÄR

1. **Kopiera** (inte flytta) från `EVE11` → `D:\EVE`
2. **Byt namn** till rena filnamn
3. **Uppdatera imports** endast i `D:\EVE`
4. **Kör tester**
5. **Lås**

**EVE11 förblir orörd historik.**

---

## UNDANTAG

Inga undantag. Alla komponenter i `D:\EVE` följer denna policy.

---

## RELATIONER

- **POL-017:** No Shadow Cognition Outside Trinity
- **POL-018:** Clean File Naming Convention (denna)

Båda policies gäller för alla komponenter i `D:\EVE`.

---

*Denna policy är LÅST och kan endast ändras via formellt governance-beslut.*
