---
name: vault-course-builder
description: "Build complete course content for the vault from any reference material — lessons, problem sets, assignments, and module indexes — into the indexed, tagged vault course directory structure. Use when the user wants to build, generate, or expand course content (lessons, problem sets, assignments, module indexes) from source materials (textbooks, slides, PDFs, syllabi, notes, course materials). Generic: any subject, any level, any learner, any time frame."

metadata:
  author: Danny Fetter
  version: "2.0.0"
---
# Vault Course Builder

## Purpose

Turn reference material about a set of topics — plus a time frame — into a set of lessons and/or
problems that bridge what the learner already knows to what they need to learn. Output is course
content stored in the vault's indexed + tagged course directory, cross-linked and comfort-tagged,
ready for a later generic teaching skill to use.

This is generic: **any subject, any level, any learner, any school, any time frame.**

**The course-builder is the course replacement.** The learner does not read the textbook alongside
these lessons; the lessons ARE the teaching. Every lesson must carry enough depth to replace the
source material, not just scaffold it.

## DEPTH STANDARD (HARD — check every lesson before shipping)

**Every lesson must carry the full conceptual scope of an hour-long college lecture at the
learner's level, going BEYOND the source material — never less.** The lesson files are teaching
kits, not just outlines. The professor skill delivers in short messages (4-6 sentences, one
concept per message), but the CONTENT filling those messages is the full lecture equivalent.

**Doctoral-level depth means covering:**

- **Historical context** — where the framework came from, what problems it was trying to solve,
  what came before it and why.
- **Competing frameworks** — other ways people define, measure, or approach the topic; why the
  chosen framework won or is preferred.
- **Edge cases and boundary conditions** — where the framework breaks down, what happens at the
  limits, the cases that test the boundaries.
- **Cross-domain connections** — how the framework applies to other fields (economics, ecology,
  equity, technology, policy, ethics).
- **Critical analysis** — common misuses of the concept, blind spots, policy implications, the
  reasoning behind every "what."
- **The WHY behind every WHAT** — not just "what is sustainability" but "why does this definition
  matter, why is it framed this way, what would break if we framed it differently."

**The test:** could a learner use the lesson alone to understand the topic at a level that goes
beyond what the textbook teaches? If the lesson is a skeleton (objective, core idea, one example,
pitfalls, check questions), it fails. Skeletons are scaffolds for conversation, not course
replacement.

**Scope vs. delivery:** the 4-6 sentence message format is the DELIVERY mechanism (vault-professor
owns delivery). The SCOPE is what fills those messages — the full conceptual weight of an hour-long
lecture. Do not confuse the two.

## Step 0 — Clarify Scope & Time Frame

Before building, confirm the scope. Ask only if the user hasn't specified it:

- **Time frame:** How long should this course take? (a week, a term, a month, self-paced)
- **Scope:** Which topics / modules, and in what order?
- **Source material:** What reference material am I working from?
- **Learner level:** Introductory, intermediate, advanced?
- **Depth expectation:** Is this a course replacement (lessons teach the material directly) or a
  supplement (lessons scaffold reading the learner does separately)? Default: **course
  replacement** — lessons must carry the full teaching weight.

## Step 1 — Read & Understand the Source

- Read the reference material thoroughly, in bounded sequential batches (one page or section at a
  time; never the whole file or a multi-page dump into context at once). See CONTEXT WINDOW
  DISCIPLINE in AGENTS.md.
- Identify the distinct topics, in the order they should be taught.
- Note the key concepts, worked examples, and problems already in the material.
- **Identify what the source material does NOT cover** — gaps, edge cases, historical context,
  competing frameworks, policy implications. The lesson must fill these gaps, not just restate the
  source.

## Step 2 — Check the Comfort Index

Read `$VAULT_ROOT/profiles/user/comfort-levels/00-Comfort-Index.md` (create it if missing).

- This is a **real-time map of everything the learner knows and how comfortably** — across all
  conversations and all topics, not just this course.
- Find topics the learner already knows at high comfort — these are the anchors to bridge new
  concepts from.
- Set every NEW topic in this course to `planned`.
- Only promote comfort tiers when the learner actually studies the topic.

## Step 3 — Create the Directory Structure

Follow the vault course structure. See `references/01-vault-design.md` for the layout.

## Step 4 — Write the Course Index

Create `$VAULT_ROOT/courses/{COURSE-CODE}/COURSE-INDEX.md`. See
`references/08-course-index-template.md`.

## Step 5 — Write the Lesson Plan

Write `$VAULT_ROOT/courses/{COURSE-CODE}/module-{N}/lessons/lesson_plan.md` FIRST. It maps each
source section to its lesson and problem numbers; everything else hangs from it. See
`references/04-lesson-plan-template.md`.

## Step 6 — Write Lessons

Create one file per lesson in `$VAULT_ROOT/courses/{COURSE-CODE}/module-{N}/lessons/`. See
`references/05-lesson-template.md`.

