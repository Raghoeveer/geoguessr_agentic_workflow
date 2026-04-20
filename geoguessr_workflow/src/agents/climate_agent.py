"""Climate Agent - Analyzes climate indicators from visual cues."""
from langchain_core.messages import HumanMessage, AIMessage
from config import get_specialist_client
from state import WorkflowState
import json


def climate_agent(state: WorkflowState) -> WorkflowState:
    """
    Analyzes climate indicators and weather patterns using Ollama.
    Processes targeted signal from vision agent for efficiency.
    Runs in parallel with other specialist agents.
    """
    print("\n☀️ CLIMATE AGENT - Analyzing climate indicators...")
    
    if not state.climate_signal:
        state.error_messages.append("No climate signal provided to climate agent")
        return state
    
    try:
        client = get_specialist_client()
        
        prompt = f"""You are a climatologist and seasonal vegetation expert for GeoGuessr.

A vision agent has extracted this climate information from a street-level image:

{state.climate_signal}

Your task:
1. Determine the climate zone or Köppen classification (tropical, arid, temperate, polar, etc.)
2. Assess the season based on vegetation state, sun angle, and any seasonal indicators
3. Analyze vegetation moisture: actively dry, dormant, lush, or growing
4. Consider altitude/elevation clues and their climate implications
5. Identify any extreme weather signs or climate-specific patterns
6. Assess temperature indicators from vegetation and landscape characteristics
7. Identify precipitation patterns suggested by landscape and plants
8. Determine latitude bands based on climate characteristics
9. Based on ALL these climate factors, identify 5 or fewer countries
10. Rate your confidence [HIGH/MED/LOW] for each country

Provide your detailed analysis first, then end with this JSON block:
{{
    "country_predictions": [
        {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Why this climate matches this country"}},
        {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Why this climate matches this country"}},
        ...up to 5 countries maximum...
    ]
}}"""
        
        response = client.invoke(prompt)
        state.climate_analysis = response.content
        
        message = HumanMessage(content=prompt)
        state.messages.append(message)
        state.messages.append(AIMessage(content=response.content))
        
        print("✓ Climate analysis complete")
        print(f"\n{response}")
        
    except Exception as e:
        print(f"❌ Error in climate agent: {e}")
        state.error_messages.append(f"Climate agent error: {e}")
    
    return state
