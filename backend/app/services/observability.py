import structlog
import uuid
from typing import Dict, Any, Optional
from datetime import datetime

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


class ObservabilityService:
    """
    Service for tracking and monitoring agent behavior and performance.
    """
    
    def __init__(self):
        self.conversation_metrics = {}
        self.qualification_metrics = {}
    
    def track_conversation_start(self, session_id: str, user_agent: str = "", ip_address: str = ""):
        """
        Track the start of a new conversation.
        """
        self.conversation_metrics[session_id] = {
            "start_time": datetime.utcnow(),
            "user_agent": user_agent,
            "ip_address": ip_address,
            "message_count": 0,
            "state_transitions": [],
            "llm_calls": 0,
            "qualification_time": None,
            "final_tier": None
        }
        
        logger.info("Conversation started", 
                   session_id=session_id,
                   user_agent=user_agent,
                   ip_address=ip_address)
    
    def track_message(self, session_id: str, role: str, message_length: int, state: str):
        """
        Track a message in the conversation.
        """
        if session_id in self.conversation_metrics:
            self.conversation_metrics[session_id]["message_count"] += 1
            
            logger.info("Message tracked",
                       session_id=session_id,
                       role=role,
                       message_length=message_length,
                       current_state=state)
    
    def track_state_transition(self, session_id: str, from_state: str, to_state: str):
        """
        Track state transitions in the dialogue.
        """
        if session_id in self.conversation_metrics:
            transition = {
                "from": from_state,
                "to": to_state,
                "timestamp": datetime.utcnow()
            }
            self.conversation_metrics[session_id]["state_transitions"].append(transition)
            
            logger.info("State transition",
                       session_id=session_id,
                       from_state=from_state,
                       to_state=to_state)
    
    def track_llm_call(self, session_id: str, prompt_tokens: int, completion_tokens: int, response_time: float):
        """
        Track LLM API calls for performance monitoring.
        """
        if session_id in self.conversation_metrics:
            self.conversation_metrics[session_id]["llm_calls"] += 1
            
            logger.info("LLM call tracked",
                       session_id=session_id,
                       prompt_tokens=prompt_tokens,
                       completion_tokens=completion_tokens,
                       response_time=response_time)
    
    def track_qualification(self, session_id: str, tier: str, score: int, reasoning: str):
        """
        Track lead qualification results.
        """
        if session_id in self.conversation_metrics:
            metrics = self.conversation_metrics[session_id]
            metrics["final_tier"] = tier
            metrics["qualification_score"] = score
            metrics["qualification_time"] = datetime.utcnow()
            
            # Calculate conversation duration
            duration = metrics["qualification_time"] - metrics["start_time"]
            
            logger.info("Lead qualified",
                       session_id=session_id,
                       tier=tier,
                       score=score,
                       reasoning=reasoning,
                       conversation_duration_seconds=duration.total_seconds(),
                       total_messages=metrics["message_count"],
                       total_llm_calls=metrics["llm_calls"])
    
    def track_error(self, session_id: str, error_type: str, error_message: str, context: Dict[str, Any] = None):
        """
        Track errors for debugging and monitoring.
        """
        logger.error("Error occurred",
                    session_id=session_id,
                    error_type=error_type,
                    error_message=error_message,
                    context=context or {})
    
    def get_conversation_metrics(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get metrics for a specific conversation.
        """
        return self.conversation_metrics.get(session_id)
    
    def get_aggregated_metrics(self) -> Dict[str, Any]:
        """
        Get aggregated metrics across all conversations.
        """
        if not self.conversation_metrics:
            return {}
        
        total_conversations = len(self.conversation_metrics)
        qualified_conversations = sum(1 for metrics in self.conversation_metrics.values() 
                                    if metrics.get("final_tier"))
        
        tier_distribution = {}
        total_messages = 0
        total_llm_calls = 0
        
        for metrics in self.conversation_metrics.values():
            tier = metrics.get("final_tier")
            if tier:
                tier_distribution[tier] = tier_distribution.get(tier, 0) + 1
            
            total_messages += metrics.get("message_count", 0)
            total_llm_calls += metrics.get("llm_calls", 0)
        
        return {
            "total_conversations": total_conversations,
            "qualified_conversations": qualified_conversations,
            "qualification_rate": qualified_conversations / total_conversations if total_conversations > 0 else 0,
            "tier_distribution": tier_distribution,
            "total_messages": total_messages,
            "total_llm_calls": total_llm_calls,
            "avg_messages_per_conversation": total_messages / total_conversations if total_conversations > 0 else 0,
            "avg_llm_calls_per_conversation": total_llm_calls / total_conversations if total_conversations > 0 else 0
        }


# Global observability service instance
observability = ObservabilityService()
