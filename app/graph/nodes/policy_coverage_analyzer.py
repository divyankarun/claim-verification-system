from app.models.state import ClaimState
from app.services.embedding_service import EmbeddingService
from app.utils.logger import logger

def policy_coverage_analyzer(state: ClaimState) -> ClaimState:
    """
    Node: PolicyCoverageAnalyzer
    Use vector DB to match damage against coverage clauses.
    """
    logger.info("---| Entering PolicyCoverageAnalyzer node |---")
    
    damage_desc = state.get("damage_description", "")
    ins_type = state.get("insurance_type")
    
    # Mock Policy Coverage Clauses Document Based on Insurance Type
    coverage_documents = {
        "third_party": "Covers damage to other vehicles, property, or individuals. Does not cover own vehicle damage.",
        "own_damage": "Covers accidental damage, fire, and theft. Excludes third party liability.",
        "comprehensive": "Covers personal injuries, damage to other vehicles, own accidental damage, fire, and theft."
    }
    
    policy_doc = coverage_documents.get(ins_type, "")
    
    # Calculate similarity score to see if damage matches policy coverage context
    similarity = EmbeddingService.calculate_similarity(damage_desc, policy_doc)
    
    logger.info(f"Coverage Semantic Match Score: {similarity:.2f}")
    
    # Add flag if claim seems disjointed from policy coverage
    if similarity < 0.15 and ins_type != "comprehensive":
        logger.warning(f"Damage description '{damage_desc[:20]}...' poorly matches {ins_type} policy.")
    
    # This is highly experimental, so we just log the output for now and don't strictly deny.
    return state
