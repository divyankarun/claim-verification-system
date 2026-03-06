from langgraph.graph import StateGraph, END
from app.models.state import ClaimState

# Nodes
from app.graph.nodes.vision_analyzer import vision_analyzer
from app.graph.nodes.vehicle_validator import vehicle_validator
from app.graph.nodes.damage_analyzer import damage_analyzer
from app.graph.nodes.insurance_type_checker import insurance_type_checker
from app.graph.nodes.policy_coverage_analyzer import policy_coverage_analyzer
from app.graph.nodes.idv_evaluator import idv_evaluator
from app.graph.nodes.repair_estimate_validator import repair_estimate_validator
from app.graph.nodes.decision_node import decision_node
from app.graph.nodes.final_response import final_response

from app.utils.logger import logger


def route_after_identity_check(state: ClaimState) -> str:
    """
    Conditional Edge: After name + plate check.
    If name doesn't match OR plate doesn't match (< 70%) → reject early → final_response.
    Otherwise continue to damage analysis.
    """
    name_verified = state.get("name_verified", True)
    plate_verified = state.get("plate_verified", True)
    detected_plate = state.get("detected_plate_text", "")
    plate_score = state.get("plate_match_score", 1.0)
    policy_valid = state.get("policy_valid", False)

    # Policy not found
    if not policy_valid:
        state["decision"] = "Reject"
        state["reasoning"] = "Policy not found in the database or has expired."
        logger.warning(f"EARLY REJECT: {state['reasoning']}")
        return "final_response"

    # Name mismatch
    if not name_verified:
        submitted = state.get("customer_name", "")
        holder = state.get("policy_holder_name", "")
        score = state.get("name_match_score", 0)
        state["decision"] = "Reject"
        state["reasoning"] = (
            f"Name mismatch: Submitted name '{submitted}' does not match "
            f"policy holder '{holder}' (Match score: {score:.2f}). Claim rejected."
        )
        logger.warning(f"EARLY REJECT: {state['reasoning']}")
        return "final_response"

    # Plate mismatch (< 70%)
    if not plate_verified and detected_plate and plate_score < 0.70:
        provided = state.get("vehicle_registration_no", "")
        state["decision"] = "Reject"
        state["reasoning"] = (
            f"Number plate mismatch: Photo shows '{detected_plate}' but claim "
            f"registration is '{provided}' (Match score: {plate_score:.2f}). "
            f"Vehicle in photo does not match the claimed vehicle."
        )
        logger.warning(f"EARLY REJECT: {state['reasoning']}")
        return "final_response"

    # Both passed → continue to damage analysis
    logger.info("Identity check PASSED (name + plate verified). Proceeding to damage analysis.")
    return "damage_analyzer"


def route_after_insurance_checker(state: ClaimState) -> str:
    """
    Conditional Edge: Routes to final_response if third-party and claiming own damage.
    """
    ins_type = state.get("insurance_type", "")
    damage_desc = state.get("damage_description", "").lower()
    
    is_own_damage_claim = any(x in damage_desc for x in ["dent", "scratch", "broken windshield", "bump"])
    
    if ins_type == "third_party" and is_own_damage_claim:
        state["decision"] = "Reject"
        state["reasoning"] = f"Own-vehicle damage (dent/scratch/bump) is not covered under a Third-Party only policy."
        logger.warning(f"EARLY REJECT: {state['reasoning']}")
        return "final_response"
        
    return "policy_coverage_analyzer"


def build_graph():
    """
    Builds the LangGraph StateGraph.
    
    Flow:
      vision_analyzer (OCR plate) → vehicle_validator (name + plate check)
        → IF name/plate FAIL → final_response (reject, skip everything else)
        → IF PASS → damage_analyzer (ViT + BERT) → insurance_type_checker
          → policy_coverage → idv_evaluator → repair_estimate_validator
          → decision_node → final_response
    """
    logger.info("Initializing LangGraph Workflow...")
    
    workflow = StateGraph(ClaimState)
    
    # 1. Add all nodes
    workflow.add_node("vision_analyzer", vision_analyzer)       # OCR plate only
    workflow.add_node("vehicle_validator", vehicle_validator)    # Name match + policy lookup
    workflow.add_node("damage_analyzer", damage_analyzer)       # ViT + BERT (expensive)
    workflow.add_node("insurance_type_checker", insurance_type_checker)
    workflow.add_node("policy_coverage_analyzer", policy_coverage_analyzer)
    workflow.add_node("idv_evaluator", idv_evaluator)
    workflow.add_node("repair_estimate_validator", repair_estimate_validator)
    workflow.add_node("decision_node", decision_node)
    workflow.add_node("final_response", final_response)
    
    # 2. Entry: OCR plate detection first
    workflow.set_entry_point("vision_analyzer")
    workflow.add_edge("vision_analyzer", "vehicle_validator")
    
    # 3. After name + plate check: reject early or continue
    workflow.add_conditional_edges(
        "vehicle_validator",
        route_after_identity_check,
        {
            "final_response": "final_response",
            "damage_analyzer": "damage_analyzer"
        }
    )
    
    # 4. After damage analysis → insurance type check
    workflow.add_edge("damage_analyzer", "insurance_type_checker")
    
    # 5. Insurance type check (third-party own damage rejection)
    workflow.add_conditional_edges(
        "insurance_type_checker",
        route_after_insurance_checker,
        {
            "policy_coverage_analyzer": "policy_coverage_analyzer",
            "final_response": "final_response"
        }
    )
    
    # 6. Linear flow: coverage → IDV → estimate → decision → final → END
    workflow.add_edge("policy_coverage_analyzer", "idv_evaluator")
    workflow.add_edge("idv_evaluator", "repair_estimate_validator")
    workflow.add_edge("repair_estimate_validator", "decision_node")
    workflow.add_edge("decision_node", "final_response")
    workflow.add_edge("final_response", END)
    
    return workflow.compile()

# Instantiate the compiled graph
claim_graph_app = build_graph()
