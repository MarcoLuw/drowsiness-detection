# Prompts

> **The current texts are placeholders.** Replace them with the tested prompts before using a real model.

`model.prompt_method` in `settings.yaml` selects the folder: `zero_shot/` or `few_shot/`.

| File | Content |
|---|---|
| `system.md` | The role, the rules and the answer format |
| `user.md` | The question. It must contain `{{photo}}` once, and for few-shot also `{{examples}}` once |
| `few_shot/examples.json` | The solved examples, in the order they are shown |
| `few_shot/images/` | The example photos. Not in Git, because they show real people |

The answer format is fixed by `schema/model_answer.py`: `prediction`, `eyes`, `mouth`, `head`, `justification`, `uncertainty`. Keep `prediction` first.

One entry of `examples.json`:

```json
{
  "photo": "01.jpg",
  "answer": {
    "prediction": "drowsy",
    "eyes": "partly closed",
    "mouth": "closed",
    "head": "leaning forward",
    "justification": "Low eyelids and a lowered head favour drowsy.",
    "uncertainty": "none"
  }
}
```

The service checks these files when it starts, and stops with a clear message if one is missing or wrong.
