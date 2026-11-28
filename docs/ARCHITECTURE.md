# Architecture

WorkSwarm v0.2.7 owns agent execution, sessions, model calls, Single/Team modes, streaming, and web UI. This repository contains domain-specific research guidance and deterministic business utilities: public search/page extraction, request budgets, evidence normalization, and Markdown report rendering.

The `skills/web-search` directory follows WorkSwarm's local Agent Skill structure. The `swarm_skills/competitor-research` directory follows v0.2.7's five required Swarm Skill files and native teammate-dispatch model. Import the Agent Skill into WorkSwarm's local skill workspace; validate and import the Swarm Skill through the official Swarm Skills interface before claiming runtime activation.

No model or search output is mocked as live evidence. DuckDuckGo HTML is the configured no-key live search provider. Public page retrieval only accepts HTTP(S) and rejects private/non-global IP ranges before each request, limits bytes and redirects, and applies TLS verification. Browser-grade hardening and full DNS pinning still need production review before exposing a reader as an Internet-facing service.
