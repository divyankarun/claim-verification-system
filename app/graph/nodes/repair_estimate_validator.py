from app.models.state import ClaimState
from app.utils.logger import logger

# Damage Severity Tiers with keyword mapping and cost ranges (INR)
SEVERITY_TIERS = {
    "minor": {
        "keywords": {"scratch", "scratched", "chip", "chipped", "paint", "dent", "dented", "mirror", "small"},
        "min_cost": 5000,
        "max_cost": 25000,
    },
    "moderate": {
        "keywords": {"crack", "cracked", "bumper", "headlight", "taillight", "panel", "door", "fender", "broken"},
        "min_cost": 15000,
        "max_cost": 60000,
    },
    "major": {
        "keywords": {"shattered", "crushed", "smashed", "windshield", "collision", "bent", "deployed", "airbag", "wreck"},
        "min_cost": 40000,
        "max_cost": 150000,
    },
    "severe": {
        "keywords": {"flood", "submerged", "fire", "theft", "stolen", "engine", "chassis", "total", "hydrolocked"},
        "min_cost": 100000,
        "max_cost": float("inf"),  # Up to IDV
    },
}

# If estimate exceeds upper bound by more than this %, flag as inflated
INFLATION_TOLERANCE = 0.30  # 30%


def repair_estimate_validator(state: ClaimState) -> ClaimState:
    """
    Node: RepairEstimateValidator
    
    Analyzes the damage description to estimate a fair repair cost range,
    then flags the claim if the user's repair estimate significantly exceeds
    that range — indicating possible cost inflation or fraud.
    """
    logger.info("---| Entering RepairEstimateValidator node |---")
    
    repair_estimate = float(state.get("repair_estimate", 0))
    damage_desc = state.get("damage_description", "").lower()
    idv = float(state.get("idv", 0))
    claim_type = state.get("claim_type", "partial_damage")
    
    # Skip validation for theft/total_loss — those pay IDV directly
    if claim_type in ("theft", "total_loss"):
        state["estimate_fair_range"] = "N/A (theft/total loss)"
        state["estimate_inflated"] = False
        state["estimate_warning"] = ""
        logger.info("Skipping estimate validation for theft/total_loss claim type.")
        return state
    
    # Determine highest matching severity tier
    desc_words = set(damage_desc.split())
    matched_tier = None
    matched_tier_name = "unknown"
    
    # Check tiers from severe → minor (pick the highest matching severity)
    for tier_name in ["severe", "major", "moderate", "minor"]:
        tier = SEVERITY_TIERS[tier_name]
        if desc_words & tier["keywords"]:
            matched_tier = tier
            matched_tier_name = tier_name
            break
    
    # Fallback: if no keywords matched, use moderate as default
    if matched_tier is None:
        matched_tier = SEVERITY_TIERS["moderate"]
        matched_tier_name = "moderate (default)"
        logger.info("No severity keywords matched — defaulting to moderate tier.")
    
    # Cap the upper bound at IDV if available
    max_cost = matched_tier["max_cost"]
    if idv > 0 and max_cost == float("inf"):
        max_cost = idv
    elif idv > 0:
        max_cost = min(max_cost, idv)
    
    min_cost = matched_tier["min_cost"]
    
    fair_range_str = f"₹{min_cost:,.0f} – ₹{max_cost:,.0f}"
    state["estimate_fair_range"] = fair_range_str
    
    logger.info(
        f"Damage severity: {matched_tier_name} | "
        f"Fair range: {fair_range_str} | "
        f"User estimate: ₹{repair_estimate:,.0f}"
    )
    
    # Check for inflation: estimate exceeds upper bound + tolerance
    inflation_threshold = max_cost * (1 + INFLATION_TOLERANCE)
    
    if repair_estimate > inflation_threshold:
        state["estimate_inflated"] = True
        over_amount = repair_estimate - max_cost
        over_pct = (over_amount / max_cost) * 100 if max_cost > 0 else 0
        
        warning = (
            f"⚠️ Repair estimate ₹{repair_estimate:,.0f} exceeds the fair range "
            f"for {matched_tier_name} damage ({fair_range_str}) by ₹{over_amount:,.0f} "
            f"({over_pct:.0f}% over). Possible cost inflation detected."
        )
        state["estimate_warning"] = warning
        logger.warning(f"INFLATED ESTIMATE DETECTED: {warning}")
    else:
        state["estimate_inflated"] = False
        state["estimate_warning"] = ""
        logger.info(f"Repair estimate ₹{repair_estimate:,.0f} is within acceptable range.")
    
    return state
