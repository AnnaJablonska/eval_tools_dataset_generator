"""
Improved LLM client with better error handling and response parsing.
"""
import json
import time
import logging
from typing import List, Dict, Any, Optional, Union
from litellm import completion
from dotenv import load_dotenv
from config_models import GenerationResult
from utils import ResponseParser, ErrorHandler

load_dotenv()
logger = logging.getLogger(__name__)


class LLMClient:
    """Centralized LLM client with improved error handling and response parsing."""
    
    def __init__(self, model_name: str, max_retries: int = 3, retry_delay: float = 1.0):
        """Initialize the LLM client."""
        self.model_name = model_name
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.parser = ResponseParser()
        
        # Validate connection on initialization
        if not self._test_connection():
            logger.warning(f"Could not validate connection to {model_name}")
    
    def _test_connection(self) -> bool:
        """Test the LLM connection with a simple prompt."""
        try:
            test_messages = [{"role": "user", "content": "Hello"}]
            response = self._make_api_call(test_messages)
            logger.info(f"✅ LLM connection validated: {self.model_name}")
            return True
        except Exception as e:
            logger.error(f"❌ LLM connection test failed: {e}")
            return False
    
    def _make_api_call(self, messages: List[Dict[str, str]]) -> str:
        """Make a single API call with error handling."""
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"LLM API call attempt {attempt + 1}/{self.max_retries}")
                
                response = completion(model=self.model_name, messages=messages)
                content = self._extract_content(response)
                
                if not content:
                    raise ValueError("Empty response from LLM")
                
                return content.strip()
                
            except Exception as e:
                logger.warning(f"LLM call attempt {attempt + 1} failed: {e}")
                
                if attempt == self.max_retries - 1:
                    raise e
                
                time.sleep(self.retry_delay)
        
        raise RuntimeError(f"Failed to get response from LLM after {self.max_retries} attempts")
    
    def _extract_content(self, response) -> str:
        """Extract content from various LLM response formats."""
        # Handle different response structures
        if hasattr(response, 'choices') and response.choices:
            return response.choices[0].message.content
        elif hasattr(response, 'content'):
            return response.content
        else:
            return str(response)
    
    def call_simple(self, messages: List[Dict[str, str]]) -> GenerationResult:
        """Simple LLM call that returns raw content."""
        try:
            content = self._make_api_call(messages)
            return GenerationResult(data=content, success=True)
        except Exception as e:
            return GenerationResult(success=False, error=str(e))
    
    def call_json(self, messages: List[Dict[str, str]]) -> GenerationResult:
        """LLM call expecting JSON response."""
        try:
            content = self._make_api_call(messages)
            parsed_data = self.parser.parse_json_response(content)
            
            return GenerationResult(
                data=parsed_data, 
                success=True,
                metadata={"raw_response": content}
            )
        except Exception as e:
            return GenerationResult(success=False, error=str(e))
    
    def call_list(self, messages: List[Dict[str, str]], list_key: str = None) -> GenerationResult:
        """LLM call expecting a list response."""
        try:
            content = self._make_api_call(messages)
            extracted_list = self.parser.extract_list_from_response(content, list_key)
            
            return GenerationResult(
                data=extracted_list, 
                success=True,
                metadata={"raw_response": content}
            )
        except Exception as e:
            return GenerationResult(success=False, error=str(e))
    
    def call_structured(self, messages: List[Dict[str, str]], 
                       expected_format: str = "json") -> GenerationResult:
        """Call LLM with structured response expectations."""
        if expected_format == "json":
            return self.call_json(messages)
        elif expected_format == "list":
            return self.call_list(messages)
        else:
            return self.call_simple(messages)
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model."""
        return {
            "model_name": self.model_name,
            "max_retries": self.max_retries,
            "retry_delay": self.retry_delay
        }


class LLMClientFactory:
    """Factory for creating LLM clients with different configurations."""
    
    @staticmethod
    def create_client(model_name: str, **kwargs) -> LLMClient:
        """Create an LLM client with the specified model."""
        return LLMClient(model_name, **kwargs)
    
    @staticmethod
    def create_fast_client(model_name: str = "gpt-4o-mini") -> LLMClient:
        """Create a fast client for testing/development."""
        return LLMClient(model_name, max_retries=2, retry_delay=0.5)
    
    @staticmethod
    def create_robust_client(model_name: str = "gpt-4o") -> LLMClient:
        """Create a robust client for production."""
        return LLMClient(model_name, max_retries=5, retry_delay=2.0) 