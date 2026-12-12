# Setup guide — one-time, about 10 minutes

## 1. Databricks access token (for GitHub Actions)

1. In the workspace, click your avatar (top right) → **Settings** → **Developer** → **Access tokens** → **Manage** → **Generate new token**.
2. Comment: `github-actions-cicd`. Lifetime: 90 days.
3. Copy the token. You only see it once.

> Enterprise setup: use a **service principal** with **GitHub OIDC (workload identity federation)** instead of a personal token, and set `run_as` to that service principal in `preprod` and `prod`. Free Edition doesn't offer the account console, so a personal token is the practical option here.

## 2. GitHub repository secrets

Repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**:

| Name | Value |
|---|---|
| `DATABRICKS_HOST` | `https://<your-workspace>.cloud.databricks.com` |
| `DATABRICKS_TOKEN` | the token from step 1 |
| `NOTIFY_EMAIL` | where failed-run alerts go (optional) |

All six environments share one Free Edition workspace, so repository-level secrets are enough. With separate workspaces, add the same two secrets on each GitHub Environment instead. Environment secrets override repository ones.

## 3. GitHub Environments and approval gates

Repo → **Settings** → **Environments** → **New environment**. Create all six:

| Environment | Protection rule |
|---|---|
| `dev` | none |
| `test` | none |
| `sit` | none |
| `uat` | **Required reviewers** → yourself |
| `preprod` | Deployment branches → `main` only |
| `prod` | **Required reviewers** → yourself, plus **Wait timer** 5 min (optional), and `main` only |

Required reviewers on Environments are free for **public** repos. On a private repo they need a paid GitHub plan.

## 4. First run

Push to `main` (or run **Actions → cd → Run workflow**). You'll see:

```
unit-tests → dev → test → sit → ⏸ uat (approve) → preprod → ⏸ prod (approve)
```

Click **Review deployments → Approve** at each pause.

## 5. Local development

```bash
# Install the CLI: https://docs.databricks.com/dev-tools/cli/install.html
databricks auth login --host https://<your-workspace>.cloud.databricks.com
databricks bundle validate            # dev is the default target
databricks bundle deploy              # deploys [dev <you>] retail_medallion_job
databricks bundle run retail_medallion_job
pip install -r requirements-dev.txt && pytest -q tests
```
