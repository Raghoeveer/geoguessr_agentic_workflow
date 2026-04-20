"""Synthesizer Agent - Combines all specialist insights into final answer."""
from langchain_core.messages import HumanMessage, AIMessage
from config import get_specialist_client
from state import WorkflowState
import json


def synthesizer_agent(state: WorkflowState) -> WorkflowState:
    """
    Synthesizes all specialist agent outputs into a final country and region prediction.
    Combines vision agent summary with all specialist insights and their country predictions.
    """
    print("\n" + "="*70)
    print("🧠 SYNTHESIZER AGENT - Synthesizing all analyses...")
    print("="*70)
    
    if not state.raw_summary:
        state.error_messages.append("No vision summary to synthesize")
        return state
    
    try:
        client = get_specialist_client()
        
        # Extract country predictions from each specialist
        specialist_countries = {}
        
        def extract_country_predictions(analysis_text, specialist_name):
            """Extract country predictions JSON from specialist analysis."""
            try:
                json_start = analysis_text.rfind('{')
                json_end = analysis_text.rfind('}') + 1
                if json_start != -1 and json_end > json_start:
                    json_str = analysis_text[json_start:json_end]
                    data = json.loads(json_str)
                    if "country_predictions" in data:
                        specialist_countries[specialist_name] = data["country_predictions"]
                        print(f"\n✓ Extracted {len(data['country_predictions'])} predictions from {specialist_name}")
                        for pred in data["country_predictions"]:
                            print(f"  • {pred['country']} [{pred['confidence']}]")
            except (json.JSONDecodeError, KeyError):
                pass
        
        # Extract predictions from each specialist
        if state.vegetation_analysis:
            extract_country_predictions(state.vegetation_analysis, "Vegetation")
        
        if state.meta_analysis:
            extract_country_predictions(state.meta_analysis, "Meta/Signs")
        
        if state.climate_analysis:
            extract_country_predictions(state.climate_analysis, "Climate")
        
        if state.architecture_analysis:
            extract_country_predictions(state.architecture_analysis, "Architecture")

        if state.search_analysis:
            extract_country_predictions(state.search_analysis, "Search/Web")
        
        # Format specialist predictions for synthesizer
        predictions_text = ""
        for specialist, predictions in specialist_countries.items():
            predictions_text += f"\n{specialist.upper()} AGENT COUNTRY PREDICTIONS:\n"
            for i, pred in enumerate(predictions, 1):
                predictions_text += f"{i}. {pred['country']} [Confidence: {pred['confidence']}] - {pred['reasoning']}\n"
        
        # Build the synthesis prompt
        prompt = f"""You are a GeoGuessr expert synthesizer with access to country predictions from specialist agents.

SCENE SUMMARY:
{state.raw_summary}

VISION AGENT CONFIDENCE:
{state.confidence_summary}

HIGH-DIAGNOSTIC FEATURES (strongest location signals):
{chr(10).join([f"  • {feature}" for feature in state.high_diagnostic_features]) if state.high_diagnostic_features else "  • None identified"}

SPECIALIST COUNTRY PREDICTIONS:
{predictions_text if predictions_text else "No specialist predictions available"}

SEARCH PRIORITY RULE (MANDATORY):
- If Search/Web predictions are present, treat them as the PRIMARY signal.
- Prefer Search/Web country and region candidates over other specialists when there is conflict.
- Only override Search/Web if there is strong contradictory evidence from multiple non-search specialists AND high-diagnostic vision features.
- In reasoning, explicitly state how Search/Web influenced the final choice.

Your task:
1. Analyze which countries appear across multiple specialists (consensus signals)
2. Identify the countries with the highest confidence ratings
3. When Search/Web exists, weight Search/Web highest, then use high-diagnostic features as tiebreakers
4. Make a final unified country and region prediction
5. Note any disagreements between specialists

Select the SINGLE MOST LIKELY country based on:
- Search/Web predictions first (if present)
- Frequency across specialists (how many predicted it)
- Confidence levels of those predictions
- High-diagnostic features from vision agent
- Any specialist that has [HIGH] confidence

Provide:
- FINAL COUNTRY: (single most likely country)
- FINAL REGION: (state/province/region within that country)
- CONFIDENCE: (HIGH if strong consensus, MEDIUM if some agreement, LOW if unclear)
- REASONING: (which specialists agreed and why)

IMPORTANT: End with this exact JSON format:
{{
    "country": "Country Name",
    "region": "Region/State/Province Name",
    "confidence": "HIGH/MEDIUM/LOW",
    "reasoning": "Brief explanation: which specialists supported this, key deciding factors"
}}"""
        
        response = client.invoke(prompt)
        result_text = response.content
        state.final_synthesis = result_text
        
        print("\n✓ Synthesis complete")
        print(f"\n{result_text}")
        
        # Extract JSON from response
        try:
            json_start = result_text.rfind('{')
            json_end = result_text.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                json_str = result_text[json_start:json_end]
                result = json.loads(json_str)
                state.result_json = result
                
                print("\n" + "="*70)
                print("📍 FINAL PREDICTION")
                print("="*70)
                print(f"Country: {result.get('country', 'N/A')}")
                print(f"Region: {result.get('region', 'N/A')}")
                print(f"Confidence: {result.get('confidence', 'N/A')}")
                print(f"Reasoning: {result.get('reasoning', 'N/A')}")
                print("="*70)
        except json.JSONDecodeError:
            print("⚠️  Could not parse final JSON result")
            state.error_messages.append("Failed to parse synthesizer JSON output")
        
        message = HumanMessage(content=prompt)
        state.messages.append(message)
        state.messages.append(AIMessage(content=result_text))
        
    except Exception as e:
        print(f"❌ Error in synthesizer agent: {e}")
        state.error_messages.append(f"Synthesizer agent error: {e}")
    
    return state
