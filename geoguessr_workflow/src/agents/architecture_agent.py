"""Architecture Agent - Analyzes building styles and infrastructure."""
from langchain_core.messages import HumanMessage, AIMessage
from config import get_specialist_client
from state import WorkflowState
import json


def architecture_agent(state: WorkflowState) -> WorkflowState:
    """
    Analyzes building styles, infrastructure, and development patterns using Ollama.
    Processes targeted signal from vision agent for efficiency.
    Runs in parallel with other specialist agents.
    """
    print("\n🏗️ ARCHITECTURE AGENT - Analyzing architecture and infrastructure...")
    
    if not state.architecture_signal:
        state.error_messages.append("No architecture signal provided to architecture agent")
        return state
    
    try:
        client = get_specialist_client()
        
        prompt = f"""You are an architectural styles and infrastructure expert for GeoGuessr.

A vision agent has extracted this information from a street-level image:

{state.architecture_signal}

Your task:
1. Identify architectural styles: modern, colonial, traditional, brutalist, Victorian, etc.
2. Analyze building materials: brick type/color, concrete finish, wood style, render color
3. Assess roof styles: pitch angle, material (tile type/color, metal, flat), condition
4. Examine infrastructure: roads, utilities, poles, wires, kerbs, gutters
5. Assess development level: wealthy/poor infrastructure, urban/rural, developed/developing
6. Identify construction quality and building maintenance standards
7. Look for distinctive regional architectural features
8. Analyze fencing, walls, gates, and boundary markers (country-specific styles)
9. Assess infrastructure modernity and standardization (EU standards vs others)
10. Based on ALL architectural patterns, identify 5 or fewer countries
11. Rate your confidence [HIGH/MED/LOW] for each country

Provide your detailed analysis first, then end with this JSON block:
{{
    "country_predictions": [
        {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Why this architecture matches this country"}},
        {{"country": "Country Name", "confidence": "HIGH/MED/LOW", "reasoning": "Why this architecture matches this country"}},
        ...up to 5 countries maximum...
    ]
}}"""
        
        response = client.invoke(prompt)
        state.architecture_analysis = response.content
        
        message = HumanMessage(content=prompt)
        state.messages.append(message)
        state.messages.append(AIMessage(content=response.content))
        
        print("✓ Architecture analysis complete")
        print(f"\n{response}")
        
    except Exception as e:
        print(f"❌ Error in architecture agent: {e}")
        state.error_messages.append(f"Architecture agent error: {e}")
    
    return state
