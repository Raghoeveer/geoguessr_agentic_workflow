"""Vegetation Agent - Analyzes flora and vegetation patterns."""
import os
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage, AIMessage
from config import get_specialist_client
from state import WorkflowState


_EMBED_MODEL = None


def _get_embed_model():
    global _EMBED_MODEL
    if _EMBED_MODEL is None:
        from sentence_transformers import SentenceTransformer
        _EMBED_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    return _EMBED_MODEL


def _query_ecoregion_rag(query: str, top_k: int = 5) -> list[dict[str, Any]]:
    """Query ecoregions collection and return top country hits."""

    try:
        import chromadb
    except Exception:
        return []

    project_root = Path(__file__).resolve().parents[2]
    db_path = Path(os.getenv("GEOGUESSR_VECTOR_DB_PATH", str(project_root / "geoguessr_collections_db")))
    collection_name = os.getenv("GEOGUESSR_ECOREGION_COLLECTION", "ecoregions")

    try:
        client = chromadb.PersistentClient(path=str(db_path))
        available = {c.name for c in client.list_collections()}
        if collection_name not in available:
            return []

        collection = client.get_collection(name=collection_name)
        model = _get_embed_model()
        query_embedding = model.encode([query]).tolist()

        raw = collection.query(
            query_embeddings=query_embedding,
            n_results=max(top_k * 3, top_k),
            include=["metadatas", "documents", "distances"],
        )

        metadatas = raw.get("metadatas", [[]])[0]
        documents = raw.get("documents", [[]])[0]
        distances = raw.get("distances", [[]])[0]

        # Keep the best entry per country, ranked by nearest vector distance.
        best_by_country: dict[str, dict[str, Any]] = {}
        for meta, doc, distance in zip(metadatas, documents, distances):
            country = (meta or {}).get("country")
            if not country:
                continue
            score = float(distance) if distance is not None else 999.0
            current = best_by_country.get(country)
            if current is None or score < current["distance"]:
                best_by_country[country] = {
                    "country": country,
                    "distance": score,
                    "document": doc or "",
                    "ecoregion": (meta or {}).get("ecoregion", ""),
                    "biome": (meta or {}).get("biome", ""),
                    "realm": (meta or {}).get("realm", ""),
                }

        return sorted(best_by_country.values(), key=lambda x: x["distance"])[:top_k]
    except Exception:
        return []


def _build_ecoregion_rag_context(signal: str) -> str:
    """Build required ecoregion RAG context for vegetation reasoning."""

    hits = _query_ecoregion_rag(signal, top_k=5)
    if not hits:
        return "Ecoregion RAG ran, but no relevant hits were found."

    lines = ["[ecoregions] top country matches:"]
    for idx, hit in enumerate(hits, start=1):
        lines.append(
            f"{idx}. Country={hit['country']} | ecoregion={hit['ecoregion']} | biome={hit['biome']} | realm={hit['realm']} | distance={hit['distance']:.4f} | evidence={hit['document']}"
        )
    return "\n".join(lines)


def vegetation_agent(state: WorkflowState) -> WorkflowState:
    """
    Analyzes vegetation patterns and flora using Ollama.
    Processes targeted signal from vision agent for efficiency.
    Runs in parallel with other specialist agents.
    """
    print("\n🌿 VEGETATION AGENT - Analyzing vegetation patterns...")
    
    if not state.vegetation_signal:
        state.error_messages.append("No vegetation signal provided to vegetation agent")
        return state
    
    try:
        client = get_specialist_client()
        rag_context = _build_ecoregion_rag_context(state.vegetation_signal)
        
        prompt = f"""You are a botanical and ecological geography specialist for GeoGuessr.
        
A vision agent has extracted this vegetation information from a street-level image:

{state.vegetation_signal}

Your task:
1. Identify tree species or plant families mentioned
2. Assess the climate zone this vegetation suggests (tropical, arid, temperate, boreal, etc.)
3. Analyze vegetation density, health, and seasonal state
4. Look for distinctive regional plant indicators
5. Consider soil type implications from vegetation
6. Based on ALL these factors, identify 5 or fewer countries where this vegetation is found
7. Rate your confidence [HIGH/MED/LOW] for each country

Ecoregions RAG output (top-5 country hits):
{rag_context}

Treat RAG output as supporting evidence, not absolute truth.
Cross-check it against visible vegetation and climate clues.

Provide your detailed analysis first, then end with this JSON block:
{{
    "country_predictions": [
        {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Specific botanical reason why this matches"}},
        {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Specific botanical reason why this matches"}},
        ...up to 5 countries maximum...
    ]
}}"""
        
        response = client.invoke(prompt)
        state.vegetation_analysis = response.content
        
        message = HumanMessage(content=prompt)
        state.messages.append(message)
        state.messages.append(AIMessage(content=response.content))
        
        print("✓ Vegetation analysis complete")
        print(f"\n{response.content}")
        
    except Exception as e:
        print(f"❌ Error in vegetation agent: {e}")
        state.error_messages.append(f"Vegetation agent error: {e}")
    
    return state
