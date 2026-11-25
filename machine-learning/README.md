# Personalized Workout Recommendation Engine

**Status: Model training complete (team-reported). Ready for local inference and integration once the trained artifacts are available.**

This service converts a user's fitness onboarding profile into a personalized weekly workout plan. It combines a trained PyTorch recommendation model with a rule-based workout assembler and constraint validator. No external LLM calls or API keys are required to generate workouts at runtime.

## Quick start — run the existing model

If you are a frontend/backend developer or simply want to try the model, follow this section. **Do not regenerate the dataset, retrain the model, or delete `data/` or `model/`.**

### 1. Check your files

Open a terminal in the directory containing `serve.py`. Ensure these trained artifacts are present:

```text
project/
├── serve.py
├── predictor.py
├── train_nn.py
├── assembler.py
├── ... (remaining Python source files)
├── data/
│   └── meta.json
└── model/
    ├── model.pt
    ├── scaler.json
    └── metrics.json       # evaluation results; optional for inference
```

`model.pt`, `scaler.json`, and `data/meta.json` are required for inference. Obtain the matching versions from the ML team if they are missing. The complete training dataset is not required to serve predictions.

### 2. Install dependencies

Use Python 3.10+ and run the following from the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy scikit-learn torch fastapi 'pydantic>=2' uvicorn
```

On Windows PowerShell, use `py -m venv .venv` and `.venv\Scripts\Activate.ps1` instead of the first two commands.

### 3. Start the API

```bash
python -m uvicorn serve:app --host 127.0.0.1 --port 8000
```

Keep this terminal running. Open **http://127.0.0.1:8000/docs** in your browser. This interactive Swagger interface lets you test the API without writing frontend code.

### 4. Generate your first workout

In Swagger, expand **POST /plan**, click **Try it out**, replace the request body with the example below, and click **Execute**.

```json
{
  "gender": 0,
  "age": 22,
  "weight_lb": 140,
  "height_in": 65,
  "activity_level": 2,
  "equipment": 2,
  "experience": 0,
  "goals": ["general_fitness", "build_muscle"],
  "muscle_focus": ["glutes", "core"],
  "limitations": [],
  "days_available": 3,
  "session_minutes": 45
}
```

This is a fictional adult test profile. A successful request returns HTTP 200 with the weekly workout, muscle volume and prediction metadata. The model loads lazily on the first plan request, so `/health` alone does not prove inference works.

## How the system works

```mermaid
flowchart TD
    A[User onboarding profile] --> B[Feature engineering]
    B --> C[Trained PyTorch model]
    C --> D[Workout assembler]
    D --> E{Constraint validator}
    E -->|Valid| F[Workout JSON]
    E -->|Invalid| G[Rule-based fallback]
    G --> E2{Validate fallback}
    E2 -->|Valid| F
    E2 -->|No valid fallback| H[HTTP 500]
```

The model predicts exercise scores, workout frequency, weekly sets per muscle, session duration and estimated completion probability. It does not write the final workout directly. The assembler uses exercise scores and predicted volume alongside hard-coded scheduling, exercise prescription and time constraints. The predicted duration is an auxiliary model output; the assembler uses the user's available session time as its budget.

The validator checks equipment, recorded limitations, exercise difficulty, session structure, estimated duration and training volume. If the model-generated plan fails, the system tries up to 30 rule-based alternatives. Validation is a software constraint check, not medical clearance.

## API contract — for frontend and backend developers

Base URL (local): `http://127.0.0.1:8000`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Basic service health |
| POST | `/plan` | Generate a weekly workout from a profile |
| GET | `/docs` | Interactive API documentation |

### Request fields

| Field | Accepted values |
|---|---|
| `gender` | `0` female, `1` male (current model encoding) |
| `age` | Integer 13–90 |
| `weight_lb` | 70–500 pounds |
| `height_in` | 48–84 inches |
| `activity_level` | 0–4, increasing activity |
| `equipment` | 0 none, 1 home equipment, 2 commercial gym |
| `experience` | 0 beginner, 1 intermediate, 2 advanced |
| `goals` | Nonempty array of goal IDs |
| `muscle_focus` | Array of muscle IDs; default `[]` |
| `limitations` | Array of limitation IDs; default `[]` |
| `days_available` | Integer 2–7; generated plans capped at 6 |
| `session_minutes` | Integer 15–120 |

