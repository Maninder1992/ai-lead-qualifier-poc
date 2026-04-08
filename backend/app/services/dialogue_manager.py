from typing import Dict, Any, Optional, List
from enum import Enum
from datetime import datetime
import json
import structlog
from app.schemas.conversation import (
    DialogueState, 
    LeadData, 
    Message,
    BusinessSegment,
    ContractStatus
)

logger = structlog.get_logger()


class DialogueManager:
    """
    Manages the conversation flow and state transitions.
    """
    
    def __init__(self):
        self.state_handlers = {
            DialogueState.GREETING: self._handle_greeting,
            DialogueState.BUSINESS_SEGMENT: self._handle_business_segment,
            DialogueState.ANNUAL_USAGE: self._handle_annual_usage,
            DialogueState.SQUARE_FOOTAGE: self._handle_square_footage,
            DialogueState.CONTRACT_STATUS: self._handle_contract_status,
            DialogueState.CONTRACT_EXPIRY: self._handle_contract_expiry,
            DialogueState.BUILDING_AGE: self._handle_building_age,
            DialogueState.CURRENT_PROVIDER: self._handle_current_provider,
            DialogueState.QUALIFICATION: self._handle_qualification,
            DialogueState.COMPLETED: self._handle_completed,
        }
    
    def process_message(
        self, 
        message: str, 
        current_state: DialogueState, 
        lead_data: LeadData,
        dialogue_history: List[Dict[str, Any]]
    ) -> tuple[str, DialogueState, LeadData]:
        """
        Process a user message and return the assistant response, next state, and updated lead data.
        """
        # Add user message to history
        dialogue_history.append({
            "role": "user",
            "content": message,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Get the appropriate handler
        handler = self.state_handlers.get(current_state, self._handle_default)
        
        # Process the message
        response, next_state, updated_lead_data = handler(message, lead_data, dialogue_history)
        
        # Add assistant response to history
        dialogue_history.append({
            "role": "assistant",
            "content": response,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        logger.info("Message processed", 
                   current_state=current_state, 
                   next_state=next_state,
                   message_length=len(message))
        
        return response, next_state, updated_lead_data
    
    def _handle_greeting(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle the greeting state.
        """
        response = (
            "Hello! I'm here to help you find the best energy solution for your business. "
            "To get started, could you tell me what type of business you have - industrial or commercial?"
        )
        return response, DialogueState.BUSINESS_SEGMENT, lead_data
    
    def _handle_business_segment(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle business segment collection.
        """
        message_lower = message.lower()
        
        if "industrial" in message_lower:
            lead_data.business_segment = BusinessSegment.INDUSTRIAL
            response = (
                "Great! An industrial operation. Now, to understand your energy needs better, "
                "could you tell me your annual electricity usage in megawatt-hours (MWh)? "
                "If you're not sure, I can help estimate it from your facility size."
            )
            return response, DialogueState.ANNUAL_USAGE, lead_data
        elif "commercial" in message_lower:
            lead_data.business_segment = BusinessSegment.COMMERCIAL
            response = (
                "Perfect! A commercial operation. To understand your energy needs better, "
                "could you tell me your annual electricity usage in megawatt-hours (MWh)? "
                "If you're not sure, I can help estimate it from your facility size."
            )
            return response, DialogueState.ANNUAL_USAGE, lead_data
        else:
            response = (
                "I need to know if your business is industrial or commercial to provide the best service. "
                "Could you please clarify which category your business falls into?"
            )
            return response, DialogueState.BUSINESS_SEGMENT, lead_data
    
    def _handle_annual_usage(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle annual usage collection with fallback to square footage.
        """
        # Try to extract a number from the message
        import re
        numbers = re.findall(r'\d+', message)
        
        if numbers:
            try:
                usage_mwh = int(numbers[0])
                lead_data.annual_usage_mwh = usage_mwh
                
                response = (
                    f"Thank you! With {usage_mwh} MWh annual usage, that's helpful information. "
                    "Now, could you tell me about your current energy contract status? "
                    "Are you expiring soon, on a fixed term, month-to-month, or do you not have a current provider?"
                )
                return response, DialogueState.CONTRACT_STATUS, lead_data
            except ValueError:
                pass
        
        # Check if user doesn't know their usage
        if any(word in message.lower() for word in ["don't know", "not sure", "unsure", "no idea"]):
            response = (
                "No problem! I can help estimate your usage. "
                "Could you tell me the total square footage of your facility?"
            )
            return response, DialogueState.SQUARE_FOOTAGE, lead_data
        
        # If we can't extract a number and they didn't say they don't know
        response = (
            "I'm looking for your annual electricity usage in MWh (megawatt-hours). "
            "Could you provide that number, or if you're not sure, just let me know and I can help estimate it?"
        )
        return response, DialogueState.ANNUAL_USAGE, lead_data
    
    def _handle_square_footage(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle square footage collection for usage estimation.
        """
        import re
        numbers = re.findall(r'\d+', message)
        
        if numbers:
            try:
                square_footage = int(numbers[0])
                lead_data.square_footage = square_footage
                
                # Estimate usage
                if lead_data.business_segment == BusinessSegment.INDUSTRIAL:
                    estimated_usage = square_footage * 15 // 1000  # 15 kWh/sq ft/year
                else:
                    estimated_usage = square_footage * 10 // 1000  # 10 kWh/sq ft/year
                
                lead_data.annual_usage_mwh = estimated_usage
                
                response = (
                    f"Based on {square_footage} square feet, I estimate your annual usage around {estimated_usage} MWh. "
                    "Now, could you tell me about your current energy contract status? "
                    "Are you expiring soon, on a fixed term, month-to-month, or do you not have a current provider?"
                )
                return response, DialogueState.CONTRACT_STATUS, lead_data
            except ValueError:
                pass
        
        response = (
            "I need the square footage to estimate your energy usage. "
            "Could you provide the total square footage of your facility?"
        )
        return response, DialogueState.SQUARE_FOOTAGE, lead_data
    
    def _handle_contract_status(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle contract status collection.
        """
        message_lower = message.lower()
        
        if any(word in message_lower for word in ["expiring", "expire", "ending", "renewing"]):
            lead_data.contract_status = ContractStatus.EXPIRING
            response = (
                "I see your contract is expiring. How many months until it expires? "
                "This helps me understand the urgency."
            )
            return response, DialogueState.CONTRACT_EXPIRY, lead_data
        elif any(word in message_lower for word in ["fixed", "term", "contracted"]):
            lead_data.contract_status = ContractStatus.FIXED_TERM
            response = (
                "Got it, you're on a fixed term contract. Do you currently have an energy provider?"
            )
            return response, DialogueState.CURRENT_PROVIDER, lead_data
        elif any(word in message_lower for word in ["month", "monthly", "m2m", "month-to-month"]):
            lead_data.contract_status = ContractStatus.MONTH_TO_MONTH
            response = (
                "Month-to-month gives you flexibility. Do you currently have an energy provider?"
            )
            return response, DialogueState.CURRENT_PROVIDER, lead_data
        elif any(word in message_lower for word in ["no provider", "none", "no current", "without"]):
            lead_data.contract_status = ContractStatus.NO_CURRENT_PROVIDER
            lead_data.has_current_provider = False
            response = (
                "Perfect! You don't have a current provider, which gives us great options. "
                "Just one more question - how old is your building?"
            )
            return response, DialogueState.BUILDING_AGE, lead_data
        else:
            response = (
                "I need to understand your contract situation. Are you: "
                "1) Expiring soon, 2) On a fixed term, 3) Month-to-month, or 4) No current provider?"
            )
            return response, DialogueState.CONTRACT_STATUS, lead_data
    
    def _handle_contract_expiry(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle contract expiry timing.
        """
        import re
        numbers = re.findall(r'\d+', message)
        
        if numbers:
            try:
                months = int(numbers[0])
                lead_data.contract_expiry_months = months
                
                response = (
                    f"Got it - {months} months until expiry. "
                    "Do you currently have an energy provider?"
                )
                return response, DialogueState.CURRENT_PROVIDER, lead_data
            except ValueError:
                pass
        
        response = (
            "How many months until your contract expires? "
            "Please provide the number of months."
        )
        return response, DialogueState.CONTRACT_EXPIRY, lead_data
    
    def _handle_current_provider(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle current provider information.
        """
        message_lower = message.lower()
        
        if any(word in message_lower for word in ["yes", "have", "currently", "existing"]):
            lead_data.has_current_provider = True
            response = (
                "Thanks for letting me know. Just one more question - "
                "how old is your building?"
            )
            return response, DialogueState.BUILDING_AGE, lead_data
        elif any(word in message_lower for word in ["no", "none", "without"]):
            lead_data.has_current_provider = False
            response = (
                "Thanks for clarifying. Just one more question - "
                "how old is your building?"
            )
            return response, DialogueState.BUILDING_AGE, lead_data
        else:
            response = (
                "Do you currently have an energy provider? "
                "Please answer yes or no."
            )
            return response, DialogueState.CURRENT_PROVIDER, lead_data
    
    def _handle_building_age(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle building age collection.
        """
        import re
        numbers = re.findall(r'\d+', message)
        
        if numbers:
            try:
                age = int(numbers[0])
                lead_data.building_age_years = age
                
                response = (
                    "Perfect! I have all the information I need. "
                    "Let me analyze your profile and determine the best approach for your energy needs..."
                )
                return response, DialogueState.QUALIFICATION, lead_data
            except ValueError:
                pass
        
        response = (
            "How old is your building in years? "
            "Please provide the number of years."
        )
        return response, DialogueState.BUILDING_AGE, lead_data
    
    def _handle_qualification(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle the qualification process (this is typically triggered automatically).
        """
        response = "I'm processing your qualification..."
        return response, DialogueState.COMPLETED, lead_data
    
    def _handle_completed(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Handle completed state.
        """
        response = (
            "Your qualification is complete! "
            "If you'd like to start a new conversation or have questions, please let me know."
        )
        return response, DialogueState.COMPLETED, lead_data
    
    def _handle_default(self, message: str, lead_data: LeadData, dialogue_history: List[Dict[str, Any]]) -> tuple[str, DialogueState, LeadData]:
        """
        Default handler for unknown states.
        """
        response = (
            "I'm here to help you find the best energy solution. "
            "Could you tell me if your business is industrial or commercial?"
        )
        return response, DialogueState.BUSINESS_SEGMENT, lead_data
