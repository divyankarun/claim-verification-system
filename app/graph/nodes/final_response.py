import httpx
from app.models.state import ClaimState
from app.utils.logger import logger

OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen3:8b"


def final_response(state: ClaimState) -> ClaimState:
    """
    Node: Final Response Generator
    
    Uses the local Ollama LLM to produce a clear, professional summary explaining
    WHY the claim was Approved, Rejected, or Escalated for human intervention.
    
    Assembles all evidence from previous nodes into a structured prompt.
    """
    logger.info("---| Entering Final Response Node |---")
    
    decision = state.get("decision", "Pending")
    reasoning = state.get("reasoning", "")
    
    # Build the evidence summary from all pipeline data
    evidence = f"""
CLAIM DETAILS:
- Customer: {state.get('customer_name', 'N/A')}
- Vehicle Registration: {state.get('vehicle_registration_no', 'N/A')}
- Claim Type: {state.get('claim_type', 'N/A').replace('_', ' ').title()}
- Damage Description: {state.get('damage_description', 'N/A')}
- Garage Repair Estimate: ₹{state.get('repair_estimate', 0):,.0f}

IDENTITY VERIFICATION:
- Policy Holder Name: {state.get('policy_holder_name', 'N/A')}
- Submitted Name: {state.get('customer_name', 'N/A')}
- Name Match Score: {state.get('name_match_score', 0):.2f}
- Name Verified: {state.get('name_verified', False)}

POLICY VERIFICATION:
- Policy Valid: {state.get('policy_valid', False)}
- Insurance Type: {state.get('insurance_type', 'N/A')}
- IDV (Insured Declared Value): ₹{state.get('idv', 0):,.0f}
- Deductible: ₹{state.get('deductible', 0):,.0f}
- Zero Depreciation Add-on: {state.get('zero_dep_addon', False)}
- Vehicle Year: {state.get('vehicle_year', 'N/A')}

IMAGE ANALYSIS:
- ViT AI Labels: {', '.join(state.get('vit_labels', []))}
- BERT Cross-Match Score: {state.get('cross_match_score', 0):.2f}
- Plate Detected in Photo: {state.get('detected_plate_text', 'N/A')}
- Plate Provided in Claim: {state.get('vehicle_registration_no', 'N/A')}
- Plate Match Score: {state.get('plate_match_score', 0):.2f}
- Plate Verified: {state.get('plate_verified', False)}

IDV EVALUATION:
- Depreciation Applied: {state.get('depreciation_applied', 0)}%
- Approved Amount: ₹{state.get('idv_approved_amount', 0):,.0f}
- IDV Assessment: {state.get('idv_assessment', 'N/A')}

REPAIR ESTIMATE VALIDATION:
- Fair Cost Range: {state.get('estimate_fair_range', 'N/A')}
- Estimate Inflated: {state.get('estimate_inflated', False)}
- Warning: {state.get('estimate_warning', 'None')}

DECISION: {decision}
INTERNAL REASONING: {reasoning}
"""

    prompt = f"""/no_think
You are an insurance claim officer writing a final verdict report.

IMPORTANT FORMAT RULES:
- Start with EXACTLY one line: "DECISION: APPROVED" or "DECISION: REJECTED" or "DECISION: ESCALATED"
- Then a blank line
- Then write a structured report with numbered sections using plain text only
- Do NOT use any markdown formatting (no **, no ##, no *, no _)
- Use simple numbered headings like "1. Verified Information:" 
- Use ₹ for currency
- Keep it factual and concise (3-4 paragraphs max)
- Do not hallucinate — only use the data provided

The report should cover:
1. Verified Information (policy, image, vehicle, identity)
2. Key Findings (IDV evaluation, depreciation, semantic match, any mismatches found)
3. Final Decision and reasoning
4. Escalation/Rejection details (if applicable: what caused it and what human review is needed)

{evidence}

FINAL VERDICT REPORT:"""

    try:
        logger.info(f"Generating final response via Ollama ({OLLAMA_MODEL})...")
        response = httpx.post(OLLAMA_API_URL, json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False
        }, timeout=120.0)
        
        if response.status_code == 200:
            llm_response = response.json().get("response", "").strip()
            logger.info(f"LLM Final Response generated ({len(llm_response)} chars)")
            state["final_response"] = llm_response
        else:
            logger.error(f"Ollama returned {response.status_code}: {response.text}")
            state["final_response"] = _build_fallback_response(state)
            
    except Exception as e:
        logger.error(f"Ollama request failed: {e}. Using rule-based fallback.")
        state["final_response"] = _build_fallback_response(state)
    
    return state


def _build_fallback_response(state: ClaimState) -> str:
    """Rule-based fallback if LLM is unavailable."""
    decision = state.get("decision", "Pending")
    reasoning = state.get("reasoning", "")
    name = state.get("customer_name", "Customer")
    reg = state.get("vehicle_registration_no", "")
    idv_assessment = state.get("idv_assessment", "")
    approved = state.get("idv_approved_amount", 0)
    
    if decision == "Approve":
        return (
            f"APPROVED: The claim for {name} (Vehicle: {reg}) has been verified and approved. "
            f"{idv_assessment} "
            f"The approved settlement amount is ₹{approved:,.0f}. "
            f"Reasoning: {reasoning}"
        )
    elif decision == "Reject":
        return (
            f"REJECTED: The claim for {name} (Vehicle: {reg}) has been rejected. "
            f"Reason: {reasoning}. "
            f"The policyholder may appeal this decision within 30 days by contacting the grievance cell."
        )
    else:
        return (
            f"ESCALATED: The claim for {name} (Vehicle: {reg}) requires human intervention. "
            f"{idv_assessment} "
            f"Reason for escalation: {reasoning}. "
            f"A senior surveyor must review this case before a final settlement can be issued."
        )
