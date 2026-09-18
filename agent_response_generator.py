import os
import json
import time
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from concurrent.futures import ThreadPoolExecutor, as_completed
from jinja2 import Template
from litellm import completion
from dotenv import load_dotenv
from tqdm import tqdm
from config_models import DatasetConfig, GenerationResult
from utils import ResponseParser, ErrorHandler, FileManager, setup_logging

load_dotenv()

class AgentResponseGenerator:
    def __init__(self, config_path: str):
        """Initialize the agent response generator."""
        # Setup logging
        self.logger = setup_logging()
        
        # Load and validate configuration using Pydantic models
        self.config = DatasetConfig.from_yaml(config_path)
        
        self.agent_model = self.config.agent_model
        self.agent_prompt_path = self.config.agent_prompt_template
        self.input_csv = Path(self.config.agent_input_csv)
        self.output_csv = Path(self.config.agent_output_csv)
        self.max_workers = self.config.max_workers
        
        # Agent configuration
        self.agent_name = self.config.agent_name
        self.agent_personality = self.config.agent_personality
        self.agent_expertise = self.config.agent_expertise
        
        # Initialize LLM client
        from llm_client import LLMClient
        self.llm_client = LLMClient(self.agent_model)
        
        # Debug: Print config values
        self.logger.info(f"🔧 Config loaded from: {config_path}")
        self.logger.info(f"📂 Input CSV: {self.input_csv}")
        self.logger.info(f"📂 Output CSV: {self.output_csv}")
        
    def _call_llm(self, messages: List[Dict[str, str]]) -> str:
        """Call the LLM with retry logic."""
        # Use the new LLM client for simple calls
        result = self.llm_client.call_simple(messages)
        
        if not result.is_success:
            raise ValueError(f"LLM call failed: {result.error}")
        
        return result.data
    
    def _render_agent_prompt(self, query: str, dimension_tuple: Dict[str, Any]) -> str:
        """Render the agent prompt template with the given context."""
        template_content = FileManager.load_text_file(self.agent_prompt_path)
        template = Template(template_content)
        
        return template.render(
            query=query,
            dimension_tuple=json.dumps(dimension_tuple, indent=2),
            agent_name=self.agent_name,
            agent_personality=self.agent_personality,
            agent_expertise=self.agent_expertise
        )
    
    def generate_response_for_query(self, query: str, dimension_tuple: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a response for a single query."""
        try:
            # Parse dimension tuple if it's a string
            if isinstance(dimension_tuple, str):
                dimension_tuple = json.loads(dimension_tuple)
            
            prompt = self._render_agent_prompt(query, dimension_tuple)
            messages = [{"role": "user", "content": prompt}]
            
            response = self._call_llm(messages)
            
            return {
                "agent_response": response,
                "success": True,
                "error": None
            }
        except Exception as e:
            return {
                "agent_response": "",
                "success": False,
                "error": str(e)
            }
    
    def generate_responses_for_dataset(self) -> List[Dict[str, Any]]:
        """Generate responses for all queries in the synthetic dataset."""
        # Load the synthetic queries
        if not self.input_csv.exists():
            raise FileNotFoundError(f"Input CSV not found: {self.input_csv}")
        
        df = pd.read_csv(self.input_csv)
        
        # Filter queries based on is_realistic_and_kept column
        # Keep queries where the column is empty or contains "yes"
        # Exclude queries where the column contains "no"
        if 'is_realistic_and_kept' in df.columns:
            # Convert to string and handle NaN values
            df['is_realistic_and_kept'] = df['is_realistic_and_kept'].fillna('').astype(str)
            
            # Filter: keep empty values and "yes", exclude "no"
            filtered_df = df[
                (df['is_realistic_and_kept'] == '') | 
                (df['is_realistic_and_kept'].str.lower() == 'yes')
            ].copy()
            
            excluded_count = len(df) - len(filtered_df)
            print(f"📊 Filtering dataset:")
            print(f"   Total queries: {len(df)}")
            print(f"   Realistic queries (kept): {len(filtered_df)}")
            print(f"   Unrealistic queries (excluded): {excluded_count}")
            
            if excluded_count > 0:
                excluded_queries = df[df['is_realistic_and_kept'].str.lower() == 'no']
                print(f"   Excluded query IDs: {excluded_queries['id'].tolist()}")
        else:
            print("⚠️  Warning: 'is_realistic_and_kept' column not found. Processing all queries.")
            filtered_df = df
        
        results = []
        
        print(f"Generating responses for {len(filtered_df)} queries using {self.agent_model}...")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {}
            
            for _, row in filtered_df.iterrows():
                query = str(row['query'])
                dimension_tuple = json.loads(str(row['dimension_tuple_json']))
                
                future = executor.submit(
                    self.generate_response_for_query, 
                    query, 
                    dimension_tuple
                )
                futures[future] = row
            
            with tqdm(total=len(futures), desc="Generating responses") as pbar:
                for future in as_completed(futures):
                    row = futures[future]
                    try:
                        response_result = future.result()
                        
                        # Combine original data with agent response
                        complete_entry = {
                            "id": row['id'],
                            "query": row['query'],
                            "dimension_tuple_json": row['dimension_tuple_json'],
                            "response": response_result["agent_response"],
                            "success": response_result["success"],
                            "error": response_result["error"]
                        }
                        
                        results.append(complete_entry)
                        
                    except Exception as e:
                        print(f"Error processing query {row['id']}: {e}")
                        # Add entry with error
                        results.append({
                            "id": row['id'],
                            "query": row['query'],
                            "dimension_tuple_json": row['dimension_tuple_json'],
                            "response": "",
                            "success": False,
                            "error": str(e)
                        })
                    
                    pbar.update(1)
        
        return results
    
    def save_complete_dataset(self, data: List[Dict[str, Any]]):
        """Save the complete dataset with queries and responses."""
        df = pd.DataFrame(data)
        
        # Ensure columns are in a logical order
        column_order = [
            "id", "query", "dimension_tuple_json", "response", "success", "error"
        ]
        df = df.reindex(columns=column_order)
        
        df.to_csv(self.output_csv, index=False)
        
        # Print statistics
        total_queries = len(df)
        successful_responses = len(df[df['success'] == True])
        failed_responses = total_queries - successful_responses
        
        print(f"\n📊 Dataset Generation Complete!")
        print(f"📁 Saved to: {self.output_csv}")
        print(f"📈 Total queries: {total_queries}")
        print(f"✅ Successful responses: {successful_responses}")
        print(f"❌ Failed responses: {failed_responses}")
        print(f"📊 Success rate: {(successful_responses/total_queries)*100:.1f}%")
        
        if failed_responses > 0:
            print(f"\n⚠️  Failed queries:")
            failed_df = df[df['success'] == False]
            for _, row in failed_df.iterrows():
                print(f"   ID {row['id']}: {row['error']}")
    
    def run(self):
        """Run the complete response generation process."""
        print(f"🤖 Starting AI Agent Response Generation")
        print(f"📖 Agent: {self.agent_name}")
        print(f"🧠 Model: {self.agent_model}")
        print(f"📝 Personality: {self.agent_personality}")
        print(f"🎯 Expertise: {self.agent_expertise}")
        print("-" * 50)
        
        dataset = self.generate_responses_for_dataset()
        self.save_complete_dataset(dataset) 