from typing import AsyncGenerator, Dict, Any, Optional
import json
import structlog
from openai import AsyncOpenAI
from app.core.config import settings
from app.schemas.conversation import LeadData, QualificationResult

logger = structlog.get_logger()


class LLMService:
    """
    Service for interacting with OpenAI API for natural language processing.
    """
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.system_prompt = self._build_system_prompt()
    
    def _build_system_prompt(self) -> str:
        """
        Build the system prompt for the LLM.
        """
        return (
            "You are an expert energy consultant for ABC Energy Solutions. "
            "Your role is to qualify commercial and industrial energy leads through natural conversation. "
            "You need to collect specific information to determine their priority tier:\n\n"
            "Required Information:\n"
            "1. Business Segment (Industrial/Commercial)\n"
            "2. Annual Usage (MWh) - if unknown, ask for square footage to estimate\n"
            "3. Contract Status (Expiring/Fixed Term/Month-to-Month/No Current Provider)\n"
            "4. Contract Expiry (months until expiry, if applicable)\n"
            "5. Building Age (years)\n"
            "6. Current Provider (Yes/No)\n\n"
            "Qualification Matrix:\n"
            "- Tier 1 (Instant Priority): Industrial >500 MWh with contract expiring <6 months, "
            "Commercial >50 MWh month-to-month, or no current provider\n"
            "- Tier 2 (Follow-up): Industrial 100-500 MWh expiring <12 months with building <5 years, "
            "Commercial 20-50 MWh fixed term with building <2 years\n"
            "- Tier 3 (Nurture): All other cases\n\n"
            "Be professional, friendly, and helpful. Use fallback strategies when users don't know specific values. "
            "Always guide the conversation toward collecting the required information."
        )
    
    async def generate_response_stream(
        self, 
        user_message: str, 
        conversation_history: list[Dict[str, Any]],
        lead_data: LeadData
    ) -> AsyncGenerator[str, None]:
        """
        Generate a streaming response from the LLM.
        """
        try:
            # Build messages for OpenAI
            messages = [
                {"role": "system", "content": self.system_prompt}
            ]
            
            # Add conversation history
            for msg in conversation_history[-10:]:  # Keep last 10 messages for context
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            # Add current user message
            messages.append({
                "role": "user",
                "content": user_message
            })
            
            # Add current lead data as context
            if lead_data and any(lead_data.model_dump().values()):
                lead_context = f"\n\nCurrent collected data: {json.dumps(lead_data.model_dump(), indent=2)}"
                messages.append({
                    "role": "system",
                    "content": lead_context
                })
            
            # Make the API call
            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                stream=True,
                temperature=0.7,
                max_tokens=500
            )
            
            # Stream the response
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error("LLM service error", error=str(e))
            yield "I apologize, but I'm having trouble processing your request. Please try again."
    
    async def extract_structured_data(
        self, 
        message: str, 
        current_state: str,
        lead_data: LeadData
    ) -> Optional[Dict[str, Any]]:
        """
        Extract structured data from user messages using function calling.
        """
        try:
            # Define the function schema based on current state
            function_schemas = self._get_function_schemas()
            
            messages = [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": f"Extract information from this message: {message}"}
            ]
            
            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                functions=function_schemas,
                function_call="auto",
                temperature=0.1
            )
            
            if response.choices[0].message.function_call:
                function_args = json.loads(response.choices[0].message.function_call.arguments)
                return function_args
                
        except Exception as e:
            logger.error("Structured data extraction error", error=str(e))
            
        return None
    
    def _get_function_schemas(self) -> list[Dict[str, Any]]:
        """
        Get function schemas for structured data extraction.
        """
        return [
            {
                "name": "extract_business_segment",
                "description": "Extract business segment from user message",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "business_segment": {
                            "type": "string",
                            "enum": ["industrial", "commercial"]
                        }
                    },
                    "required": ["business_segment"]
                }
            },
            {
                "name": "extract_usage_info",
                "description": "Extract energy usage information",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "annual_usage_mwh": {"type": "integer"},
                        "square_footage": {"type": "integer"},
                        "unknown_usage": {"type": "boolean"}
                    },
                    "required": []
                }
            },
            {
                "name": "extract_contract_info",
                "description": "Extract contract information",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "contract_status": {
                            "type": "string",
                            "enum": ["expiring", "fixed_term", "month_to_month", "no_current_provider"]
                        },
                        "expiry_months": {"type": "integer"}
                    },
                    "required": []
                }
            },
            {
                "name": "extract_facility_info",
                "description": "Extract facility information",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "building_age_years": {"type": "integer"},
                        "has_current_provider": {"type": "boolean"}
                    },
                    "required": []
                }
            }
        ]
    
    async def generate_qualification_summary(self, qualification_result: QualificationResult) -> str:
        """
        Generate a human-readable qualification summary.
        """
        try:
            prompt = (
                f"Generate a professional summary for this energy lead qualification result:\n\n"
                f"Priority Tier: {qualification_result.priority_tier}\n"
                f"Score: {qualification_result.score}\n"
                f"Reasoning: {qualification_result.reasoning}\n"
                f"Lead Data: {json.dumps(qualification_result.lead_data.model_dump(), indent=2)}\n\n"
                "Provide a concise, professional summary for the sales team."
            )
            
            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert energy sales consultant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=300
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error("Qualification summary generation error", error=str(e))
            return qualification_result.reasoning
