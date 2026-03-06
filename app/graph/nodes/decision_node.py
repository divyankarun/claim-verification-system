from app.models.state import ClaimState
from app.utils.logger import logger

def decision_node(state: ClaimState) -> ClaimState:
    """
    Node: DecisionNode
    Only runs AFTER name + plate have already been verified (early rejections handled by workflow router).
    
    Rules:
    1. Damage description inconsistent → Reject
    2. Constructive total loss → Escalate
    3. Inflated repair estimate → Escalate
    4. All passed → Approve
    """
    logger.info("---| Entering DecisionNode |---")
    
    match_score = state.get("cross_match_score", 1.0)
    idv_assessment = state.get("idv_assessment", "")
    idv_approved = state.get("idv_approved_amount", 0)
    
    reasons = []
    
    # 1. Damage description inconsistent → Reject
    if match_score < 0.40:
        state["decision"] = "Reject"
        reasons.append(
            f"Damage description inconsistent with photo: Image analysis does not match "
            f"the claimed damage (Similarity: {match_score:.2f}). Claim rejected."
        )
        state["reasoning"] = " | ".join(reasons)
        logger.warning(f"DECISION: {state['decision']} | {state['reasoning']}")
        return state
    
    # 2. Constructive total loss → Escalate
    if "CONSTRUCTIVE TOTAL LOSS" in idv_assessment.upper():
        state["decision"] = "Escalate"
        reasons.append(f"Constructive total loss detected — requires surveyor review.")
        reasons.append(f"{idv_assessment}")
        state["reasoning"] = " | ".join(reasons)
        logger.warning(f"DECISION: {state['decision']} | {state['reasoning']}")
        return state
    
    # 3. Inflated repair estimate → Escalate
    if state.get("estimate_inflated", False):
        state["decision"] = "Escalate"
        reasons.append(state.get("estimate_warning", "Repair estimate appears inflated."))
        reasons.append(f"Fair range: {state.get('estimate_fair_range', 'N/A')}")
        reasons.append(f"{idv_assessment}")
        state["reasoning"] = " | ".join(reasons)
        logger.warning(f"DECISION: {state['decision']} | {state['reasoning']}")
        return state
    
    # 4. All checks passed → Approve
    state["decision"] = "Approve"
    reasons.append(
        f"Claim verified. Image analysis consistent (Similarity: {match_score:.2f})."
    )
    reasons.append(f"{idv_assessment}")
    reasons.append(f"Approved Amount: ₹{idv_approved:,.0f}")
    state["reasoning"] = " | ".join(reasons)
    
    logger.info(f"DECISION: {state['decision']} | {state['reasoning']}")
    return state
