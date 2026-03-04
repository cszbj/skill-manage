# Enterprise Skill Runtime

An enterprise-grade Skill Runtime system with LLM integration for building tool-calling agents.

## Features

- **Skill Registry**: Auto-discovery and validation of skills from `/skills` directory
- **Skill Schema Validation**: JSON Schema-based validation with `skill.yaml`
- **Skill Execution Runtime**: Timeout support, error handling, and audit logging
- **Multi-step Tool Calling**: Agent orchestrator for complex workflows
- **LLM Adapters**: Unified interface for Anthropic, OpenAI, and DeepSeek
- **Tool Router**: Maps LLM tool calls to skill executions

## Project Structure

```
skills/
  <skill_name>/
    skill.yaml      # Skill definition and schema
    handler.py      # Implementation

runtime/
  registry.py      # Skill registry and lifecycle management
  executor.py      # Skill execution with timeout/error handling
  validator.py     # Schema validation
  loader.py        # Dynamic skill loading

llm/
  anthropic_adapter.py
  openai_adapter.py
  deepseek_adapter.py

agent/
  orchestrator.py  # Multi-step tool-calling agent
  router.py        # Tool routing from LLM to skills

app/
  main.py          # CLI application
```

## Installation

```bash
pip install -r requirements.txt
```

Set your API key in `.env` or environment:
```bash
export ANTHROPIC_API_KEY=your_key
# or
export OPENAI_API_KEY=your_key
# or
export DEEPSEEK_API_KEY=your_key
```

## Usage

### Interactive Mode

```bash
python -m app.main --provider anthropic --interactive
```

### Single Prompt

```bash
python -m app.main --provider anthropic --prompt "What's the weather in Tokyo?"
```

### List Available Skills

```bash
python -m app.main --list-skills
```

## Web UI (API + Frontend)

### Start API server

```bash
pip install -r requirements.txt
uvicorn app.api_server:app --reload --port 8000
```

Environment (optional):

```bash
export SKLL_LLM_PROVIDER=anthropic   # or openai / deepseek / glm (if available)
export SKLL_LLM_MODEL=your_model
export SKLL_CORS_ORIGINS=http://localhost:5173

# Optional (default off): when importing Claude Code skills, let the LLM suggest skill.yaml `parameters`
# while keeping deterministic fallbacks and strict validation.
export SKLL_SKILLGEN_USE_LLM=1
export SKLL_SKILLGEN_LLM_TIMEOUT=15
export SKLL_SKILLGEN_LLM_MAX_TOKENS=512
export SKLL_SKILLGEN_LLM_TEMPERATURE=0.2
```

### Start frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend reads `VITE_API_BASE_URL` (see `frontend/env.example`). If not set, it defaults to `http://localhost:8000`.

### docs_writer skill & docs writing flow

This project ships with a built-in `docs_writer` skill that can create and edit Markdown documents under the project-level `docs/` directory. It is fully wired through the SkillRuntime (registry → executor → API → frontend).

Once the backend is running, you can do a system-level check for this skill:

1. **Check overall health**

   - Call `GET /api/health`
   - You will see:
     - `total_skills`, `loaded_skills`, `enabled_skills`, `execution_records`
     - plus:
       - `usable_skills`: number of skills that passed a lightweight smoke test
       - `unusable_skills`: number of skills that failed smoke test
       - `categories`: aggregated A/B/C counts

2. **Verify docs_writer is registered**

   - Call `GET /api/skills` and locate `docs_writer`
   - It should contain at least these parameters:
     - `action` (enum: `info` / `write` / `append`, required)
     - `path` (optional, target document path relative to `docs/`, e.g. `guide/intro.md`)
     - `content` (optional, Markdown content to write or append)
   - Its `category` should be `A` and `is_usable` should be `true` (startup runs a smoke test for all enabled skills, including `docs_writer`).

3. **Invoke docs_writer via the generic execute API**

   - Call `POST /api/skills/execute` with a body like:

   ```json
   {
     "skill_name": "docs_writer",
     "parameters": {
       "action": "write",
       "path": "getting-started.md",
       "content": "# Getting Started\\n\\nThis file was written via docs_writer."
     }
   }
   ```

   - Expected:
     - Response contains `success: true`, an `execution_id`, and `duration_ms`
     - A file `docs/getting-started.md` is created under the project root

4. **Use the frontend to call docs_writer via a unified form**

   With the frontend running:

   - Open the **Skills** page, search for `docs_writer`
   - Click the skill name to open **Skill Detail**
   - In the *Parameters* card:
     - choose `action` = `write` or `append`
     - set `path` (for example `guide/intro.md`)
     - set `content` to any Markdown text
   - Click **Execute skill**
   - The result appears in the *Execution response* card, and the corresponding file under `docs/` will be created or updated.

## Creating a New Skill

Create a new directory under `/skills/`:

```
skills/my_skill/
  skill.yaml
  handler.py
```

**skill.yaml**:
```yaml
name: my_skill
version: 1.0.0
description: My awesome skill
author: Your Name
timeout: 30
parameters:
  - name: input
    type: string
    required: true
tools:
  - name: do_something
    description: Does something
    parameters:
      - name: arg1
        type: string
        required: true
```

**handler.py**:
```python
class MySkillHandler:
    def __init__(self, config=None):
        self.config = config or {}

    async def execute(self, parameters, context=None):
        # Main skill logic
        return {"success": True, "data": ...}

    async def do_something(self, arg1):
        # Tool method
        return {"result": ...}

    def get_tools(self):
        return {"do_something": self.do_something}
```

## License

MIT
