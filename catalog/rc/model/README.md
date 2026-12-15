# Model extension

Use this extension when your workload sends requests to an AI model, such as a
large language model or an embedding model.

The profile comes from the code. A Condition of kind `rc.model` says what your
code does: which API shape it uses, and what it fixes itself, such as the model
ID, the service it sends requests to, or the region. Anything the code leaves
open stays out of the Condition, and the platform decides it.

Your code is written for one API shape: the way it sends a request and reads
the answer. That shape is the interface type. Code written for the OpenAI Chat
Completions API cannot talk to a model that only accepts the Anthropic Messages
API. Many services offer the same shape (Azure OpenAI, Amazon Bedrock, vLLM and
Ollama all serve OpenAI Chat Completions, for example), so the interface type
says how your code talks to the model, not who runs the model.

The first release is [`0.1.0`](releases/0.1.0/runtimeconditions.extension.yaml).
[docs/design-and-provenance.md](docs/design-and-provenance.md) lists the SDK
sources that every rule and every example below was checked against.

## Interface types

| Interface type | API shape |
| --- | --- |
| `openai_chat_completions` | OpenAI Chat Completions, `POST /v1/chat/completions` |
| `openai_responses` | OpenAI Responses, `POST /v1/responses` |
| `openai_realtime` | OpenAI Realtime, a WebSocket session |
| `anthropic_messages` | Anthropic Messages, `POST /v1/messages` |
| `gemini_generate_content` | Gemini `generateContent` and `streamGenerateContent` |
| `gemini_interactions` | Gemini Interactions, `POST /v1beta/interactions` |
| `ollama_chat` | native Ollama chat, `POST /api/chat` |
| `bedrock_converse` | Amazon Bedrock `Converse` and `ConverseStream` |
| `bedrock_invoke` | Amazon Bedrock `InvokeModel`, with a body in the model's own format |
| `openai_embeddings` | OpenAI Embeddings, `POST /v1/embeddings` |
| `gemini_embed_content` | Gemini `embedContent` and `batchEmbedContents` |
| `ollama_embed` | native Ollama embed, `POST /api/embed` |
| `bedrock_invoke_embeddings` | Amazon Bedrock `InvokeModel`, for embedding models |

The interface type is the shape of the request body and of the answer, not the
SDK and not the host. `AnthropicBedrock()`, `AnthropicVertex()` and a plain
`Anthropic()` client all send an Anthropic Messages body, so all three are
`anthropic_messages`. They differ only in `provider`. `bedrock_invoke` is only
for bodies that have no interface type of their own, such as Amazon Titan Text
or Amazon Nova.

## Interface fields

Every field except `type` is optional. Write a field only when the code shows it.

| Field | Types | What it says |
| --- | --- | --- |
| `model` | all | The model ID, when the code writes it in. |
| `region` | all | The cloud region, when the code writes it in. |
| `provider` | all except `bedrock_*` | The service, when the code fixes it. |
| `capabilities` | all | What the code uses, such as `tool_use` or `streaming`. |
| `minContextTokens` | the nine types that write text | The smallest context window, in tokens. |
| `dimensions` | the four embedding types | How many numbers each vector must have. |
| `bodyFormat` | `bedrock_invoke`, `bedrock_invoke_embeddings` | The model's own body format. |
| `operations` | required on `bedrock_*`; optional on `anthropic_messages` and `openai_chat_completions` | The Amazon Bedrock Runtime operations that the code calls. |

The interface accepts fields from other extensions too.

### model and region

Write `model` and `region` only when they are written in the code, such as
`model="claude-sonnet-5-5"` or `region_name="us-east-1"`. If the code reads them
from an environment variable, list that variable under `configuration` with the
property `model` or `region` instead. Code that picks between two models that
it writes in gets one Condition for each model.

### provider

Write `provider` when the code fixes the service. The code fixes it with:

- a client class that talks to one service, such as `AzureOpenAI`,
  `AnthropicBedrock` or `AnthropicVertex`;
- a provider option, such as `provider: bedrock(...)` on an OpenAI client, or
  `Backend: genai.BackendGeminiAPI` on a Google Gen AI client;
- a base URL written in the code whose host names a public service, such as
  `https://bedrock-runtime.us-east-1.amazonaws.com/openai/v1`.

Leave it out when the code lets the environment choose, for example through
`OPENAI_BASE_URL`, and when the base URL is a local server such as
`http://localhost:8000/v1`. The `bedrock_*` types have no `provider`: the type
already names the service.

`provider` is an open value in lower case words joined by `_`. These values are
known:

