# PatchRelay — Build. Test. Repair.

PatchRelay is an agent-assisted backend API verification and repair
system. It uses independent testing, an LLM-based Builder Agent,
a Python orchestrator, and controlled repair operations.

## Problem

Backend APIs can contain sequence-dependent business logic defects.
For example, cancelling the same reservation twice may restore
inventory more than once.

## Architecture

```mermaid
flowchart TD
    A[Approved Business Rules] --> B[Python Orchestrator]
    B --> C[Builder Agent]
    B --> D[Independent Tester Agent]
    D --> E[FastAPI Backend]
    E --> D
    D --> F[Failure Findings and Traces]
    F --> C
    C --> G[Repair Proposal]
    G --> B
    B --> H[Allowlisted Repair]
    H --> E
    E --> I[Independent Retest]
    I --> J[Reviewer Dashboard]