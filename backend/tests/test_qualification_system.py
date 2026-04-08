import pytest
import asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.main import app
from app.core.database import get_async_db, AsyncSessionLocal
from app.services.qualification_engine import QualificationEngine
from app.services.dialogue_manager import DialogueManager
from app.schemas.conversation import LeadData, BusinessSegment, ContractStatus, PriorityTier

# Test client
client = TestClient(app)

# Override database dependency for testing
async def override_get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

app.dependency_overrides[get_async_db] = override_get_db


class TestQualificationEngine:
    """
    Test cases for the qualification engine.
    """
    
    def setup_method(self):
        self.engine = QualificationEngine()
    
    def test_tier_1_industrial_high_usage_expiring_soon(self):
        """Test Tier 1 qualification for industrial with high usage expiring soon."""
        lead_data = LeadData(
            business_segment=BusinessSegment.INDUSTRIAL,
            annual_usage_mwh=600,
            contract_status=ContractStatus.EXPIRING,
            contract_expiry_months=3
        )
        
        result = self.engine.qualify_lead(lead_data)
        
        assert result.priority_tier == PriorityTier.TIER_1
        assert result.score >= 90
        assert "Industrial" in result.reasoning
        assert "600 MWh" in result.reasoning
    
    def test_tier_1_commercial_month_to_month(self):
        """Test Tier 1 qualification for commercial month-to-month."""
        lead_data = LeadData(
            business_segment=BusinessSegment.COMMERCIAL,
            annual_usage_mwh=75,
            contract_status=ContractStatus.MONTH_TO_MONTH
        )
        
        result = self.engine.qualify_lead(lead_data)
        
        assert result.priority_tier == PriorityTier.TIER_1
        assert result.score >= 90
        assert "Commercial" in result.reasoning
        assert "month-to-month" in result.reasoning
    
    def test_tier_1_no_current_provider(self):
        """Test Tier 1 qualification for no current provider."""
        lead_data = LeadData(
            business_segment=BusinessSegment.COMMERCIAL,
            annual_usage_mwh=25,
            contract_status=ContractStatus.NO_CURRENT_PROVIDER
        )
        
        result = self.engine.qualify_lead(lead_data)
        
        assert result.priority_tier == PriorityTier.TIER_1
        assert result.score >= 90
        assert "No current provider" in result.reasoning
    
    def test_tier_2_industrial_moderate_usage(self):
        """Test Tier 2 qualification for industrial moderate usage."""
        lead_data = LeadData(
            business_segment=BusinessSegment.INDUSTRIAL,
            annual_usage_mwh=300,
            contract_status=ContractStatus.EXPIRING,
            contract_expiry_months=8,
            building_age_years=3
        )
        
        result = self.engine.qualify_lead(lead_data)
        
        assert result.priority_tier == PriorityTier.TIER_2
        assert result.score >= 70
        assert "Industrial" in result.reasoning
    
    def test_tier_2_commercial_fixed_term_new_building(self):
        """Test Tier 2 qualification for commercial fixed term with new building."""
        lead_data = LeadData(
            business_segment=BusinessSegment.COMMERCIAL,
            annual_usage_mwh=35,
            contract_status=ContractStatus.FIXED_TERM,
            building_age_years=1
        )
        
        result = self.engine.qualify_lead(lead_data)
        
        assert result.priority_tier == PriorityTier.TIER_2
        assert result.score >= 70
        assert "Commercial" in result.reasoning
    
    def test_tier_3_default(self):
        """Test Tier 3 qualification for default cases."""
        lead_data = LeadData(
            business_segment=BusinessSegment.COMMERCIAL,
            annual_usage_mwh=15,
            contract_status=ContractStatus.FIXED_TERM,
            building_age_years=10
        )
        
        result = self.engine.qualify_lead(lead_data)
        
        assert result.priority_tier == PriorityTier.TIER_3
        assert result.score < 70
    
    def test_usage_estimation_from_square_footage(self):
        """Test usage estimation from square footage."""
        # Industrial
        industrial_usage = self.engine.estimate_usage_from_square_footage(
            50000, BusinessSegment.INDUSTRIAL
        )
        assert industrial_usage == 750  # 50000 * 15 / 1000
        
        # Commercial
        commercial_usage = self.engine.estimate_usage_from_square_footage(
            30000, BusinessSegment.COMMERCIAL
        )
        assert commercial_usage == 300  # 30000 * 10 / 1000


