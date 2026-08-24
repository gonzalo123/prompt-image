# What if you could turn an idea into an image? Building an image generator with AWS Bedrock

When we play with image generation, the API call is usually
the easy part. You send a prompt, wait a few seconds and get an image back.

![logo](img/logo.png)

The difficult part comes earlier. What exactly should the image show? Is it a
product screenshot, a technical illustration or something more abstract? What
should be visible? What should be left out? Where will the image be used?

Most of the time I start with something like this:

```text
Create a desktop mockup for an industrial AI assistant.
```

It is a valid prompt, but it leaves too many decisions to the model. Sometimes
the result is good. Sometimes it is a generic science-fiction dashboard with
neon colours and unreadable text.

So I built Prompt Image, a small command-line experiment that turns a rough
idea into an image with AWS Bedrock. Before generating anything, it asks a few
questions, builds a more complete image brief and shows me the result. Only
then does it call the image model.

That is the idea.

## Asking questions before generating the image

The first version sent my initial sentence directly to Stable Image Ultra. It
worked, but it also meant that the model had to make every creative decision on
its own.

The current version uses Claude on Bedrock as a small design review. It looks
at the rough idea and asks three to five questions about the decisions that
could materially change the image.

For example:

```json
{
  "questions": [
    {
      "id": "audience",
      "question": "Who will see this image and where will it be published?",
      "reason": "This changes the level of detail and the composition."
    }
  ]
}
```

The questions are generated for the idea. They are not a fixed form displayed
for every request. If the visual style is already clear, the model does not
need to ask about it. If the destination matters, it should ask about that
instead.

```mermaid
flowchart LR
    A[Rough idea] --> B[Creative review with Claude]
    B --> C[3–5 questions]
    C --> D[Answers in the terminal]
    D --> E[Image brief in English]
    E --> F[Stable Image Ultra]
    F --> G[Local image file]
```

There are two text-model calls and one image-model call. The first text call
finds the missing decisions. The second turns the answers into a complete
image prompt. Stable Image Ultra renders the final result.

Each step has a different responsibility. This is more interesting to me than
asking one large prompt to do everything, because I can inspect what happened
when the image is not what I expected.

## The prompt is a small data structure

After I answer the questions, Claude creates one self-contained image brief in
English. It includes the subject, environment, composition, viewpoint,
lighting, palette, materials and mood. It also describes whether text is
actually required in the image.

The response is not passed directly to the image model. It is validated with
Pydantic first:

```python
class OptimizedPrompt(BaseModel):
    prompt: str = Field(min_length=1)
    negative_prompt: str = ""
    summary: str = Field(min_length=1, max_length=500)
```

The `summary` is only for me. It explains how the application interpreted the
original idea. The positive and negative prompts are the fields sent to
Stability.

The terminal displays the result and asks for confirmation before generating
the image. This is useful for two reasons. I can reject an interpretation that
is clearly wrong, and I do not spend an image-generation request on something
I already know I will not use.

There is also a default rule about text. Unless the original idea explicitly
asks for a title, label, sign or logo, the generated prompt asks for no visible
text. A project name found in a README may help explain the concept, but it is
not a reason to render that name inside the image. Image models are still very
good at producing text that looks almost right and is completely wrong.

## Turning a project into an image

The other command starts with a repository instead of a sentence:

```bash
prompt-image project-to-image .
```

A software project already contains a story. It has a domain, an architecture,
interfaces, dependencies and a problem it is trying to solve. I wanted to see
if that story could become a useful technical image.

The command creates a bounded snapshot of the project. It includes the file
tree, the README, manifests such as `pyproject.toml` or `package.json`, and a
small selection of source files from conventional application directories. It
skips `.git`, virtual environments, generated output, lock files, binary
assets and secret-shaped files such as `.env`.

This is intentionally not a complete repository index. Sending everything to
the model would add noise, increase the cost and make accidental credential
forwarding easier. Python decides which parts of the project are useful;
Bedrock decides how to represent them visually.

The selected project context is sent to AWS Bedrock. Do not run this command on
a private repository unless sending bounded source excerpts and documentation
to your configured Bedrock account is acceptable. The scanner excludes common
secret filenames and high-confidence credential patterns, but it is not a
replacement for reviewing the project before sending it.

