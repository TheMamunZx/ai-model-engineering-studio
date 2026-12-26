# AI Model Engineering Studio — বাংলা গাইড

Design reproducible model experiments and training/inference pipelines with data governance, measurable evaluation, and realistic compute constraints.

## ব্যবহারের নিয়ম

এই Repository-তে একটি মাত্র Selectable Master Skill আছে: `ai-model-engineering-studio`। বাকি **7টি** Specialist Module তার `references/` ফোল্ডারে Internal Playbook হিসেবে থাকবে:

- `llm-engineer.md`
- `machine-learning-engineer.md`
- `neural-network-engineer.md`
- `model-training-engineer.md`
- `computer-vision-engineer.md`
- `evaluation-and-benchmarking.md`
- `inference-optimization-and-serving.md`

প্রতিবার আলাদা আলাদা Skill নির্বাচন করতে হবে না। `.claude/skills/` এবং `.agents/skills/` দুই ফোল্ডারেই 100% File ও SHA-256 Parity বজায় রাখা হয়।

## Supported Agents ও ব্যবহার

এই Skill **Claude Code**, **OpenCode**, **Codex**, এবং **Antigravity**-তে ব্যবহারযোগ্য:

- **Claude Code:** `/ai-model-engineering-studio`
- **OpenCode:** `@ai-model-engineering-studio`
- **Codex / Antigravity:** Discovered skills থেকে `ai-model-engineering-studio` নির্বাচন করুন

## Global Installation

**Linux / macOS:**
```bash
./install-global-unix.sh --target all      # claude | agents | all
```

**Windows (PowerShell):**
```powershell
.\install-global-windows.ps1 -Target all   # claude | agents | all
```

## Helper Scripts (Zero-Dependency Stdlib)

```bash
# Environment, GPU/VRAM ও installed ML library পরীক্ষা
python .claude/skills/ai-model-engineering-studio/scripts/check_env.py --json

# Training/inference-এর আগে heuristic VRAM হিসাব
python .claude/skills/ai-model-engineering-studio/scripts/estimate_vram.py --params-b 7 --mode qlora --precision int4 --json

# Package validation ও smoke tests
python scripts/validate_pack.py
python -m unittest discover -s tests -v
```

প্রথমে Project-এর বর্তমান ফাইল, নির্দেশনা, Dependencies ও Tools পরীক্ষা করতে হবে। প্রয়োজনীয় Reference Module নিজে নির্বাচন করে Master Skill সম্পূর্ণ Workflow ও 3-Gate Checkpoint Contract চালাবে।

## গুরুত্বপূর্ণ

এই Repository AI Model বা API দেয় না। বাইরের Provider, API Key, Tool, Permission, Dependency ও Hardware প্রয়োজন হলে সেগুলো আলাদাভাবে Configure করতে হবে। কাজ সত্যিই Build/Test/Generate না হলে Agent সেটি সম্পন্ন হয়েছে বলে দাবি করতে পারবে না।

বিস্তারিত ইংরেজি নির্দেশনা: [README.md](README.md)।
