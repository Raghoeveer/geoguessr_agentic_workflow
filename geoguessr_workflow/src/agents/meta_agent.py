"""Meta Agent - Analyzes text, signs, and infrastructure metadata."""
import os
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage, AIMessage
from config import get_specialist_client
from state import WorkflowState


META_RAG_CATEGORIES = {
    "bollards": ["bollard", "bollards"],
    "chevrons": ["chevron", "chevrons"],
    "license-plate": ["license plate", "license plates", "plate", "plates", "number plate"],
    "poles": ["pole", "poles", "utility pole", "power pole"],
    "street-markings": ["street marking", "street markings", "road marking", "lane marking"],
    "street-sign": ["street sign", "street signs", "road sign", "road signs", "traffic sign"],
    "street-name": ["street name", "street names", "road name", "road names"],
}

CATEGORY_ALIASES = {
    "license_plate": "license-plate",
    "street_markings": "street-markings",
    "street_sign": "street-sign",
    "street_name": "street-name",
}

_EMBED_MODEL = None


def _is_enabled(env_key: str) -> bool:
    return os.getenv(env_key, "false").lower() in {"1", "true", "yes"}


def _get_embed_model():
    global _EMBED_MODEL
    if _EMBED_MODEL is None:
        from sentence_transformers import SentenceTransformer
        _EMBED_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    return _EMBED_MODEL


def _query_category_rag(query: str, category_collection: str, top_k: int = 5) -> list[dict[str, Any]]:
    """Optional tool: query one metadata collection and return top country hits."""
    try:
        import chromadb
    except Exception:
        return []

    project_root = Path(__file__).resolve().parents[2]
    db_path = Path(os.getenv("GEOGUESSR_VECTOR_DB_PATH", str(project_root / "geoguessr_collections_db")))

    try:
        client = chromadb.PersistentClient(path=str(db_path))
        collection_names = [c.name for c in client.list_collections()]
        if category_collection not in collection_names:
            return []

        collection = client.get_collection(name=category_collection)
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

        # Keep the best match per country, then return top-k by smallest distance.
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
                }

        return sorted(best_by_country.values(), key=lambda x: x["distance"])[:top_k]
    except Exception:
        return []


def _collect_meta_rag_hits(meta_signal: str) -> dict[str, list[dict[str, Any]]]:
    """Query enabled category collections when clues appear in the signal."""
    if not _is_enabled("ENABLE_META_RAG"):
        return {}

    signal_l = meta_signal.lower()
    force_all = "[USE_META_RAG]" in meta_signal

    # Explicit selection format examples:
    # [USE_RAG:chevrons]
    # [USE_RAG:license_plate,street_sign]
    # [USE_RAG:all]
    explicit_tokens: set[str] = set()
    marker_start = "[USE_RAG:"
    search_from = 0
    while True:
        start = meta_signal.find(marker_start, search_from)
        if start == -1:
            break
        end = meta_signal.find("]", start)
        if end == -1:
            break
        payload = meta_signal[start + len(marker_start):end]
        for raw_token in payload.split(","):
            token = raw_token.strip().lower()
            if not token:
                continue
            normalized = token.replace("_", "-")
            normalized = CATEGORY_ALIASES.get(token, normalized)
            explicit_tokens.add(normalized)
        search_from = end + 1

    explicit_all = "all" in explicit_tokens
    explicit_selected = {t for t in explicit_tokens if t != "all" and t in META_RAG_CATEGORIES}

    # Optional hard disable marker if you want no retrieval at all for a turn.
    if "[NO_META_RAG]" in meta_signal:
        return {}

    hits_by_category: dict[str, list[dict[str, Any]]] = {}
    for collection_name, keywords in META_RAG_CATEGORIES.items():
        per_category_env = f"ENABLE_META_RAG_{collection_name.upper().replace('-', '_')}"
        per_category_enabled = os.getenv(per_category_env, "true").lower() in {"1", "true", "yes"}
        if not per_category_enabled:
            continue

        clue_match = any(keyword in signal_l for keyword in keywords)
        if explicit_selected:
            should_query = collection_name in explicit_selected
        else:
            should_query = force_all or explicit_all or clue_match

        if not should_query:
            continue

        hits = _query_category_rag(meta_signal, collection_name, top_k=5)
        if hits:
            hits_by_category[collection_name] = hits

    return hits_by_category


def _format_rag_context(hits_by_category: dict[str, list[dict[str, Any]]]) -> str:
    if not hits_by_category:
        return "No meta RAG retrieval used for this query."

    sections: list[str] = []
    for category, hits in hits_by_category.items():
        lines = [f"[{category}] top country matches:"]
        for idx, hit in enumerate(hits[:5], start=1):
            lines.append(
                f"{idx}. Country={hit['country']} | distance={hit['distance']:.4f} | evidence={hit['document']}"
            )
        sections.append("\n".join(lines))
    return "\n\n".join(sections)


def meta_agent(state: WorkflowState) -> WorkflowState:
    """
    Analyzes visible text, signs, logos, and metadata clues using Groq.
    Processes targeted signal from vision agent for efficiency.
    Runs in parallel with other specialist agents.
    """
    print("\n🔤 META AGENT - Analyzing signs and text metadata...")
    
    if not state.meta_signal:
        state.error_messages.append("No meta signal provided to meta agent")
        return state
    
    try:
        client = get_specialist_client()
        rag_hits_by_category = _collect_meta_rag_hits(state.meta_signal)
        rag_context = _format_rag_context(rag_hits_by_category)
        
        prompt = f"""You are a signs, text, and infrastructure labeling expert for GeoGuessr.

        A vision agent has extracted this metadata from a street-level image:

        {state.meta_signal}

        Your task:
        1. Identify the language(s) and script(s) present (Latin, Cyrillic, Arabic, CJK, Georgian, etc.)
        2. Analyze road signs: shapes, colors, text content, and regional signage styles
        3. Identify visible car makes/models and their typical regions
        4. Assess license plate format, colors, and any readable characters
        5. Look for logos, brand names, and region-specific products or services
        6. Analyze street markings: colors, line styles, patterns (country-specific)
        7. Identify infrastructure markers: bollards, chevrons, street furniture typical to specific countries
        8. Assess if Google Street View car is visible or identifiable
        9. Based on ALL these signs and metadata, identify 5 or fewer countries
        10. Rate your confidence [HIGH/MED/LOW] for each country

        Optional tool output (meta-category RAG top-5 country hits per category):
        {rag_context}

        The tool output may include exactly one category block, multiple category blocks, or all category blocks.

        If tool output is present, treat it as supporting evidence, not absolute truth.
        Cross-check it against language/sign/road-marking clues.

        Provide your detailed analysis first, then end with this JSON block:
        {{
            "country_predictions": [
                {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Why signs/text/infrastructure match this country"}},
                {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Why signs/text/infrastructure match this country"}},
                ...up to 5 countries maximum...
            ]
        }}"""
        
        response = client.invoke(prompt)
        state.meta_analysis = response.content
        
        message = HumanMessage(content=prompt)
        state.messages.append(message)
        state.messages.append(AIMessage(content=response.content))
        
        print("✓ Meta analysis complete")
        print(f"\n{response.content}")
        
    except Exception as e:
        print(f"❌ Error in meta agent: {e}")
        state.error_messages.append(f"Meta agent error: {e}")
    
    return state
