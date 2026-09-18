# AI Evaluation Dataset Generator Framework

A **universal framework** for creating synthetic datasets to evaluate AI agents across any domain. Perfect for beginners who want to create custom evaluation datasets for customer support, code review, content creation, or any AI assistant.

## Features

✅ **Universal**: Works for any domain (recipes, support, coding, etc.)  
✅ **Custom Dimensions**: Add your own JSON with dimensions  
✅ **Configurable Volume**: Select how many tuples to generate  
✅ **AI Agent Responses**: Generate responses using any LLM model  
✅ **Complete Datasets**: Queries + responses for full evaluation  
✅ **Evaluation Ready**: CSV with columns for manual review and filtering  
✅ **Future-Proof**: Easy to change dimensions, prompts, and examples  

## Quick Start

### 1. Set up your dimensions
Edit `dimensions.json` with your custom dimensions for any domain:

**Example: Customer Support**
```json
{
    "IssueType": ["technical", "billing", "account", "product"],
    "Urgency": ["low", "medium", "high", "critical"],
    "CustomerTier": ["basic", "premium", "enterprise"],
    "Language": ["formal", "casual", "technical", "simple"]
}
```

**Example: Code Review**
```json
{
    "Language": ["python", "javascript", "java", "go"],
    "Complexity": ["simple", "moderate", "complex"],
    "SecurityConcern": ["none", "low", "high", "critical"],
    "ReviewType": ["functionality", "performance", "security", "style"]
}
```

**Example: Content Creation**
```json
{
    "Tone": ["professional", "casual", "friendly", "authoritative"],
    "Length": ["short", "medium", "long"],
    "TargetAudience": ["beginners", "intermediate", "experts"],
    "ContentType": ["tutorial", "explanation", "comparison", "review"]
}
```

### 2. Configure your generation
Edit `config.yaml`:

**Dataset Generation Settings:**
```yaml
num_tuples: 10                    # How many dimension combinations
num_queries_per_tuple: 5          # Queries per combination
model_name: "gpt-4o-mini"         # LLM to use for queries
output_csv: "results/dataset.csv" # Output file
```

**Agent Response Settings:**
```yaml
agent_model: "gpt-4o-mini"        # LLM to use for responses
agent_name: "AI Assistant"        # Agent's name
agent_personality: "helpful and professional"  # Agent's personality
agent_expertise: "general knowledge"           # Agent's expertise
```


## Configuration System

The framework uses **Pydantic models** for robust configuration validation and type safety.

## Utility System

The framework includes **comprehensive utility classes** for robust operation and error handling.

### Configuration Structure

**`config_models.py`** defines the schema and validation rules:
- **Type Safety**: All configuration values are properly typed
- **Automatic Validation**: File existence and output directory creation
- **Smart Defaults**: Sensible defaults with constraints (e.g., `num_tuples` between 1-100)
- **Error Prevention**: Catches configuration errors early with clear messages

**`config.yaml`** provides the actual configuration values:
- **Flexibility**: Easy to change values without touching code
- **Environment-Specific**: Different config files for different environments
- **Validation**: Pydantic ensures your YAML values meet the requirements

### Configuration Fields

**Dataset Generation Settings:**
```yaml
dimension_file: "data/dimensions.json"           # Path to dimensions JSON
num_tuples: 10                                   # Number of dimension combinations (1-100)
num_queries_per_tuple: 5                         # Queries per combination (1-50)
model_name: "gpt-4o-mini"                        # LLM model for query generation
max_workers: 5                                    # Max concurrent workers (1-20)
```

**Agent Response Generation Settings:**
```yaml
agent_model: "gpt-4o-mini"                       # LLM model for agent responses
agent_name: "AI Assistant"                        # Agent's name
agent_personality: "helpful and professional"     # Agent's personality
agent_expertise: "general knowledge"              # Agent's expertise area
```

### Utility Classes

**`ResponseParser`**: Handles LLM responses with fallback strategies
- **JSON Parsing**: Extracts JSON from various response formats
- **Fallback Support**: Handles markdown code blocks and malformed responses
- **List Extraction**: Automatically finds lists in different response structures

**`DimensionValidator`**: Validates dimension configurations
- **Structure Validation**: Ensures proper dimension format
- **Quality Checks**: Identifies empty dimensions and duplicates
- **Improvement Suggestions**: Recommends better dimension coverage

