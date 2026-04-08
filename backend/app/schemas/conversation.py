from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class BusinessSegment(str, Enum):
    INDUSTRIAL = "industrial"
    COMMERCIAL = "commercial"


class ContractStatus(str, Enum):
    EXPIRING = "expiring"
    FIXED_TERM = "fixed_term"
    MONTH_TO_MONTH = "month_to_month"
    NO_CURRENT_PROVIDER = "no_current_provider"


class PriorityTier(str, Enum):
    TIER_1 = "tier_1"
    TIER_2 = "tier_2"
    TIER_3 = "tier_3"


class DialogueState(str, Enum):
    GREETING = "greeting"
    BUSINESS_SEGMENT = "business_segment"
    ANNUAL_USAGE = "annual_usage"
    SQUARE_FOOTAGE = "square_footage"
    CONTRACT_STATUS = "contract_status"
    CONTRACT_EXPIRY = "contract_expiry"
    BUILDING_AGE = "building_age"
    CURRENT_PROVIDER = "current_provider"
    QUALIFICATION = "qualification"
    COMPLETED = "completed"


class Message(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime


class ChatRequest(BaseModel):
    message: str
    session_id: str


class ChatResponse(BaseModel):
    message: str
    session_id: str
    state: DialogueState
    is_completed: bool = False
    qualification_result: Optional[Dict[str, Any]] = None


class LeadData(BaseModel):
    business_segment: Optional[BusinessSegment] = None
    annual_usage_mwh: Optional[int] = None
    square_footage: Optional[int] = None
    contract_status: Optional[ContractStatus] = None
    contract_expiry_months: Optional[int] = None
    building_age_years: Optional[int] = None
    has_current_provider: Optional[bool] = None
    company_name: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None


class QualificationResult(BaseModel):
    priority_tier: PriorityTier
    score: int
    reasoning: str
    lead_data: LeadData
