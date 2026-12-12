"""The full pipeline as a LangGraph workflow:
extract profile -> generate billing -> analyze and recommend."""
from typing import Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from src.billing_generator import generate_billing
from src.json_llm import LLMOutputError
from src.profile_extractor import extract_profile
from src.recommender import run_cost_analysis
from src.schemas import BillingRecord, CostOptimizationReport, ProjectProfile

# Errors we expect and want to show the user as a clean message
EXPECTED_ERRORS = (LLMOutputError, FileNotFoundError, ValueError)


class PipelineState(TypedDict, total=False):
    """The shared 'notebook' that every node reads from and writes to."""
    provider: Optional[str]              # input: aws / azure / gcp (None = auto-detect)
    profile: ProjectProfile              # written by node 1
    records: list[BillingRecord]         # written by node 2
    report: CostOptimizationReport       # written by node 3
    error: Optional[str]                 # set by any node that fails


# ------------------------------------------------------------------ nodes
# Each node returns only the keys it wants to update in the state.

def extract_profile_node(state: PipelineState) -> dict:
    print("[1/3] Extracting project profile...")
    try:
        return {"profile": extract_profile()}
    except EXPECTED_ERRORS as exc:
        return {"error": f"Profile extraction failed: {exc}"}


def generate_billing_node(state: PipelineState) -> dict:
    print("[2/3] Generating synthetic billing...")
    try:
        records = generate_billing(state["profile"], state.get("provider"))
        return {"records": records}
    except EXPECTED_ERRORS as exc:
        return {"error": f"Billing generation failed: {exc}"}


def analyze_node(state: PipelineState) -> dict:
    print("[3/3] Analyzing costs and writing recommendations...")
    try:
        report = run_cost_analysis(state["profile"], state["records"])
        return {"report": report}
    except EXPECTED_ERRORS as exc:
        return {"error": f"Cost analysis failed: {exc}"}


# ---------------------------------------------------------------- routing
def _continue_or_stop(next_node: str):
    """Build a router: go to `next_node`, unless a node has set an error."""
    def route(state: PipelineState) -> str:
        return END if state.get("error") else next_node
    return route


# ------------------------------------------------------------------ graph
def build_graph():
    graph = StateGraph(PipelineState)

    graph.add_node("extract_profile", extract_profile_node)
    graph.add_node("generate_billing", generate_billing_node)
    graph.add_node("analyze", analyze_node)

    graph.add_edge(START, "extract_profile")
    graph.add_conditional_edges(
        "extract_profile", _continue_or_stop("generate_billing"),
        {"generate_billing": "generate_billing", END: END},
    )
    graph.add_conditional_edges(
        "generate_billing", _continue_or_stop("analyze"),
        {"analyze": "analyze", END: END},
    )
    graph.add_edge("analyze", END)

    return graph.compile()


_app = build_graph()  # built once, reused for every run


def run_pipeline(provider: Optional[str] = None) -> PipelineState:
    """Run the full analysis. The returned state has either 'report' or 'error'."""
    return _app.invoke({"provider": provider})