**`ErrorHandler`**: Centralized error handling and retry logic
- **Standardized Results**: Consistent error handling across all operations
- **Retry Logic**: Exponential backoff for transient failures
- **Async Support**: Handles concurrent operation errors

**`FileManager`**: Robust file operations
- **Safe Loading**: JSON and text file loading with error handling
- **Directory Creation**: Automatic output directory creation
- **Encoding Support**: Proper UTF-8 handling for international content

**`setup_logging`**: Enhanced logging with Rich support
- **Rich Formatting**: Beautiful console output with colors and formatting
- **Fallback Support**: Graceful degradation to basic logging
- **Structured Output**: Clear, organized log messages

### LLM Client System

**`LLMClient`**: Centralized LLM client with improved error handling
- **Connection Testing**: Validates LLM connectivity on initialization
- **Structured Responses**: Support for JSON, list, and raw responses
- **Retry Logic**: Exponential backoff with configurable retry settings
- **Error Handling**: Consistent error handling with `GenerationResult` returns

**`LLMClientFactory`**: Factory for creating different client configurations
- **Fast Client**: Quick responses for testing/development
- **Robust Client**: Production-ready with higher retry limits
- **Custom Config**: Flexible configuration for specific use cases

## Setup

### 1. Python Environment Setup

**Using venv (Recommended)**
```bash
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Your terminal prompt should now show (venv) at the beginning
```

### 2. Install Requirements

```bash
pip install -r requirements.txt
```

**Enhanced Logging (Optional):**
The framework automatically detects and uses the `rich` library for enhanced console output if available. If not installed, it gracefully falls back to basic logging.

Make sure you have your LLM API key in `.env` file:

**For OpenAI models:**
```
OPENAI_API_KEY=sk-your-openai-api-key-here
```

**For Gemini models:**
```
GOOGLE_API_KEY=your-google-api-key-here
```

**Get your API keys:**
- OpenAI: https://platform.openai.com/api-keys
- Google Gemini: https://makersuite.google.com/app/apikey

**Example `.env` file:**
```bash
# Copy env.example to .env and add your actual keys
cp env.example .env
# Then edit .env with your real API keys
```

### 3. Generate synthetic queries
```bash
python main.py
```

### 4. Review and filter queries
Open `results/synthetic_queries.csv` and manually review each query:
- **Empty `is_realistic_and_kept`**: Query is realistic (default)
- **"yes" in `is_realistic_and_kept`**: Query is realistic and should be kept
- **"no" in `is_realistic_and_kept`**: Query is unrealistic and will be excluded

### 5. Generate AI agent responses (Optional)
```bash
python generate_responses.py
```
This will automatically filter out queries marked as "no" and only generate responses for realistic queries.

### 6. Review the complete dataset
The generated CSV will have these columns:

**Synthetic Queries CSV:**
- `id`: Unique identifier
- `query`: Generated synthetic query
- `dimension_tuple_json`: The dimension combination used
- `is_realistic_and_kept`: **YOU FILL THIS** (empty/yes/no)
- `notes_for_filtering`: **YOU FILL THIS** (quality notes)

**Complete Dataset CSV (with responses):**
- `id`: Unique identifier
- `query`: Generated synthetic query
- `dimension_tuple_json`: The dimension combination used
- `response`: AI agent's response
- `success`: Whether response generation succeeded
- `error`: Any error messages

## File Structure

```
evals_tools/
├── dimensions.json              # Your custom dimensions
├── config.yaml                  # Configuration settings
├── config_models.py             # Pydantic configuration models and validation
├── utils.py                     # Utility classes for parsing, validation, and error handling
├── prompts/
│   ├── README.md                # 📖 [Prompt documentation and examples](prompts/README.md)
│   ├── generate_tuples_prompt.txt    # Generic prompt for creating dimension combinations
│   ├── generate_queries_prompt.txt   # Generic prompt for generating queries
│   └── agent_response_prompt.txt     # Generic prompt for AI agent responses
├── results/
│   ├── synthetic_queries.csv    # Generated queries dataset
│   └── complete_dataset.csv     # Complete dataset with responses
├── main.py                      # Generate synthetic queries
├── generate_responses.py        # Generate AI agent responses
├── dataset_generator.py          # Core dataset generation logic
├── agent_response_generator.py    # Core response generation logic
└── llm_client.py                # Enhanced LLM client with error handling
```

