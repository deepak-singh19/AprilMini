# April - LiveKit AI IT Help Desk

A complete voice-enabled IT Help Desk solution built with LiveKit, OpenAI, and React. This system provides automated ticket creation through natural voice conversations with real-time speech-to-text and text-to-speech capabilities.

## 🏗️ Architecture Overview

```markdown:/Users/deepaksingh/Desktop/April/README.md
<code_block_to_apply_changes_from>
```
April/
├── backend/                 # Python LiveKit Agent
│   ├── main.py             # Main entry point & agent setup
│   ├── config.py           # Configuration & environment variables
│   ├── database.py         # SQLite database operations
│   ├── llm.py              # LLM streaming & processing
│   ├── tts.py              # Text-to-Speech operations
│   ├── tools.py            # Function tools & ticket operations
│   ├── performance.py      # Performance metrics & tracking
│   ├── logger.py           # Logging configuration
│   ├── validation.py       # Input validation utilities
│   ├── server.py           # Flask API server
│   └── requirements.txt    # Python dependencies
├── frontend/               # React Web Application
│   ├── src/
│   │   ├── App.jsx         # Main React application
│   │   ├── components/
│   │   │   ├── LiveKitModal.jsx      # LiveKit connection modal
│   │   │   └── SimpleVoiceAssistant.jsx # Voice UI component
│   │   └── main.jsx        # React entry point
│   ├── package.json        # Node.js dependencies
│   └── vite.config.js      # Vite configuration
└── README.md               # This file
```

##  Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- OpenAI API Key
- LiveKit Account & Credentials

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp sample.env .env
# Edit .env with your API keys
python main.py dev
```

### Frontend Setup
```bash
cd frontend
npm install
cp sample.env .env
# Edit .env with your LiveKit URL
npm run dev
```

## 🔧 Backend Architecture

### Core Components

#### `main.py` - Agent Orchestration
- **Purpose**: Main entry point and LiveKit agent setup
- **Key Features**:
  - Event-based transcript streaming
  - Deepgram STT integration
  - OpenAI LLM & TTS integration
  - Session management with timeout handling
  - Performance monitoring

#### `config.py` - Configuration Management
- **Purpose**: Centralized configuration and environment variables
- **Key Settings**:
  - TTS voice and speed settings
  - Database configuration
  - Session timeouts
  - Supported IT services and pricing
  - Performance metrics structure

#### `database.py` - Data Layer
- **Purpose**: SQLite database operations and ticket management
- **Key Features**:
  - Ultra-fast ticket creation
  - Contact information validation
  - Session state tracking
  - Ticket finalization with email confirmation

#### `tools.py` - Function Tools
- **Purpose**: LiveKit function tools for ticket operations
- **Available Tools**:
  - `create_ticket_with_contact_info()` - Create ticket with name/email
  - `add_phone_number()` - Add phone number to ticket
  - `add_address_to_ticket()` - Add address information
  - `quote_price_for_issue()` - Quote service pricing
  - `finalize_ticket_ultra_fast()` - Complete ticket creation
  - `edit_ticket_info()` - Modify ticket information

#### `llm.py` - Language Processing
- **Purpose**: LLM streaming and text processing
- **Key Features**:
  - Real-time transcript processing
  - Stream-based response generation
  - Text extraction and normalization
  - Performance tracking

#### `tts.py` - Speech Synthesis
- **Purpose**: Text-to-Speech operations
- **Key Features**:
  - OpenAI TTS integration
  - Audio caching for performance
  - Speed optimization
  - Deduplication to prevent repeated speech

#### `performance.py` - Metrics & Monitoring
- **Purpose**: Performance tracking and analytics
- **Metrics Tracked**:
  - End-to-end latency
  - Transcript processing time
  - LLM response time
  - TTS generation time
  - Cache hit rates

## 🎨 Frontend Architecture

### React Components

#### `App.jsx` - Main Application
- **Purpose**: Main React application container
- **Features**:
  - LiveKit connection management
  - Voice assistant integration
  - Modal state management

#### `LiveKitModal.jsx` - Connection Interface
- **Purpose**: LiveKit room connection modal
- **Features**:
  - Room token generation
  - Connection status display
  - Error handling

#### `SimpleVoiceAssistant.jsx` - Voice UI
- **Purpose**: Voice interaction interface
- **Features**:
  - Real-time audio visualization
  - Connection status indicators
  - User interaction controls

##  Data Flow

```mermaid
graph TD
    A[User Voice Input] --> B[Deepgram STT]
    B --> C[Transcript Processing]
    C --> D[LLM Analysis]
    D --> E[Function Tool Execution]
    E --> F[Database Operations]
    F --> G[Response Generation]
    G --> H[OpenAI TTS]
    H --> I[Audio Output]
    
    J[Performance Metrics] --> K[Logging]
    E --> J
    F --> J
    H --> J
```

## 🛠️ Supported IT Services

| Service | Description | Price |
|---------|-------------|-------|
| Wi-Fi Issues | Network connectivity problems | $20 |
| Email Login | Password reset and login issues | $15 |
| Laptop Performance | CPU upgrade and optimization | $25 |
| Printer Problems | Hardware and connectivity issues | $10 |

## ⚙️ Configuration

### Environment Variables

#### Backend (`backend/.env`)
```env
LIVEKIT_URL="your_livekit_url"
LIVEKIT_API_SECRET="your_api_secret"
LIVEKIT_API_KEY="your_api_key"
OPENAI_API_KEY="your_openai_key"
OPENAI_TTS_SPEED="1.4"              # Speech speed (0.25-4.0)
OPENAI_TTS_VOICE="alloy"             # Voice selection
OPENAI_TTS_REQUEST_TIMEOUT="6.0"     # TTS timeout
SESSION_TIMEOUT="300"                # Session timeout (seconds)
LLM_SENTENCE_PAUSE_TIMEOUT="0.22"    # LLM pause timing
LLM_MIN_START_CHAR="8"               # Min chars for LLM start
TTS_DEDUP_WINDOW_S="1.0"             # TTS deduplication
HTTPX_DEFAULT_TIMEOUT="8.0"          # HTTP timeout
HTTPX_READ_TIMEOUT="5.0"             # HTTP read timeout
```

#### Frontend (`frontend/.env`)
```env
VITE_LIVEKIT_URL="your_livekit_url"
```

## 📊 Performance Features

- **Ultra-fast TTS**: Optimized caching and streaming
- **Real-time Processing**: Event-based transcript handling
- **Performance Monitoring**: Comprehensive metrics tracking
- **Session Management**: Automatic timeout handling
- **Error Recovery**: Graceful fallback mechanisms

## 🔍 Monitoring & Logging

- **Structured Logging**: JSON-formatted logs with timestamps
- **Performance Metrics**: Real-time latency tracking
- **Error Tracking**: Comprehensive exception handling
- **Session Analytics**: User interaction monitoring

## 🚀 Deployment

### Development
```bash
# Backend
cd backend && python main.py dev

# Frontend
cd frontend && npm run dev
```

### Production
- Use environment-specific configuration
- Set up proper logging and monitoring
- Configure database backups
- Implement proper error handling

## 📝 API Endpoints

The backend includes a Flask server (`server.py`) with REST endpoints:
- `GET /health` - Health check
- `POST /tickets` - Create ticket
- `GET /tickets/{id}` - Get ticket details
- `PUT /tickets/{id}` - Update ticket

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request
