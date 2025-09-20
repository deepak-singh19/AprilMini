# Claude IT Help Desk Agent - Modular Structure

This document describes the modular architecture of the Claude IT Help Desk Agent.

## 📁 Module Structure

### `config.py`
- **Purpose**: Configuration and environment variables
- **Contents**: Database paths, TTS settings, LLM parameters, session timeouts, supported services, regex patterns
- **Key Variables**: `DB_PATH`, `OPENAI_TTS_VOICE`, `SUPPORTED_SERVICES`, `PERFORMANCE_METRICS`

### `logger.py`
- **Purpose**: Logging configuration and utilities
- **Contents**: Logger setup, file/console handlers, log formatting
- **Key Functions**: `setup_logger()`, `get_logger()`

### `database.py`
- **Purpose**: Database operations and models
- **Contents**: `UltraFastTicketDB` class, ticket CRUD operations, session state tracking
- **Key Methods**: `create_ticket_with_name_email()`, `add_phone_to_ticket()`, `finalize_ticket_fast()`

### `performance.py`
- **Purpose**: Performance metrics and tracking
- **Contents**: `PerformanceMetrics` class, timing functions, metric calculations
- **Key Functions**: `record_transcript_received()`, `record_llm_start()`, `get_performance_summary()`

### `tts.py`
- **Purpose**: Text-to-Speech operations
- **Contents**: TTS caching, OpenAI integration, audio generation
- **Key Functions**: `ultra_fast_say()`, `synth_bytes_openai_speed_optimized()`

### `llm.py`
- **Purpose**: LLM streaming and processing
- **Contents**: Stream workers, text extraction, LiveKit integration
- **Key Functions**: `llm_stream_worker()`, `llm_stream_consumer()`, `extract_text_simple()`

### `tools.py`
- **Purpose**: Function tools and ticket operations
- **Contents**: All LiveKit function tools, ticket workflow functions
- **Key Tools**: `create_ticket_with_contact_info()`, `add_phone_number()`, `finalize_ticket_ultra_fast()`

### `main.py`
- **Purpose**: Main entry point and agent setup
- **Contents**: Agent initialization, session management, main event loop
- **Key Functions**: `claude_streaming_entrypoint()`, `setup_event_based_transcript_streaming()`

## 🚀 Usage

### Running the Agent
```bash
python main.py dev
```

### Importing Modules
```python
from config import SUPPORTED_SERVICES, DB_PATH
from database import ultra_db
from performance import record_llm_start
from tts import ultra_fast_say
from tools import ALL_TOOLS
```

## 🔄 Data Flow

1. **main.py** → Initializes agent and session
2. **database.py** → Manages ticket data and state
3. **tools.py** → Handles user interactions and ticket operations
4. **llm.py** → Processes transcripts and generates responses
5. **tts.py** → Converts responses to speech
6. **performance.py** → Tracks metrics throughout the process
7. **logger.py** → Logs all operations

## 🛠️ Benefits of Modular Structure

- **Maintainability**: Each module has a single responsibility
- **Testability**: Modules can be tested independently
- **Reusability**: Components can be reused in other projects
- **Scalability**: Easy to add new features or modify existing ones
- **Debugging**: Easier to isolate and fix issues
- **Collaboration**: Multiple developers can work on different modules

## 📊 Dependencies

- **config.py**: No dependencies (base configuration)
- **logger.py**: Depends on config.py
- **database.py**: Depends on config.py, logger.py
- **performance.py**: Depends on logger.py
- **tts.py**: Depends on config.py, logger.py, performance.py
- **llm.py**: Depends on config.py, logger.py, performance.py
- **tools.py**: Depends on config.py, logger.py, database.py
- **main.py**: Depends on all other modules

## 🔧 Configuration

All configuration is centralized in `config.py`. Key settings include:

- **Database**: `DB_PATH` for SQLite database location
- **TTS**: Voice, speed, and timeout settings
- **LLM**: Model, temperature, and processing parameters
- **Session**: Timeout and behavior settings
- **Services**: Supported IT services and pricing
