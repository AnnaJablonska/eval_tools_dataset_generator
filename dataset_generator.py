import os
import json
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any
from pydantic import create_model, BaseModel, Field
from concurrent.futures import ThreadPoolExecutor, as_completed
from jinja2 import Template
from tqdm import tqdm
from llm_client import LLMClient
from config_models import DatasetConfig, GenerationResult, ValidationResult
from utils import ResponseParser, DimensionValidator, ErrorHandler, FileManager, setup_logging

class DatasetGenerator:
    def __init__(self, config_path: str):
        # Setup logging
        self.logger = setup_logging()
        
        # Load and validate configuration using Pydantic models
        self.config = DatasetConfig.from_yaml(config_path)
        
        self.dimension_data = self._load_dimensions(self.config.dimension_file)
        self.dimension_keys = list(self.dimension_data.keys())
        self.DimensionTuple = self._create_dynamic_model(self.dimension_keys)
        self.model_name = self.config.model_name
        self.num_tuples = self.config.num_tuples
        self.num_queries_per_tuple = self.config.num_queries_per_tuple
        self.tuples_prompt_path = self.config.tuples_prompt_template
        self.queries_prompt_path = self.config.queries_prompt_template
        self.output_csv = Path(self.config.dataset_output_csv)
        self.max_workers = self.config.max_workers
        
        # Initialize LLM client
        self.llm_client = LLMClient(self.model_name)
        
        # Validate configuration
        self._validate_config()

    def _validate_config(self) -> ValidationResult:
        """Validate the configuration and required files."""
        # Validate dimensions using utility class
        result = DimensionValidator.validate_dimensions(self.dimension_data)
        
        if result.is_valid:
            self.logger.info(f"✅ Configuration validated successfully")
            self.logger.info(f"📊 Dimensions: {len(self.dimension_keys)} keys loaded")
            self.logger.info(f"🤖 Model: {self.model_name}")
            
            # Add suggestions for improvement
            suggestions = DimensionValidator.suggest_improvements(self.dimension_data)
            for suggestion in suggestions:
                result.add_suggestion(suggestion)
                self.logger.info(f"💡 {suggestion}")
        else:
            self.logger.error(f"❌ Configuration validation failed:")
            for issue in result.issues:
                self.logger.error(f"   - {issue}")
        
        return result

    def _load_dimensions(self, path: str) -> Dict[str, List[str]]:
        """Load dimension data from JSON file."""
        return FileManager.load_json_file(path)

    def _create_dynamic_model(self, keys: List[str]) -> type:
        """Create a dynamic Pydantic model with the given dimension keys."""
        fields = {}
        for key in keys:
            fields[key] = (str, Field(...))
        return create_model("DimensionTuple", **fields)

    def _extract_tuples(self, data: Any) -> List[Dict]:
        """Extract tuple list from various response formats."""
        try:
            return ResponseParser.extract_list_from_response(data, key="tuples")
        except ValueError as e:
            raise ValueError(f"Unexpected response format: {type(data)} - {e}")

    def _find_matching_value(self, tup: Dict, dim_key: str) -> str:
        """Find the matching value for a dimension key in a tuple."""
        if dim_key in tup:
            return tup[dim_key]
        else:
            raise ValueError(f"Dimension key not found in tuple: {dim_key}")
    def _map_single_tuple(self, tup: Dict) -> Dict:
        """Map a single tuple to dimension keys."""
        mapped = {}
        for dim_key in self.dimension_keys:
            mapped[dim_key] = self._find_matching_value(tup, dim_key)
        return mapped

    def _map_dimension_fields(self, data: Any) -> Any:
        """Map LLM response fields to dimension keys."""
        tuples = self._extract_tuples(data)
        return [self._map_single_tuple(tup) for tup in tuples]

    def _render_prompt(self, context: Dict[str, Any], prompt_path: str | None = None) -> str:
        """Render the prompt template with the given context."""
        if prompt_path is None:
            prompt_path = self.queries_prompt_path  # Default to queries prompt
        assert prompt_path is not None  # Type checker satisfaction
        
        template_content = FileManager.load_text_file(prompt_path)
        template = Template(template_content)
        return template.render(**context)

    def generate_dimension_tuples(self) -> List[BaseModel]:
        """Generate dimension tuples using the LLM."""
        prompt = self._render_prompt({
            "num": self.num_tuples,
            "dimension_json": json.dumps(self.dimension_data, indent=2)
        }, self.tuples_prompt_path)
        messages = [{"role": "user", "content": prompt}]

        # Use the new structured call method expecting JSON response
        result = self.llm_client.call_structured(messages, expected_format="json")
        
        if not result.is_success:
            raise ValueError(f"LLM call failed: {result.error}")
        
        # Map dimension fields and extract tuples from response
        raw_result = result.data
        if isinstance(raw_result, (dict, list)):
            mapped_result = self._map_dimension_fields(raw_result)
        else:
            raise ValueError(f"Unexpected response format: {type(raw_result)}")
        
        if isinstance(mapped_result, dict) and "tuples" in mapped_result:
            data = mapped_result["tuples"]
        elif isinstance(mapped_result, list):
            data = mapped_result
        else:
            raise ValueError(f"Unexpected response format: {type(mapped_result)}")

        return [self.DimensionTuple(**t) for t in data]

    
    def generate_queries_for_tuple(self, dimension_tuple: BaseModel) -> List[str]:
        """Generate queries for a specific dimension tuple."""
        prompt = self._render_prompt({
            "num": self.num_queries_per_tuple,
            "dimension_json": dimension_tuple.model_dump_json(indent=2)
        }, self.queries_prompt_path)
        messages = [{"role": "user", "content": prompt}]
        
        # Use the new list call method expecting a list response
        result = self.llm_client.call_list(messages, list_key="queries")
        
        if not result.is_success:
            raise ValueError(f"LLM call failed: {result.error}")
        
        # Return the extracted list
        return result.data

    def generate_dataset(self) -> List[Dict[str, Any]]:
        """Generate the complete dataset with dimension tuples and queries."""
        tuples = self.generate_dimension_tuples()
        results = []
        query_id = 1

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {executor.submit(self.generate_queries_for_tuple, tup): tup for tup in tuples}

            with tqdm(total=len(futures), desc="Generating queries") as pbar:
                for future in as_completed(futures):
                    tup = futures[future]
                    try:
                        queries = future.result()
                        for query in queries:
                            results.append({
                                "id": query_id,
                                "query": query,
                                "dimension_tuple_json": tup.model_dump_json(),
                                "is_realistic_and_kept": "",  # Empty for manual evaluation
                                "notes_for_filtering": ""     # Empty for manual notes
                            })
                            query_id += 1
                    except Exception as e:
                        print(f"Error generating query for tuple: {e}")
                    pbar.update(1)
        return results

    def save_to_csv(self, data: List[Dict[str, Any]]):
        """Save the dataset to a CSV file with evaluation columns."""
        df = pd.DataFrame(data)
        
        # Ensure columns are in the correct order
        column_order = ["id", "query", "dimension_tuple_json", "is_realistic_and_kept", "notes_for_filtering"]
        df = df.reindex(columns=column_order)
        
        df.to_csv(self.output_csv, index=False)
        print(f"Saved {len(df)} entries to {self.output_csv}")
        print(f"Columns: {', '.join(df.columns.tolist())}")
        print("\nNext steps:")
        print("1. Review the generated queries manually")
        print("2. Fill in 'is_realistic_and_kept' column (yes/no)")
        print("3. Add notes in 'notes_for_filtering' column")
        print("4. Filter out low-quality queries based on your criteria")

    def run(self):
        """Run the complete dataset generation process."""
        dataset = self.generate_dataset()
        self.save_to_csv(dataset)