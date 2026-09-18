"""
Utility functions and classes for dataset generation.
"""
import json
import logging
import time
from typing import Dict, List, Any, Optional, Union, Callable
from pathlib import Path
from config_models import GenerationResult, ValidationResult

logger = logging.getLogger(__name__)


class ResponseParser:
    """Centralized response parsing utilities."""
    
    @staticmethod
    def parse_json_response(response: str) -> Dict[str, Any]:
        """Parse LLM response with fallback strategies."""
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # Try extracting JSON from markdown code blocks
            return ResponseParser._extract_json_from_text(response)
    
    @staticmethod
    def _extract_json_from_text(text: str) -> Dict[str, Any]:
        """Extract JSON from text with code blocks or other formatting."""
        # Remove markdown code blocks
        text = text.replace('```json', '').replace('```', '')
        
        # Try to find JSON-like content
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        
        if start_idx != -1 and end_idx != -1:
            json_str = text[start_idx:end_idx + 1]
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass
        
        # If all else fails, try to parse as list
        start_idx = text.find('[')
        end_idx = text.rfind(']')
        
        if start_idx != -1 and end_idx != -1:
            json_str = text[start_idx:end_idx + 1]
            try:
                parsed = json.loads(json_str)
                return {"items": parsed}
            except json.JSONDecodeError:
                pass
        
        raise ValueError(f"Could not extract JSON from response: {text[:100]}...")
    
    @staticmethod
    def extract_list_from_response(response: Union[str, Dict], key: str = None) -> List[str]:
        """Extract list from various response formats."""
        if isinstance(response, str):
            try:
                response = ResponseParser.parse_json_response(response)
            except ValueError:
                # If parsing fails, try to extract lines
                lines = response.strip().split('\n')
                return [line.strip() for line in lines if line.strip()]
        
        if isinstance(response, dict):
            if key and key in response:
                return response[key]
            
            # Try common list keys
            for list_key in ['queries', 'items', 'results', 'data', 'tuples']:
                if list_key in response:
                    return response[list_key]
        
        if isinstance(response, list):
            return response
        
        raise ValueError(f"Could not extract list from response: {type(response)}")


class DimensionValidator:
    """Validator for dimension configurations."""
    
    @staticmethod
    def validate_dimensions(dimensions: Dict[str, List[str]]) -> ValidationResult:
        """Validate dimension structure and values."""
        result = ValidationResult()
        
        if not dimensions:
            result.add_issue("No dimensions provided")
            return result
        
        for dim_name, dim_values in dimensions.items():
            if not isinstance(dim_values, list):
                result.add_issue(f"Dimension '{dim_name}' must be a list")
                continue
            
            if not dim_values:
                result.add_issue(f"Dimension '{dim_name}' cannot be empty")
                continue
            
            if len(dim_values) < 2:
                result.add_suggestion(f"Dimension '{dim_name}' has only one value - consider adding more for variety")
            
            # Check for duplicates
            if len(dim_values) != len(set(dim_values)):
                result.add_issue(f"Dimension '{dim_name}' contains duplicate values")
        
        return result
    
    @staticmethod
    def suggest_improvements(dimensions: Dict[str, List[str]]) -> List[str]:
        """Suggest dimension improvements for better coverage."""
        suggestions = []
        
        total_combinations = 1
        for dim_values in dimensions.values():
            total_combinations *= len(dim_values)
        
        if total_combinations < 10:
            suggestions.append("Consider adding more dimension values to increase variety")
        
        if total_combinations > 1000:
            suggestions.append("Large number of combinations - consider reducing some dimensions")
        
        return suggestions


class ErrorHandler:
    """Centralized error handling utilities."""
    
    @staticmethod
    def handle_generation_error(func: Callable, *args, **kwargs) -> GenerationResult:
        """Standardized error handling wrapper for generation functions."""
        try:
            result = func(*args, **kwargs)
            return GenerationResult(data=result, success=True)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {e}")
            return GenerationResult(success=False, error=str(e))
    
    @staticmethod
    def handle_async_errors(futures_dict: Dict, progress_callback: Optional[Callable] = None) -> List[GenerationResult]:
        """Handle errors from concurrent operations."""
        results = []
        
        for future, context in futures_dict.items():
            try:
                result = future.result()
                results.append(GenerationResult(data=result, success=True, metadata=context))
            except Exception as e:
                logger.error(f"Error in async operation: {e}")
                results.append(GenerationResult(
                    success=False, 
                    error=str(e), 
                    metadata=context
                ))
            
            if progress_callback:
                progress_callback()
        
        return results
    
    @staticmethod
    def retry_with_backoff(func: Callable, max_retries: int = 3, base_delay: float = 1.0, *args, **kwargs) -> Any:
        """Retry function with exponential backoff."""
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if attempt == max_retries - 1:
                    raise e
                
                delay = base_delay * (2 ** attempt)
                logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
                time.sleep(delay)
        
        raise RuntimeError("Max retries exceeded")


class FileManager:
    """File management utilities."""
    
    @staticmethod
    def ensure_directory_exists(file_path: str) -> Path:
        """Ensure the directory for a file path exists."""
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
    
    @staticmethod
    def load_json_file(file_path: str) -> Dict[str, Any]:
        """Load JSON file with error handling."""
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"JSON file not found: {file_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in file {file_path}: {e}")
    
    @staticmethod
    def save_json_file(data: Any, file_path: str) -> None:
        """Save data to JSON file with error handling."""
        path = FileManager.ensure_directory_exists(file_path)
        try:
            with open(path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            raise ValueError(f"Failed to save JSON file {file_path}: {e}")
    
    @staticmethod
    def load_text_file(file_path: str) -> str:
        """Load text file with error handling."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            raise FileNotFoundError(f"Text file not found: {file_path}")
        except Exception as e:
            raise ValueError(f"Failed to read text file {file_path}: {e}")


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Setup structured logging with rich formatting if available."""
    try:
        from rich.logging import RichHandler
        
        logging.basicConfig(
            level=getattr(logging, level.upper()),
            format="%(message)s",
            datefmt="[%X]",
            handlers=[RichHandler(rich_tracebacks=True)]
        )
        logger.info("✅ Rich logging enabled")
    except ImportError:
        # Fallback to basic logging if rich is not available
        logging.basicConfig(
            level=getattr(logging, level.upper()),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        logger.info("📝 Basic logging enabled (install 'rich' for enhanced formatting)")
    
    return logging.getLogger(__name__)
