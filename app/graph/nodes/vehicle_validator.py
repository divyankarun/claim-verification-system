from app.models.state import ClaimState
from app.utils.logger import logger
from difflib import SequenceMatcher
import json
import os


def _fuzzy_name_match(name1: str, name2: str) -> float:
    """
    Computes fuzzy similarity between two names.
    Uses both full match and partial (first/last name) matching.
    Returns score between 0.0 and 1.0.
    """
    n1 = name1.strip().lower()
    n2 = name2.strip().lower()
    
    if not n1 or not n2:
        return 0.0
    
    # Exact match
    if n1 == n2:
        return 1.0
    
    # Full string similarity
    full_score = SequenceMatcher(None, n1, n2).ratio()
    
    # Partial match: check if any word from one name appears in the other
    words1 = set(n1.split())
    words2 = set(n2.split())
    common_words = words1 & words2
    partial_score = len(common_words) / max(len(words1), len(words2)) if words1 and words2 else 0.0
    
    # Return the higher of the two scores
    return max(full_score, partial_score)


def vehicle_validator(state: ClaimState) -> ClaimState:
    """
    Node: VehicleValidator
    1. Validate registration exists in the customer/policy JSON database.
    2. Fetch policy details including IDV, deductible, zero-dep addon.
    3. Validate customer name against policy holder name (fuzzy match).
    """
    logger.info("---| Entering VehicleValidator node |---")
    
    reg_no = state.get("vehicle_registration_no", "").strip().replace(" ", "").upper()
    
    # DB LOOKUP: Load customer/policy database
    # __file__ is in app/graph/nodes/ -> go up 3 levels to reach project root
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "insurance_claims_data.json")
    
    if not os.path.exists(db_path):
        logger.error(f"Database not found at {db_path}")
        state["policy_valid"] = False
        return state
        
    try:
        with open(db_path, "r") as f:
            policy_db = json.load(f)
            
        # Search for registration matching (normalized)
        matched_policy = next(
            (item for item in policy_db if item.get("vehicle_registration_no", "").replace(" ", "").upper() == reg_no), 
            None
        )
        
        if matched_policy:
            state["policy_valid"] = True
            state["insurance_type"] = matched_policy.get("insurance_type", "third_party").lower()
            
            # Pull IDV-related fields from policy
            state["idv"] = float(matched_policy.get("idv") or 0)
            state["vehicle_year"] = int(matched_policy.get("vehicle_year", 0))
            state["deductible"] = float(matched_policy.get("deductible") or 0)
            state["zero_dep_addon"] = bool(matched_policy.get("zero_dep_addon", False))
            
            # --- NAME VALIDATION ---
            policy_holder_name = matched_policy.get("customer_name", "")
            submitted_name = state.get("customer_name", "")
            name_score = _fuzzy_name_match(submitted_name, policy_holder_name)
            
            state["policy_holder_name"] = policy_holder_name
            state["name_match_score"] = round(name_score, 2)
            state["name_verified"] = name_score >= 0.6
            
            if state["name_verified"]:
                logger.info(
                    f"Name VERIFIED: Submitted='{submitted_name}', "
                    f"PolicyHolder='{policy_holder_name}', Score={name_score:.2f}"
                )
            else:
                logger.warning(
                    f"Name MISMATCH: Submitted='{submitted_name}', "
                    f"PolicyHolder='{policy_holder_name}', Score={name_score:.2f}"
                )
            
            logger.info(
                f"Validator complete: Valid=True, Type={state['insurance_type']}, "
                f"IDV=₹{state['idv']:,.0f}, Deductible=₹{state['deductible']:,.0f}, "
                f"ZeroDep={state['zero_dep_addon']}, VehicleYear={state['vehicle_year']}"
            )
        else:
            state["policy_valid"] = False
            state["name_verified"] = False
            state["name_match_score"] = 0.0
            state["policy_holder_name"] = ""
            logger.warning(f"Registration Not Found in Policy DB: {reg_no}")
            
    except Exception as e:
        logger.error(f"Error accessing DB: {e}")
        state["policy_valid"] = False
        
    return state