Supported IDs (case-sensitive):

- Goals: `lose_fat`, `build_muscle`, `build_strength`, `improve_endurance`, `general_fitness`, `improve_mobility`, `gain_weight`.
- Muscles: `chest`, `back`, `shoulders`, `biceps`, `triceps`, `quads`, `hamstrings`, `glutes`, `calves`, `core`.
- Limitations: `knee_pain`, `lower_back_pain`, `shoulder_pain`, `wrist_pain`.

### Response structure

| Path | Meaning |
|---|---|
| `plan.days_per_week` | Number of scheduled workouts |
| `plan.sessions` | Array of sessions with `day`, `focus`, and `exercises` |
| `plan.rationale` | Short explanation |
| `weekly_sets` | Estimated weekly sets per muscle (secondary muscles count fractionally) |
| `meta.source` | `model`, `model_repaired`, or `rule_fallback` |
| `meta.valid` | Whether the plan passed validation |
| `meta.errors` | Validation errors; empty for valid plans |
| `meta.predicted_completion` | Heuristic-trained adherence estimate, 0–1 |
| `meta.pet_risk` | `low`, `medium`, or `high` |
| `meta.suggested_days_if_risky` | Suggested reduced frequency for high risk; otherwise null |

Exercise objects contain `exercise_id`, `sets`, `rest_sec` and either `reps_min`/`reps_max` (rep-based) or `duration_sec` (timed). Map exercise IDs to the app's exercise display names and media. Session `day` is a schedule index from 1 to 7, not a date.

### Frontend integration example

```javascript
async function generateWorkout(profile) {
  const response = await fetch("http://127.0.0.1:8000/plan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  });
  if (!response.ok) {
    throw new Error(`Workout generation failed (${response.status})`);
  }
  return response.json();
}
```

For browser clients on a different origin, configure CORS in the API or use a same-origin backend proxy. CORS is not currently configured in `serve.py`. Replace the local URL with the deployed service URL for remote clients. Handle HTTP 422 (invalid input), HTTP 500 (generation/server failure), and network errors with a clear retry state.

### Gamification / pet integration

| Completion estimate | `pet_risk` |
|---|---|
| Below 0.50 | high |
| 0.50 to below 0.65 | medium |
| 0.65 and above | low |

High risk also returns a suggested reduction of one workout day, with a minimum of two. This is a suggestion, not an automatic schedule change. The estimate is trained on a hand-written heuristic, not observed user adherence; it may not reflect changes made by the assembler or fallback. Do not present it as a calibrated probability or punish users based on it.

## Repository guide

| File | Responsibility |
|---|---|
| `serve.py` | API and input schema |
| `predictor.py` | Load trained weights and scalers; run inference |
| `assembler.py` | Build, adjust and validate workout plans; fallback and risk metadata |
| `validator.py` | Exercise eligibility and workout constraints |
| `exercise_db.py` | Starter library of 159 exercises and metadata |
| `config.py` | Shared enums, ranges and limits |
| `features.py` | BMI, BMR, TDEE and numerical feature encoding |
| `scheme.py` | Goal-based sets, reps, rest and scheduling rules |
| `generate_profiles.py` | Synthetic profiles and edge cases |
| `plan_generation.py` | LLM/rule-based teacher plans and rule fallback |
| `labels.py` | Training targets and heuristic completion labels |
| `build_dataset.py` | Dataset assembly and deterministic 80/10/10 split |
| `common.py` | Scaling, loading and evaluation metrics |
| `baseline.py` | Random forest and naive benchmarks |
| `train_nn.py` | Shared neural network with five prediction heads |
| `evaluate_pipeline.py` | End-to-end evaluation on held-out profiles |

## ML team only — training and evaluation

The training pipeline generates synthetic user profiles, creates teacher workout plans, validates them, extracts labels and trains a multi-task neural network. The model uses two 256-unit hidden layers and five output heads. Mock labels imitate existing rules; LLM-generated labels are still synthetic, not expert-reviewed ground truth.

To evaluate the existing model, obtain the complete matching dataset (`data/dataset.npz`, `data/dataset.jsonl`, `data/meta.json`) and run:

```bash
python evaluate_pipeline.py --nn
```

