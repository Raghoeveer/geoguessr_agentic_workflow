"""LangGraph workflow definition with parallel agent execution."""
from typing import Union, Any
from langgraph.graph import StateGraph, START, END
from concurrent.futures import ThreadPoolExecutor
import asyncio

from state import WorkflowState
from agents.vision_agent import vision_agent
from agents.vegetation_agent import vegetation_agent
from agents.meta_agent import meta_agent
from agents.climate_agent import climate_agent
from agents.architecture_agent import architecture_agent
from agents.search_agent import search_agent
from agents.synthesizer_agent import synthesizer_agent


def route_to_specialists(state: WorkflowState) -> list[str]:
    """
    Determine which specialist agents to route to based on vision analysis.
    """
    routes = ["synthesizer"]  # Always route to synthesizer
    
    if state.route_vegetation:
        routes.insert(0, "vegetation")
    if state.route_meta:
        routes.insert(0, "meta")
    if state.route_climate:
        routes.insert(0, "climate")
    if state.route_architecture:
        routes.insert(0, "architecture")
    if state.route_search:
        routes.insert(0, "search")
    
    return routes


def build_workflow() -> Any:
    """Build and compile the LangGraph workflow."""
    
    workflow = StateGraph(WorkflowState)
    
    # Add nodes
    workflow.add_node("vision", vision_agent)
    workflow.add_node("vegetation", vegetation_agent)
    workflow.add_node("meta", meta_agent)
    workflow.add_node("climate", climate_agent)
    workflow.add_node("architecture", architecture_agent)
    workflow.add_node("search", search_agent)
    workflow.add_node("synthesizer", synthesizer_agent)
    
    # Define edges
    workflow.add_edge(START, "vision")
    
    # Conditional routing from vision to specialists
    workflow.add_conditional_edges(
        "vision",
        route_to_specialists,
    )
    
    # All specialists route to synthesizer
    workflow.add_edge("vegetation", "synthesizer")
    workflow.add_edge("meta", "synthesizer")
    workflow.add_edge("climate", "synthesizer")
    workflow.add_edge("architecture", "synthesizer")
    workflow.add_edge("search", "synthesizer")
    
    # Synthesizer to end
    workflow.add_edge("synthesizer", END)
    
    # Compile the workflow
    return workflow.compile()


def run_workflow_parallel(state: WorkflowState, executor: ThreadPoolExecutor = None) -> WorkflowState:
    """
    Run the workflow with parallel specialist agent execution.
    """
    if executor is None:
        executor = ThreadPoolExecutor(max_workers=5)
    
    # First, run vision agent
    print("\n" + "="*70)
    print("🚀 WORKFLOW STARTED")
    print("="*70)
    
    state = vision_agent(state)
    
    # Collect specialist tasks
    tasks = []
    if state.route_vegetation:
        tasks.append(("vegetation", vegetation_agent, state))
    if state.route_meta:
        tasks.append(("meta", meta_agent, state))
    if state.route_climate:
        tasks.append(("climate", climate_agent, state))
    if state.route_architecture:
        tasks.append(("architecture", architecture_agent, state))
    if state.route_search:
        tasks.append(("search", search_agent, state))
    
    # Run specialists in parallel
    if tasks:
        print(f"\n⚡ Running {len(tasks)} specialist agents in parallel...")
        results = {}
        
        def run_agent(name, agent_fn, st):
            return name, agent_fn(st.copy_state() if hasattr(st, 'copy_state') else st)
        
        # Use ThreadPoolExecutor for parallel execution
        futures = {
            executor.submit(agent_fn, state): name 
            for name, agent_fn, _ in tasks
        }
        
        for future in futures:
            name = futures[future]
            try:
                result_state = future.result()
                # Merge results back into state
                if name == "vegetation":
                    state.vegetation_analysis = result_state.vegetation_analysis
                elif name == "meta":
                    state.meta_analysis = result_state.meta_analysis
                elif name == "climate":
                    state.climate_analysis = result_state.climate_analysis
                elif name == "architecture":
                    state.architecture_analysis = result_state.architecture_analysis
                elif name == "search":
                    state.search_analysis = result_state.search_analysis
            except Exception as e:
                print(f"❌ Error running {name}: {e}")
                state.error_messages.append(f"{name} error: {e}")
    
    # Finally, run synthesizer
    state = synthesizer_agent(state)
    
    print("\n" + "="*70)
    print("✓ WORKFLOW COMPLETED")
    print("="*70)
    
    return state
