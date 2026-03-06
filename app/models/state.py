from typing import TypedDict, List, Dict, Any, Optional

class ClaimState(TypedDict):
    """
    The state shared between LangGraph nodes during the claim verification workflow.
    This will be populated sequentially as nodes execute.
    """
    # 1. Initial Input Data (from service centre employee)
    customer_name: str
    vehicle_registration_no: str
    vehicle_photo_path: str  # Temp path where uploaded image was saved
    damage_description: str
    claim_type: str  # "partial_damage", "theft", "total_loss"
    repair_estimate: float  # Garage estimate amount (INR)
    
    # 2. Vision & OCR Outputs
    detected_plate_text: str
    plate_verified: bool
    plate_match_score: float
    
    # 3. Policy Lookup Results (from DB)
    insurance_type: str  # third_party, own_damage, comprehensive
    policy_valid: bool
    name_verified: bool  # Whether customer name matches policy holder
    name_match_score: float  # Fuzzy match score (0.0 - 1.0)
    policy_holder_name: str  # Name from policy DB for comparison
    idv: float  # Insured Declared Value from policy
    vehicle_year: int  # From policy DB
    deductible: float  # From policy DB
    zero_dep_addon: bool  # From policy DB
    
    # 4. Image Analytics (ViT + BERT Cross Check)
    vit_labels: List[str]
    cross_match_score: float
    
    # 5. IDV Evaluation Outputs
    depreciation_applied: float  # Percentage of depreciation
    idv_approved_amount: float  # Final computed approved amount
    idv_assessment: str  # Summary of IDV evaluation
    
    # 6. Repair Estimate Validation
    estimate_fair_range: str  # Computed fair cost range (e.g., "₹15,000 – ₹60,000")
    estimate_inflated: bool  # Whether estimate exceeds fair range
    estimate_warning: str  # Warning message if inflated
    
    # 7. Final Decision & Orchestration Outputs
    decision: str  # Approve, Reject, Escalate
    reasoning: str
    final_response: str  # LLM-generated professional verdict report
