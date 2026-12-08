# AI Production Debugging Copilot

**An evidence-driven AI incident investigation copilot that helps engineers diagnose production failures, retrieve supporting evidence, and identify corrective actions.**

Built with Python, FastAPI, retrieval-augmented generation (RAG), investigation tools, and a locally running language model through Ollama.

## Overview

AI Production Debugging Copilot assists engineers with production incident investigation.

Given an incident description, it searches relevant application logs, technical documentation, historical incidents, and code context. It aggregates the retrieved evidence and passes the relevant context to a local language model to generate a structured diagnosis.

The system is designed around:

- Evidence-driven incident analysis
- Tool-based investigation
- Retrieval relevance and evidence validation
- Explicit abstention when evidence is insufficient
- Per-tool execution diagnostics
- Evaluation-driven reliability improvements

**Example incident:**

`POST /payment is returning HTTP 500`

The copilot investigates the available context and returns a structured analysis containing a diagnosis, supporting evidence, confidence score, possible causes, recommended actions, and verification steps.

## Key Features

- **Incident analysis API** â€” submit production incidents through a FastAPI endpoint.
- **RAG-based evidence retrieval** â€” retrieve relevant context from engineering knowledge sources.
- **Tool-based investigation** â€” search application logs, technical documentation, historical incidents, and code context.
- **Evidence aggregation** â€” combine relevant findings before generating a diagnosis.
- **Cross-tool evidence prioritization** - prioritize high-scoring evidence while distributing context across investigation sources.
- **Local LLM inference** â€” generate incident analysis using Ollama without requiring a paid LLM API key.
- **Structured diagnosis** â€” return possible causes, recommended actions, and verification steps.
- **Evidence validation** â€” validate model-provided citations against retrieved evidence.
- **Safe abstention** â€” return an insufficient-evidence response when the available context does not support a diagnosis.
- **Tool execution diagnostics** â€” expose per-tool execution status, duration, result counts, and error types.
- **Failure isolation** â€” handle individual investigation-tool failures without automatically terminating the entire evidence-collection process.
- **Privacy-conscious logging** â€” log incident metadata such as input length rather than writing raw incident descriptions to application logs.
- **Confidence reporting** â€” expose model-reported confidence alongside generated findings.
- **Request tracing** â€” associate requests with request IDs.
- **Reliability Console** â€” submit incidents, inspect investigation results, and view evaluation metrics.
- **Evaluation pipeline** â€” compare generated diagnoses against expected outcomes.
- **Automated tests** â€” verify agent behavior, API functionality, retrieval, tool diagnostics, validation, and evaluation logic.

## Screenshots

### 1. Incident Investigation

The incident intake interface and investigation pipeline.

![Incident Investigation](docs/screenshots/dashboard.png)

### 2. Evaluation Summary

Evaluation metrics covering diagnosis accuracy, coverage, and insufficient-evidence handling.

![Evaluation Summary](docs/screenshots/evaluation-results.png)

### 3. AI-Generated Incident Analysis

A completed investigation showing the suspected root cause, supporting evidence, model-reported confidence, recommended actions, and verification steps.

![Incident Analysis](docs/screenshots/incident-analysis.png)

## Architecture

```text
                    Incident Report
                          |
                          v
                     FastAPI API
                          |
                          v
                    Incident Agent
                          |
              +-----------+-----------+
              |           |           |
              v           v           v
          Log Search  Documentation  Incident History
                         Search         Search
              |           |           |
              +-----------+-----------+
                          |
                          v
                    Code Context Search
                          |
                          v
                  Evidence Aggregation
                          |
                          v
                 Evidence Validation
                          |
                          v
                     Local LLM
                      (Ollama)
                          |
                          v
                 Structured Diagnosis
                          |
             +------------+-------------+
             |            |             |
             v            v             v
          Evidence   Confidence    Recommended
                                    Actions
                          |
                          v
                  Verification Steps

       Tool Execution Diagnostics and Request Tracing
                          |
                          v
                  Reliability Console

                 Evaluation Pipeline
                          |
                          v
                 Evaluation Metrics
```

### Main Components

| Component | Responsibility |
|---|---|
| FastAPI | Exposes incident analysis and operational endpoints |
| Incident Agent | Coordinates investigation, evidence processing, and model analysis |
| Evidence Collector | Executes investigation tools and aggregates relevant findings |
| Investigation Tools | Search logs, documentation, incident history, and code context |
| Search Utilities | Extract query terms and filter irrelevant evidence |
| Evidence Validation | Checks whether generated citations correspond to retrieved evidence |
| Ollama / Local LLM | Generates structured incident analysis using supplied context |
| Tool Diagnostics | Records tool execution status, duration, result counts, and error types |
| Evaluation Pipeline | Measures diagnosis matching, coverage, and abstention behavior |
| Reliability Console | Presents incident results and evaluation metrics |