| Value | Service |
| --- | --- |
| `openai` | the OpenAI API |
| `azure_openai` | Azure OpenAI |
| `anthropic` | the Claude API |
| `amazon_bedrock_runtime` | Amazon Bedrock Runtime (`bedrock-runtime`) |
| `amazon_bedrock_mantle` | Amazon Bedrock Mantle (`bedrock-mantle`) |
| `google_gemini_api` | the Gemini API |
| `google_vertex_ai` | Google Cloud Vertex AI |
| `anthropic_aws` | Claude Platform on AWS |
| `anthropic_google_cloud` | Claude on Google Cloud, run by Anthropic |
| `microsoft_foundry` | Microsoft Foundry |
| `mistral` | the Mistral API |
| `ollama` | Ollama Cloud |

If the code picks the service at run time from the environment, write
`provider` on each list under `configuration.alternatives` instead. It is never
in both places.

### capabilities

`capabilities` lists what the code uses, each value once. The list is open: any
value in lower case words joined by `_` is accepted, so code can ask for
something new before this extension knows about it. A platform that does not
know a value reports that it cannot meet it. These values are known:

| Value | The code |
| --- | --- |
| `vision` | sends pictures |
| `tool_use` | defines tools (functions) for the model to call |
| `structured_output` | gives a JSON Schema for the answer |
| `streaming` | reads the answer in parts while the model writes it |
| `reasoning` | sets how much the model thinks before it answers |
| `pdf_input` | sends PDF files |
| `audio_input` | sends sound, such as speech |
| `batch` | sends its requests through a batch API |
| `web_search` | asks the service to search the web |
| `computer_use` | asks the model to use a computer |

The Condition lists every capability that any path of the code uses.

### minContextTokens and dimensions

`minContextTokens` is the smallest context window that the model must have, in
tokens. A profiler does not find this in code: declare it yourself when your
workload sends large inputs, for example whole documents in one request.

`dimensions` is how many numbers each embedding vector must have. Write it when
the code asks for a size, such as `dimensions=1536` in the OpenAI SDK or
`output_dimensionality=768` in the Google Gen AI SDK.

### bodyFormat

`bodyFormat` names the body that the code builds and reads on `bedrock_invoke`
and `bedrock_invoke_embeddings`. It is open. These values are known:
`titan_text`, `nova`, `nova_sonic`, `mistral_text`,
`anthropic_text_completions`, `titan_embed_text`, `titan_embed_image` and
`cohere_embed`. An Anthropic Messages body or an OpenAI Chat Completions body is
never a `bodyFormat`: write `anthropic_messages` or `openai_chat_completions`
with `provider: amazon_bedrock_runtime` instead.

### operations

`operations` lists the Amazon Bedrock Runtime operations that the code calls,
by their AWS API names, such as `Converse`, `ConverseStream` or `InvokeModel`.
Each operation needs its own AWS permission, so the platform can give the
workload only what it calls. The allowed names come from the AWS model that
[`aws-model.yaml`](aws-model.yaml) names. The
[`Watch AWS models for new operations`](../../../.github/workflows/aws-model-watch.yml)
workflow checks it every day and opens an issue when AWS adds or removes an
operation.

| Type | Operations |
| --- | --- |
| `bedrock_converse` | `Converse`, `ConverseStream`, `CountTokens`, `ApplyGuardrail`, `InvokeGuardrailChecks` |
| `bedrock_invoke` | `InvokeModel`, `InvokeModelWithResponseStream`, `InvokeModelWithBidirectionalStream`, `StartAsyncInvoke`, `GetAsyncInvoke`, `ListAsyncInvokes`, `CountTokens`, `ApplyGuardrail`, `InvokeGuardrailChecks` |
| `bedrock_invoke_embeddings` | `InvokeModel` |
| `anthropic_messages`, `openai_chat_completions` | `InvokeModel`, `InvokeModelWithResponseStream`, `CountTokens`, `ApplyGuardrail`, `InvokeGuardrailChecks` |

On `anthropic_messages` and `openai_chat_completions`, write `operations` only
when the requests go to Amazon Bedrock Runtime through `InvokeModel`, as with
`AnthropicBedrock()`. A streamed answer on Bedrock is both the `streaming`
capability and the stream operation.

## Example: a support assistant

A support assistant chats with users through the Anthropic Messages API, with
tools, and shows the answer while the model writes it. It also searches old
tickets, so it turns text into vectors with the OpenAI Embeddings API, in the
size of its vector database:

```python
from anthropic import Anthropic
from openai import OpenAI

chat = Anthropic()
search = OpenAI()

with chat.messages.stream(model="claude-sonnet-5-5", max_tokens=1024, tools=TOOLS, messages=history) as stream:
    for text in stream.text_stream:
        send(text)

vectors = search.embeddings.create(model="text-embedding-3-small", input=chunks, dimensions=1536)
```

