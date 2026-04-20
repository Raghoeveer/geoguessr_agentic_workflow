"""Vision Agent - Comprehensive analysis and routing decisions."""
import json
from langchain_core.messages import HumanMessage, AIMessage
from config import groq_client
from state import WorkflowState


VISION_AGENT_PROMPT = """
You are the vision front-end for five specialist agents.
Only extract information that these agents need:
- Meta agent: text/signs/plates/road markings/bollards/chevrons/poles/Google car
- Vegetation agent: flora/ecoregion/biome/soil/land cover
- Climate agent: sky/light/season/moisture/temperature pattern
- Architecture agent: buildings/roads/utilities/construction style
- Search agent: OCR-like text clues to verify online (business names, domains, phone codes, place names, road numbers)

Do not waste tokens on generic scene narration.
Prioritize dense, specific, country-diagnostic observations.

REQUIRED DETAIL LEVEL (especially for meta clues):
When a clue exists, describe exact visual attributes, not category labels.

For bollards, specify:
- shape (cylindrical/square/slanted top), height class, color bands order,
- reflector placement/color, cap shape, spacing, side-of-road usage.

For chevrons, specify:
- board background color, arrow color, arrow count, orientation,
- border style, post style, mounting height.

For license plates, specify:
- background color, text color, side bands, stripe color,
- plate dimensions/aspect, front-vs-rear color difference,
- readable prefixes/suffixes if visible.

For street markings, specify:
- centerline color and pattern (single/double, dashed/solid),
- edge lines, lane arrows, stop lines, crosswalk style.

For poles and utility hardware, specify:
- pole material (wood/concrete/metal), crossarms, insulator style,
- wire count/stacking and transformer visibility.

For Google car clues, specify EXACT identifiable cues if present, e.g.:
- "Ghana-like: visible roof rack with black tape on right end of front bar"
- "UAE-like: white Street View car visible when panning down"
- "Jordan-like: darker/black Street View car appearance"

Use this style for high-value clues:
- "country": "Country name"
- "description": "Specific observable feature"

You may include multiple country-style hypotheses when uncertain, but every
hypothesis must be tied to a concrete visual feature.

DIAGNOSTIC STRENGTH:
- [HIGH] strongly narrows country or tiny region
- [MED] useful region clue but shared broadly
- [LOW] generic and weak

═══════════════════════════════════════════════════════════════════════════════
JSON OUTPUT (REQUIRED)
═══════════════════════════════════════════════════════════════════════════════

After your focused specialist-oriented analysis, output ONLY this JSON block at the very end 
of your response with no trailing text after it:

{
    "analyze_vegetation": <true if meaningful vegetation signals present>,
    "analyze_meta": <true if any text, signs, logos, or markings visible>,
    "analyze_climate": <true if sky, lighting, or seasonal signals present>,
    "analyze_architecture": <true if buildings, roads, or infrastructure visible>,
    "analyze_search": <true if visible text clues are strong enough for web lookup>,
    "confidence_summary": "<one sentence: what you are most confident about and why>",
    "vegetation_signal": "<dense specific paragraph for vegetation agent: tree species/families, climate zone indicators, vegetation density/moisture/health, soil type/color, seasonal state, distinctive flora, agricultural patterns, and what all this suggests>",
    "meta_signal": "<dense specific paragraph for meta agent with exact physical descriptors: language/scripts, sign geometry/colors/content, bollard specs, chevron specs, plate format/colors, pole hardware, road-marking pattern, and Google car cues with concrete observations>",
    "climate_signal": "<dense specific paragraph for climate agent: Köppen climate zone, sun angle/sky conditions, seasonal indicators, vegetation moisture state, temperature feel, latitude band, altitude/elevation, precipitation patterns, and atmospheric characteristics>",
    "architecture_signal": "<dense specific paragraph for architecture agent: architectural styles, building materials (brick/concrete/wood/render colors), roof pitch/material/color, infrastructure (roads/poles/wires/kerbs), development level, construction quality, wall/fence/boundary styles, utilities, maintenance standards, EU standards indicators, and building code patterns>",
    "search_signal": "<compact web-search query text containing only OCR-like clues and literal tokens seen in image: street names, domains, company names, route numbers, phone country code formats, place names>",
    "high_diagnostic_features": ["<only HIGH rated observations that most strongly narrow location>"],
    "raw_summary": "<2-3 sentence overall scene description for synthesizer>"
}

Signal paragraphs are the ONLY input to specialists.
Write them as actionable forensic briefings, not summaries.
"""



def vision_agent(state: WorkflowState) -> WorkflowState:
    """
    Initial vision analysis using Groq.
    Provides comprehensive analysis and determines which specialist agents to route to.
    """
    print("\n" + "="*70)
    print("🔍 VISION AGENT - Analyzing screenshot...")
    print("="*70)

    if not state.image_base64:
        state.error_messages.append("No image provided to vision agent")
        print("❌ No image provided")
        return state

    try:
        message = HumanMessage(content=[
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/png;base64,{state.image_base64}",
                },
            },
            {
                "type": "text",
                "text": VISION_AGENT_PROMPT
            }
        ])

        response = groq_client.invoke([message])
        analysis = response.content

        state.vision_analysis = analysis
        state.messages.append(message)
        state.messages.append(AIMessage(content=analysis))

        print("✓ Vision analysis complete")
        print(f"\n{analysis}")

        # Parse routing decisions and signal extractions
        try:
            json_start = analysis.rfind('{')
            json_end = analysis.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                json_str = analysis[json_start:json_end]
                routing = json.loads(json_str)

                # routing flags — same field names as your state
                state.route_vegetation = routing.get("analyze_vegetation", True)
                state.route_meta = routing.get("analyze_meta", True)
                state.route_climate = routing.get("analyze_climate", True)
                state.route_architecture = routing.get("analyze_architecture", True)
                state.route_search = routing.get("analyze_search", False)

                # store extracted signals so specialist agents get
                # targeted descriptions rather than the full analysis
                state.vegetation_signal = routing.get("vegetation_signal", "")
                state.meta_signal = routing.get("meta_signal", "")
                state.climate_signal = routing.get("climate_signal", "")
                state.architecture_signal = routing.get("architecture_signal", "")
                state.search_signal = routing.get("search_signal", "")

                # store for synthesizer
                state.high_diagnostic_features = routing.get(
                    "high_diagnostic_features", []
                )
                state.raw_summary = routing.get("raw_summary", "")
                state.confidence_summary = routing.get("confidence_summary", "")

                print(f"\n📋 Routing Decisions:")
                print(f"  • Vegetation:    {state.route_vegetation}")
                print(f"  • Meta/Signs:    {state.route_meta}")
                print(f"  • Climate:       {state.route_climate}")
                print(f"  • Architecture:  {state.route_architecture}")
                print(f"  • Search:        {state.route_search}")
                print(f"\n💡 Confidence: {state.confidence_summary}")
                print(f"\n🎯 High diagnostic features:")
                for feature in state.high_diagnostic_features:
                    print(f"  • {feature}")

        except json.JSONDecodeError:
            print("⚠️  Could not parse routing JSON, routing to all agents")
            state.route_vegetation = True
            state.route_meta = True
            state.route_climate = True
            state.route_architecture = True
            state.route_search = False

    except Exception as e:
        print(f"❌ Error in vision agent: {e}")
        state.error_messages.append(f"Vision agent error: {e}")

    return state