## Technology Stack

- **Language:** Python
- **API framework:** FastAPI
- **LLM runtime:** Ollama
- **Generation model:** Qwen3 8B
- **Retrieval:** Semantic search and RAG
- **Embedding model:** Sentence Transformers / `all-MiniLM-L6-v2`
- **API validation:** Pydantic
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** pytest

## Getting Started

### Prerequisites

- Windows, macOS, or Linux
- Python compatible with the project dependencies
- Git
- Ollama
- Sufficient memory and disk space for the selected local models

### 1. Clone the repository

```bash
git clone https://github.com/HarshitaDixit2001/ai-production-debugging-copilot.git
cd ai-production-debugging-copilot
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Install and configure Ollama

Install Ollama from [ollama.com](https://ollama.com/) if it is not already installed.

The default generation configuration uses `qwen3:8b`. The embedding model is `all-MiniLM-L6-v2`, loaded through Sentence Transformers.

Pull the generation model if necessary:

```powershell
ollama pull qwen3:8b
```

Ensure the Ollama service is running and the configured models can be loaded by the application.

### 5. Run the application

From the project root:

```powershell
uvicorn app.main:app --reload
```

Open the following URLs:

| Resource | URL |
|---|---|
| Reliability Console | http://127.0.0.1:8000/ |
| Interactive API documentation | http://127.0.0.1:8000/docs |
| Health check | http://127.0.0.1:8000/health |
| Readiness check | http://127.0.0.1:8000/ready |
| Evaluation summary | http://127.0.0.1:8000/evaluation/summary |

The readiness endpoint checks whether the configured Ollama model is available. The evaluation summary endpoint reads the latest saved evaluation report.

## Using the Copilot

1. Open the Reliability Console.
2. Enter a production incident, such as `POST /payment is returning HTTP 500`.
3. Submit the incident for investigation.
4. Review the generated diagnosis, retrieved evidence, confidence, possible causes, recommended actions, and verification steps.
5. Inspect tool diagnostics to understand which investigation tools succeeded, failed, or returned evidence.
6. Review the evaluation metrics to understand the current measured performance.

**Important:** Treat generated diagnoses as investigation assistance, not verified production facts. Validate the supporting evidence and proposed actions before making changes to a live system. The copilot provides recommendations; it does not autonomously remediate production systems.

## Evaluation

Run the evaluation pipeline from the project root:

```powershell
python scripts/run_evaluation.py
```

The generated report is saved to:

```text
evaluation/latest_report.json
```

The dashboard reads this report to display the latest evaluation metrics.

### Latest Evaluation Results

The latest recorded evaluation completed against the project's four-case dataset.

| Metric | Result |
|---|---:|
| Test cases | 4 |
| Correct diagnoses / outcomes | 4 |
| Diagnosis accuracy | 100% |
| Diagnosis coverage | 75% |
| Insufficient-evidence cases | 1 |
| Insufficient-evidence accuracy | 100% |
| Average model-reported confidence | 0.65 |
| Failed cases | 0 |
| Error cases | 0 |

The evaluation includes three incidents where a diagnosis is expected and one incident where the system should abstain because evidence is insufficient.

The timeout case now retrieves the corresponding historical incident and produces a diagnosis matching the expected connection-pool exhaustion cause. The unknown-endpoint case continues to produce an insufficient-evidence response.

**Evaluation limitations:**

- The dataset contains only four cases.
- The 100% result is an observed result on this small dataset, not an estimate of real-world accuracy.
- Diagnosis coverage of 75% means the system provided diagnoses for three cases and abstained on one.
- Diagnosis matching uses text normalization and defined equivalence rules; it is not a complete measure of semantic correctness.
- Model-reported confidence is not a calibrated probability of correctness.
- Citation validation checks correspondence with retrieved evidence; it does not independently prove that a diagnosis is logically supported by that evidence.

### What Is Evaluated?

- Whether a generated diagnosis matches the expected diagnosis.
- Whether the system provides a diagnosis or appropriately abstains.
- Whether insufficient-evidence handling works on the designated test case.
- Whether confidence values are valid.
- Whether evaluation cases complete without execution errors.
- Whether model-provided citations correspond to retrieved source IDs, chunk IDs, or evidence excerpts.
- Whether unsupported citations trigger safe abstention.

## Automated Tests

Run the complete test suite:

```powershell
python -m pytest -q
```

**Latest verified result: 80 passed, 1 non-blocking deprecation warning.**

The suite covers:

- Core incident-agent behavior
- API request and response validation
- Evidence retrieval and relevance filtering
- Evidence prioritization and source diversity
- Investigation-tool execution and diagnostics
- Tool failure handling and limits
- Request ID behavior
- Health and readiness endpoints
- Evaluation metrics and summary functionality

The latest run reported one non-blocking deprecation warning from the Starlette/AnyIO dependency stack.

Run the tests again after making changes to verify the current repository state.

## Project Structure

```text
ai-production-debugging-copilot/
â”œâ”€â”€ app/
â”‚   â”œâ”€â”€ agents/
â”‚   â”œâ”€â”€ api/
â”‚   â”œâ”€â”€ core/
â”‚   â”œâ”€â”€ evaluation/
â”‚   â”œâ”€â”€ frontend/
â”‚   â”œâ”€â”€ models/
â”‚   â”œâ”€â”€ services/
â”‚   â”œâ”€â”€ tools/
â”‚   â””â”€â”€ main.py
â”œâ”€â”€ data/
â”‚   â”œâ”€â”€ logs/
â”‚   â”œâ”€â”€ docs/
â”‚   â”œâ”€â”€ incidents/
â”‚   â””â”€â”€ code_context/
â”œâ”€â”€ docs/
â”‚   â””â”€â”€ screenshots/
â”œâ”€â”€ evaluation/
â”‚   â”œâ”€â”€ dataset.json
â”‚   â””â”€â”€ latest_report.json
â”œâ”€â”€ scripts/
â”‚   â”œâ”€â”€ run_evaluation.py
â”‚   â””â”€â”€ debug_retrieval.py
â”œâ”€â”€ tests/
â”œâ”€â”€ requirements.txt
â””â”€â”€ README.md
```

This is a representative overview of the main project directories.

## Limitations and Future Improvements

- The evaluation dataset currently contains only four cases and needs broader, more representative coverage.
- Diagnosis quality depends on retrieved evidence, the selected local model, and prompt design.
- Model-reported confidence is not necessarily a calibrated probability of correctness.
- The system requires evaluation against realistic incidents, ambiguous evidence, noisy logs, and failure scenarios before production use.
- Generated remediation steps require engineering review and should not be executed automatically without appropriate safeguards.
- Performance, latency, resource consumption, and retrieval quality should be measured under representative workloads.
- Tool diagnostics provide execution visibility but do not replace centralized production monitoring.

Potential improvements include expanding the evaluation dataset, adding more incident categories, improving evidence attribution, measuring latency and retrieval quality, and testing additional model configurations.

## Engineering Focus

This project demonstrates practical work in:

- AI agent orchestration and tool-based investigation
- Retrieval-augmented generation over engineering knowledge
- Semantic evidence retrieval and relevance filtering
- Structured outputs and input validation
- Evaluation-driven development
- Safe abstention when evidence is insufficient
- Tool execution diagnostics and failure isolation
- API reliability and request tracing
- Privacy-conscious application logging
- Local model integration
- Developer-facing observability and debugging interfaces

The goal is to demonstrate how an AI system can assist engineers with production troubleshooting while making its evidence, limitations, execution behavior, and recommended next steps visible.

---

**Project:** AI Production Debugging Copilot
**Focus:** AI-assisted incident investigation, RAG, agent-based workflows, evaluation, reliability, and observability

## Configuration

Copy `.env.example` to `.env` for local development and adjust the values as needed.
The application supports `OLLAMA_HOST`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS`,
`EMBEDDING_MODEL`, and `RETRIEVAL_TOP_K`. Do not commit `.env` or real credentials.

## Docker and Ollama

The Docker Compose configuration connects the application container to Ollama running
on the host through `host.docker.internal:11434`. Ensure Ollama is running on the host
and that the configured model (default: `qwen3:8b`) is already available. On systems
where the host Ollama service only listens on loopback, configure Ollama and the host
firewall deliberately before exposing it to containers. The application container does
not install or manage Ollama itself.

Sample `.log` files are intentionally included in the Docker build context because they
are inputs to the log-search and knowledge-ingestion workflows. Avoid placing real
production logs or secrets in the sample data directories.