class TestDialogueManager:
    """
    Test cases for the dialogue manager.
    """
    
    def setup_method(self):
        self.manager = DialogueManager()
    
    def test_greeting_state(self):
        """Test greeting state handling."""
        response, next_state, lead_data = self.manager.process_message(
            "hello",
            "greeting",
            LeadData(),
            []
        )
        
        assert "industrial or commercial" in response.lower()
        assert next_state == "business_segment"
    
    def test_business_segment_industrial(self):
        """Test business segment detection for industrial."""
        response, next_state, lead_data = self.manager.process_message(
            "We are an industrial manufacturing company",
            "business_segment",
            LeadData(),
            []
        )
        
        assert lead_data.business_segment == BusinessSegment.INDUSTRIAL
        assert "annual usage" in response.lower()
        assert next_state == "annual_usage"
    
    def test_business_segment_commercial(self):
        """Test business segment detection for commercial."""
        response, next_state, lead_data = self.manager.process_message(
            "We run a commercial office building",
            "business_segment",
            LeadData(),
            []
        )
        
        assert lead_data.business_segment == BusinessSegment.COMMERCIAL
        assert "annual usage" in response.lower()
        assert next_state == "annual_usage"
    
    def test_annual_usage_with_number(self):
        """Test annual usage extraction with number."""
        response, next_state, lead_data = self.manager.process_message(
            "We use about 250 MWh per year",
            "annual_usage",
            LeadData(business_segment=BusinessSegment.INDUSTRIAL),
            []
        )
        
        assert lead_data.annual_usage_mwh == 250
        assert "contract status" in response.lower()
        assert next_state == "contract_status"
    
    def test_annual_usage_unknown_fallback(self):
        """Test annual usage fallback to square footage."""
        response, next_state, lead_data = self.manager.process_message(
            "I don't know our usage",
            "annual_usage",
            LeadData(business_segment=BusinessSegment.INDUSTRIAL),
            []
        )
        
        assert "square footage" in response.lower()
        assert next_state == "square_footage"
    
    def test_square_footage_estimation(self):
        """Test square footage to usage estimation."""
        response, next_state, lead_data = self.manager.process_message(
            "Our facility is about 20000 square feet",
            "square_footage",
            LeadData(business_segment=BusinessSegment.INDUSTRIAL),
            []
        )
        
        assert lead_data.square_footage == 20000
        assert lead_data.annual_usage_mwh == 300  # 20000 * 15 / 1000
        assert "contract status" in response.lower()
        assert next_state == "contract_status"


class TestAPIEndpoints:
    """
    Test cases for API endpoints.
    """
    
    def test_health_check(self):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    def test_chat_endpoint(self):
        """Test chat endpoint."""
        session_id = "test_session_123"
        
        # First message - greeting
        response = client.post(
            "/api/chat",
            json={"message": "Hello", "session_id": session_id}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == session_id
        assert "message" in data
        assert "state" in data
    
    def test_conversation_retrieval(self):
        """Test conversation retrieval endpoint."""
        session_id = "test_session_456"
        
        # Create a conversation first
        client.post(
            "/api/chat",
            json={"message": "Hello", "session_id": session_id}
        )
        
        # Retrieve conversation
        response = client.get(f"/api/conversation/{session_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == session_id
        assert "dialogue_history" in data
        assert "collected_data" in data
    
    def test_leads_endpoint(self):
        """Test leads endpoint."""
        response = client.get("/api/leads")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestIntegration:
    """
    Integration tests for the complete flow.
    """
    
    def test_complete_qualification_flow(self):
        """Test complete qualification flow from start to finish."""
        session_id = "integration_test_session"
        
        # Step 1: Greeting
        response = client.post(
            "/api/chat",
            json={"message": "Hi, I need help with energy solutions", "session_id": session_id}
        )
        assert response.status_code == 200
        
        # Step 2: Business segment
        response = client.post(
            "/api/chat",
            json={"message": "We are an industrial company", "session_id": session_id}
        )
        assert response.status_code == 200
        
        # Step 3: Annual usage
        response = client.post(
            "/api/chat",
            json={"message": "We use about 600 MWh per year", "session_id": session_id}
        )
        assert response.status_code == 200
        
        # Step 4: Contract status
        response = client.post(
            "/api/chat",
            json={"message": "Our contract is expiring in 3 months", "session_id": session_id}
        )
        assert response.status_code == 200
        
        # Step 5: Current provider
        response = client.post(
            "/api/chat",
            json={"message": "Yes, we have a current provider", "session_id": session_id}
        )
        assert response.status_code == 200
        
        # Step 6: Building age
        response = client.post(
            "/api/chat",
            json={"message": "Our building is 4 years old", "session_id": session_id}
        )
        assert response.status_code == 200
        
        # Check final state
        final_response = client.get(f"/api/conversation/{session_id}")
        conversation_data = final_response.json()
        
        assert conversation_data["is_completed"] == True
        assert conversation_data["qualification_result"] is not None
        assert conversation_data["qualification_result"]["priority_tier"] == "tier_1"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
