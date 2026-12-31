# ADR-{{number}}: The pipeline has four steps

## Status

accepted

## Date

{{today}}

## Context

Each step can be read and tested alone.

## Decision

The pipeline makes features, trains, predicts and then checks the run, with one module for each step. Only `pipeline.py` knows the order.