📖 **Need help with prompts?** See [prompts/README.md](prompts/README.md) for detailed documentation, examples, and specialized agent scenarios.

## Use Cases & Examples

### Customer Support Bot
**Dimensions:**
- Issue type, urgency, customer tier, language style
**Sample Queries:**
- "I can't log into my account, this is urgent!"
- "hey, my subscription got charged twice this month"
- "URGENT: System down, need immediate assistance"

### Code Review Assistant
**Dimensions:**
- Programming language, complexity, security level, review focus
**Sample Queries:**
- "Can you review this Python function for security issues?"
- "check my js code for performance problems"
- "Review this complex algorithm for edge cases"

### Content Creation Helper
**Dimensions:**
- Tone, length, audience, content type
**Sample Queries:**
- "Write a short tutorial for beginners about APIs"
- "need a professional explanation of blockchain"
- "Create a friendly comparison of cloud providers"

### Recipe Assistant (Original Example)
**Dimensions:**
- Dietary restrictions, ingredients, cuisine, skill level
**Sample Queries:**
- "I need a vegan recipe using chicken and rice"
- "quick gluten-free meal ideas pls"
- "Advanced Italian pasta recipe for experienced cooks"

## Customization Guide

### Adding New Dimensions
1. Edit `dimensions.json`
2. Add new key-value pairs
3. Run the generator - it automatically adapts!

### Changing Prompts
The prompts are now **completely generic** and work for any domain:
- No hardcoded domain terms
- Automatically uses your dimension names
- Works with any AI assistant type

### Different Use Cases
The framework is **universal** - just change your dimensions:
- **Customer Support**: `issue_type`, `urgency`, `customer_tier`
- **Code Review**: `language`, `complexity`, `security_concern`
- **Content Creation**: `tone`, `length`, `target_audience`
- **Medical Assistant**: `symptom_type`, `severity`, `patient_age`
- **Financial Advisor**: `investment_type`, `risk_tolerance`, `time_horizon`

## Workflow

### Basic Workflow (Queries Only)
1. **Generate Queries** → Creates synthetic queries with dimension combinations
2. **Review** → Manually check each query for quality
3. **Filter** → Mark unrealistic queries as "no" in `is_realistic_and_kept`
4. **Annotate** → Add notes about why queries were kept/rejected
5. **Use** → Import filtered dataset into your evaluation pipeline

### Complete Workflow (Queries + Responses)
1. **Generate Queries** → Creates synthetic queries with dimension combinations
2. **Review Queries** → Manually check each query for quality
3. **Filter Queries** → Mark unrealistic queries as "no" in `is_realistic_and_kept`
4. **Generate Responses** → AI agent responds to realistic queries only
5. **Review Responses** → Check agent responses for quality
6. **Annotate** → Add notes about quality of both queries and responses
7. **Use** → Import complete dataset for comprehensive evaluation

## Example Output

**Synthetic Queries:**
```csv
id,query,dimension_tuple_json,is_realistic_and_kept,notes_for_filtering
1,"I can't access my account",{"IssueType":"technical","Urgency":"high"},,
2,"Need help with billing question",{"IssueType":"billing","Urgency":"low"},,
```

**Complete Dataset (with responses):**
```csv
id,query,dimension_tuple_json,response,success,error
1,"I can't access my account",{"IssueType":"technical","Urgency":"high"},"I understand you're having trouble accessing your account...",True,
2,"Need help with billing question",{"IssueType":"billing","Urgency":"low"},"I'd be happy to help you with your billing question...",True,
```

## Tips for Beginners

- Start with 5-10 tuples to test your setup
- Review the generated queries to ensure quality
- Use the notes column to track patterns in good/bad queries
- The framework is **completely generic** - works for any domain!
- Adjust your dimensions based on your specific use case
- The prompts automatically adapt to your dimension names
- **For AI responses**: Start with a smaller dataset first (response generation takes longer)
- **Model selection**: Use faster models like `gpt-4o-mini` for testing, `gpt-4o` for production
- **Agent personality**: Customize the agent's personality and expertise in `config.yaml`


## Why This Framework is Universal

✅ **Generic Prompts**: No hardcoded domain terms  
✅ **Dynamic Dimensions**: Works with any JSON structure  
✅ **Flexible Output**: Same format for all use cases  
✅ **Easy Customization**: Just change dimensions, everything else adapts  
✅ **Beginner Friendly**: Simple file-based configuration

