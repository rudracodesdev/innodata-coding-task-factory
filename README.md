# Automated Coding Task Factory (`colinhacks/zod` + Harbor `0.25.x`)

**Innodata AI Hackathon — Track 1: Coding Task Factory**

An automated, self-healing benchmark generation pipeline that transforms a pinned upstream commit of `colinhacks/zod` (`v3.23.8`, commit `8483941193860565c1b86d10903b14d9f16025f6`) into **5 substantively distinct, Docker-verified feature-development task packages** conforming strictly to **Harbor `0.25.x`**.

---

## Quickstart & Judge Reproduction Steps

### 1. Prerequisites
- **Docker Engine** running locally
- **Python 3.10+**
- **Git**

### 2. Install Harbor `0.25.x`
```bash
python -m venv .venv
source .venv/bin/activate        # On Windows Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
harbor --version                 # Must report 0.25.x
```

### 3. Run End-to-End Task Factory + Docker Validation + Mutation Testing
```bash
# Deterministic / reproducible mode (zero external API keys required):
python run_pipeline.py --repo zod --ref v3.23.8 --num-tasks 5 --validate --mutate

# Dynamic LLM generation + self-healing repair mode (requires GEMINI_API_KEY):
export GEMINI_API_KEY="your-api-key"
python run_pipeline.py --repo zod --ref v3.23.8 --num-tasks 5 --use-llm --validate --mutate
```

### 4. Standalone Harbor Validation Commands (Per Task)
```bash
# Baseline (nop) check -> Expected reward: 0.0
harbor run -p generated_tasks/zod_task_01_string_entropy -a nop -k 1 -o validation_logs/manual_nop --no-delete -y

# Oracle (oracle) check -> Expected reward: 1.0
harbor run -p generated_tasks/zod_task_01_string_entropy -a oracle -k 1 -o validation_logs/manual_oracle --no-delete -y
```
