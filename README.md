# Relay · Custom ReAct & Reflection Engine

[Open the web app](https://react-reflection-momena.vercel.app)

A framework-free Python runtime for inspecting tool selection, execution, observations and recovery. The UI uses plain HTML, CSS and JavaScript. Python 3.11+ recommended. No pip packages required.

## Run with a local language model

Install [Ollama](https://ollama.com/download) and start it. If the Ollama service is already running, skip the first command.

    ollama serve

In another terminal, from this directory, run

    ollama pull qwen2.5:3b
    python serve.py

Open http://127.0.0.1:8000 and choose **Local Ollama**. On Windows, use py instead of python if needed. Set OLLAMA_MODEL to override the model. Leave OLLAMA_API_KEY unset for local inference. The server binds only to loopback. A cold model may take longer than the 25-second request timeout. Warm it up with ollama run qwen2.5:3b first.

## Hosted demo

- **Rule-based demo** runs the same Python engine with a limited deterministic planner. Try “Calculate (72 + 8) / 4”, “Weather in Lahore” or “12 divided by 0”. It cannot answer general questions or perform arbitrary multi-tool planning.
- **Ollama Cloud** uses your own [API key](https://ollama.com/settings/keys) and gpt-oss:20b. Requests pass through the app server to Ollama. The app excludes credentials from traces, clears the field on submission and does not persist keys. Use local inference for private work. Provider limits apply.
- **Weather** uses [Open-Meteo](https://open-meteo.com/) geocoding and current conditions. The first matching city is used. Check the returned country and UTC timestamp. Weather requires internet access.
- Vercel serves public/index.html and api/run.py. A local Ollama daemon on your laptop is accessible to the local Python app only.

## How it works

1. The planner receives the query, registered tools and structured history. A decision event identifies the stage of the loop. No private model reasoning is requested.
2. A JSON action such as {"tool":"calculator","args":{"expression":"12/3"}} is validated against the registry. Only named tools run. Arithmetic uses an allowlisted AST walker with expression, exponent and magnitude limits.
3. The observation returns to the planner. Ollama may call another tool or return {"final":"4"}. A final response marks termination and does not by itself prove correctness.
4. A failure produces an error code, failed action when available and targeted critique. Reflection allows at most two retries across six iterations. Turning it off stops at the first error. A genuine zero divisor is never silently changed by the demo planner.

Register a string-input tool in engine.registry() with r.register('echo', 'Repeat text', {'text':'string'}, lambda text: text). Ollama receives the new schema automatically. Extend rules() separately for deterministic routing.

## Reproduce the evaluation

    python test_engine.py

Five forced first-step errors cover malformed JSON, unknown tools, invalid arguments, division by zero and API timeout. Each case compares the final answer to a fixed expected result. The timeout fixture uses a weather stub for reproducibility. The browser retries against the live service. The no-reflection control stops immediately, while the reflection arm can replan. This measures recovery under this policy, not the isolated effect of critique versus retry alone or a language model success rate. The Ollama protocol unit test mocks HTTP.

For a live demonstration, choose malformed JSON, disable reflection, run and export the trace. Enable reflection and repeat. Compare the action, observation and final answer. Next try API timeout. Finally remove fault injection and enter 12/0 to demonstrate an impossible request. Select Local Ollama to repeat with a real model. Inspect answers against tool observations because language models can make mistakes.

## API

GET /api/run returns tool metadata. POST /api/run accepts application/json, e.g.

    {"query":"Calculate 12/3","mode":"rules","reflection":true,"scenario":"zero"}

The result includes answer, ok, trace, steps, errors and elapsed milliseconds. A simulated fault replaces only the first decision. Never put keys in source control or screenshots.
