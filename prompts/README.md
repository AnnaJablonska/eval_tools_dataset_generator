# Prompts Documentation

This folder contains all prompt templates used for dataset and agent response generation. Prompts are designed to be generic, configurable, and easy to adapt to new domains or tasks.

## Prompt Types

### 1. Tuple Generation Prompt
- **Purpose:** Generate diverse and realistic combinations of dimension values (tuples) for your evaluation dataset.
- **Template Variables:**
  - `{{ num }}`: Number of tuples to generate
  - `{{ dimension_json }}`: JSON object with all dimension names and possible values
- **Example:**
  ```
  Generate {{ num }} diverse and realistic dimension tuples for the following dimensions:
  {{ dimension_json }}
  Return as a JSON list of objects, each with all dimension keys.
  ```

### 2. Query Generation Prompt
- **Purpose:** Generate synthetic queries that match a given dimension tuple.
- **Template Variables:**
  - `{{ num }}`: Number of queries to generate
  - `{{ dimension_json }}`: JSON object representing a single dimension tuple
- **Example:**
  ```
  Given the following dimension tuple:
  {{ dimension_json }}
  Generate {{ num }} realistic, diverse, and challenging queries that match this tuple. Return as a JSON list or {"queries": [...]}.
  ```

### 3. Agent Response Prompt
- **Purpose:** Generate an AI agent's response to a query, using the context of the dimension tuple.
- **Template Variables:**
  - `{{ agent_name }}`: Name of the agent
  - `{{ agent_personality }}`: Personality description
  - `{{ agent_expertise }}`: Area of expertise
  - `{{ query }}`: The user query
  - `{{ dimension_tuple }}`: JSON object with the context
- **Example:**
  ```
  You are {{ agent_name }}, a(n) {{ agent_personality }} expert in {{ agent_expertise }}.
  Given the following query and context:
  Query: {{ query }}
  Context: {{ dimension_tuple }}
  Write a helpful, accurate, and contextually appropriate response.
  ```

## Specialized Agent Scenarios

You can adapt the agent response prompt for specific domains:

- **Customer Support:**
  > You are {{ agent_name }}, a friendly and knowledgeable customer support agent. Respond to the following customer query, using the provided context:
  > Query: {{ query }}
  > Context: {{ dimension_tuple }}

- **Code Review:**
  > You are {{ agent_name }}, a senior software engineer. Review the following code-related query and provide constructive feedback:
  > Query: {{ query }}
  > Context: {{ dimension_tuple }}

- **Content Creation:**
  > You are {{ agent_name }}, a creative content writer. Write a response or article snippet for the following prompt:
  > Query: {{ query }}
  > Context: {{ dimension_tuple }}

- **Recipe Assistant:**
  > You are {{ agent_name }}, a culinary expert. Answer the following cooking-related question:
  > Query: {{ query }}
  > Context: {{ dimension_tuple }}

## Usage
- Place your prompt templates in this folder and reference them in your `config.yaml`.
- Use the variables as shown above for dynamic prompt rendering.
- See `prompt_examples.txt` for ready-to-copy prompt templates.

---

For more examples or to add new scenarios, simply extend the templates in this folder. 
