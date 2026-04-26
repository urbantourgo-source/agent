# Open-Source Local AI Agent

A lightweight, multitasking AI agent that uses **real local LLMs** (no API keys required).

## Features

- ✅ **Real AI Model**: Uses local LLMs via Ollama (Llama 3.2, Mistral, Phi-3, etc.)
- ✅ **No API Keys**: 100% local execution, no cloud dependencies
- ✅ **Multitasking**: Concurrent task execution with thread pooling
- ✅ **Portable**: Runs anywhere with Python 3.7+ and Ollama
- ✅ **Tool Use**: AI can execute shell commands, read/write files, browse directories
- ✅ **ReAct Architecture**: Reasoning + Acting loop for autonomous task completion

## Prerequisites

1. **Install Ollama**: https://ollama.com
   ```bash
   # Linux/Mac
   curl -fsSL https://ollama.com/install.sh | sh
   
   # Windows: Download from ollama.com
   ```

2. **Pull a model**:
   ```bash
   ollama pull llama3.2
   # Or any other model: mistral, phi3, gemma2, etc.
   ```

3. **Start Ollama**:
   ```bash
   ollama serve
   ```

4. **Install Python dependencies**:
   ```bash
   pip install requests
   ```

## Usage

### Single Task
```bash
python agent.py "List all Python files in this directory"
```

### Multiple Tasks (Multitasking)
```bash
python agent.py "Find all .txt files; Create a summary file; Count total lines"
```

### Demo Mode
```bash
python agent.py --demo
```

### Custom Model
```bash
python agent.py --model mistral "Your task here"
```

### Custom Ollama URL
```bash
python agent.py --url http://remote-server:11434 "Your task here"
```

## How It Works

1. **ReAct Loop**: The agent follows a Reason-Act-Observe cycle
2. **Tool Selection**: The LLM decides which tool to use based on the task
3. **Execution**: Tools are executed safely with sanitization
4. **Iteration**: Results are fed back to the LLM until task completion

## Available Tools

- `execute_shell`: Run system commands
- `read_file`: Read file contents
- `write_file`: Create/modify files
- `list_directory`: Browse folders
- `final_answer`: Return results to user

## Security

- Dangerous commands (`rm -rf /`, etc.) are blocked
- Command timeout protection (30s)
- File read limits (5000 chars)

## License

MIT License - Free for personal and commercial use