**Each lesson must meet the DEPTH STANDARD above.** This is not optional. A lesson that is a
scaffold (objective, core idea, one example, pitfalls, check questions) is not a course
replacement — it is a conversation starter. The lesson files must carry the full teaching weight.

**Structure for a doctoral-level lesson:**

- **Historical context** — where this concept came from, what problem it solved, what came before.
- **The core framework** — the definition/idea, split into its parts, with the WHY behind each
  part.
- **Competing frameworks** — other ways to approach this topic; why this one is preferred.
- **Multiple worked examples** — at least 2-3, covering different domains, showing the framework
  in action. Vary the surface, preserve the structure.
- **Edge cases and boundary conditions** — where the framework breaks down or gets tested.
- **Cross-domain connections** — how this applies to other fields.
- **Critical analysis** — common misuses, blind spots, policy implications.
- **The "why it matters" layer** — not just what the concept is, but why it matters for the
  learner's world, their field, their life.

**Teaching approach within each lesson:**

- Teach each concept fully first, then layer in "why it matters."
- Bridge new concepts to topics the learner already knows at high comfort.
- Cross-link lessons with wikilinks (prior / next).
- Match the front-matter style of the course you are working in.

## Step 7 — Write Problems

Create one file per problem in `$VAULT_ROOT/courses/{COURSE-CODE}/module-{N}/problems/`. See
`references/06-problem-template.md`.

- Write problems AFTER lessons — problems test what lessons teach.
- Always link back to the lesson it tests.
- Problems should test understanding of the full lesson scope, not just the core idea.

## Step 8 — Write Assignments (if applicable)

Create assignments / projects / labs in `$VAULT_ROOT/courses/{COURSE-CODE}/module-{N}/assignments/`
or `project-<N>.md`. See `references/07-assignment-template.md`.

## Step 9 — Update Comfort Levels

- Add new topics to the comfort index at `planned`.
- Only promote topics as completed after the learner studies them, then update the index.

## Step 10 — Cross-Link Everything

- Every lesson links to prior / next lessons.
- Every problem links to the lesson it tests.
- Every assignment links to the lessons it draws on.
- The course index links to each module's first lesson.
- Use wikilinks for internal vault links.

## Step 11 — Wire the Course into the Whole Vault (vault-linking)

Run the `vault-linking` skill to tag and wire the newly built course into the ENTIRE vault — not
just the course files. It links the course index to the Comfort Index, connects the course to
related concepts and people, and resolves any dangling links the build introduced. This is **not
optional**: a course built without vault-linking is orphaned, and the professor cannot bridge to
it cleanly. See `vault-linking`.

## Step 12 — Confirm the Build (DEPTH CHECK)

Verify every course file exists, is tagged, and is wired (Step 11). **Then verify DEPTH:**

- **Every lesson meets the DEPTH STANDARD** — not just "has a core idea and examples," but carries
  historical context, competing frameworks, edge cases, cross-domain connections, critical
  analysis, and the WHY behind every WHAT.
- **A learner could use the lesson alone** to understand the topic at a level beyond the source
  material.
- **If a lesson is a scaffold** (objective, core idea, one example, pitfalls, check questions), it
  fails — rebuild it to meet the DEPTH STANDARD.

The xLog is read-only: The User's Log Session button writes it — never append, edit, or stage it.

## Consuming the content

The lessons built here are what `vault-professor` teaches. Nothing surfaces the course to the
professor cleanly until vault-linking has run (Step 11) and the build is verified (Step 12).

**The professor skill delivers in short messages (4-6 sentences, one concept per message), but the
lesson files carry the full teaching weight.** Do not confuse delivery format with content scope.

## Output Format Rules

- **Front-matter:** `topics`, `tags`, `course`, `module`, `type`, `created`. Tags include the
  course code, `module-N`, and the type. Only include `learned` after the topic has actually been
  studied.
- **Wikilinks:** use `[[path/to/file|label]]` for internal vault links.
- **Callouts:** use `> [!tip]`, `> [!note]`, `> [!warning]` for highlights.
- **Math:** LaTeX only (`$...$` inline, `$$...$$` block) for all formulas.
- **Anchors:** bridge new concepts to what the learner already knows at high comfort.

## Teaching Devices

The goal is to bridge known concepts to new ones. Match the teaching device to the topic and the
learner — vary the device rather than forcing one. Options include analogy, worked example,
Socratic framing, and visual / diagram. Choose what best conveys this specific topic to this
specific learner.

**Example integrity:** cases are tangentially related, never structurally parallel to the course's
graded material. An analogy bridges only from a connection that genuinely exists; when no real
mapping is present, teach from first principles.

## Constraints

- Stay within the vault's file conventions (Obsidian-flavored markdown).
- Keep front-matter consistent across the whole course.
- Build only from what the user provides.
- Only promote comfort tiers after the learner actually studies the topic.
- **Every lesson must meet the DEPTH STANDARD — no scaffold-only lessons.**