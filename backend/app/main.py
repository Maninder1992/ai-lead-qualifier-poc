from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import json
import structlog
import uuid
from typing import Dict, Any

from app.core.config import settings
from app.core.database import get_async_db, async_engine, Base
from app.models.conversation import Conversation, Lead
from app.schemas.conversation import ChatRequest, ChatResponse, DialogueState, LeadData
from app.services.dialogue_manager import DialogueManager
from app.services.qualification_engine import QualificationEngine
from app.services.llm_service import LLMService

logger = structlog.get_logger()

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    debug=settings.DEBUG
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
dialogue_manager = DialogueManager()
qualification_engine = QualificationEngine()
llm_service = LLMService()

@app.get("/")
async def root():
    """
    Root endpoint to verify API is running.
    """
    return {"message": "Agentic Model API is running", "version": settings.VERSION}

@app.on_event("startup")
async def startup_event():
    """
    Initialize database tables on startup.
    """
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Application started", version=settings.VERSION)


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    return {"status": "healthy", "version": settings.VERSION}

@app.get("/")
async def root():
    return {"message": "Agentic model API is running", "version": settings.VERSION}

@app.post("/api/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Process a chat message and return the AI response.
    """
    try:
        # Get or create conversation
        conversation = await _get_or_create_conversation(db, request.session_id)
        
        # Parse current lead data
        lead_data = LeadData(**conversation.collected_data) if conversation.collected_data else LeadData()
        
        # Process message through dialogue manager
        response, next_state, updated_lead_data = dialogue_manager.process_message(
            request.message,
            DialogueState(conversation.current_state),
            lead_data,
            conversation.dialogue_history or []
        )
        
        # Update conversation state
        conversation.current_state = next_state.value
        conversation.collected_data = updated_lead_data.model_dump()
        conversation.dialogue_history = conversation.dialogue_history or []
        
        # Check if qualification is needed
        if next_state == DialogueState.QUALIFICATION:
            qualification_result = qualification_engine.qualify_lead(updated_lead_data)
            conversation.qualification_result = qualification_result.model_dump()
            
            # Generate qualification summary
            summary = await llm_service.generate_qualification_summary(qualification_result)
            response = f"{response}\n\n{summary}"
            
            # Create lead record
            await _create_lead_record(db, qualification_result, conversation.id)
            
            next_state = DialogueState.COMPLETED
            conversation.current_state = next_state.value
            conversation.is_completed = True
        
        # Save conversation
        await db.commit()
        
        return ChatResponse(
            message=response,
            session_id=request.session_id,
            state=next_state,
            is_completed=conversation.is_completed,
            qualification_result=conversation.qualification_result
        )
        
    except Exception as e:
        logger.error("Chat processing error", error=str(e), session_id=request.session_id)
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/chat/stream")
async def chat_stream(
    request: ChatRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Process a chat message with streaming response.
    """
    async def generate_stream():
        try:
            # Get or create conversation
            conversation = await _get_or_create_conversation(db, request.session_id)
            
            # Parse current lead data
            lead_data = LeadData(**conversation.collected_data) if conversation.collected_data else LeadData()
            
            # Process message through dialogue manager for state transition
            _, next_state, updated_lead_data = dialogue_manager.process_message(
                request.message,
                DialogueState(conversation.current_state),
                lead_data,
                conversation.dialogue_history or []
            )
            
            # Stream LLM response
            response_chunks = []
            async for chunk in llm_service.generate_response_stream(
                request.message,
                conversation.dialogue_history or [],
                updated_lead_data
            ):
                response_chunks.append(chunk)
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"
            
            # Combine response chunks
            full_response = "".join(response_chunks)
            
            # Update conversation state
            conversation.current_state = next_state.value
            conversation.collected_data = updated_lead_data.model_dump()
            conversation.dialogue_history = conversation.dialogue_history or []
            
            # Check if qualification is needed
            if next_state == DialogueState.QUALIFICATION:
                qualification_result = qualification_engine.qualify_lead(updated_lead_data)
                conversation.qualification_result = qualification_result.model_dump()
                
                # Generate and stream qualification summary
                summary = await llm_service.generate_qualification_summary(qualification_result)
                summary_chunks = summary.split()
                for chunk in summary_chunks:
                    yield f"data: {json.dumps({'chunk': chunk + ' '})}\n\n"
                
                # Create lead record
                await _create_lead_record(db, qualification_result, conversation.id)
                
                next_state = DialogueState.COMPLETED
                conversation.current_state = next_state.value
                conversation.is_completed = True
            
            # Save conversation
            await db.commit()
            
            # Send final state update
            yield f"data: {json.dumps({'state': next_state.value, 'is_completed': conversation.is_completed, 'qualification_result': conversation.qualification_result})}\n\n"
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            logger.error("Stream processing error", error=str(e), session_id=request.session_id)
            yield f"data: {json.dumps({'error': 'Internal server error'})}\n\n"
            yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Disable nginx buffering
        }
    )


