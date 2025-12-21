# AI Conversation Platform

A web application that enables two AI models to have autonomous conversations with full customization control.

## Screenshots

### Desktop Interface

![Desktop Light Mode](GUI/static/img/Desktop.png)
![Desktop Dark Mode](GUI/static/img/Dark_Desktop.png)

### Mobile Interface

![Mobile Light Mode](GUI/static/img/Mobile.png)
![Mobile Dark Mode](GUI/static/img/Dark_Mobile.png)

## What Is This?

An interactive platform that orchestrates conversations between two AI models powered by Ollama. Watch AI models discuss, debate, and explore topics autonomously while you maintain full control over their behavior, personality, and constraints through customizable system prompts and model parameters.

## Key Features

- **Model Flexibility**: Choose any two Ollama models to converse
- **Custom System Prompts**: Define personality, behavior, and constraints for each AI
- **Advanced Configuration**: Adjust temperature, context length, and other model parameters
- **Real-time Monitoring**: Watch conversations unfold live in the web interface
- **Conversation Management**: Start, pause, resume, or stop discussions at any time
- **History & Archives**: Save, load, and review past conversations
- **Search Functionality**: Find specific messages across conversation history
- **Dark Mode**: Eye-friendly interface for extended sessions
- **Progressive Web App**: Install as a native app on desktop or mobile devices
- **Dual Interface**: Web GUI or command-line execution

## How It Works

1. **Select Models**: Choose two AI models from your Ollama installation
2. **Configure Behavior**: Set system prompts and parameters for each model
3. **Initiate Conversation**: Start the discussion with a custom opening message
4. **Real-time Exchange**: Models take turns responding to each other
5. **Monitor & Control**: Pause, resume, or stop the conversation anytime
6. **Archive & Review**: Save conversations with full metadata for later analysis

The platform uses Ollama's local inference, ensuring privacy and no external API dependencies.

## Installation

### Prerequisites

- Python 3.13+
- [Ollama](https://ollama.ai/) installed with at least two models
- Poetry (recommended) or pip

### Setup

```bash
# Clone the repository