#!/usr/bin/env python3
"""Lightweight Multitasking AI Agent - No API Keys Required"""

import asyncio, json, os, re, sys, glob, csv, hashlib
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor

@dataclass
class TaskResult:
    task_id: str
    task_type: str
    success: bool
    result: Any
    error: Optional[str] = None
    execution_time: float = 0.0

class SecurityValidator:
    DANGEROUS_PATTERNS = [r"__import__", r"eval\s*\(", r"exec\s*\(", r"rm\s+-rf\s+/"]
    
    @classmethod
    def is_safe_command(cls, command: str) -> tuple:
        for pattern in cls.DANGEROUS_PATTERNS:
            if re.search(pattern, command, re.IGNORECASE):
                return False, f"Dangerous pattern: {pattern}"
        return True, "OK"
    
    @classmethod
    def sanitize_path(cls, path: str) -> str:
        return os.path.normpath(os.path.abspath(path))

class FileOperationHandler:
    def can_handle(self, task_type: str) -> bool:
        return task_type in ["file_operation", "file", "files"]
    
    async def execute(self, action: str, path: str = None, pattern: str = None, **kwargs) -> TaskResult:
        try:
            result = None
            if action == "list":
                if pattern:
                    files = glob.glob(pattern, recursive=True)
                elif path:
                    files = os.listdir(SecurityValidator.sanitize_path(path))
                else:
                    files = os.listdir(".")
                result = {"files": files, "count": len(files)}
            elif action == "count_lines":
                safe_path = SecurityValidator.sanitize_path(path)
                with open(safe_path, "r") as f:
                    lines = sum(1 for _ in f)
                result = {"lines": lines}
            return TaskResult(task_id=kwargs.get("task_id", "x"), task_type="file_operation", success=True, result=result)
        except Exception as e:
            return TaskResult(task_id=kwargs.get("task_id", "x"), task_type="file_operation", success=False, result=None, error=str(e))

class SystemCommandHandler:
    def can_handle(self, task_type: str) -> bool:
        return task_type in ["system_command", "shell", "command"]
    
    async def execute(self, command: str, timeout: int = 30, **kwargs) -> TaskResult:
        try:
            is_safe, msg = SecurityValidator.is_safe_command(command)
            if not is_safe:
                return TaskResult(task_id=kwargs.get("task_id", "x"), task_type="system_command", success=False, result=None, error=msg)
            process = await asyncio.create_subprocess_shell(command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
            result = {"stdout": stdout.decode("utf-8"), "stderr": stderr.decode("utf-8"), "return_code": process.returncode}
            return TaskResult(task_id=kwargs.get("task_id", "x"), task_type="system_command", success=process.returncode == 0, result=result)
        except Exception as e:
            return TaskResult(task_id=kwargs.get("task_id", "x"), task_type="system_command", success=False, result=None, error=str(e))

class AIAgent:
    def __init__(self, max_workers: int = 4):
        self.handlers = [FileOperationHandler(), SystemCommandHandler()]
        self.max_workers = max_workers
        self.task_history = []
    
    def _generate_task_id(self) -> str:
        return hashlib.md5(datetime.now().isoformat().encode()).hexdigest()[:12]
    
    def _parse_natural_language(self, query: str) -> Dict[str, Any]:
        q = query.lower()
        if any(w in q for w in ["list", "show", "find files"]):
            if ".py" in q or "python" in q:
                return {"task_type": "file_operation", "action": "list", "pattern": "*.py"}
            return {"task_type": "file_operation", "action": "list"}
        if "count" in q and "line" in q:
            match = re.search(r"in\s+([\w./\-]+)", q)
            return {"task_type": "file_operation", "action": "count_lines", "path": match.group(1) if match else None}
        return {"task_type": "system_command", "command": query}
    
    def _get_handler(self, task_type: str):
        for h in self.handlers:
            if h.can_handle(task_type):
                return h
        return None
    
    async def execute_async(self, task, **kwargs) -> TaskResult:
        start = datetime.now()
        task_id = self._generate_task_id()
        task_dict = self._parse_natural_language(task) if isinstance(task, str) else task
        task_dict["task_id"] = task_id
        handler = self._get_handler(task_dict.get("task_type", "unknown"))
        if handler:
            result = await handler.execute(**task_dict)
        else:
            result = TaskResult(task_id=task_id, task_type="unknown", success=False, result=None, error="No handler")
        result.execution_time = (datetime.now() - start).total_seconds()
        self.task_history.append(result)
        return result
    
    def execute(self, task, **kwargs) -> TaskResult:
        return asyncio.run(self.execute_async(task, **kwargs))
    
    def execute_multiple(self, tasks: List, **kwargs) -> List[TaskResult]:
        async def run():
            sem = asyncio.Semaphore(self.max_workers)
            async def limited(t):
                async with sem:
                    return await self.execute_async(t, **kwargs)
            return await asyncio.gather(*[limited(t) for t in tasks], return_exceptions=True)
        results = asyncio.run(run())
        return [r if isinstance(r, TaskResult) else TaskResult("x", "x", False, None, str(r)) for r in results]
    
    def get_statistics(self) -> Dict:
        if not self.task_history:
            return {"total_tasks": 0}
        successful = sum(1 for t in self.task_history if t.success)
        return {"total_tasks": len(self.task_history), "successful": successful, "failed": len(self.task_history) - successful}

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Lightweight AI Agent")
    parser.add_argument("--task", "-t", type=str, help="Task to execute")
    parser.add_argument("--demo", "-d", action="store_true", help="Run demo")
    args = parser.parse_args()
    agent = AIAgent()
    if args.demo:
        print("Running demo...\n")
        tasks = ["List all Python files", "Count lines in README.md", "Show directory"]
        results = agent.execute_multiple(tasks)
        for i, (t, r) in enumerate(zip(tasks, results), 1):
            status = "OK" if r.success else "FAIL"
            print(f"{i}. {t}: [{status}] ({r.execution_time:.2f}s)")
            if r.result:
                print(f"   Result: {json.dumps(r.result, default=str)[:150]}...")
        print(f"\nStats: {agent.get_statistics()}")
    elif args.task:
        r = agent.execute(args.task)
        status = "OK" if r.success else "FAIL"
        print(f"[{status}] {r.result if r.success else r.error}")
    else:
        print("Interactive mode. Type 'quit' to exit.")
        while True:
            try:
                inp = input("> ").strip()
                if inp.lower() in ["quit", "exit"]:
                    break
                if inp:
                    r = agent.execute(inp)
                    status = "OK" if r.success else "FAIL"
                    output = json.dumps(r.result, default=str, indent=2) if r.success else r.error
                    print(f"[{status}] {output}")
            except (KeyboardInterrupt, EOFError):
                break

if __name__ == "__main__":
    main()
