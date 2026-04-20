"""Search Agent - Uses Tavily web search to resolve textual clues to countries."""
import os

from langchain_core.messages import HumanMessage, AIMessage
from langchain_community.tools.tavily_search import TavilySearchResults

from config import get_specialist_client
from state import WorkflowState


def _format_tavily_results(results: list[dict], max_items: int = 5) -> str:
    if not results:
        return "No search results returned."

    lines = []
    for idx, item in enumerate(results[:max_items], start=1):
        title = item.get("title", "")
        url = item.get("url", "")
        content = item.get("content", "")
        lines.append(f"{idx}. Title: {title}\n   URL: {url}\n   Snippet: {content}")
    return "\n".join(lines)


def search_agent(state: WorkflowState) -> WorkflowState:
    """Use web search on OCR-like clues and infer likely countries."""
    print("\n🔎 SEARCH AGENT - Resolving text clues via web search...")

    if not state.search_signal:
        state.error_messages.append("No search signal provided to search agent")
        return state

    try:
        if not os.getenv("TAVILY_API_KEY"):
            raise ValueError("TAVILY_API_KEY is not set")

        client = get_specialist_client()
        tavily = TavilySearchResults(max_results=5)
        search_results = tavily.invoke({"query": state.search_signal})
        results_context = _format_tavily_results(search_results)

        prompt = f"""You are a GeoGuessr text-clue verification specialist.

        The vision agent extracted OCR-like clues from an image:
        {state.search_signal}

        Web search results from Tavily:
        {results_context}

        Your task:
        1. Cross-check the extracted text clues against search results.
        2. Identify the most likely countries based on place names, domains, road numbers, language, organizations, and phone code patterns.
        3. Ignore weak or contradictory web snippets.
        4. Return up to 5 country candidates with confidence and concise reasoning.

        Provide your detailed analysis first, then end with this JSON block:
        {{
            "country_predictions": [
                {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Why search evidence supports this country"}},
                {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Why search evidence supports this country"}},
                ...up to 5 countries maximum...
            ]
        }}"""

        response = client.invoke(prompt)
        state.search_analysis = response.content

        state.messages.append(HumanMessage(content=prompt))
        state.messages.append(AIMessage(content=response.content))

        print("✓ Search analysis complete")
        print(f"\n{response.content}")

    except Exception as e:
        print(f"❌ Error in search agent: {e}")
        state.error_messages.append(f"Search agent error: {e}")

    return state
