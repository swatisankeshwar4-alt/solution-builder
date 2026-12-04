# CI for the bundle — validate only (GitHub Actions)

Use this in **Stage 4** when you package the project as a DAB.

## What to do
1. Copy `references/dab/templates/validate-bundle.yml` to `.github/workflows/validate-bundle.yml` in the project.
2. Replace `<TARGET>` with a target name that exists in the project's `databricks.yml` (for example `dev`).
3. Add `.github/workflows/validate-bundle.yml` to the bundle project's file list in `dab_instructions.md`.
4. Tell the user which two repository secrets to add: `DATABRICKS_HOST` and `DATABRICKS_TOKEN`.

## What this CI does
- Installs the Databricks CLI.
- Runs `databricks bundle validate` on every pull request that changes bundle, pipeline or test files.
- Checks that `tests/mock_rules_test.sql` exists.

## What this CI does NOT do
- It does **not** run `bundle deploy` or `bundle run`. Deploying changes a workspace, so it stays a manual decision by the user.
- It does not run the SQL tests unless the user enables the optional `mock-tests` job.

## Safety notes to give the user
- Use the **narrowest token you can**. Prefer an OAuth service principal where the workspace supports it. A personal access token in a secret works but is broader than needed.
- Never commit tokens or put them in `databricks.yml`.
- Pin `databricks/setup-cli` to a release tag or commit SHA before relying on this in a real repository.
- `bundle validate` needs workspace authentication. If the secrets are missing, the job fails with an authentication error, and that is expected.

## Check locally first
```
databricks bundle validate -t <TARGET>
```