@app.get("/api/conversation/{session_id}")
async def get_conversation(
    session_id: str,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Get conversation details by session ID.
    """
    try:
        conversation = await _get_conversation(db, session_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return {
            "session_id": conversation.session_id,
            "current_state": conversation.current_state,
            "collected_data": conversation.collected_data,
            "dialogue_history": conversation.dialogue_history,
            "is_completed": conversation.is_completed,
            "qualification_result": conversation.qualification_result,
            "created_at": conversation.created_at,
            "updated_at": conversation.updated_at
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Get conversation error", error=str(e), session_id=session_id)
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/leads")
async def get_leads(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Get list of qualified leads.
    """
    try:
        # Query leads with pagination
        from sqlalchemy import select, desc
        
        stmt = select(Lead).order_by(desc(Lead.created_at)).offset(skip).limit(limit)
        result = await db.execute(stmt)
        leads = result.scalars().all()
        
        return [
            {
                "id": lead.id,
                "business_segment": lead.business_segment,
                "annual_usage_mwh": lead.annual_usage_mwh,
                "priority_tier": lead.priority_tier,
                "qualification_score": lead.qualification_score,
                "reasoning": lead.reasoning,
                "company_name": lead.company_name,
                "contact_name": lead.contact_name,
                "created_at": lead.created_at
            }
            for lead in leads
        ]
        
    except Exception as e:
        logger.error("Get leads error", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


# Helper functions
async def _get_or_create_conversation(db: AsyncSession, session_id: str) -> Conversation:
    """
    Get existing conversation or create new one.
    """
    from sqlalchemy import select
    
    stmt = select(Conversation).where(Conversation.session_id == session_id)
    result = await db.execute(stmt)
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        conversation = Conversation(
            session_id=session_id,
            current_state=DialogueState.GREETING.value,
            collected_data={},
            dialogue_history=[]
        )
        db.add(conversation)
        await db.flush()
    
    return conversation


async def _get_conversation(db: AsyncSession, session_id: str) -> Conversation:
    """
    Get conversation by session ID.
    """
    from sqlalchemy import select
    
    stmt = select(Conversation).where(Conversation.session_id == session_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def _create_lead_record(db: AsyncSession, qualification_result, conversation_id: int):
    """
    Create a lead record from qualification result.
    """
    lead_data = qualification_result.lead_data
    
    lead = Lead(
        business_segment=lead_data.business_segment.value if lead_data.business_segment else None,
        annual_usage_mwh=lead_data.annual_usage_mwh,
        square_footage=lead_data.square_footage,
        contract_status=lead_data.contract_status.value if lead_data.contract_status else None,
        contract_expiry_months=lead_data.contract_expiry_months,
        building_age_years=lead_data.building_age_years,
        has_current_provider=lead_data.has_current_provider,
        priority_tier=qualification_result.priority_tier.value,
        qualification_score=qualification_result.score,
        reasoning=qualification_result.reasoning,
        company_name=lead_data.company_name,
        contact_name=lead_data.contact_name,
        contact_email=lead_data.contact_email,
        conversation_id=conversation_id
    )
    
    db.add(lead)
    await db.flush()
    return lead