Review `model/metrics.json` for saved model metrics. End-to-end evaluation reports valid-plan rates, fallback rates, exercise coverage, time utilization and inference timing. No benchmark numbers are asserted here.

Only rebuild when intentionally changing the model or its training data. Back up existing `data/` and `model/` first; preferably use a separate working copy with clean output directories.

```bash
python generate_profiles.py --n 8000 --seed 42
python plan_generation.py --mock --attempts 5
python build_dataset.py
python baseline.py
python train_nn.py
python evaluate_pipeline.py --nn
```

For optional LLM-generated teacher labels, install `anthropic` (or `openai` for an OpenAI-compatible provider), set the relevant API key as an environment variable, and select a currently supported model ID. Start with a small paid test:

```bash
python -m pip install anthropic
python plan_generation.py --model YOUR_MODEL_ID --limit 50
```

Set `ANTHROPIC_API_KEY` before running. Never commit credentials. The generator resumes by skipping IDs already in plans/rejects files; use separate output files or a clean working copy when switching label sources. Changing feature order, exercise IDs, goals or model architecture requires compatible rebuilt artifacts.

## Troubleshooting

| Problem | What to check |
|---|---|
| `ModuleNotFoundError` | Activate the virtual environment and install dependencies |
| Missing `model.pt`, `scaler.json`, or `meta.json` | Obtain matching trained artifacts; run from the project directory |
| Model shape mismatch | Ensure code, exercise library, metadata and checkpoint versions match |
| HTTP 422 | Check field names, enum IDs, units and ranges in Swagger |
| HTTP 500 | Inspect server logs and returned validation errors; test a standard adult profile |
| Browser CORS error | Configure allowed origins or use a backend proxy |
| Port already in use | Start Uvicorn with `--port 8001` and update the client URL |

## Current limitations and next steps

- Completion estimates are heuristic-trained; collect real adherence data before treating them as predictive probabilities.
- Synthetic training profiles primarily cover ages 16–75, while the API accepts ages 13–90. Age-specific safeguards, especially for minors, and professional review are needed before broad release.
- The model does not currently learn from live workout history or automatically implement progressive overload.
- Local API code does not include production authentication, rate limiting, persistence or deployment configuration.
- Before release, verify model artifacts and metrics, run end-to-end tests, review workout quality with qualified professionals, and confirm frontend enum mappings and error handling.

**Team takeaway:** To use the completed model, install dependencies, obtain the three required inference artifacts, start Uvicorn, and test `POST /plan` in `/docs`. Training is not part of the normal application startup.

## Model Evaluation Results

Training is complete. The trained model artifacts are included
in this repository; retraining is not required for inference.

### Neural Network Performance

| Metric | Naive Baseline | Neural Network |
|---|---:|---:|
| Exercise top-k precision (masked) | 31.0% | 37.2% |
| Exercise top-k precision (unmasked) | 29.0% | 36.6% |
| Incompatible exercise rate (unmasked) | 6.2% | 1.7% |
| Days/week accuracy | 38.1% | 69.6% |
| Days/week MAE | 0.735 | 0.332 |
| Weekly sets/muscle MAE | 2.865 | 1.767 |
| Session duration MAE | 9.295 min | 4.232 min |
| Completion probability MAE | 0.089 | 0.073 |

Training stopped at epoch 30 using early stopping,
with the lowest reported validation loss at epoch 20.

### End-to-End Pipeline Evaluation

Evaluated on 766 held-out synthetic user profiles.

| Metric | Result |
|---|---:|
| Final valid plans delivered | 100% |
| Model-generated plans valid, including repairs | 97.5% |
| Plans requiring repair | 20.5% |
| Rule-based fallback rate | 2.5% |
| Failed plans | 0% |
| Exercise library utilization | 151/159 |
| Average exercises per weekly plan | 21.3 |
| Average available session time utilized | 85% |
| Assembly and validation latency | 1.0 ms/plan |

### Integration Status

- Model training: Complete
- Held-out evaluation: Complete
- Workout assembly and validation: Complete
- Local FastAPI server: Tested
- POST /plan endpoint: Successfully returned HTTP 200
- Frontend/backend integration: Pending
- Production deployment: Pending

These metrics measure performance against synthetic training
targets and programmed workout constraints. Completion probability
is heuristic-based, not calibrated against real user adherence.
Real-world effectiveness and safety require further validation.
