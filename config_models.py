"""
Configuration models with Pydantic validation.
"""
from pathlib import Path
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, field_validator
import yaml


class DatasetConfig(BaseModel):
    """Configuration for dataset generation."""
    
    # Dataset Generation Settings
    dimension_file: str = Field(..., description="Path to dimensions JSON")
    tuples_prompt_template: str = Field(default="prompts/generate_tuples_prompt.txt")
    queries_prompt_template: str = Field(default="prompts/generate_queries_prompt.txt")
    num_tuples: int = Field(default=5, ge=1, le=100, description="Number of dimension combinations")
    num_queries_per_tuple: int = Field(default=1, ge=1, le=50, description="Queries per combination")
    model_name: str = Field(default="gpt-4o-mini", description="LLM model for query generation")
    dataset_output_csv: str = Field(default="results/synthetic_queries.csv")
    max_workers: int = Field(default=5, ge=1, le=20, description="Max concurrent workers")
    
    # Agent Response Generation Settings
    agent_model: str = Field(default="gpt-4o-mini", description="LLM model for agent responses")
    agent_prompt_template: str = Field(default="prompts/agent_response_prompt.txt")
    agent_input_csv: str = Field(default="results/synthetic_queries.csv")
    agent_output_csv: str = Field(default="results/complete_dataset.csv")
    agent_name: str = Field(default="AI Assistant", description="Agent's name")
    agent_personality: str = Field(default="helpful and professional", description="Agent's personality")
    agent_expertise: str = Field(default="general knowledge", description="Agent's expertise area")
    
    @field_validator('dimension_file')
    @classmethod
    def validate_dimension_file(cls, v):
        """Validate dimension file exists."""
        if not Path(v).exists():
            raise ValueError(f"Dimension file not found: {v}")
        return v
    
    @field_validator('tuples_prompt_template', 'queries_prompt_template', 'agent_prompt_template')
    @classmethod
    def validate_prompt_files(cls, v):
        """Validate prompt template files exist."""
        if not Path(v).exists():
            raise ValueError(f"Prompt template file not found: {v}")
        return v
    
    @field_validator('dataset_output_csv', 'agent_input_csv', 'agent_output_csv')
    @classmethod
    def validate_output_paths(cls, v):
        """Ensure output directories exist."""
        output_path = Path(v)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        return v
    
    @classmethod
    def from_yaml(cls, config_path: str) -> 'DatasetConfig':
        """Load configuration from YAML file."""
        with open(config_path) as f:
            config_data = yaml.safe_load(f)
        return cls(**config_data)


class GenerationResult(BaseModel):
    """Standardized result for all generation operations."""
    
    data: Optional[Any] = None
    success: bool = True
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    @property
    def is_success(self) -> bool:
        """Check if operation was successful."""
        return self.success and self.error is None
    
    @property
    def is_failure(self) -> bool:
        """Check if operation failed."""
        return not self.success or self.error is not None


class ValidationResult(BaseModel):
    """Result of dimension validation."""
    
    is_valid: bool = True
    issues: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    
    def add_issue(self, issue: str):
        """Add a validation issue."""
        self.issues.append(issue)
        self.is_valid = False
    
    def add_suggestion(self, suggestion: str):
        """Add a suggestion for improvement."""
        self.suggestions.append(suggestion)
