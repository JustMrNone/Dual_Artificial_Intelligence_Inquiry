# AI Conversation Module

Eternal discussion between two AI models using Ollama.

## Setup

```bash
poetry install
```

## Usage

### Run with default models (llama3.1 & llama3.2)

```bash
poetry run python start.py
```

### Run with custom models

```bash
poetry run python start.py model1 model2
```

Example:

```bash
poetry run python start.py llama3.1 mistral
```

## Module Usage

```python
from Module.eternal_discussion import Conversation

# Create conversation
conv = Conversation(
    modelone='llama3.1',
    modeltwo='llama3.2'
)

# Start discussion
conv.converse()
```

## Output

Conversations are saved to `History/Conversations.json` with full metadata.

## System Prompts

Edit prompts in `System_Prompts/One/` and `System_Prompts/Two/` folders
