from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Conversation state
    current_state = Column(String, nullable=False, default="greeting")
    collected_data = Column(JSON, nullable=False, default={})
    dialogue_history = Column(JSON, nullable=False, default=[])
    
    # Lead information
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    lead = relationship("Lead", back_populates="conversation")
    
    # Metadata
    is_completed = Column(Boolean, default=False)
    qualification_result = Column(JSON, nullable=True)


class Lead(Base):
    __tablename__ = "leads"
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Lead qualification data
    business_segment = Column(String, nullable=True)  # Industrial/Commercial
    annual_usage_mwh = Column(Integer, nullable=True)
    square_footage = Column(Integer, nullable=True)
    contract_status = Column(String, nullable=True)  # Expiring/Fixed/Month-to-Month/None
    contract_expiry_months = Column(Integer, nullable=True)
    building_age_years = Column(Integer, nullable=True)
    has_current_provider = Column(Boolean, nullable=True)
    
    # Qualification result
    priority_tier = Column(String, nullable=True)  # Tier 1/Tier 2/Tier 3
    qualification_score = Column(Integer, nullable=True)
    reasoning = Column(Text, nullable=True)
    
    # Contact information (if collected)
    company_name = Column(String, nullable=True)
    contact_name = Column(String, nullable=True)
    contact_email = Column(String, nullable=True)
    
    # Relationship
    conversation = relationship("Conversation", back_populates="lead", uselist=False)
