"""State management for the workflow."""
from typing import Annotated, Optional, Any
from dataclasses import dataclass, field
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
import json


@dataclass
class WorkflowState:
    """State dictionary for the LangGraph workflow."""
    
    # Input
    messages: Annotated[list[BaseMessage], add_messages] = field(default_factory=list)
    image_base64: Optional[str] = None
    
    # Vision Agent Output
    vision_analysis: Optional[str] = None
    confidence_summary: Optional[str] = None
    raw_summary: Optional[str] = None
    high_diagnostic_features: list[str] = field(default_factory=list)
    
    # Targeted signals for specialist agents
    vegetation_signal: Optional[str] = None
    meta_signal: Optional[str] = None
    climate_signal: Optional[str] = None
    architecture_signal: Optional[str] = None
    search_signal: Optional[str] = None
    
    # Routing decisions
    route_vegetation: bool = False
    route_meta: bool = False
    route_climate: bool = False
    route_architecture: bool = False
    route_search: bool = False
    
    # Specialist Agent Outputs
    vegetation_analysis: Optional[str] = None
    meta_analysis: Optional[str] = None
    climate_analysis: Optional[str] = None
    architecture_analysis: Optional[str] = None
    search_analysis: Optional[str] = None
    
    # Final Output
    final_synthesis: Optional[str] = None
    result_json: Optional[dict] = None
    
    # Metadata
    error_messages: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Convert state to dictionary."""
        return {
            "messages": self.messages,
            "image_base64": self.image_base64,
            "vision_analysis": self.vision_analysis,
            "route_vegetation": self.route_vegetation,
            "route_meta": self.route_meta,
            "route_climate": self.route_climate,
            "route_architecture": self.route_architecture,
            "route_search": self.route_search,
            "vegetation_analysis": self.vegetation_analysis,
            "meta_analysis": self.meta_analysis,
            "climate_analysis": self.climate_analysis,
            "architecture_analysis": self.architecture_analysis,
            "search_analysis": self.search_analysis,
            "final_synthesis": self.final_synthesis,
            "result_json": self.result_json,
            "error_messages": self.error_messages,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "WorkflowState":
        """Create state from dictionary."""
        # Filter out keys that aren't in the dataclass
        fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered_data = {k: v for k, v in data.items() if k in fields}
        return cls(**filtered_data)
