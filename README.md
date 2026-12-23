# CampaignForge

CampaignForge is a personal AI engineering project that automates the creation of marketing content from campaign briefs, product data, brand guidelines and customer feedback.

The goal is to generate factually grounded, brand-compliant first drafts that are ready for human review, rather than publish content directly from an LLM.

The project combines deterministic Python processing with structured LLM outputs, independent content evaluation, parallel execution and automated regression testing.

## Features

- Automated campaign brief extraction
- Semantic product matching and claim mapping
- Deterministic factual validation
- Numeric normalization and unit conversion
- Customer survey processing and PII redaction
- Context engineering
- Parallel content generation
- Cross-model LLM-as-a-Judge evaluation
- Checkpoint-based failure recovery
- Golden evaluation datasets
- Automated regression testing through GitHub Actions

## Architecture and Design Decisions

I initially considered using RAG to retrieve product information, brand guidelines and customer feedback. However, after examining the structured product catalog, data volume and workflow requirements, I chose direct retrieval and a predefined workflow instead of introducing a vector database or an autonomous agent.

The architecture uses LLMs for semantic understanding, interpretation and creative generation while relying on deterministic code for explicit, verifiable business rules.

### 1. Campaign Brief Intake and Extraction

- Parse Word documents using `python-docx`, including paragraphs and tables.
- Extract campaign objectives, audiences, product claims, positioning and deliverable requirements using an LLM.
- Convert unstructured information into standardized JSON using Pydantic schemas.
- Preserve original claims for subsequent factual validation.

### 2. Product Matching and Campaign Validation

- Identify the corresponding product using semantic matching against catalog candidates.
- Retrieve authoritative product information using the matched SKU.
- Map campaign claims to relevant product attributes.
- Normalize dates, currencies, numeric values and measurement units.
- Compare campaign claims against authoritative product data using deterministic Python logic.

Each claim is classified as:

| Status | Description |
| --- | --- |
| `valid` | Campaign value matches the authoritative product data |
| `corrected` | Campaign value differs from the authoritative value |
| `unsupported` | No supporting catalog attribute exists |
| `needs_review` | Missing or ambiguous information prevents validation |

The product catalog is treated as the source of truth. Unsupported claims are retained in the validation report but excluded from verified product facts used during content generation.

### 3. Content Context Preparation

The validated campaign information is enriched with structured brand guidelines and customer insights.

**Brand Guidelines**

- Extract atomic rules from brand guideline documents.
- Identify mandatory requirements, restrictions and tone-of-voice preferences.
- Retain supporting source text for traceability.

**Customer Survey Processing**

- Clean survey data and remove duplicate responses.
- Normalize customer survey scores.
- Redact personally identifiable information using Microsoft Presidio, spaCy and custom regular expressions.
- Extract customer segments, pain points, preferences and purchasing motivations.
- Associate customer insights with supporting survey response IDs.

Automated PII redaction is not guaranteed to identify every sensitive detail. Survey data should be reviewed before transmission to external LLM providers.

The verified product facts, brand rules and customer insights are combined into a shared structured campaign context.

### 4. Parallel Content Generation

The workflow generates three independent content assets:

- Customer-facing blog post
- LinkedIn post
- Five-slide retailer presentation

Each deliverable uses a dedicated prompt and structured output schema while sharing the same verified campaign context.

Generation requests execute concurrently using `asyncio` and `asyncio.to_thread()`.

Mandatory brand guidelines take precedence over conflicting campaign instructions.

Successful deliverables are saved independently so failed requests can be retried without regenerating previously completed content.

### 5. Content Evaluation

A separate LLM-as-a-Judge evaluates generated content against verified product information, brand guidelines, customer evidence and predefined quality criteria.

The evaluation covers:

- Factual accuracy
- Unsupported product claims
- Brand compliance
- Audience relevance
- Customer insight grounding
- Overall content quality

The evaluator returns structured scores, issue severities and corrective feedback.

Deterministic Python logic enforces predefined passing thresholds rather than relying entirely on the LLM's pass/fail decision.

The application supports separate model providers for generation and evaluation to reduce shared model biases.

