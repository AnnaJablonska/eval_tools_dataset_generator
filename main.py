"""Main entry point for the dataset generation tool."""

from dataset_generator import DatasetGenerator
from agent_response_generator import AgentResponseGenerator
from utils import setup_logging

if __name__ == "__main__":
    # Setup logging
    logger = setup_logging()
    logger.info("🚀 Starting AI Evaluation Dataset Generation Framework")
    
    try:
        # Generate synthetic queries
        logger.info("📊 Step 1: Generating synthetic queries...")
        dataset_generator = DatasetGenerator("config.yaml")
        # If you want to test different configuration use test_config file
        # dataset_generator = DatasetGenerator("test_config.yaml")
        dataset_generator.run()
        logger.info("✅ Synthetic queries generated successfully")

        # Generate AI agent responses
        logger.info("🤖 Step 2: Generating AI agent responses...")
        agent_response_generator = AgentResponseGenerator("config.yaml")
        agent_response_generator.run()
        logger.info("✅ AI agent responses generated successfully")
        
        logger.info("🎉 Dataset generation completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Error during dataset generation: {e}")
        raise