#!/usr/bin/env python3
"""
Open-Source Local AI Agent
- Uses Real Local LLMs (via Ollama)
- No API Keys Required
- Multitasking Capable
- Portable (Python Standard Lib + Requests)
"""

import os
import sys
import json
import subprocess
import threading
import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any, Optional

# Try to import requests, if not found, guide user
try:
    import requests
except ImportError:
    print("Error: 'requests' library not found.")
    print("Please install it: pip install requests")
    sys.exit(1)

class LocalAIAgent:
    def __init__(self, model: str = "llama3.2", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        self.tools = self._define_tools()
        self.history = []

    def _define_tools(self) -> List[Dict]:
        """Define capabilities the AI can use."""
        return [
            {
                "name": "execute_shell",
                "description": "Execute a shell command safely. Use for file ops, system info, installing packages.",
                "parameters": {"command": "string"}
            },
            {
                "name": "read_file",
                "description": "Read content of a file.",
                "parameters": {"path": "string"}
            },
            {
                "name": "write_file",
                "description": "Write content to a file.",
                "parameters": {"path": "string", "content": "string"}
            },
            {
                "name": "list_directory",
                "description": "List files in a directory.",
                "parameters": {"path": "string"}
            },
            {
                "name": "final_answer",
                "description": "Provide the final result to the user.",
                "parameters": {"answer": "string"}
            }
        ]

    def _call_ollama(self, prompt: str) -> Optional[str]:
        """Send prompt to local Ollama instance."""
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.7}
        }
        
        try:
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            return response.json().get("response")
        except requests.exceptions.ConnectionError:
            print("\n[ERROR] Could not connect to Ollama. Is it running? (ollama serve)")
            return None
        except Exception as e:
            print(f"\n[ERROR] Ollama request failed: {e}")
            return None

    def _execute_tool(self, tool_name: str, args: Dict) -> str:
        """Execute a specific tool based on AI decision."""
        print(f"  🛠️  Executing: {tool_name}({args})")
        
        try:
            if tool_name == "execute_shell":
                cmd = args.get("command", "")
                # Security: Basic sanitization
                if any(bad in cmd for bad in ["rm -rf /", "sudo rm", "> /dev/sda"]):
                    return "Error: Dangerous command blocked."
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
                return f"Stdout:\n{result.stdout}\nStderr:\n{result.stderr}"
            
            elif tool_name == "read_file":
                path = args.get("path", "")
                if not os.path.exists(path):
                    return "Error: File not found."
                with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()[:5000] # Limit output size
            
            elif tool_name == "write_file":
                path = args.get("path", "")
                content = args.get("content", "")
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                return f"Successfully wrote to {path}"
            
            elif tool_name == "list_directory":
                path = args.get("path", ".")
                files = os.listdir(path)
                return "\n".join(files[:50]) # Limit list
            
            elif tool_name == "final_answer":
                return args.get("answer", "")
            
            else:
                return f"Error: Unknown tool {tool_name}"
                
        except Exception as e:
            return f"Error executing tool: {str(e)}"

    def _parse_action(self, response: str) -> Optional[Dict]:
        """Parse JSON action from LLM response."""
        # Look for JSON block
        match = re.search(r'\{.*\}', response, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                return None
        return None

    def run_task(self, task: str) -> str:
        """Main ReAct loop: Reason -> Act -> Observe."""
        print(f"\n🤖 Agent starting task: '{task}' (Model: {self.model})")
        
        system_prompt = f"""
You are an autonomous AI agent running locally. You have access to these tools:
{json.dumps(self.tools, indent=2)}

Format your response as a JSON object to take action:
{{
    "thought": "Your reasoning here",
    "action": "tool_name",
    "action_input": {{ "param": "value" }}
}}

If you have the final answer, use action: "final_answer".
Do not output markdown code blocks. Just raw JSON.
User Task: {task}
"""
        
        max_steps = 10
        for step in range(max_steps):
            print(f"\n--- Step {step + 1} ---")
            
            # Construct conversation history for context
            full_prompt = system_prompt
            if self.history:
                full_prompt += "\n\nHistory:\n" + "\n".join(self.history[-6:]) # Last 6 turns
            
            response = self._call_ollama(full_prompt)
            if not response:
                return "Failed to get response from AI."
            
            print(f"🧠 AI Thought: {response[:100]}...")
            
            action_data = self._parse_action(response)
            if not action_data:
                # Fallback if AI talks too much without JSON
                if "final answer" in response.lower():
                    return response
                self.history.append(f"AI: {response}")
                continue
            
            action = action_data.get("action")
            inputs = action_data.get("action_input", {})
            
            if action == "final_answer":
                result = inputs.get("answer", "Task completed.")
                print(f"\n✅ Final Answer: {result}")
                return result
            
            # Execute tool
            observation = self._execute_tool(action, inputs)
            self.history.append(f"Thought: {action_data.get('thought')}")
            self.history.append(f"Action: {action}, Input: {inputs}")
            self.history.append(f"Observation: {observation}")
            
        return "Max steps reached without final answer."

    def run_multitask(self, tasks: List[str]) -> List[str]:
        """Run multiple tasks concurrently."""
        results = []
        print(f"\n🚀 Starting multitasking mode with {len(tasks)} tasks...")
        
        def worker(task):
            return self.run_task(task)
        
        with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
            results = list(executor.map(worker, tasks))
            
        return results

def main():
    parser = argparse.ArgumentParser(description="Local Open-Source AI Agent")
    parser.add_argument("task", nargs="*", help="Task(s) to perform")
    parser.add_argument("--model", default="llama3.2", help="Ollama model name (default: llama3.2)")
    parser.add_argument("--url", default="http://localhost:11434", help="Ollama API URL")
    parser.add_argument("--demo", action="store_true", help="Run demo tasks")
    
    args = parser.parse_args()
    
    agent = LocalAIAgent(model=args.model, base_url=args.url)
    
    if args.demo:
        tasks = [
            "List the first 5 files in the current directory.",
            "Create a file named 'test_agent.txt' with content 'Hello from AI'.",
            "Tell me the current date using a shell command."
        ]
        results = agent.run_multitask(tasks)
        print("\n--- Demo Results ---")
        for i, res in enumerate(results):
            print(f"Task {i+1}: {res}")
            
    elif args.task:
        task_str = " ".join(args.task)
        # Check if multiple tasks separated by semicolon
        if ";" in task_str:
            tasks = [t.strip() for t in task_str.split(";")]
            results = agent.run_multitask(tasks)
        else:
            result = agent.run_task(task_str)
            print(f"\nResult: {result}")
    else:
        print("Usage: python agent.py 'your task here'")
        print("       python agent.py --demo")
        print("\nMake sure Ollama is running: ollama serve")

if __name__ == "__main__":
    main()
