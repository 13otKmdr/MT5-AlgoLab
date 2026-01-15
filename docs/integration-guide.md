# Antigravity + Agent Skills Integration Guide

This guide explains how Agent Skills integrate with Antigravity's 3-layer architecture.

## The 3-Layer Architecture

1. **Layer 1: Directive** (SOPs in Markdown / Skills)
2. **Layer 2: Orchestration** (AI Agent)
3. **Layer 3: Execution** (Deterministic Scripts)

**Agent Skills** are an evolution of Layer 1. They are standardized, portable, and automatically discoverable.

## Directory Structure

- `skills/`: All skills live here.
- `execution/`: Shared Python scripts.
- `directives/`: Legacy or project-specific SOPs.
