# rc/model: design and sources

This page explains how the rules of the model extension were made, and lists
the sources that they were checked against.

## The rule behind every choice

The profile comes from the code. A profiler reads application code and writes
Conditions, so the extension must let a Condition say what real code does, and
nothing more. Every field and every rule was tested the same way:

1. Take a real code snippet from an SDK README, an SDK example or a provider's
   documentation.
2. Write the Condition that a profiler would write for that snippet.
3. Check the Condition against the release. If the release rejects it, the
   release is wrong.

[`tests/profiles.yaml`](../tests/profiles.yaml) holds those snippets and their
Conditions, each with its source. The tests check every one of them, and also a
list of Conditions that the release must reject.

This is why the extension has no rule that only a platform could follow: there
is no variable that names the provider for the platform, no list of preferred
providers, and no required variable that the code does not read.

## Choices and why

- **The interface type is the API shape.** The request body and the answer
  decide whether code can talk to a model. The SDK and the host do not:
  `AnthropicBedrock()` sends the same Messages body as `Anthropic()`.
- **provider says where the requests go, only when the code fixes it.** An
  OpenAI client made with `provider: bedrock(...)` still sends OpenAI requests,
  but it can only reach Amazon Bedrock.
- **Open values for provider, capabilities, bodyFormat and property.** New
  services, features and settings appear every month. A closed list would reject
  real code until the next release. A platform that does not know a value says
  so.
- **One closed list: Amazon Bedrock Runtime operations.** Each operation needs
  its own AWS permission, and AWS publishes the full list in its Smithy model,
  so the list can be complete and checked every day.
- **Streaming is a capability on every type.** On Amazon Bedrock the stream
  operation is listed too, because it needs its own permission.
- **Environment variables follow what the code and the model SDK read.**
  Variables that only the AWS, Google Cloud or Azure core SDKs read through
  their credential and region chains are left out: those chains also read files
  and other sources, so the code does not depend on the variable.

## Sources

### API shapes and operations

- Amazon Bedrock: which models support which API,
  <https://docs.aws.amazon.com/bedrock/latest/userguide/models-api-compatibility.html>
- Amazon Bedrock Runtime Smithy model, with all eleven operations under
  resources of `AmazonBedrockFrontendService`,
  <https://github.com/aws/api-models-aws/blob/main/models/bedrock-runtime/service/2023-09-30/bedrock-runtime-2023-09-30.json>
- Amazon Bedrock InvokeModel and Converse,
  <https://docs.aws.amazon.com/bedrock/latest/userguide/inference-api.html>
- Amazon Bedrock OpenAI-compatible endpoints,
  <https://docs.aws.amazon.com/bedrock/latest/userguide/inference-chat-completions.html>
- Amazon Titan Text Embeddings body,
  <https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters-titan-embed-text.html>
- Cohere Embed v3 and v4 bodies,
  <https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters-embed-v3.html>,
  <https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters-embed-v4.html>

### Environment variables that the model SDKs read

| Client | Source |
| --- | --- |
| `OpenAI()` (Python) | <https://github.com/openai/openai-python/blob/main/src/openai/_client.py> |
| `AzureOpenAI()` (Python) | <https://github.com/openai/openai-python/blob/main/src/openai/lib/azure.py> |
| OpenAI client with `provider: bedrock(...)` | <https://github.com/openai/openai-node/blob/master/docs/bedrock.md> |
| `Anthropic()` (Python) | <https://github.com/anthropics/anthropic-sdk-python/blob/main/src/anthropic/_client.py> |
| `AnthropicBedrock()` (Python) | <https://github.com/anthropics/anthropic-sdk-python/blob/main/src/anthropic/lib/bedrock/_client.py> |
| `AnthropicVertex()` (Python) | <https://github.com/anthropics/anthropic-sdk-python/blob/main/src/anthropic/lib/vertex/_client.py> |
| `genai.Client()` (Python) | <https://github.com/googleapis/python-genai/blob/main/google/genai/_api_client.py> |
| `ollama` (Python) | <https://github.com/ollama/ollama-python/blob/main/ollama/_client.py> |
| AWS SDKs and Bedrock API keys | <https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys-use.html> |

### Code snippets

Every entry in [`tests/profiles.yaml`](../tests/profiles.yaml) names the page
its code comes from. Entries marked "written for these tests" use an SDK call
in a way that the documentation describes but does not show as one snippet.

## Known limits

- A local model server, such as `http://localhost:8000/v1`, has no `provider`.
- Settings that code takes from command-line flags, files or Java system
  properties are not environment variables, so `configuration` cannot list
  them.
- Some paths to a model are not Smithy operations, such as the
  OpenAI-compatible `/openai/v1` path of Amazon Bedrock Runtime, Amazon Bedrock
  Mantle and Vertex AI `rawPredict`. They have no `operations` entry.
- Code that sends two different API shapes, for example OpenAI or Anthropic
  picked at run time, gets two Conditions, though it uses only one at a time.
- Storage for batch jobs (Amazon S3, Cloud Storage, BigQuery) belongs to the
  extensions for those services.
