# Two Flask builds through BlackKnight Relay

[Back to the Relay README](../README.md#flask-examples)

In the December 16, 2026 lab session, VS Code with Cline and a Python task
runner both sent requests through Relay to a Qwen4-35B-A3B model served by
llama.cpp on an R730. Relay provided the model connection. The task runner
supplied the briefs, ran the project checks, and recorded the results.

## Microblog

The first experiment gave the model a broad request for a Flask microblog.
The team then split the job into smaller tasks and gave each task a brief,
the relevant files, and a check. The resulting app served seeded review posts
and an admin view. The team carried that harness and its checks into the
rental project.

![Microblog homepage](images/flask-examples/microblog-index.jpg)

## Rental booking

The rental experiment added listings, date and guest validation, price
calculation, booking requests, and an admin view. Cline wrote the booking
module interactively. The scripted runner generated the database and routes
and handled the template work. Each new check was exercised against a working
reference and a deliberately broken version.

The first themed version passed the functional checks while still showing
placeholder copy and images. The next brief supplied the finished tagline
and credited Wikimedia Commons photos. Qwen4 adapted the Forty template
from HTML5 UP in one call with 1,625 output tokens. After a human approved
the upgrade, the lab verified that a booking from the earlier version
was still present.

| Plain Flask page | Forty redesign at phone width |
| --- | --- |
| ![Original rental index](images/flask-examples/rental-v1-index.jpg) | ![Redesigned rental index on mobile](images/flask-examples/rental-mobile-index.jpg) |

## VS Code and Cline settings

The lab used Cline's OpenAI Compatible provider with a dedicated Relay listener
whose default backend was Qwen4. Pinning the listener kept follow-up requests
on the same backend. A Relay routing directive applies to the request that
carries it.

| Setting | Lab value |
| --- | --- |
| Base URL | `http://127.0.0.1:18180/v1` |
| Model ID | The ID advertised by the listener at `/v1/models` |
| API key | Nonempty placeholder for the local Relay listener |
| Context window | 32,768 tokens for the tested backend |
| Images | Off |
| Reasoning Effort | None |

The tested Relay build added `enable_thinking: false`. Cline's
`reasoning_effort` setting conflicted with it in the Qwen chat template.
Setting Reasoning Effort to None let the request through. In the Flatpak
VS Code session, Cline's shell integration did not surface command output.
The model recovered the output from Cline's logs under `/tmp/cline/`.

## What the receipts measured

Cline's interactive booking task accumulated 56,971 prompt tokens over 11
turns. A scripted call for the database module used 738 prompt tokens. The
scripted rental work recorded 19,797 tokens in total, including both theme
attempts. The tasks and context differed, so those figures describe the work
in this session.

The admin views in both lab apps still needed authentication. The rental
redesign also left two visual issues for follow-up. The overlay muted the
property photos, and the booking error appeared above the photo instead of
beside the form.
