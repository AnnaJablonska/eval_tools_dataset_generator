"""Main entry point for the agent response generation tool."""

import sys
from pathlib import Path
from agent_response_generator import AgentResponseGenerator

ERROR_MESSAGES = {
    "CONFIG_NOT_FOUND": "Configuration file not found: {}",
}

PROGRESS_MESSAGES = {
    "STARTING_AGENT_GEN": "🤖 Starting AI Agent Response Generation",
    "AGENT_COMPLETE": "✅ Agent response generation completed successfully!",
} 

def main(config_path: str = "config.yaml") -> None:
    """Main function to run the agent response generation process."""
    try:
        if not Path(config_path).exists():
            print(f"❌ {ERROR_MESSAGES['CONFIG_NOT_FOUND'].format(config_path)}")
            sys.exit(1)
        
        print(PROGRESS_MESSAGES["STARTING_AGENT_GEN"])
        generator = AgentResponseGenerator(config_path)
        generator.run()
        print(PROGRESS_MESSAGES["AGENT_COMPLETE"])
        
    except Exception as e:
        print(f"❌ Error during agent response generation: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 