The Anthropic SDK reads an API key or an auth token, and fails without one of
them. The OpenAI SDK reads the key from `OPENAI_API_KEY` and fails without it.
The code uses two models, so the profile has two Conditions, each with a name.
This is the [resulting profile](examples/support-assistant-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: support-assistant
workload:
  uri: https://example.com/support-assistant
extensions:
  - https://runtimeconditions.io/extensions/rc/model/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - name: chat-model
    kind: rc.model
    interface:
      type: anthropic_messages
      model: claude-sonnet-5-5
      capabilities: [streaming, tool_use]
    configuration:
      alternatives:
        - env:
            - property: apiKey
              name: ANTHROPIC_API_KEY
              sensitive: true
              required: true
            - property: baseUrl
              name: ANTHROPIC_BASE_URL
        - env:
            - property: authToken
              name: ANTHROPIC_AUTH_TOKEN
              sensitive: true
              required: true
            - property: baseUrl
              name: ANTHROPIC_BASE_URL
  - name: embedding-model
    kind: rc.model
    interface:
      type: openai_embeddings
      model: text-embedding-3-small
      dimensions: 1536
    configuration:
      env:
        - property: apiKey
          name: OPENAI_API_KEY
          sensitive: true
          required: true
        - property: baseUrl
          name: OPENAI_BASE_URL
        - property: organization
          name: OPENAI_ORG_ID
        - property: project
          name: OPENAI_PROJECT_ID
```

## Example: an invoice reader on the Gemini API

An invoice reader written in Go sends photos of invoices to the Gemini API and
gets back JSON that matches its schema. The code picks the Gemini API itself
and reads the key from `GEMINI_API_KEY`:

```go
client, err := genai.NewClient(ctx, &genai.ClientConfig{
	APIKey:  os.Getenv("GEMINI_API_KEY"),
	Backend: genai.BackendGeminiAPI,
})
result, err := client.Models.GenerateContent(ctx, "gemini-4-hydrogen", photoAndPrompt, &genai.GenerateContentConfig{
	ResponseMIMEType: "application/json",
	ResponseSchema:   invoiceSchema,
})
```

This is the [resulting profile](examples/invoice-reader-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: invoice-reader
workload:
  uri: https://example.com/invoice-reader
extensions:
  - https://runtimeconditions.io/extensions/rc/model/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - name: invoice-model
    kind: rc.model
    interface:
      type: gemini_generate_content
      model: gemini-4-hydrogen
      provider: google_gemini_api
      capabilities: [vision, structured_output]
    configuration:
      env:
        - property: apiKey
          name: GEMINI_API_KEY
          sensitive: true
          required: true
```

## Example: one client, two services

A service uses the Anthropic API by default, and Claude on Amazon Bedrock when
`USE_BEDROCK` is set. It reads the model ID from `MODEL`:

```python
client = AnthropicBedrock() if os.getenv("USE_BEDROCK") else Anthropic()
reply = client.messages.create(model=os.environ["MODEL"], max_tokens=1024, messages=history)
```

Both clients send an Anthropic Messages body, so this is one Condition. The
code picks the service at run time, so each list under `alternatives` says
which service it reaches. `USE_BEDROCK` picks the list, so it has the property
`selector`.

This is the [resulting profile](examples/model-switch-profile.yaml):

```yaml
apiVersion: runtimeconditions.io/v1alpha1
kind: RuntimeConditionsProfile
metadata:
  name: model-switch
workload:
  uri: https://example.com/model-switch
extensions:
  - https://runtimeconditions.io/extensions/rc/model/0.1.0/runtimeconditions.extension.yaml:0.1.0
conditions:
  - name: assistant
    kind: rc.model
    interface:
      type: anthropic_messages
      operations:
        - name: InvokeModel
    configuration:
      alternatives:
        - provider: anthropic
          env:
            - property: model
              name: MODEL
              required: true
            - property: apiKey
              name: ANTHROPIC_API_KEY
              sensitive: true
              required: true
            - property: baseUrl
              name: ANTHROPIC_BASE_URL
        - provider: anthropic
          env:
            - property: model
              name: MODEL
              required: true
            - property: authToken
              name: ANTHROPIC_AUTH_TOKEN
              sensitive: true
              required: true
            - property: baseUrl
              name: ANTHROPIC_BASE_URL
        - provider: amazon_bedrock_runtime
          env:
            - property: model
              name: MODEL
              required: true
            - property: selector
              name: USE_BEDROCK
              required: true
            - property: region
              name: AWS_REGION
            - property: region
              name: AWS_DEFAULT_REGION
            - property: apiKey
              name: AWS_BEARER_TOKEN_BEDROCK
              sensitive: true
            - property: baseUrl
              name: ANTHROPIC_BEDROCK_BASE_URL
```

## Configuration

`configuration` is optional. It says which environment variables your code, or
the model SDK it uses, reads to reach the model. It lists only the names of the
variables, never their values. The platform finds the values and puts them in
those variables.

Use `env` for one list. Use `alternatives` for two or more lists, each of which
works on its own. The order of the lists means nothing: your code decides what
happens when more than one list is set. An item under `alternatives` can say
which service its list reaches with `provider`.

Each entry has:

- `property`: which setting the variable holds, in camelCase, such as `apiKey`.
- `name`: the name of the environment variable, such as `OPENAI_API_KEY`.
- `sensitive` (optional): `true` if the value is secret.
- `required` (optional): `true` if the list does not work without the variable.
  Leave it out if the code or the SDK can do without it.

`property` is open. These values are known: `apiKey`, `authToken`, `baseUrl`,
`endpoint`, `region`, `project`, `organization`, `workspace`, `resource`,
`apiVersion`, `model`, `dimensions` and `selector`. A `selector` is a variable
that the code reads to pick a service or a way to sign in, such as
`GOOGLE_GENAI_USE_VERTEXAI`.

### What to list

1. List a variable if your code reads it, or if the model SDK reads it itself
   in the way your code uses the SDK.
2. If one required setting can come from several names, such as
   `GEMINI_API_KEY` or `GOOGLE_API_KEY`, give each name its own list under
   `alternatives`. If the setting is optional, put all its names in the same
   list, without `required`.
3. Do not list variables that only the AWS, Google Cloud or Azure core SDKs
   read through their own credential and region chain, such as `AWS_REGION`
   read by boto3. Those chains also read files and other sources. List the same
   names when a model SDK reads them itself, as the OpenAI Bedrock provider
   reads `AWS_REGION`.
4. Do not list variables for features that the code does not use, or settings
   for the HTTP transport or tests.

### Variables that the model SDKs read

| Client | Variables (property) |
| --- | --- |
| `OpenAI()` | `OPENAI_API_KEY` (apiKey), `OPENAI_BASE_URL` (baseUrl), `OPENAI_ORG_ID` (organization), `OPENAI_PROJECT_ID` (project) |
| `AzureOpenAI()` (Python) | `AZURE_OPENAI_API_KEY` (apiKey), `AZURE_OPENAI_AD_TOKEN` (authToken), `AZURE_OPENAI_ENDPOINT` (endpoint) |
| OpenAI client with `provider: bedrock(...)` | `AWS_BEARER_TOKEN_BEDROCK` (apiKey), `AWS_BEDROCK_BASE_URL` (baseUrl), `AWS_REGION` or `AWS_DEFAULT_REGION` (region) |
| `Anthropic()` | `ANTHROPIC_API_KEY` (apiKey), `ANTHROPIC_AUTH_TOKEN` (authToken), `ANTHROPIC_BASE_URL` (baseUrl) |
| `AnthropicBedrock()` (Python) | `AWS_BEARER_TOKEN_BEDROCK` (apiKey), `ANTHROPIC_BEDROCK_BASE_URL` (baseUrl), `AWS_REGION` or `AWS_DEFAULT_REGION` (region, when the code gives no `aws_region`) |
| `AnthropicVertex()` (Python) | `ANTHROPIC_VERTEX_BASE_URL` (baseUrl) |
| `genai.Client()` (Python) | `GEMINI_API_KEY` or `GOOGLE_API_KEY` (apiKey), `GOOGLE_GEMINI_BASE_URL` and `GOOGLE_VERTEX_BASE_URL` (baseUrl), `GOOGLE_GENAI_USE_VERTEXAI` or `GOOGLE_GENAI_USE_ENTERPRISE` (selector), `GOOGLE_CLOUD_PROJECT` (project), `GOOGLE_CLOUD_LOCATION` (region), `GOOGLE_GENAI_API_VERSION` (apiVersion) |
| `ollama` | `OLLAMA_HOST` (baseUrl), `OLLAMA_API_KEY` (apiKey) |
| AWS SDKs (`bedrock-runtime`) | none: they read the region and credentials through their own chain |

A variable passed by the code, such as `api_key=...`, replaces the variable the
SDK would read. The other variables in the row are still read.

## What this extension does not say

It does not hold the values of addresses, API keys or other credentials, and it
does not say anything about rate limits or prices. A model ID, provider or
region appears only when the code fixes it.
