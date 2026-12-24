---
status: accepted
kind: choice
date: {{today}}
---

# {{number}}. The pipeline has four steps

## Decision

The pipeline makes features, trains, predicts and then checks the run, with one module for each step. Only `pipeline.py` knows the order.

## Why

Each step can be read and tested alone.
