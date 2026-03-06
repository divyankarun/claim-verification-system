from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from enum import Enum
from datetime import datetime

class InsuranceType(str, Enum):
    THIRD_PARTY = "third_party"
    OWN_DAMAGE = "own_damage"
    COMPREHENSIVE = "comprehensive"

class DecisionType(str, Enum):
    APPROVE = "Approve"
    REJECT = "Reject"
    ESCALATE = "Escalate"
    PENDING = "Pending"

class Customer(BaseModel):
    id: str = Field(alias="_id")
    name: str
    email: str
    phone_number: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Vehicle(BaseModel):
    id: str = Field(alias="_id")
    customer_id: str
    registration_no: str
    make: str
    model: str
    year: int
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Policy(BaseModel):
    id: str = Field(alias="_id")
    vehicle_id: str
    policy_number: str
    insurance_type: InsuranceType
    start_date: datetime
    expiry_date: datetime
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ClaimRecord(BaseModel):
    id: str = Field(alias="_id")
    policy_id: str
    
    damage_description: str
    vehicle_photo_path: str
    
    # System outputs post-LangGraph
    detected_plate_text: Optional[str] = None
    plate_verified: bool = False
    plate_match_score: float = 0.0
    
    extracted_damage: Optional[str] = None
    forgery_score: float = 0.0
    fraud_score: float = 0.0
    
    status: DecisionType = DecisionType.PENDING
    reasoning: Optional[str] = None
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