## Reliability and Failure Handling

The workflow implements:

- Centralized LLM provider abstraction
- Configurable model selection
- Bounded retries with randomized exponential backoff
- Structured output validation
- Intermediate JSON checkpoints
- Independent deliverable execution
- Partial failure recovery

Successful intermediate outputs are retained to avoid unnecessary LLM requests when recovering from failures.

The current checkpoint implementation is file-based. Changes to input documents, prompts or schemas require invalidating the affected checkpoints and dependent outputs.

## AI Evaluation Framework

The evaluation framework was developed while applying concepts from [Claude Academy's Introduction to Evals course](https://academy.claude.com/courses/introduction-to-evals/).

The objective is to measure application reliability, identify failure patterns and detect regressions when modifying prompts, models or business logic.

### Golden Evaluation Datasets

Manually labelled datasets contain representative inputs and expected outcomes.

The initial claim validation dataset covers:

| Test Scenario | Expected Behavior |
| --- | --- |
| Correct product claim | Mark as valid |
| Incorrect warranty claim | Identify and correct discrepancy |
| Equivalent measurement units | Normalize and validate |
| Unsupported product capability | Flag as unsupported |
| Compound product claims | Split and validate independently |
| Missing attribute value | Flag for review |

### Deterministic Grading

A code-based grader compares actual validation results against manually labelled expectations.

The grader verifies:

- Correct catalog attribute mapping
- Correct extracted campaign values
- Correct validation statuses
- Missing and unexpected claims
- Duplicate claims

Claim ordering does not affect evaluation results.

### Evaluation-Driven Development

The initial evaluation exposed limitations in numeric normalization, prompt instructions and grading criteria.

Targeted improvements included:

- Support for measurement unit conversions.
- Numeric normalization for dates, prices and warranties.
- Explicit handling of missing values.
- Improved instructions for semantic claim mapping.
- Corrections to overly restrictive grading criteria.

#### Evaluation Results

| Evaluation Run | Passed | Case Pass Rate |
| --- | ---: | ---: |
| Initial baseline | 2/6 | 33.33% |
| Latest confirmed CI evaluation | 5/6 | 83.33% |

These results represent improvements observed on a small development dataset, not a production-level accuracy estimate.

The improvement reflects changes to the grader, deterministic validation logic and prompts rather than improvements to the underlying LLM alone.

### LLM Judge Calibration

A separate evaluation dataset tests the reliability of the content evaluator itself.

The dataset contains manually labelled compliant content and controlled variations containing factual errors, unsupported claims, brand violations and fabricated customer insights.

The evaluation framework measures:

- Accuracy
- Precision
- Recall
- F1 score
- False acceptance rate
- False rejection rate

False acceptance rate is particularly important because incorrectly approving noncompliant marketing content is more consequential than unnecessarily rejecting a valid draft.

The initial judge evaluation correctly classified all three completed cases, while five requests encountered execution errors. Additional successful runs are required to establish judge reliability.

### Continuous Evaluation with GitHub Actions

The claim validation evaluation suite is integrated into GitHub Actions.

The CI workflow:

1. Checks out the repository.
2. Configures the Python environment.
3. Installs evaluation dependencies.
4. Executes the golden evaluation dataset.
5. Calculates evaluation metrics.
6. Enforces the configured quality threshold.
7. Uploads structured JSON evaluation reports as artifacts.

Evaluations run automatically on pushes to `main`, eligible pull requests and manual workflow execution.

The CI check fails whenever the evaluation suite does not satisfy the quality gate.

## Technology Stack

| Component | Technology |
| --- | --- |
| Programming Language | Python |
| LLM Integration | Google Gemini, OpenRouter |
| Structured Outputs | Pydantic |
| Document Processing | python-docx |
| Data Processing | Pandas, openpyxl |
| PII Redaction | Microsoft Presidio, spaCy, Regex |
| Parallel Execution | asyncio |
| Retry Mechanism | Tenacity |
| Persistence | JSON checkpoints, local filesystem |
| AI Evaluation | Golden datasets, code-based graders, LLM-as-a-Judge |
| Continuous Integration | GitHub Actions |

## Project Structure

```text
campaign-forge/
├── .github/
│   └── workflows/
│       └── evaluations.yml
├── backend/
│   ├── main.py
│   ├── prompts/
│   ├── schemas/
│   └── services/
│       ├── llm_service.py
│       ├── document_parser.py
│       ├── brief_extractor.py
│       ├── product_catalog.py
│       ├── product_matcher.py
│       ├── claim_mapper.py
│       ├── campaign_validator.py
│       ├── brand_guidelines.py
│       ├── survey_processor.py
│       ├── context_builder.py
│       ├── content_generator.py
│       └── content_evaluator.py
├── evals/
│   ├── datasets/
│   ├── fixtures/
│   ├── graders/
│   ├── results/
│   ├── run_claim_evals.py
│   └── run_judge_evals.py
├── data/
│   ├── inputs/
│   └── outputs/
├── requirements.txt
├── requirements-evals.txt
├── .env.example
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12 recommended for CI evaluations
- Git
- Gemini API key
- OpenRouter API key for OpenRouter-based content evaluation

Model availability and free-tier limits depend on the provider.

### Installation

Clone the repository:

```bash
git clone https://github.com/rahulyapotla/campaign-forge.git
cd campaign-forge
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m spacy download en_core_web_lg
```

### Environment Configuration

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite

OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=openrouter/free
```

Use available models that support structured outputs and adjust the configuration if using an alternative provider.

Never commit API keys or the `.env` file to version control.

### Input Documents

Place your own synthetic or authorized input documents in the `data/inputs/` directory.

```text
data/inputs/
├── campaign_brief.docx
├── product_data.xlsx
├── brand_guidelines.docx
└── customer_survey.csv
```

The product catalog contains structured attributes such as:

- `sku`
- `product_name`
- `launch_date`
- `price_usd`
- `warranty_years`
- `leak_detection_seconds`

### Run the Workflow

```bash
python -m backend.main
```

Intermediate checkpoints and generated content drafts are saved in:

```text
data/outputs/
```

Review newly redacted survey data before allowing it to be transmitted to an external LLM.

### Run Claim Validation Evaluations

```bash
python -m evals.run_claim_evals
```

Alternatively, install only the evaluation dependencies:

```bash
python -m pip install -r requirements-evals.txt
```

### Run Judge Evaluations

```bash
python -m evals.run_judge_evals
```

Evaluation reports are saved in:

```text
evals/results/
```

### GitHub Actions Configuration

To enable automated claim evaluations, add the following repository secret under:

`Settings → Secrets and variables → Actions`

```text
GEMINI_API_KEY
```

The workflow is defined in:

```text
.github/workflows/evaluations.yml
```

## Current Scope and Potential Extensions

CampaignForge is a local AI engineering learning project rather than a deployed production platform.

The current implementation produces structured content drafts, verified campaign context and evaluation reports.

Potential extensions include:

- Corrective regeneration using evaluator feedback
- Word and PowerPoint document rendering
- Workflow orchestration using n8n
- External PIM and CMS integrations
- Tool calling and agent execution loops
- Reusable skills and progressive context loading
- RAG-based knowledge retrieval
- MCP integrations
- Persistent workflow state using PostgreSQL
- Human approval interface
- AI observability with Langfuse
- Comparative model benchmarking
- Held-out evaluation datasets
- Production drift detection

## Key Learnings

This project provided practical experience with:

- Designing hybrid AI and deterministic workflows
- Semantic claim mapping and factual grounding
- Prompt and context engineering
- Structured LLM outputs and validation
- Privacy-aware data processing
- Parallel execution and failure recovery
- Evaluation-driven development
- LLM judge calibration
- Continuous evaluation and automated quality gates

One of the most interesting findings was that failed AI evaluations do not necessarily indicate a model limitation. Several failures were caused by incomplete normalization logic, ambiguous instructions or overly restrictive grading criteria.

Building the evaluation framework made it possible to identify these issues systematically and make targeted improvements rather than immediately switching to a more capable model.