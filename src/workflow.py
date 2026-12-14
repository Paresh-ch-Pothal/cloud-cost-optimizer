# Here the whole workflow that is user text -> profile --> billing records --> analysis --> recommendations --> summary
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from src.llm import LLMError
from src.extract_profile import extract_profile 
from src.billing_record import generate_billing
from src.recommend_analyzer import run_cost_analysis


KNOWN_ERRORS = (LLMError, FileNotFoundError, ValueError)

class CostOptimizeState(TypedDict, total=False):
    provider: str     # input from the user: aws / azure / gcp (empty = auto-detect)
    profile: object   
    records: list     
    report: object    
    error: str 


def get_profile(state):
    print("[1/3] Extracting project profile...")
    try:
        return {'profile':extract_profile()}
    except KNOWN_ERRORS as error:
        return {"error": f"Profile step failed: {error}"}

def make_billing(state):
    print("[2/3] Generating synthetic billing...")
    try:
        records = generate_billing(state["profile"], state.get("provider"))
        return {"records": records}
    except KNOWN_ERRORS as error:
        return {"error": f"Billing step failed: {error}"}

def analyze(state):
    print("[3/3] Analyzing costs and writing recommendations...")
    try:
        report = run_cost_analysis(state["profile"], state["records"])
        return {"report": report}
    except KNOWN_ERRORS as error:
        return {"error": f"Analysis step failed: {error}"}

def after_profile(state):
    return "stop" if state.get("error") else "continue"

def after_billing(state):
    return "stop" if state.get("error") else "continue"


graph = StateGraph(CostOptimizeState)

graph.add_node("get_profile",get_profile)
graph.add_node("make_billing",make_billing)
graph.add_node("analyze",analyze)

graph.add_edge(START,'get_profile')
graph.add_conditional_edges("get_profile",after_profile,{"continue":"make_billing","stop":END})
graph.add_conditional_edges("make_billing", after_billing, {"continue": "analyze", "stop": END})

graph.add_edge("analyze",END)

app = graph.compile()


def run_pipeline(provider=None):
    return app.invoke({'provider':provider})
