from typing import Dict, Any, Optional, List
from enum import Enum
from app.schemas.conversation import (
    BusinessSegment, 
    ContractStatus, 
    PriorityTier, 
    DialogueState,
    LeadData,
    QualificationResult
)


class QualificationEngine:
    """
    Implements the qualification matrix logic with fallback strategies.
    """
    
    def __init__(self):
        self.qualification_matrix = self._build_qualification_matrix()
    
    def _build_qualification_matrix(self) -> Dict[str, Any]:
        """
        Define the qualification matrix based on the requirements.
        """
        return {
            # Tier 1 (Instant Priority) rules
            "tier_1_rules": [
                {
                    "condition": lambda data: (
                        data.get("business_segment") == BusinessSegment.INDUSTRIAL and
                        data.get("annual_usage_mwh", 0) > 500 and
                        data.get("contract_status") == ContractStatus.EXPIRING and
                        data.get("contract_expiry_months", 999) < 6
                    ),
                    "reasoning": "Industrial client with high usage (>500 MWh) and contract expiring in < 6 months"
                },
                {
                    "condition": lambda data: (
                        data.get("business_segment") == BusinessSegment.COMMERCIAL and
                        data.get("annual_usage_mwh", 0) > 50 and
                        data.get("contract_status") == ContractStatus.MONTH_TO_MONTH
                    ),
                    "reasoning": "Commercial client with moderate usage (>50 MWh) on month-to-month contract"
                },
                {
                    "condition": lambda data: (
                        data.get("contract_status") == ContractStatus.NO_CURRENT_PROVIDER
                    ),
                    "reasoning": "No current energy provider - immediate opportunity"
                }
            ],
            # Tier 2 (Follow-up) rules
            "tier_2_rules": [
                {
                    "condition": lambda data: (
                        data.get("business_segment") == BusinessSegment.INDUSTRIAL and
                        100 <= data.get("annual_usage_mwh", 0) <= 500 and
                        data.get("contract_status") == ContractStatus.EXPIRING and
                        data.get("contract_expiry_months", 999) < 12 and
                        data.get("building_age_years", 999) < 5
                    ),
                    "reasoning": "Industrial client with moderate usage (100-500 MWh) and contract expiring in < 12 months, newer building"
                },
                {
                    "condition": lambda data: (
                        data.get("business_segment") == BusinessSegment.COMMERCIAL and
                        20 <= data.get("annual_usage_mwh", 0) <= 50 and
                        data.get("contract_status") == ContractStatus.FIXED_TERM and
                        data.get("building_age_years", 999) < 2
                    ),
                    "reasoning": "Commercial client with lower usage (20-50 MWh) on fixed term, very new building"
                }
            ],
            # Tier 3 (Nurture) rules
            "tier_3_rules": [
                {
                    "condition": lambda data: True,  # Catch-all
                    "reasoning": "Does not meet immediate priority criteria - nurture for future opportunity"
                }
            ]
        }
    
    def estimate_usage_from_square_footage(self, square_footage: int, business_segment: BusinessSegment) -> int:
        """
        Estimate annual usage in MWh based on square footage and business segment.
        """
        if business_segment == BusinessSegment.INDUSTRIAL:
            # Industrial: ~15 kWh per sq ft per year
            kwh_per_sq_ft = 15
        else:  # Commercial
            # Commercial: ~10 kWh per sq ft per year
            kwh_per_sq_ft = 10
        
        total_kwh = square_footage * kwh_per_sq_ft
        return total_kwh // 1000  # Convert to MWh
    
    def qualify_lead(self, lead_data: LeadData) -> QualificationResult:
        """
        Qualify a lead based on the collected data.
        """
        # Convert to dict for easier processing
        data_dict = lead_data.model_dump()
        
        # Apply fallback logic if needed
        if not data_dict.get("annual_usage_mwh") and data_dict.get("square_footage"):
            estimated_usage = self.estimate_usage_from_square_footage(
                data_dict["square_footage"], 
                data_dict.get("business_segment")
            )
            data_dict["annual_usage_mwh"] = estimated_usage
        
        # Check Tier 1 rules first
        for rule in self.qualification_matrix["tier_1_rules"]:
            if rule["condition"](data_dict):
                return QualificationResult(
                    priority_tier=PriorityTier.TIER_1,
                    score=90,
                    reasoning=rule["reasoning"],
                    lead_data=lead_data
                )
        
        # Check Tier 2 rules
        for rule in self.qualification_matrix["tier_2_rules"]:
            if rule["condition"](data_dict):
                return QualificationResult(
                    priority_tier=PriorityTier.TIER_2,
                    score=70,
                    reasoning=rule["reasoning"],
                    lead_data=lead_data
                )
        
        # Default to Tier 3
        tier_3_rule = self.qualification_matrix["tier_3_rules"][0]
        return QualificationResult(
            priority_tier=PriorityTier.TIER_3,
            score=40,
            reasoning=tier_3_rule["reasoning"],
            lead_data=lead_data
        )
    
    def get_next_required_field(self, lead_data: LeadData, current_state: DialogueState) -> Optional[DialogueState]:
        """
        Determine the next field to collect based on current state and available data.
        """
        data_dict = lead_data.model_dump()
        
        # Define the order of data collection
        field_order = [
            DialogueState.BUSINESS_SEGMENT,
            DialogueState.ANNUAL_USAGE,
            DialogueState.CONTRACT_STATUS,
            DialogueState.CURRENT_PROVIDER,
            DialogueState.BUILDING_AGE,
        ]
        
        # Find the first missing required field
        for field in field_order:
            if field == DialogueState.BUSINESS_SEGMENT and not data_dict.get("business_segment"):
                return field
            elif field == DialogueState.ANNUAL_USAGE and not data_dict.get("annual_usage_mwh"):
                # Check if we can use square footage as fallback
                if not data_dict.get("square_footage"):
                    return field
            elif field == DialogueState.CONTRACT_STATUS and not data_dict.get("contract_status"):
                return field
            elif field == DialogueState.CURRENT_PROVIDER and data_dict.get("contract_status") != ContractStatus.NO_CURRENT_PROVIDER and not data_dict.get("has_current_provider"):
                return field
            elif field == DialogueState.BUILDING_AGE and not data_dict.get("building_age_years"):
                return field
        
        return None  # All required fields collected
