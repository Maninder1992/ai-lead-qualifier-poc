# ABC Energy Solutions - AI-Powered Lead Qualification System

A sophisticated full-stack application that combines real-time communication, AI-driven conversation, and smart lead management to qualify high-value commercial energy leads through natural dialogue.

## Overview

This system implements an autonomous agent capable of conducting discovery dialogues to profile potential clients across 7 key variables and determine their priority tier based on a complex qualification matrix with intelligent fallback strategies.

## Architecture

### Backend (FastAPI + Python)
- **Async Streaming**: Server-Sent Events for real-time LLM responses
- **State Management**: Sophisticated dialogue state machine
- **Qualification Engine**: Rule-based matrix with fallback logic
- **Database**: PostgreSQL with async SQLAlchemy
- **LLM Integration**: OpenAI API with function calling
- **Observability**: Structured logging and metrics tracking

### Frontend (React + TypeScript)
- **Real-time Chat**: Streaming responses with typing indicators
- **Responsive Design**: Tailwind CSS with mobile support
- **Type Safety**: Full TypeScript implementation
- **State Management**: React hooks for conversation flow

### Infrastructure
- **Containerization**: Docker & Docker Compose
- **Database**: PostgreSQL with Redis caching
- **Reverse Proxy**: Nginx for production deployment
- **Health Checks**: Comprehensive monitoring

## Qualification Matrix

The system evaluates leads based on 7 key variables:

### Tier 1 (Instant Priority)
- Industrial > 500 MWh with contract expiring < 6 months
- Commercial > 50 MWh on month-to-month contracts
- No current energy provider

### Tier 2 (Follow-up)
- Industrial 100-500 MWh with contract expiring < 12 months + building < 5 years
- Commercial 20-50 MWh on fixed term + building < 2 years

### Tier 3 (Nurture)
- All other cases

### Fallback Strategies
- **Usage Unknown**: Ask for square footage to estimate usage
- **Contract Unclear**: Ask about renewal timeline
- **Building Age Unknown**: Ask about renovation history

## Quick Start

### Prerequisites
- Docker & Docker Compose
- OpenAI API Key
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)

### 1. Clone and Setup
```bash
git clone <repository-url>
cd agentic_model
cp .env.example .env
# Edit .env with your OpenAI API key
```

### 2. Start with Docker
```bash
docker-compose up -d
```

This will start:
- PostgreSQL (port 5432)
- Redis (port 6379)
- FastAPI Backend (port 8000)
- React Frontend (port 3000)

### 3. Access the Application
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

## Local Development

### Backend Development
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development
```bash
cd frontend
npm install
npm start
```

## API Documentation

### Chat Endpoints

#### POST /api/chat
Process a chat message and get AI response.
```json
{
  "message": "We are an industrial company",
  "session_id": "session_123"
}
```

#### POST /api/chat/stream
Process with streaming responses using Server-Sent Events.

#### GET /api/conversation/{session_id}
Retrieve conversation details and history.

#### GET /api/leads
Get list of qualified leads with pagination.

### Health Check
#### GET /health
System health status.

## Testing

### Backend Tests
```bash
cd backend
pytest tests/ -v
```

### Test Coverage
- Qualification engine logic
- Dialogue state management
- API endpoints
- Integration flows
- Fallback strategies

## Architecture Decisions

### Dialogue State Management
**Choice**: State Machine Pattern
**Rationale**: Clear state transitions, predictable behavior, easy to test and debug

### Async Streaming
**Choice**: Server-Sent Events (SSE)
**Rationale**: Simpler than WebSockets for one-way streaming, better browser support, lower overhead

### Database Design
**Choice**: PostgreSQL with JSONB
**Rationale**: Structured data for leads, flexible JSON for conversation history, strong consistency

### LLM Integration
**Choice**: OpenAI API with Function Calling
**Rationale**: High-quality responses, structured data extraction, reliable performance

### Frontend Framework
**Choice**: React with TypeScript
**Rationale**: Strong ecosystem, type safety, excellent for real-time applications

## Observability & Monitoring

### Structured Logging
- JSON-formatted logs with correlation IDs
- Request/response tracking
- Error categorization and context

### Metrics Tracking
- Conversation duration and message count
- LLM API usage and response times
- Qualification rates and tier distribution
- State transition patterns

### Performance Monitoring
- Database query performance
- API response times
- Memory and CPU usage

## Production Deployment

### Scaling Considerations

#### Horizontal Scaling
- Stateless backend design
- Database connection pooling
- Redis for session management
- Load balancer configuration

#### Performance Optimization
- Database indexing on session_id and timestamps
- Redis caching for frequent queries
- CDN for static assets
- Connection pooling for LLM API

#### High Availability
- Database replication
- Redis clustering
- Multi-instance deployment
- Health checks and auto-restart

### Security
- API key management
- Input validation and sanitization
- Rate limiting
- CORS configuration
- Security headers

## Future Extensions

### Scaling to 1,000+ Concurrent Sessions

1. **Database Optimization**
   - Read replicas for conversation queries
   - Partitioning by date ranges
   - Optimized indexes for high-traffic queries

2. **Caching Strategy**
   - Redis clustering for session data
   - Application-level caching
   - CDN for static responses

3. **Microservices Architecture**
   - Separate dialogue service
   - Dedicated qualification service
   - Independent LLM service

4. **Load Balancing**
   - Horizontal pod autoscaling
   - Geographic distribution
   - Smart routing based on load

### Advanced AI Features

1. **Fine-tuning**
   - Custom model training on domain-specific conversations
   - LoRA adapters for cost-effective specialization

2. **RAG Architecture**
   - Knowledge base integration
   - Document retrieval for complex queries
   - Context-aware responses

3. **Multi-modal Support**
   - Document upload for utility bills
   - Image processing for facility analysis
   - Voice interaction capabilities

## Monitoring & Evaluation

### Agent Evaluation Framework
- Automated test suite with 50+ scenarios
- A/B testing for dialogue improvements
- Qualification accuracy metrics
- User satisfaction tracking

### Quality Assurance
- Conversation flow validation
- Qualification logic verification
- Response quality assessment
- Error handling testing

## Contributing

1. Fork the repository
2. Create a feature branch
3. Implement changes with tests
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Support

For technical questions or support:
- Create an issue in the repository
- Contact the development team
- Check the API documentation

---

**Built with**: FastAPI, React, PostgreSQL, OpenAI, Docker, Tailwind CSS

**Architecture Pattern**: Microservices with event-driven communication

**Deployment**: Containerized with Docker Compose, ready for Kubernetes
