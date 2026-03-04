"""Main application for the Enterprise Skill Runtime."""

import asyncio
import signal
import sys
from pathlib import Path
from typing import Optional
import logging

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from runtime import SkillRegistry, SkillExecutor
from agent import ToolRouter, AgentOrchestrator, OrchestratorConfig
from agent import bash_tool
from llm import create_adapter, list_providers, is_available


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SkillRuntimeApp:
    """
    Main application for the Enterprise Skill Runtime.

    Provides a complete runtime environment for skills with LLM integration.
    """

    def __init__(
        self,
        skills_dir: Optional[Path] = None,
        llm_provider: str = "anthropic",
        llm_config: dict = None
    ):
        """
        Initialize the runtime application.

        Args:
            skills_dir: Directory containing skills (defaults to ./skills)
            llm_provider: LLM provider (anthropic, openai, deepseek)
            llm_config: Additional LLM configuration
        """
        self.skills_dir = Path(skills_dir or Path(__file__).parent.parent / "skills")

        # Check provider availability
        if not is_available(llm_provider):
            available = [p for p in list_providers() if is_available(p)]
            raise ValueError(
                f"LLM provider '{llm_provider}' is not available. "
                f"Available providers: {', '.join(available)}"
            )

        # Initialize LLM adapter
        llm_config = llm_config or {}
        self.llm = create_adapter(llm_provider, **llm_config)

        # Initialize registry
        self.registry = SkillRegistry(self.skills_dir)

        # Initialize executor
        self.executor = SkillExecutor(
            self.registry,
            default_timeout=30,
            enable_audit_log=True
        )

        # Initialize router
        self.router = ToolRouter(self.executor)

        # Register built-in tools (bash, etc.)
        bash = bash_tool.get_bash_tool()
        self.router.register_builtin_tool(
            name="bash",
            description="Execute shell commands. Use this when you need to run commands like curl, python, grep, etc. Be careful with destructive commands.",
            handler=bash.execute,
            parameters={
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The shell command to execute"
                    },
                    "timeout": {
                        "type": "number",
                        "description": "Optional timeout in seconds (default: 30)"
                    }
                },
                "required": ["command"]
            }
        )

        # Initialize orchestrator
        self.orchestrator = AgentOrchestrator(
            self.llm,
            self.router,
            OrchestratorConfig(
                max_iterations=10,
                max_tool_calls_per_iteration=5,
                stop_on_first_error=False
            )
        )

        self._running = False

    async def initialize(self) -> None:
        """Initialize the runtime (discover and register skills)."""
        logger.info("Initializing Skill Runtime...")

        # Discover and register skills
        summary = await self.registry.initialize()
        logger.info(f"Registered {summary['registered']} skills")

        # Register tools from skills
        for skill in self.registry.list_skills():
            await self.load_skill(skill.name)

        # Health check
        health = self.registry.get_health_status()
        logger.info(f"Runtime health: {health}")

    async def load_skill(self, skill_name: str) -> bool:
        """Load a skill and register its tools."""
        success = await self.registry.load_skill(skill_name)
        if success:
            self.router.register_tools_from_skill(skill_name)
            logger.info(f"Loaded and registered tools for '{skill_name}'")
        return success

    async def execute_skill(
        self,
        skill_name: str,
        parameters: dict,
        context: dict = None
    ) -> dict:
        """Execute a single skill directly."""
        return await self.executor.execute(
            skill_name,
            parameters,
            context
        )

    async def run_agent(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        context: dict = None
    ) -> dict:
        """
        Run the agent orchestrator with a prompt.

        The agent will use available tools to complete the request.
        """
        return await self.orchestrator.run(
            prompt,
            context,
            system_prompt
        )

    def list_skills(self) -> list:
        """List all registered skills."""
        return self.registry.list_skills()

    def list_tools(self) -> list:
        """List all available tools."""
        return self.router.get_all_tools()

    async def shutdown(self) -> None:
        """Shutdown the runtime gracefully."""
        logger.info("Shutting down Skill Runtime...")
        await self.registry.shutdown()
        logger.info("Shutdown complete")

    async def run_interactive(self) -> None:
        """Run an interactive REPL session."""
        print("\n" + "=" * 50)
        print("  Enterprise Skill Runtime - Interactive Mode")
        print("=" * 50)
        print("\nCommands:")
        print("  /skills    - List available skills")
        print("  /tools     - List available tools")
        print("  /health    - Show runtime health")
        print("  /quit      - Exit")
        print("\nOr just type a prompt to run the agent!\n")

        while True:
            try:
                user_input = input(">>> ").strip()

                if not user_input:
                    continue

                if user_input == "/quit":
                    break

                if user_input == "/skills":
                    for skill in self.list_skills():
                        status = "loaded" if skill.loaded else "unloaded"
                        print(f"  - {skill.name} (v{skill.version}) [{status}]")
                    continue

                if user_input == "/tools":
                    for tool in self.list_tools():
                        print(f"  - {tool['name']}: {tool.get('description', '')}")
                    continue

                if user_input == "/health":
                    health = self.registry.get_health_status()
                    print(f"  Total skills: {health['total_skills']}")
                    print(f"  Loaded: {health['loaded_skills']}")
                    print(f"  Enabled: {health['enabled_skills']}")
                    print(f"  Executions: {health['execution_records']}")
                    continue

                # Run agent
                print("\nRunning agent...")
                result = await self.run_agent(user_input)

                if result.get("success"):
                    response = result.get("response", {})
                    content = response.get("content", [])

                    for block in content:
                        if block.get("type") == "text":
                            print(f"\n{block['text']}")
                else:
                    print(f"\nError: {result.get('error', 'Unknown error')}")

                print(f"\n[Iterations: {result.get('iterations', 0)}, Tool calls: {result.get('tool_calls_count', 0)}]\n")

            except KeyboardInterrupt:
                print("\nUse /quit to exit")
            except EOFError:
                break
            except Exception as e:
                logger.error(f"Error: {e}")
                print(f"\nError: {e}\n")


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Enterprise Skill Runtime")
    parser.add_argument(
        "--provider",
        choices=["anthropic", "openai", "deepseek", "glm", "zhipu"],
        default="anthropic",
        help="LLM provider to use"
    )
    parser.add_argument(
        "--model",
        help="Override default model"
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run in interactive mode"
    )
    parser.add_argument(
        "--prompt",
        help="Run agent with a single prompt"
    )
    parser.add_argument(
        "--list-skills",
        action="store_true",
        help="List available skills and exit"
    )

    args = parser.parse_args()

    # Build LLM config
    llm_config = {}
    if args.model:
        llm_config["model"] = args.model

    # Create app
    app = SkillRuntimeApp(
        llm_provider=args.provider,
        llm_config=llm_config
    )

    # Initialize
    await app.initialize()

    # Handle commands
    if args.list_skills:
        print("\nAvailable Skills:")
        for skill in app.list_skills():
            print(f"  - {skill.name} (v{skill.version})")
            print(f"    {skill.description}")
            if skill.tools:
                for tool in skill.tools:
                    print(f"      • {tool['name']}: {tool.get('description', '')}")
        return

    if args.interactive:
        await app.run_interactive()
    elif args.prompt:
        result = await app.run_agent(args.prompt)
        if result.get("success"):
            response = result.get("response", {})
            content = response.get("content", [])
            for block in content:
                if block.get("type") == "text":
                    print(block["text"])
        else:
            print(f"Error: {result.get('error')}")
    else:
        # Default to interactive
        await app.run_interactive()

    # Cleanup
    await app.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutdown complete")
