# A prompt is not a sentence: turning an idea into an image with Bedrock

I have used image models enough times to recognize the moment when a prompt
looks complete but is not. It names a subject, perhaps a style, and then leaves
the important decisions to somebody else. Is the image for a blog header or a
product page? Should the camera be close or wide? Is the interface meant to
look like a real application or like a concept illustration? What must not be
there?

The model can answer all those questions. It can also answer them differently
every time.

That is the small problem behind Prompt Image. It is a command-line experiment
that treats image generation as a short creative review. I start with a rough
idea. The tool asks a few questions in Spanish, collects my answers, translates
and expands the result into an English image brief, shows me that brief, and
only then spends a request on the image model.

The interesting part is not the final `invoke-model` call. That call is small.
The interesting part is deciding what should happen before it.

## The prompt is a decision boundary

A direct request is tempting:

```text
Create a desktop mockup for an industrial AI assistant.
```

It is short, but it contains several unresolved decisions. A model has to
guess the audience, the visual language, the information density, the
composition, the amount of visible text and the difference between a plausible
application and a decorative science-fiction screen.

When the image is wrong, adding adjectives is not always the answer. Sometimes
the missing piece is a decision that was never made.

Prompt Image makes those decisions visible. Its first Bedrock request is not
asked to write a beautiful prompt. It is asked to behave like a design
director and identify the few ambiguities that are worth resolving:

```mermaid
flowchart LR
    A[Rough idea] --> B[Creative review on Bedrock]
    B --> C[3–5 focused questions]
    C --> D[Answers in the terminal]
    D --> E[Typed image brief in English]
    E --> F[Stable Image Ultra]
    F --> G[Inspectable JPEG or PNG]
```

The flow is deliberately sequential. The first model narrows the problem. The
second model writes the brief. The image model renders it. Each stage has a
different job, and each stage leaves an artifact that can be inspected when
the result is surprising.

## Grilling instead of guessing

The word *grilling* is intentional. These are not five generic onboarding
questions displayed every time. The first prompt tells the model to ask only
questions that materially improve the image, and to avoid asking about things
that are already clear.

The response is constrained to a small JSON shape:

```json
{
  "questions": [
    {
      "id": "audience",
      "question": "¿Quién va a ver esta imagen y dónde se publicará?",
      "reason": "This changes the level of detail and the composition."
    }
  ]
}
```

The question is in Spanish because that is the language of the conversation.
The reason is shown in the terminal as well. It is a small but useful detail:
the tool does not only ask for a decision, it explains why the decision is
relevant.

The answers are ordinary terminal input. There is no second chat window, no
browser and no hidden session to recover. The conversation is short enough to
keep in working memory, but explicit enough to change the result.

## From answers to a model-ready brief

Once the questions are answered, a second prompt asks Bedrock to produce one
self-contained image prompt in English. It is told to preserve the original
intent and make the visual decisions explicit: subject, environment,
composition, viewpoint, lighting, palette, materials, mood and typography.

The output is validated with Pydantic rather than passed directly to the image
model:

```python
class OptimizedPrompt(BaseModel):
    prompt: str = Field(min_length=1)
    negative_prompt: str = ""
    summary: str = Field(min_length=1, max_length=500)
```

The `summary` is written in Spanish and is not sent to Stability. It is there
for the person at the keyboard: a compact explanation of how the rough idea
was interpreted. The positive and negative prompts are the actual image
request.

The terminal displays this result before asking for confirmation. That pause
is part of the design, not just a debugging convenience. Image generation is
cheap compared with a long rendering pipeline, but it is not free, and a user
should be able to reject a bad interpretation before paying for it.

## The AWS boundary is intentionally boring

The image adapter uses the native request format for [Stable Image Ultra](https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters-diffusion-stable-ultra-text-image-request-response.html):

```python
body = {
    "prompt": prompt,
    "mode": "text-to-image",
    "aspect_ratio": aspect_ratio,
    "output_format": output_format,
}

if negative_prompt:
    body["negative_prompt"] = negative_prompt

response = runtime.invoke_model(
    modelId=settings.bedrock_image_model_id,
    body=json.dumps(body).encode("utf-8"),
    contentType="application/json",
    accept="application/json",
)
```

The response contains base64 image data. Python decodes it and writes the
artifact locally. There is no image abstraction trying to hide the provider,
and no database pretending that a single generated file is a media platform.
This is a small adapter around a small API.

There is one detail worth keeping visible. Stability can return a response
without `images` when generation is filtered or fails. The response includes a
`finish_reasons` field in that case. The application reports that reason rather
than producing an empty file or a traceback that says only “no image”. A
filtered prompt and an inference failure are different problems and should be
diagnosed differently.

## A project where the command is easy to find

The source follows the same command-oriented structure I use in my other CLI
experiments:

```text
src/
├── cli.py
├── settings.py
├── commands/
│   ├── common.py
│   └── generate.py
├── ai/
│   ├── bedrock_client.py
│   ├── json_response.py
│   └── prompts.py
├── application/
│   └── generate_image.py
├── domain/
│   └── prompt.py
└── ui/
    └── terminal.py
```

`cli.py` only registers commands. `commands/generate.py` owns the user-facing
workflow and its options. Shared command concerns such as settings overrides
and Bedrock error messages live in `commands/common.py`. The Bedrock adapter,
prompt text, typed contracts and terminal presentation remain separate from
that workflow.

This boundary matters when the experiment grows. Adding an `inspect` command
or a `history` command should not turn the entry point into a second application
service.

## Testing the part that should be deterministic

The image itself cannot be asserted in a unit test. The orchestration can.

The tests replace the Bedrock runtime with a small fake and verify that:

- Markdown-wrapped JSON from a text model can be recovered safely.
- The answers and aspect ratio reach the optimization request.
- The image payload is sent as JSON bytes.
- A base64 response becomes a local image artifact.
- A Stability `finish_reasons` response becomes an actionable error.

That division is useful. The model remains probabilistic where creativity is
the point. The Python code remains deterministic where correctness is the
point. A generated image may still be ugly, but a provider rejection should
not be mysterious and a successful response should not disappear silently.

## Running the experiment

With the standard AWS environment variables configured, the command I wanted
was this:

```bash
export AWS_PROFILE=sandbox
export AWS_DEFAULT_REGION=us-west-2
```

```bash
poetry run prompt-image generate \
  "Create a high-fidelity desktop web application mockup for an industrial AI assistant" \
  --output output/ris-ai-mockup.jpeg
```

For a prompt-only run, `--dry-run` stops after displaying the optimized brief.
For a direct image request, `--skip-grilling` keeps the original prompt and
avoids the creative review.

The default text model is the US cross-Region [Claude Sonnet 4.6](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-4-6.html)
inference profile. The image model is `stability.stable-image-ultra-v1:1`.
Both are configuration values rather than assumptions embedded in the
adapter, because Bedrock model lifecycles change faster than a small README
should pretend.

## What this does not solve

One round of questions is not a complete art-direction session. The model can
still choose a visual detail I would have chosen differently, and a good
English prompt does not guarantee a good image. The tool does not keep a prompt
history, compare several generations or edit an existing image.

It also does not try to make every image photorealistic. The goal is narrower:
make the important creative decisions explicit before the renderer receives
them, and keep enough of the path visible to understand what happened.

That is the experiment. The model still creates the image. The useful change
is that it has to listen for a moment before it starts drawing.
