# deliver-story

Implement a Jira story in an isolated Git worktree, validate quality gates, and close review feedback through an implementation/review loop.

## Required input

- `JIRA_ID` (for example: `PROJ-123`)

## Optional input

- `BRANCH_PREFIX` (default: `story/`)

## Workflow

1. **Load story context**
   - Read the Jira story with:
     - `python -m app.cli.work_item jira-story --issue <JIRA_ID>`
   - Capture acceptance criteria and constraints before coding.

2. **Create isolated workspace**
   - Create a dedicated branch and worktree from `main`:
     - Branch name: `<BRANCH_PREFIX><JIRA_ID>`
   - Perform all implementation work in that worktree.

3. **Implement the story**
   - Follow existing project structure and conventions.
   - Keep changes focused on the story scope.
   - Add/adjust tests only for changed behavior.

4. **Run quality gates**
   - Run the project validation command:
     - `make check`
   - If failures appear, fix root causes and re-run until green.

5. **Independent review**
   - Ask a second agent (fresh context) to review the branch diff.
   - Reviewer must report concrete issues with severity and file pointers.

6. **Feedback loop**
   - If reviewer finds blocking issues, the implementation agent fixes them.
   - Re-run `make check`.
   - Re-request reviewer validation.
   - Repeat until no blocking review comments remain.

7. **Done criteria**
   - Story implementation matches Jira acceptance criteria.
   - Unit/integration tests pass.
   - Linters/type checks pass (`make check` green).
   - Independent reviewer reports no blocking comments.
   - The story branch is pushed to remote.

8. **Publish branch**
   - Push the story branch to origin:
     - `git push -u origin <BRANCH_PREFIX><JIRA_ID>`
   - Include branch URL/reference in the delivery summary.

## Output

- Short delivery summary:
  - Jira ID
  - Branch/worktree used
  - Files changed
  - Test/lint results
  - Reviewer findings addressed
