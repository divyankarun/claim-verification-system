from app.models.state import ClaimState
from app.utils.logger import logger

def insurance_type_checker(state: ClaimState) -> ClaimState:
    """
    Node: InsuranceTypeChecker
    Determine if policy is: third_party, own_damage, comprehensive
    (Acts as a passthrough, the conditional checks happen at the Workflow edge level)
    """
    logger.info("---| Entering InsuranceTypeChecker node |---")
    
    ins_type = state.get("insurance_type", "")
    logger.info(f"Policy type confirmed as: {ins_type}")
    
    # The actual immediate rejection (if third-party and own damage claim) 
    # will be handled dynamically in the Workflow's Conditional Edge logic.
    
    return state
