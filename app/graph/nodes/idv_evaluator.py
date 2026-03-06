from app.models.state import ClaimState
from app.utils.logger import logger
from datetime import datetime

# IRDAI Standard Depreciation Schedule for Motor Parts
DEPRECIATION_SCHEDULE = {
    # Vehicle age in years: depreciation percentage on parts
    0: 0,    # Less than 6 months
    1: 5,    # 6 months to 1 year
    2: 10,   # 1-2 years
    3: 15,   # 2-3 years
    4: 25,   # 3-4 years
    5: 30,   # 4-5 years
    6: 40,   # 5-6 years
    7: 50,   # 6+ years
}

def get_depreciation_rate(vehicle_year: int) -> float:
    """Computes depreciation rate based on vehicle age using IRDAI schedule."""
    current_year = datetime.now().year
    age = current_year - vehicle_year
    
    if age <= 0:
        return DEPRECIATION_SCHEDULE[0]
    elif age >= 7:
        return DEPRECIATION_SCHEDULE[7]
    else:
        return DEPRECIATION_SCHEDULE.get(age, 40)


def idv_evaluator(state: ClaimState) -> ClaimState:
    """
    Node: IDV Evaluation Node
    
    Evaluates the claim amount against IDV (Insured Declared Value) for motor insurance.
    
    Logic:
    1. Compute part depreciation based on vehicle age (IRDAI schedule)
    2. If zero_dep_addon → skip depreciation
    3. For partial_damage: check if repair > 75% IDV → constructive total loss
    4. For theft/total_loss: payout = IDV - deductible
    5. For partial: payout = repair_estimate - depreciation_amount - deductible
    """
    logger.info("---| Entering IDV Evaluation Node |---")
    
    claim_type = state.get("claim_type", "partial_damage")
    repair_estimate = float(state.get("repair_estimate", 0))
    idv = float(state.get("idv", 0))
    vehicle_year = int(state.get("vehicle_year", 2020))
    deductible = float(state.get("deductible", 0))
    zero_dep = state.get("zero_dep_addon", False)
    
    # 1. Calculate depreciation
    dep_rate = get_depreciation_rate(vehicle_year)
    
    if zero_dep:
        dep_rate = 0.0
        logger.info("Zero Depreciation add-on active → No depreciation applied.")
    
    state["depreciation_applied"] = dep_rate
    
    # 2. Handle based on claim type
    if claim_type in ("theft", "total_loss"):
        # For theft/total loss: payout = IDV - deductible
        approved = max(idv - deductible, 0)
        state["idv_approved_amount"] = approved
        state["idv_assessment"] = (
            f"{claim_type.replace('_', ' ').title()} claim. "
            f"IDV: ₹{idv:,.0f}, Deductible: ₹{deductible:,.0f}. "
            f"Approved payout: ₹{approved:,.0f}."
        )
        logger.info(f"IDV Assessment [{claim_type}]: Approved=₹{approved:,.0f}")
        
    else:
        # Partial damage
        # Check for constructive total loss (repair > 75% of IDV)
        if idv > 0 and repair_estimate > 0.75 * idv:
            # Constructive Total Loss → treat as total loss
            approved = max(idv - deductible, 0)
            state["idv_approved_amount"] = approved
            state["idv_assessment"] = (
                f"⚠️ CONSTRUCTIVE TOTAL LOSS: Repair estimate ₹{repair_estimate:,.0f} exceeds "
                f"75% of IDV (₹{0.75 * idv:,.0f}). Treated as total loss. "
                f"Approved payout: ₹{approved:,.0f} (IDV - Deductible)."
            )
            logger.warning(f"Constructive Total Loss detected! Repair=₹{repair_estimate:,.0f} > 75% IDV=₹{0.75*idv:,.0f}")
        else:
            # Standard partial damage calculation
            depreciation_amount = repair_estimate * (dep_rate / 100)
            net_claim = repair_estimate - depreciation_amount
            approved = max(net_claim - deductible, 0)
            
            state["idv_approved_amount"] = approved
            state["idv_assessment"] = (
                f"Partial damage claim. Repair estimate: ₹{repair_estimate:,.0f}. "
                f"Depreciation ({dep_rate}%): -₹{depreciation_amount:,.0f}. "
                f"Deductible: -₹{deductible:,.0f}. "
                f"Net approved: ₹{approved:,.0f}."
            )
            logger.info(
                f"IDV Assessment [partial]: Repair=₹{repair_estimate:,.0f}, "
                f"Dep={dep_rate}% (-₹{depreciation_amount:,.0f}), "
                f"Deductible=-₹{deductible:,.0f}, Approved=₹{approved:,.0f}"
            )
    
    return state
