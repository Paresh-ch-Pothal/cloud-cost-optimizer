# Cloud Cost Optimizer (LLM-Driven)

A menu-driven command-line tool that acts like a small "cloud cost consultant".
You describe a project in plain English, and the tool works out a profile,
creates a realistic synthetic cloud bill, checks the bill against your budget,
and suggests ways to save money across AWS, Azure, GCP and open-source options.

---

## Table of Contents

1. [What this project does](#1-what-this-project-does)
2. [Features](#2-features)
3. [How it works](#3-how-it-works)
4. [Project structure](#4-project-structure)
5. [Setup](#5-setup)
6. [How to use it](#6-how-to-use-it)
7. [Example run](#7-example-run)
8. [Output file formats](#8-output-file-formats)
9. [Design decisions](#9-design-decisions)
10. [Error handling](#10-error-handling)
11. [Testing](#11-testing)
12. [Troubleshooting](#12-troubleshooting)
13. [Limitations](#13-limitations)
14. [Tools Used](#14-tools-used)
15. [Assignment checklist](#15-assignment-checklist)

---

## 1. What this project does

In simple words: **you type what you are building and your monthly budget, and
the tool tells you how to spend less on the cloud.**

For example, you type:

> _"I want to build a market analysis tool for e-commerce. React frontend,
> Node.js backend, MongoDB, Nginx proxy, hosted on AWS. My monthly budget is
> 3000."_

The tool then runs four steps:

| Step             | What happens                                                                     | Who does the work      |
| ---------------- | -------------------------------------------------------------------------------- | ---------------------- |
| 1. Understand    | Turns your text into a structured project profile                                | LLM                    |
| 2. Create a bill | Invents 12 to 20 realistic cloud billing records that fit the project and budget | LLM                    |
| 3. Analyze       | Adds up the costs, compares them with the budget, finds the expensive services   | Python                 |
| 4. Advise        | Suggests 6 to 10 ways to save money, with savings, risk and effort               | LLM, checked by Python |

Everything is controlled from a simple menu in the terminal.

> The billing data is **synthetic** (made up by the LLM), so the goal is not
> "correct" prices. The goal is a reliable pipeline: LLM output that is always
> valid JSON, checked against strict rules, with all arithmetic done in code.

---

## 2. Features

### Mandatory features (from the assignment)

| Feature                                                                                               | Status | Where                         |
| ----------------------------------------------------------------------------------------------------- | ------ | ----------------------------- |
| Project profile extraction, LLM only, saved as `project_profile.json`                                 | Done   | `src/extract_profile.py`      |
| Synthetic billing, 12 to 20 records, spread across compute, database, storage, networking, monitoring | Done   | `src/billing_record.py`       |
| Cost analysis: total, cost per service, budget variance                                               | Done   | `src/recommend_analyzer.py`   |
| 6 to 10 multi-cloud recommendations, including open-source and free-tier options                      | Done   | `src/recommend_analyzer.py`   |
| Menu-driven CLI                                                                                       | Done   | `cost_optimizer_main.py`      |
| Strict JSON-only LLM output, clear failure when invalid                                               | Done   | `src/llm.py`, `src/models.py` |
| API keys in `.env`                                                                                    | Done   | `src/config.py`               |

### Optional (bonus) features

| Feature                                            | Status | How                                                                                                  |
| -------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------- |
| Prompt retry with stricter instructions on failure | Done   | On a bad answer, the exact problem is sent back to the LLM, up to 3 attempts in total (`src/llm.py`) |
| JSON Schema validation                             | Done   | Pydantic models check every field, range and allowed value (`src/models.py`)                         |
| Azure / GCP specific billing                       | Done   | Choose AWS, Azure or GCP (or auto-detect) before the run                                             |
| Export HTML report                                 | Done   | Styled, self-contained HTML page (`src/result_html_report.py`)                                       |

---

## 3. How it works

### The big picture

```mermaid
flowchart LR
    U(["User"]) --> M["CLI menu"]

    M -->|"1. Enter description"| D[("project_description.txt")]
    M -->|"2. Run full analysis"| P1

    D --> P1["Extract profile<br/>LLM"]
    P1 --> PF[("project_profile.json")]
    PF --> P2["Generate billing<br/>LLM, 12 to 20 records"]
    P2 --> BF[("mock_billing.json")]
    BF --> P3["Analyze costs<br/>Python math"]
    PF --> P3
    P3 --> P4["Write recommendations<br/>LLM, 6 to 10 items"]
    P4 --> P5["Check savings and build report<br/>Python"]
    P5 --> RF[("cost_optimization_report.json")]

    M -->|"3. View recommendations"| RF
    M -->|"4. Export report"| EX["JSON and HTML export"]
    RF --> EX
```

How to read it:

- **Rounded boxes** are steps, **cylinders** are files saved in the `output/`
  folder.
- Steps marked **LLM** call the AI. Steps marked **Python** are ordinary code,
  so the numbers are always exact.
- Menu option 2 runs the whole chain. Options 3 and 4 only read the finished
  report.

### Splitting the work: LLM thinks, Python calculates

| The LLM is used for                                | Python is used for                                                |
| -------------------------------------------------- | ----------------------------------------------------------------- |
| Reading the description and filling in the profile | Totals, cost per service, budget variance                         |
| Inventing realistic billing records                | Setting the correct month and cloud provider on every record      |
| Writing recommendation text and savings ideas      | Keeping the bill near the budget (rescaling costs)                |
|                                                    | Replacing the LLM's cost figures with the real ones from the bill |
|                                                    | Savings summary (without counting the same money twice)           |

LLMs are unreliable at arithmetic, so no number in the final report depends on
LLM maths.

### What happens when an LLM answer is wrong

Every LLM call goes through one helper, `ask_for_json_llm` in `src/llm.py`:

```mermaid
flowchart TD
    A(["A task needs JSON<br/>prompt + data model"]) --> B["Call the LLM"]
    B -->|"API error: no key, quota, network"| X["Stop immediately<br/>and show a clear error"]
    B -->|"Got a reply"| C["Extract the JSON<br/>remove code fences and extra text"]
    C --> D{"Valid JSON and<br/>passes the rules in models.py?"}
    D -->|"Yes"| OK(["Return the checked object"])
    D -->|"No"| E{"Attempts left?<br/>3 in total"}
    E -->|"Yes"| F["Add the exact error to the prompt"]
    F --> B
    E -->|"No"| X
```

Key points:

- Replies wrapped in markdown fences or extra chatter are cleaned up and not
  treated as failures.
- On a bad reply, the **exact problem** (for example "billing must include the
  monitoring category") is sent back, so the LLM knows what to fix. This is the
  "retry with stricter instructions" bonus feature.
- **API errors are not retried**, so a rate limit does not waste your free-tier
  quota.

### The workflow (LangGraph)

The three main steps are connected with **LangGraph**. Each step is a node, and
a shared "state" carries the results from one node to the next. If a step fails,
the graph stops right there and reports the error, so later steps never run on
bad data.

```
START -> extract profile -> generate billing -> analyze + recommend -> END
              |                   |                    |
              +--- on error ------+------ on error ----+--> stop, show the error
```

---

## 4. Project structure

```
cloud-cost-optimizer/
|-- cost_optimizer_main.py      # Entry point: the menu
|-- create_samples.py           # Runs the pipeline once and fills the samples/ folder
|-- requirements.txt            # Python packages
|-- .env.example                # Template for your API keys (copy to .env)
|-- .gitignore
|
|-- src/
|   |-- __init__.py
|   |-- config.py               # Reads .env, defines file paths
|   |-- llm.py                  # Calls the LLM, extracts JSON, validates, retries, provider fallback
|   |-- models.py               # Pydantic models: the exact shape of every JSON file
|   |-- prompts.py              # All prompt templates in one place
|   |-- extract_profile.py      # Step 1: description -> project_profile.json
|   |-- billing_record.py       # Step 2: profile -> mock_billing.json
|   |-- recommend_analyzer.py   # Step 3: cost analysis + recommendations -> report
|   |-- workflow.py             # LangGraph workflow joining the three steps
|   |-- result_html_report.py   # Terminal output, JSON and HTML export
|
|-- tests/                      # Scripts used to check each module while building
|-- samples/                    # Example input and output files
|-- output/                     # Files from your latest run (created automatically)
|-- exports/                    # Reports exported from menu option 4 (created automatically)
```

### What each file does

| File                     | Job                                                                                                                             |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------- |
| `config.py`              | Loads settings from `.env` and defines where every file is saved                                                                |
| `llm.py`                 | The only file that talks to the AI. Tries each provider in order, cleans the reply, validates it, retries on bad output         |
| `models.py`              | Describes what valid data looks like (types, ranges, allowed values, 12 to 20 records, all five categories)                     |
| `prompts.py`             | The instructions sent to the LLM, kept separate so the wording is easy to tune                                                  |
| `extract_profile.py`     | Saves your description, asks the LLM for the profile, saves `project_profile.json`                                              |
| `billing_record.py`      | Detects or accepts the cloud provider, asks the LLM for billing, fixes the month, provider and total, saves `mock_billing.json` |
| `recommend_analyzer.py`  | Does the cost maths, asks the LLM for recommendations, corrects their numbers, builds the final report                          |
| `workflow.py`            | Connects the three steps as a LangGraph workflow with stop-on-error routing                                                     |
| `result_html_report.py`  | Prints the summary and recommendations, exports JSON and HTML                                                                   |
| `cost_optimizer_main.py` | The menu that ties everything together                                                                                          |

---

## 5. Setup

**Requirements:** Python 3.10 or newer, and an API key for at least one LLM
provider. Tested on Windows.

### Step 1: Get the code

```
git clone https://github.com/<your-username>/cloud-cost-optimizer.git
cd cloud-cost-optimizer
```

### Step 2: Create a virtual environment and install packages

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

On macOS or Linux, activate with `source venv/bin/activate`.

### Step 3: Add your API key

Copy the template and edit it:

```
copy .env.example .env
```

Open `.env` and fill in the key for the provider you want:

```
# Providers are tried in this order; later ones are fallbacks
LLM_PROVIDERS=gemini,huggingface

GOOGLE_API_KEY=your_gemini_key_here
GEMINI_MODEL=gemini-2.5-flash

HF_TOKEN=your_huggingface_token_here
HF_MODEL=meta-llama/Llama-3.1-8B-Instruct
```

| Setting                    | Meaning                                                               |
| -------------------------- | --------------------------------------------------------------------- |
| `LLM_PROVIDERS`            | Providers to try, in order. If the first fails, the next one is used  |
| `GOOGLE_API_KEY`           | Free key from [Google AI Studio](https://aistudio.google.com/apikey)  |
| `HF_TOKEN`                 | Hugging Face access token with permission to call Inference Providers |
| `GEMINI_MODEL`, `HF_MODEL` | Model names. Change them without touching any code                    |

You only need **one** key. A provider with no key is skipped automatically. The
`.env` file is listed in `.gitignore`, so your keys are never uploaded to
GitHub.

### Which LLM does it use?

The assignment suggests the Hugging Face Inference API with a JSON-friendly
model such as `meta-llama/Meta-Llama-3-8B-Instruct`, or an equivalent. This
project supports **both Hugging Face and Google Gemini**. During development the
free Hugging Face credits ran out (HTTP 402 errors), so Gemini
(`gemini-2.5-flash`) was used for the sample runs. Switching providers only
needs a change in `.env`.

---

## 6. How to use it

From the project folder, with the virtual environment active:

```
python cost_optimizer_main.py
```

You will see this menu:

```
==============================================================
  CLOUD COST OPTIMIZER
==============================================================
  1. Enter a new project description
  2. Run Complete Cost Analysis
  3. View Recommendations
  4. Export Report
  5. Exit
```

### Typical session

| Order | Option                                 | What to do                                                              | Result                                                                   |
| ----- | -------------------------------------- | ----------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| 1     | **1. Enter a new project description** | Type your project and monthly budget, then press Enter on an empty line | Saved to `output/project_description.txt`                                |
| 2     | **2. Run Complete Cost Analysis**      | Choose AWS, Azure, GCP or auto-detect, then wait for the three steps    | Profile, billing and report files in `output/`, plus a summary on screen |
| 3     | **3. View Recommendations**            | Nothing to enter                                                        | All recommendations, biggest saving first                                |
| 4     | **4. Export Report**                   | Choose JSON, HTML or both                                               | Files in `exports/`                                                      |
| 5     | **5. Exit**                            |                                                                         |                                                                          |

Tips:

- Always state a **monthly budget** in your description. Without one, the tool
  stops with a clear error instead of guessing.
- Option 2 deletes the previous report before running, so a failed run never
  leaves an old report to be shown by mistake.
- Open the exported `.html` file in any browser to see the formatted report.

---

## 7. Example run

**Input** (menu option 1), taken from the assignment:

```
Hi, I want to build a market analysis tool for e-commerce. The tool should track
the highest-selling products each month. For the front end, I am using React, for
the backend Node.js, and MongoDB for storing the data. I'll use Nginx as a proxy
server and AWS for hosting. My monthly budget is 3000.
```

**Step 1 result**, `project_profile.json`:

```json
{
  "name": "E-commerce Market Analysis Tool",
  "budget_inr_per_month": 3000.0,
  "description": "A market analysis tool for e-commerce that tracks the highest-selling products each month.",
  "tech_stack": {
    "frontend": "React",
    "backend": "Node.js",
    "database": "MongoDB",
    "proxy": "Nginx",
    "hosting": "AWS"
  },
  "non_functional_requirements": []
}
```

**Steps 2 and 3:** `mock_billing.json` and `cost_optimization_report.json` are
created. See the complete, real examples in the [`samples/`](samples/) folder:

| File                                                                             | What it shows                           |
| -------------------------------------------------------------------------------- | --------------------------------------- |
| [`samples/project_description.txt`](samples/project_description.txt)             | The input text                          |
| [`samples/project_profile.json`](samples/project_profile.json)                   | The extracted profile                   |
| [`samples/mock_billing.json`](samples/mock_billing.json)                         | The synthetic bill                      |
| [`samples/cost_optimization_report.json`](samples/cost_optimization_report.json) | The final report                        |
| `samples/*.html`                                                                 | The same report as a formatted web page |

To regenerate the samples (this makes real LLM calls):

```
python create_samples.py
```

---

## 8. Output file formats

### `project_profile.json`

| Field                         | Type                  | Rule              |
| ----------------------------- | --------------------- | ----------------- |
| `name`                        | text                  | not empty         |
| `budget_inr_per_month`        | number                | greater than 0    |
| `description`                 | text                  | not empty         |
| `tech_stack`                  | object of text values | at least one item |
| `non_functional_requirements` | list of text          | can be empty      |

### `mock_billing.json`: a list of 12 to 20 records

```json
{
  "month": "2026-11",
  "service": "EC2",
  "category": "compute",
  "cloud_provider": "aws",
  "resource_id": "i-ecommerce-web-01",
  "region": "ap-south-1",
  "usage_type": "Linux/UNIX (on-demand)",
  "usage_quantity": 720,
  "unit": "hours",
  "cost_inr": 900,
  "desc": "Ecommerce web server"
}
```

- `month` is `YYYY-MM` and is always last month, set by Python.
- `category` is one of `compute`, `database`, `storage`, `networking`,
  `monitoring`, `other`. All of the first five must appear.
- `cloud_provider` is `aws`, `azure` or `gcp`.

### `cost_optimization_report.json`

| Section           | Contents                                                                                                   |
| ----------------- | ---------------------------------------------------------------------------------------------------------- |
| `project_name`    | Name from the profile                                                                                      |
| `analysis`        | `total_monthly_cost`, `budget`, `budget_variance`, `service_costs`, `high_cost_services`, `is_over_budget` |
| `recommendations` | 6 to 10 items (see below)                                                                                  |
| `summary`         | `total_potential_savings`, `savings_percentage`, `recommendations_count`, `high_impact_recommendations`    |

Each recommendation has: `title`, `service`, `current_cost`,
`potential_savings`, `recommendation_type`, `description`,
`implementation_effort` (low, medium, high), `risk_level` (low, medium, high),
`steps` and `cloud_providers`.

Recommendation types: `right_sizing`, `reserved_pricing`, `free_tier`,
`open_source`, `alternative_provider`, `storage_tiering`, `architecture`,
`optimization`, `other`.

**How the numbers are defined:**

- `budget_variance = total cost - budget`. A **positive** number means over
  budget.
- A service is **high cost** if it is 20% or more of the total bill.
- A recommendation is **high impact** if it saves 10% or more of the total bill.

---

## 9. Design decisions

| Decision                                             | Why                                                                                                                                                                                                                     |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Python does all the maths**                        | LLMs make arithmetic mistakes. Totals, variance and savings are calculated in code, so the report is trustworthy                                                                                                        |
| **One LLM helper for every call**                    | `ask_for_json_llm` is written once and used by all three steps, so cleaning, validation and retries are never duplicated                                                                                                |
| **Pydantic models for validation**                   | Wrong types, out-of-range values and missing categories are rejected with clear messages, and those messages guide the retry                                                                                            |
| **Retry sends back the exact error**                 | More effective than a plain "try again". The retry prompt also forbids inventing missing values, because otherwise the LLM may make up a budget just to pass validation                                                 |
| **Missing budget gives an error, not a guess**       | The profile prompt tells the LLM to answer `0` when no budget is stated, which the model rejects, so the user sees a clear message                                                                                      |
| **Python stamps month and provider on billing**      | The LLM can get these wrong, and Python cannot                                                                                                                                                                          |
| **Costs are rescaled to the budget**                 | If the LLM's total is far from the budget, every cost is multiplied by one factor, so the bill stays realistic for the project                                                                                          |
| **Savings are not double counted**                   | Several ideas can target the same service (right-size EC2, buy reserved EC2, move EC2). You can only save that money once, so only the largest saving per service is counted, and the total is capped at the whole bill |
| **LLM cost figures are overwritten**                 | Each recommendation's `current_cost` is replaced by the real cost from the bill, and its saving is capped at that cost                                                                                                  |
| **Recommendations for unknown services are dropped** | Advice about a service that is not on the bill would be meaningless                                                                                                                                                     |
| **Provider fallback**                                | If one LLM provider fails, the next one in `LLM_PROVIDERS` is tried automatically                                                                                                                                       |
| **LangGraph for the workflow**                       | The pipeline is naturally a graph of steps, and conditional edges give clean stop-on-error behaviour                                                                                                                    |
| **HTML output is escaped**                           | Text from the LLM is passed through `html.escape`, so a stray `<` cannot break the page                                                                                                                                 |
| **Terminal uses "INR", HTML uses the rupee sign**    | The Windows console can crash on the rupee character                                                                                                                                                                    |

---

## 10. Error handling

The tool is designed to **fail clearly** and never crash with a raw traceback in
the menu.

| Situation                                 | What the user sees                                                                                |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Menu option 2 or 3 chosen too early       | "No project description yet. Choose option 1 first." / "No report yet."                           |
| Empty description                         | "Project description is empty."                                                                   |
| No budget in the description              | Error after the retries, ending with the tip "make sure your description states a monthly budget" |
| LLM returns invalid JSON or breaks a rule | Retried up to 3 times with the exact problem, then a clear error that includes the last problem   |
| No API key, quota used up, network down   | Immediate error listing why each provider failed. No wasted retries                               |
| Invalid menu choice                       | "Please enter a number from 1 to 5."                                                              |
| A step fails inside the workflow          | The workflow stops, later steps are skipped, and the error is shown                               |

---

## 11. Testing

The `tests/` folder contains the scripts used to check each module while
building it, for example:

| Script                    | Checks                                                                             |
| ------------------------- | ---------------------------------------------------------------------------------- |
| `test_llm.py`             | The connection to the LLM and the fallback between providers                       |
| `test_models.py`          | Good data is accepted and bad data is rejected                                     |
| `test_llm_json.py`        | JSON extraction and the retry loop                                                 |
| `test_extract_profile.py` | Profile extraction, including the "no budget" failure case                         |
| `test_billing_record.py`  | Billing for AWS, Azure and GCP: record count, categories and total near the budget |
| `test_workflow.py`        | The full workflow, including stopping at the first failed step                     |

Run a script from the project folder as a module (no `.py` at the end):

```
python -m tests.test_models
```

Most of these scripts call the **live LLM**, so they need a valid key in `.env`
and use some of your free-tier quota. Wait a minute between runs if you hit a
rate limit.

**Manual checks performed:**

- Profile extraction on the assignment's e-commerce example.
- A description with no budget fails clearly and does not produce an invented
  budget.
- Billing generated for AWS, Azure and GCP, with 12 to 20 records, all five
  categories, and a total near the budget.
- Recommendations include open-source and multi-cloud options.
- Every menu option, including invalid input and options chosen in the wrong
  order.
- The exported HTML report opened in a browser.

---

## 12. Troubleshooting

| Problem                                                                     | Cause and fix                                                                                                   |
| --------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `ModuleNotFoundError: No module named 'src'`                                | Run commands from the project folder. For files inside `tests/`, use `python -m tests.<name>`                   |
| `Error while finding module specification ... tests.test_x.py`              | With `python -m`, leave out `.py`: `python -m tests.test_x`                                                     |
| Hugging Face `402 Payment Required`                                         | Free monthly credits are used up. Put `gemini` first in `LLM_PROVIDERS`                                         |
| Hugging Face `400 ... model not supported by any provider you have enabled` | Enable providers at huggingface.co/settings/inference-providers, or use another model                           |
| `429` or "resource exhausted"                                               | Free-tier rate limit. Wait a minute and run again                                                               |
| `UserWarning: ... temperature will be ignored`                              | Harmless. Gemini 2.5 models ignore the temperature setting                                                      |
| "All LLM providers failed"                                                  | Check that `.env` exists and holds a valid key. The message lists each provider's reason                        |
| Analysis fails after 3 attempts                                             | The free model returned bad output repeatedly. Run again, and make sure the description states a monthly budget |
| `Ran 0 tests ... NO TESTS RAN`                                              | Your editor started the Python test runner. Run scripts from the terminal instead                               |

---

## 13. Limitations

- All billing data is **synthetic**. Costs are plausible, not real prices.
- Savings figures are **estimates** from the LLM and are not checked against
  real cloud price lists.
- Costs are rescaled in Python to stay near the budget, so a record's cost may
  not follow exactly from its usage quantity.
- Free-tier LLM plans have rate limits. A full run uses at least three LLM
  calls, more if retries are needed.
- Very small budgets can produce unrealistic bills.
- Results can differ from run to run, because LLM output is not deterministic.

---

## 14. Tools Used

The assignment allows AI tools when they are cited, when the code is understood,
and when full solutions are not copy-pasted. These are the tools used:

| Tool                                       | Used for                                                                                                         |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| **Claude (Anthropic)**                     | Explaining concepts, helped to write or improve code, debugging errors, and reviewing the code and documentation |
| **Google Gemini API** (`gemini-2.5-flash`) | The LLM that runs inside the project                                                                             |
| **Hugging Face Inference Providers**       | Supported as an alternative LLM provider                                                                         |
| **Python libraries**                       | `langchain` (LLM calls), `langgraph` (workflow), `pydantic` (validation), `python-dotenv` (settings)             |

I worked through the project one module at a time, tested each part as I built
it, organised the final file structure, and can explain how every file and
function works.

---

## 15. Assignment checklist

| Requirement from the assignment                                                                 | Where it is met                                                                      |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| Python 3.10+ console tool, Windows-friendly                                                     | `cost_optimizer_main.py`, Windows commands in this README                            |
| Plain-English description saved to `project_description.txt`                                    | Menu option 1                                                                        |
| Profile generated only by an LLM, saved as `project_profile.json`                               | `src/extract_profile.py`                                                             |
| Fail clearly if the LLM response is invalid                                                     | `src/llm.py`, [error handling](#10-error-handling)                                   |
| `mock_billing.json` with 12 to 20 records across compute, DB, storage, networking, monitoring   | `src/billing_record.py`, `src/models.py`                                             |
| `cost_optimization_report.json` with total, costs by service, variance, 6 to 10 recommendations | `src/recommend_analyzer.py`                                                          |
| Multi-cloud recommendations plus open-source and free-tier options                              | Recommendation prompt and checks in `src/models.py`                                  |
| Menu: new description, run analysis, view recommendations, export report                        | `cost_optimizer_main.py`                                                             |
| Strict JSON-only output from the LLM                                                            | `src/llm.py`                                                                         |
| `.env` for API keys                                                                             | `src/config.py`, `.env.example`                                                      |
| Bonus: retry with stricter instructions                                                         | `src/llm.py`                                                                         |
| Bonus: JSON schema validation                                                                   | `src/models.py`                                                                      |
| Bonus: Azure and GCP billing                                                                    | Provider choice in menu option 2                                                     |
| Bonus: HTML report export                                                                       | `src/result_html_report.py`                                                          |
| Sample artifacts                                                                                | [`samples/`](samples/)                                                               |
| README with setup, examples, run steps, Tools Used                                              | This file                                                                            |
| GitHub repository                                                                               | `https://github.com/Paresh-ch-Pothal/cloud-cost-optimizer`                           |
| Demo video (optional, up to 5 minutes)                                                          | `https://drive.google.com/file/d/1g444uuuzv22f4ev4ceUk2D7KN2bYV7gk/view?usp=sharing` |

---
