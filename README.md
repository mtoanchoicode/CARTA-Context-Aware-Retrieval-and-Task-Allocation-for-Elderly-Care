# CARTA: Context-Aware Dual Retrieval and Chain-of-Thought Task Allocation

This repository contains the implementation of the **Graph-Constrained Retrieval-Augmented Generation (Graph-RAG)** pathway from the **CARTA** framework for environment-grounded elderly care assistance.

## Overview

In dynamic elderly care environments, user queries range from general informational requests to actionable, context-dependent needs (e.g., "I need help quickly" or "I am hungry"). 

This codebase implements the context-dependent intent reasoning pipeline described in the paper:
1. **Intent Segmentation:** Classifies abstract natural language queries into structured intent representations (category, physical/emotional state, constraints).
2. **Graph Construction & Enrichment:** Builds a relational environment graph from available objects and spatial data, then enriches it with semantic affordances and safety priors via LLM.
3. **Graph-Constrained Retrieval:** Retrieves the most relevant primary and secondary objects along with their locations by scoring nodes against the inferred user intent.
4. **Task Generation:** Employs Chain-of-Thought (CoT) reasoning to generate actionable, executable task plans for an assistive robot, along with an empathetic natural language response for the user.
5. **Evaluation:** Calculates the Environment Constraint Satisfaction Rate (ECSR) to validate the task plan against environmental constraints.

## Repository Structure

The pipeline is implemented sequentially across the following core scripts:

| File | Description |
|------|-------------|
| `query_parser.py` | Extracts structured intents from natural language queries using GPT models. |
| `csv_to_graph.py` | Parses AI2-THOR environment object CSVs to construct a base relational scene graph `G = (V, E)`. |
| `enrich_graph.py` | Augments the base graph with semantic knowledge (affordances, effort level, safety rules) to create the enriched graph `G⁺`. |
| `graph_retriever.py`| Navigates the enriched graph to retrieve feasible objects based on the parsed user intent. |
| `task_generator.py` | Uses the retrieved objects and intent to generate a grounded 3-step robot task plan and a human-facing response. |
| `eval_calculate.py` | Calculates the ECSR (Environment Constraint Satisfaction Rate) metric. |

### Datasets & Pre-computed Artifacts

- `object_ai2thor_floor_X.csv`: Raw simulated environment object states exported from AI2-THOR.
- `ecsr_dataset.csv`: Evaluation dataset containing test queries and the ground-truth required objects needed to satisfy those queries.
- `environment_graph.json` & `enriched_environment_graph.json`: Pre-computed graph data so you can run the retrieval and generation pipeline immediately without rebuilding the graph.


## Setup Instructions

1. **Install Dependencies:**
   Ensure you have Python 3.8+ installed. Install the required packages (you may want to use a virtual environment):
   ```bash
   pip install openai pandas numpy scikit-learn rank-bm25 faiss-cpu sentence-transformers
   ```

2. **Set OpenAI API Key:**
   The framework relies on OpenAI models (e.g., `gpt-4o-mini`, `gpt-3.5-turbo`) for intent parsing, enrichment, and task generation. 
   You must set your API key as an environment variable before running the scripts:
   
   **Windows (Command Prompt):**
   ```cmd
   set OPENAI_API_KEY=your-api-key-here
   ```
   **Windows (PowerShell):**
   ```powershell
   $env:OPENAI_API_KEY="your-api-key-here"
   ```
   **Linux/Mac:**
   ```bash
   export OPENAI_API_KEY="your-api-key-here"
   ```

## Usage: Running the Pipeline

Since the pre-computed graph artifacts are included in this repository, you can skip directly to step 3 to test retrieval and generation. However, if you want to execute the full pipeline from raw data, follow these steps in order:

1. **Generate the Base Graph (Optional):**
   Converts the AI2-THOR CSV observation into a base JSON graph.
   ```bash
   python csv_to_graph.py
   ```
   *Output: `environment_graph.json`*

2. **Enrich the Graph (Optional):**
   Uses LLMs to add affordances and attributes to the graph nodes. *(Note: This makes multiple API calls).*
   ```bash
   python enrich_graph.py
   ```
   *Output: `enriched_environment_graph.json`*

3. **Test Retrieval & Task Generation:**
   We have provided a simple demonstration script that allows you to see the entire pipeline in action for a single query (without running full evaluations). You can edit the `test_query` variable inside the script to test different intents!
   ```bash
   python demo_single_query.py
   ```

## Metric: Environment Constraint Satisfaction Rate (ECSR)

The system's performance is measured using **ECSR** (calculated via `eval_calculate.py`). This metric validates whether the generated plan successfully grounds the abstract query into the physical environment by checking if the required ground-truth objects (from `ecsr_dataset.csv`) are correctly incorporated into the final tasks or the assistant's response.
