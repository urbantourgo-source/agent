# Lightweight Multitasking AI Agent

A fully open-source, lightweight AI agent that runs locally without requiring any API keys. Built with Python, it supports multitasking and can perform various tasks including:

- **File Operations**: Read, write, organize files
- **Web Scraping**: Extract data from websites
- **Data Analysis**: Process CSV, JSON, Excel files
- **Code Execution**: Run Python code snippets safely
- **System Commands**: Execute shell commands securely
- **Text Processing**: Search, replace, analyze text
- **Task Scheduling**: Run multiple tasks concurrently

## Features

✅ **No API Keys Required** - Runs completely offline with local processing
✅ **Lightweight** - Minimal dependencies, fast startup
✅ **Multitasking** - Concurrent task execution with async support
✅ **Portable** - Runs anywhere Python is available
✅ **Extensible** - Easy to add new capabilities
✅ **Secure** - Sandboxed code execution

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the agent
python agent.py

# Or run with specific task
python agent.py --task "analyze data.csv"
```

## Usage Examples

```python
from agent import AIAgent

# Initialize agent
agent = AIAgent()

# Single task
result = agent.execute("List all Python files in current directory")

# Multiple concurrent tasks
tasks = [
    "Count lines in README.md",
    "Find all TODO comments in .py files",
    "Create a backup of config files"
]
results = agent.execute_multiple(tasks)

# Custom task with parameters
result = agent.execute_task(
    task_type="file_operation",
    action="search",
    pattern="*.py",
    recursive=True
)
```

## Architecture

The agent uses a modular architecture:
- **Task Router**: Routes tasks to appropriate handlers
- **Task Handlers**: Specialized modules for different task types
- **Executor**: Manages concurrent task execution
- **Security Layer**: Validates and sanitizes inputs

## License

MIT License - Free to use, modify, and distribute
