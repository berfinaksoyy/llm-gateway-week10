# Fallback demo

## outage
- primary error: NotFoundError: litellm.NotFoundError: GeminiException - {
- answered by: ollama/llama3.1:8b (fell_back=True)
- latency: 17.87 s, cost: $0.0
- answer (first 200 chars): '**Bug Explanation**\n\nThe bug in the code is that it does not handle the case where the input list `xs` is empty. In this case, `len(xs)` returns 0, and attempting to divide by zero results in a `ZeroD'

## timeout
- primary error: Timeout: litellm.Timeout: Connection timed out. Timeout passed=0.01, time taken=0.183 seconds
- answered by: ollama/llama3.1:8b (fell_back=True)
- latency: 14.63 s, cost: $0.0
- answer (first 200 chars): '**Bug Explanation**\n\nThe code calculates the average of a list of numbers using the `sum` and `len` functions. However, there is a potential bug: what if the input list `xs` is empty? In this case, `l'

## loop guard
- the fallback call failed and was raised (no retry loop): NotFoundError: litellm.NotFoundError: OllamaException - {"error":"model 'model-that-does-not-exist' not found"}