The optional `--focus` argument is useful when a project has more than one
possible story:

```bash
prompt-image project-to-image . \
  --focus "the boundary between deterministic audio analysis and Bedrock suggestions" \
  --output output/project-hero.png
```

The prompt can use a visual metaphor, but it should be connected to the actual
project. A CLI should not automatically become a fake SaaS dashboard. A music
analysis tool should not become a generic laptop surrounded by neon code.

## The Bedrock adapter

The image part is deliberately small. Prompt Image uses the native request
format for [Stable Image Ultra](https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters-diffusion-stable-ultra-text-image-request-response.html):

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
result to a local file. There is no media database or image abstraction here.
This is just a small adapter around a small API.

One detail is worth mentioning. Stability can return a response without an
`images` field when the request is filtered or generation fails. In that case,
the response contains `finish_reasons`. The application reports that reason
instead of writing an empty file or showing a traceback that only says that no
image was returned.

A filtered prompt and an inference failure are different problems. The error
message should make that distinction visible.

## The command-line application

The source follows the same command-oriented structure I use in my other small
CLI experiments:

```text
src/
├── cli.py
├── settings.py
├── commands/
│   ├── common.py
│   ├── generate.py
│   └── project_to_image.py
├── ai/
│   ├── bedrock_client.py
│   ├── json_response.py
│   └── prompts.py
├── application/
│   └── generate_image.py
├── domain/
│   ├── project.py
│   └── prompt.py
├── project/
│   └── scanner.py
└── ui/
    └── terminal.py
```

`cli.py` only registers the commands. The command modules own the user-facing
workflow and options. The Bedrock adapter, prompt text, typed contracts,
project scanner and terminal presentation live in separate modules.

This is probably more structure than this experiment strictly needs. I still
prefer it because the boundaries are easy to find. Adding an `inspect` or
`history` command should not turn the entry point into a second application
service.

![logo](img/logo3.jpeg)

## Testing the deterministic parts

I cannot assert that a generated image is beautiful in a unit test. I can
assert that the orchestration does what it should.

The tests replace the Bedrock runtime with a small fake and verify that:

- Markdown-wrapped JSON from the text model can be recovered safely.
- The answers and aspect ratio reach the optimization request.
- The image payload is sent as JSON bytes.
- A base64 response becomes a local image artifact.
- A Stability `finish_reasons` response becomes an actionable error.
- Project scanning excludes secrets and generated directories.
- A project snapshot contains a bounded tree and selected source files.

The model remains probabilistic where creativity is the point. Python remains
deterministic where correctness is the point. The image may still be ugly, but
a provider rejection should not be mysterious and a successful response
should not disappear silently.

## Running the experiment

With an AWS profile configured, the command I wanted to run was this:

```bash
export AWS_PROFILE=sandbox
export AWS_DEFAULT_REGION=us-west-2
```

```bash
poetry run prompt-image generate \
  "Create a high-fidelity desktop web application mockup for an industrial AI assistant" \
  --output output/ris-ai-mockup.jpeg
```

`--dry-run` stops after displaying the optimized brief. `--skip-grilling`
keeps the original prompt and skips the creative review.

`project-to-image` uses the same image-generation stage, but replaces the rough
prompt and grilling answers with the scanned project snapshot.

The default text model is the US Cross-Region [Claude Sonnet 4.6](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-4-6.html)
inference profile. The image model is `stability.stable-image-ultra-v1:1`.
Both are configuration values instead of assumptions hidden in the adapter.

![logo](img/logo2.jpeg)

## Things that still feel awkward

One round of questions is not a complete art-direction session. LLMs can ask
the wrong question, and I can give an answer that is too vague. A good English
prompt does not guarantee a good image either.

Prompt Image does not keep a prompt history, compare several generations or
edit an existing image. It is also not trying to replace a designer or become
a general-purpose image platform.

It is a small experiment around one observation: when an image is wrong, the
problem is not always the choice of adjective. Sometimes an important decision
was never made.

The model still creates the image. The useful change is that it has to listen
for a moment before it starts drawing.

All the images of this post are images generated with script from different projects.
