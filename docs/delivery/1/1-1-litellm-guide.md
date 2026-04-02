# Task 1-1 LiteLLM Guide

Date: 2026-04-02

## Purpose

This guide caches the LiteLLM usage details needed for Task 1-1 implementation.

## Sources

- [LiteLLM Getting Started](https://docs.litellm.ai/docs/)
- [LiteLLM completion input params](https://docs.litellm.ai/docs/completion/input)
- [LiteLLM GitHub repository](https://github.com/BerriAI/litellm)

## Key API Notes

- Install with: `pip install litellm`
- Primary call pattern: `completion(model=..., messages=[...], ...)`
- Required fields for a chat call: `model` and `messages`.
- Useful optional fields used in this repo: `temperature`, `timeout`, `api_key`, `api_base`.

## Minimal Example

```python
from litellm import completion

response = completion(
    model="openai/gpt-4o-mini",
    messages=[
        {"role": "system", "content": "You are Artoo."},
        {"role": "user", "content": "How does cover work in SW5e?"},
    ],
    temperature=0.0,
    timeout=15,
)

text = response.choices[0].message.content
```

## Integration Decisions

- Keep provider/model selection in environment configuration.
- Wrap LiteLLM behind `RuleAnswerer` protocol so Artoo remains model agnostic.
- Keep all prompt safety constraints in the Artoo system prompt layer.
