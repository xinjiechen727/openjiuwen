---
name: competitor-research
version: 0.1.0
author: openjiuwen-research-agent
description: >
  A real WorkSwarm team for parallel direct competitor and alternative research,
  with a leader that validates evidence and writes a unified opportunity report.
  Use for broad innovation research requiring independent research tracks.
  Do not use for a simple factual lookup.
kind: swarm-skill
roles:
  - id: leader
    kind: ai_agent
    purpose: Understand scope, dispatch two independent research tracks, merge evidence, identify gaps, and produce the final report.
    skills: [web-search]
    tools: [research_search, research_read]
  - id: direct_researcher
    kind: ai_agent
    purpose: Find and compare direct products, supported users, features, positioning, and public pricing.
    skills: [web-search]
    tools: [research_search, research_read]
  - id: alternative_researcher
    kind: ai_agent
    purpose: Find indirect competitors, substitutes, and existing ways the target users solve the need.
    skills: [web-search]
    tools: [research_search, research_read]
---

# Competitor Research Team

Read [workflow.md](workflow.md), [bind.md](bind.md), [dependencies.yaml](dependencies.yaml), and the assigned role file before dispatch. Use actual WorkSwarm team task dispatch and teammate return messages. Never emulate team members inside a single agent.

## Roles

- Leader: [roles/leader.md](roles/leader.md)
- Direct Researcher: [roles/direct_researcher.md](roles/direct_researcher.md)
- Alternative Researcher: [roles/alternative_researcher.md](roles/alternative_researcher.md)

## Files

- Workflow: [workflow.md](workflow.md)
- Boundaries: [bind.md](bind.md)
- Dependencies: [dependencies.yaml](dependencies.yaml)
- Shared report shape: [templates/report-outline.md](templates/report-outline.md)
