from pathlib import Path
import json
from datetime import datetime

MEMORY_FILE = Path("agent_memory.json")

TARGETS = {
    Path("notes/week1.md"): "Week 1 Notes\n\nCreated by the mini agent.",
    Path("agent_output.txt"): "The mini agent completed its week 1 task."
}


def load_memory():
    if MEMORY_FILE.exists():
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    return []


def save_memory(memory):
    MEMORY_FILE.write_text(json.dumps(memory, indent=2), encoding="utf-8")


def observe():
    """Return the target files that do not exist yet."""
    return [path for path in TARGETS if not path.exists()]


def decide(missing_files):
    """Choose the next action."""
    return missing_files[0] if missing_files else None


def write_file_tool(path):
    """Tool used by the agent to change the environment."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TARGETS[path], encoding="utf-8")


def remember(memory, message):
    """Store a message in the agent's memory."""
    memory.append({"time": datetime.now().isoformat(), "event": message})
    save_memory(memory)


def run_agent():
    memory = load_memory()

    while True:
        missing = observe()
        next_file = decide(missing)

        if next_file is None:
            remember(memory, "Completed.")
            print("All tasks completed.")
            return

        print(f"Observed missing file: {next_file}")
        print(f"Decision: Create {next_file}")
        write_file_tool(next_file)
        remember(memory, f"Created {next_file} at {datetime.now().isoformat()}")
        print(f"Created {next_file}.")


if __name__ == "__main__":
    run_agent()