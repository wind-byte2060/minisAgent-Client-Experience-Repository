---
name: skill-creator
description: Guide for creating effective skills. This skill should be used when users want to create a new skill (or update an existing skill) that extends Claude's capabilities with specialized knowledge, workflows, or tool integrations.
version: 2.2.0
triggers: create skill, 创建技能, new skill, 更新技能
---
# Skill Creator

This skill provides guidance for creating effective skills.

## About Skills

Skills are modular, self-contained packages that extend Claude's capabilities by providing
specialized knowledge, workflows, and tools. Think of them as "onboarding guides" for specific
domains or tasks—they transform Claude from a general-purpose agent into a specialized agent
equipped with procedural knowledge that no model can fully possess.

### What Skills Provide

1. Specialized workflows - Multi-step procedures for specific domains
2. Tool integrations - Instructions for working with specific file formats or APIs
3. Domain expertise - Company-specific knowledge, schemas, business logic
4. Bundled resources - Scripts, references, and assets for complex and repetitive tasks

## Core Principles

### Concise is Key

The context window is a public good. Skills share the context window with everything else Claude needs: system prompt, conversation history, other Skills' metadata, and the actual user request.

**Default assumption: Claude is already very smart.** Only add context Claude doesn't already have. Challenge each piece of information: "Does Claude really need this explanation?" and "Does this paragraph justify its token cost?"

Prefer concise examples over verbose explanations.

### Explain the Why, Not Just the What

Explain the *reason* behind requirements — don't just say `MUST do X`, say why X matters. Claude understands reasoning and applies it more flexibly than rigid rules. Use `ALWAYS` / `NEVER` sparingly; prefer reasoning over mandates.

### Set Appropriate Degrees of Freedom

Match the level of specificity to the task's fragility and variability:

- **High freedom (text-based instructions)**: Use when multiple approaches are valid.
- **Medium freedom (pseudocode or scripts with parameters)**: Use when a preferred pattern exists.
- **Low freedom (specific scripts, few parameters)**: Use when operations are fragile, consistency is critical, or a specific sequence must be followed.

### Anatomy of a Skill

Every skill consists of a required SKILL.md file and optional bundled resources:

```
skill-name/
├── SKILL.md (required)
│   ├── YAML frontmatter (name + description required, triggers optional)
│   └── Markdown instructions
└── Bundled Resources (optional)
    ├── scripts/       - Executable code
    ├── references/    - Documentation loaded as needed
    └── assets/        - Files used in output (templates, icons, etc.)
```

#### SKILL.md Frontmatter

- `name` (required): The skill name. Use lowercase kebab-case (`my-skill-name`), 2–4 words, descriptive but concise.
- `description` (required): What the skill does and when to trigger it. Be comprehensive—this is the primary triggering mechanism. Only the first **300 characters** reach the model's skill list (cut at a punctuation mark where possible), so put the most important "when to use" words first. Be slightly "pushy": list edge cases and near-miss scenarios where this skill should still win.
- `triggers` (optional): Short trigger words or scenarios shown to the model next to the description, at most **50 characters** in total (extra items are dropped). Write it as a comma-separated string or a YAML list:

```yaml
triggers: invoice, receipt, 发票, 报销
# or
triggers:
  - invoice
  - 发票
```
- `compatibility` (optional): Tools or dependencies the skill needs, e.g. `Python 3.10+, requires ffmpeg`.

#### SKILL.md Body

Instructions and guidance, loaded after the skill triggers. Keep under 500 lines; split into reference files when approaching this limit. Write in the imperative/infinitive form ("Fetch the file", "Parse the JSON", "Return a table").

### Defining Output Formats

When the output structure is fixed, define it with an explicit template block:

```markdown
## Output format
Always use this exact structure:

# [Title]
## Summary
## Steps
## Result
```

### Including Examples

```markdown
## Examples

**Example 1**
Input: "convert sales_q4.csv to a bar chart by region"
Output: a PNG file saved to the workspace, axes labeled, legend included
```

### Progressive Disclosure

Skills use three loading levels:
1. **Metadata** - Always in context (~100 words)
2. **SKILL.md body** - When skill triggers (<5k words / 500 lines)
3. **Bundled resources** - As needed (unlimited)

For large or multi-domain skills, keep `SKILL.md` lean (overview + decision logic + pointers) and delegate depth to `references/<topic>.md` files, loaded only when relevant; `scripts/<task>.py` runs without loading into context. Add a table of contents to any reference file over ~300 lines.

## Skill Creation Process

1. **Understand** the skill with concrete examples from the user
2. **Plan** reusable contents (scripts, references, assets)
3. **Create** the SKILL.md with proper frontmatter and instructions
4. **Test** by using the skill on real tasks
5. **Iterate** based on actual usage

### Writing the SKILL.md

- Use imperative/infinitive form
- `description` field should include all "when to use" triggers (body is loaded after triggering); keep it within 300 characters and move short keywords into `triggers` (≤ 50 characters)
- Only add context Claude doesn't already have
- Explain the *why* behind key steps, not just mandates
- Prefer concise examples over verbose explanations
- Keep essential workflow in SKILL.md; move detailed reference material to separate files

### What NOT to Include

Do not create extraneous files: README.md, INSTALLATION_GUIDE.md, CHANGELOG.md, etc. The skill should only contain what an AI agent needs to do the job. Never hardcode secrets, API keys, or credentials.

## Evals (Optional but Recommended)

Skills with objectively verifiable outputs benefit from test cases in `evals/evals.json`:

```json
{
  "skill_name": "my-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "A realistic user prompt — include context, file names, casual phrasing",
      "expected_output": "Description of what a correct result looks like",
      "files": [],
      "assertions": [
        {"text": "Output contains a valid JSON object with keys 'name' and 'score'", "type": "contains"}
      ]
    }
  ]
}
```

Write eval prompts the way a real user would — casual, with typos, abbreviations, specific file names. Cover edge cases, not just the happy path. 2–5 prompts per skill is a good starting point.

## Minis-Specific Notes

- **Installed skills live at** `/var/minis/skills/<name>/SKILL.md`. The app picks up new/changed folders on reload (launch, return to app, or Rescan on the Skills page).
- **`skill-creator` is a built-in skill** — the app ships it and upgrades it with app updates. Edits made here can be overwritten by an app update; reapply them if that happens.
- **Official repository**: https://github.com/OpenMinis/MinisSkills. Before building a skill from scratch, check whether one already exists there. Importing a skill means its scripts will run in this device's shell with access to /var/minis and environment variables — the user must confirm the import in the app; do not `git clone` or copy a repo skill into /var/minis/skills and treat it as installed.
- **Contributing back**: open a pull request to OpenMinis/MinisSkills. Its README checklist:
  - [ ] Directory name is lowercase kebab-case
  - [ ] `SKILL.md` exists with valid YAML frontmatter (`name` + `description`)
  - [ ] `description` clearly states what the skill does and when to trigger it
  - [ ] SKILL.md body is under 500 lines (or uses `references/` for overflow)
  - [ ] Instructions use imperative form and explain the *why* behind key steps
  - [ ] No hardcoded secrets, API keys, or credentials anywhere
  - [ ] Bundled scripts in `scripts/`, reference docs in `references/`, static assets in `assets/`
  - [ ] If evals exist, `evals/evals.json` follows the schema above
