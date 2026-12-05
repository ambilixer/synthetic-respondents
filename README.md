# Exploring synthetic research respondents

An interactive data story about AI "synthetic respondents" in market research. I ran a simple concept test: 100 AI personas, answered by three different language models, were shown a hypothetical bag of kettle chips and asked how likely they'd be to buy it. The answers looked realistic and consistent in a topline analysis, but small changes (which model answered, a sentence or two of the prompt) moved the results a lot.

**Read the interactive:** https://ambilixer.github.io/synthetic-respondents/ (or open `index.html` locally).

Experiments, code and visuals built with AI assistance (Claude, made by Anthropic), which is also one of the models tested. Design, analysis and opinions are mine.

## What was tested

- **Personas:** 100, drawn to roughly match US adult proportions on age, gender, region, area (urban/suburban/rural), household income and household type (`data/personas.csv`). The same 100 personas were used for every model. No human panel was used to build "twin" personas or to validate the results.
- **Question:** "How likely would you be to buy this product?" on a five-point scale (1 = Definitely would buy ... 5 = Definitely would not buy), plus a one-sentence reason.
- **Models:**
  - Claude Sonnet (`claude-sonnet-5-5`), via Claude Code's non-interactive mode, with its built-in instructions replaced by one neutral line and all tools off. No seed or temperature control.
  - Gemma 4 E4B (`gemma4:e4b`) and qwen3.5:9b, run locally with Ollama: temperature 1.0, fixed seeds, every prompt variant reusing each response's original seed.
- **Each response is independent:** one separate request per persona and concept, with no memory of other respondents.

## Concepts (`data/concepts.json`)

| Code | Concept |
|---|---|
| `A` | Regular chips: 5 flavors, $2.49 per 2 oz bag, sold at most grocery and convenience stores and Target |
| `A099`, `A149`, `A2X` | The regular chips at $0.99, $1.49 and $4.99 |
| `C` | Built-to-fail concept: 1 flavor, $7.99 per 2 oz bag, online only, 12-bag minimum, ships in 2 to 3 weeks |
| `B`, `A_SS` | Tested on qwen only and not used in the story: a limited-distribution version, and the regular chips described as "single-serve" |

## Prompts

| File | Prompt |
|---|---|
| `data/prompts.json` | Original prompt |
| `data/prompts_V1_careful.json` | Original + "Read the product description carefully and make sure you fully understand what is being offered." |
| `data/prompts_V2_full.json` | V1 + "When evaluating price and quantity, double-check any calculations you make to ensure accuracy. If you are unsure, it is okay for that to be reflected in your response." |

## Results files (`data/`)

| File | Model | Prompt | Concepts | Rows |
|---|---|---|---|---|
| `results_sonnet_cli.csv` | Claude Sonnet | Original | A099, A149, A, A2X, C | 500 |
| `results_sonnet_cli_V1.csv` | Claude Sonnet | + read carefully | A, C | 200 |
| `results_sonnet_cli_V2.csv` | Claude Sonnet | + double-check | A, C | 200 |
| `results_gemma4.csv` | Gemma 4 E4B | Original | A099, A149, A, A2X, C | 500 |
| `results_gemma4_V1.csv` | Gemma 4 E4B | + read carefully | A, C | 200 |
| `results_gemma4_V2.csv` | Gemma 4 E4B | + double-check | A, C | 200 |
| `results_local.csv` | qwen3.5:9b | Original | all 7 | 700 |
| `results_V1_careful.csv` | qwen3.5:9b | + read carefully | all 7 | 700 |
| `results_V2_full.csv` | qwen3.5:9b | + double-check | all 7 | 700 |

Key columns: `persona_id`, `concept`, `answer` (1 to 5, 1 = definitely would buy), `reason`, `raw_reply` (the model's full reply). Local-model files also record `seed`, `model_digest` and `temperature`; Sonnet files record the model version used and token counts. "Would buy" in the story means an answer of 1 or 2.

## Code (`code/`)

- `make_personas.py`, `make_prompts.py`, `make_prompt_variants.py`: build the personas and prompt files.
- `run_local.py`: runs a prompt file through a local Ollama model (fixed seeds, resumable).
- `run_sonnet_cli.py`: runs a prompt file through Claude Sonnet via Claude Code's non-interactive mode (resumable).

The scripts expect the prompt files in the folder they're run from; run them from `data/` or pass `--prompts` with a path.

## Limits

These results describe the method, not any vendor's product, and there is no human benchmark: they show how much synthetic answers move with the setup, not which answers are right.

## License

- **Code** (`code/` and the scripts in `index.html`): [MIT](LICENSE).
- **Content and data** (the page's text, charts and images, and everything in `data/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Reuse is fine with credit and a link back to this repository.

See `LICENSE` for details.
