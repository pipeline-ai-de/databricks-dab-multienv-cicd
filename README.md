# Databricks Asset Bundles — 6-Environment CI/CD

One codebase, promoted through six environments with **Databricks Asset Bundles** and **GitHub Actions**:

```
 PR ─► ci: unit tests + validate all 6 targets
 merge to main ─► cd:
   unit tests ─► dev ─► test ─► sit ─► ⏸ uat ─► preprod ─► ⏸ prod
                 smoke  smoke          approve   smoke      approve
```

The workload is a small retail medallion job (bronze → silver → gold → data-quality gate) running on serverless compute, so the pipeline itself is the focus.

## What it shows

- **One bundle, six targets** (`dev`, `test`, `sit`, `uat`, `preprod`, `prod`), each with its own schema, workspace folder, job name prefix, data volume and schedule.
- **Deployment modes and presets**: `development` mode for per-developer sandboxes, `production` mode for preprod/prod, and `presets` (name prefixes, tags, paused schedules) for the rest.
- **Unity Catalog schema as a bundle resource**, so each environment's schema is created and versioned with the code.
- **Business logic in a tested Python module** (`src/retail`) and thin notebooks, with unit tests on a local SparkSession in CI.
- **Approval gates** on UAT and PROD through GitHub Environments.
- **A reusable deploy workflow** (`_deploy.yml`) called once per environment, with a concurrency lock per environment.
- **Manual deploys** of any single environment for hotfixes.

## Repo layout

```
├── databricks.yml              bundle + 6 targets
├── resources/
│   ├── schema.yml              UC schema per environment
│   └── retail_job.yml          4-task serverless job
├── src/retail/transforms.py    business logic (pure functions)
├── notebooks/                  01_bronze → 02_silver → 03_gold → 04_data_quality
├── tests/test_transforms.py    pytest + local Spark
├── .github/workflows/
│   ├── ci.yml                  PR checks
│   ├── cd.yml                  promotion chain
│   ├── _deploy.yml             reusable deploy step
│   └── manual-deploy.yml       deploy one environment on demand
└── docs/
    ├── setup-guide.md          token, secrets, GitHub Environments
    └── runbook.md              promote, hotfix, roll back, tear down
```

## Environments

| Target | Mode | Schema | Job name | Schedule | Gate |
|---|---|---|---|---|---|
| dev | development | `dev_<you>_retail_dev` | `[dev <you>] …` | paused | — |
| test | presets | `retail_test` | `[TEST] …` | paused | — |
| sit | presets | `retail_sit` | `[SIT] …` | paused | — |
| uat | presets | `retail_uat` | `[UAT] …` | paused | reviewer |
| preprod | production | `retail_preprod` | `[PREPROD] …` | paused | main only |
| prod | production | `retail_prod` | `[PROD] …` | **daily 05:43** | reviewer |

This runs on **Databricks Free Edition**, which has one workspace, so the environments share it and are isolated by schema, folder and name. In a real organisation each target would point at its own workspace: change `workspace.host` per target and move the secrets onto each GitHub Environment.

## Get started

See [docs/setup-guide.md](docs/setup-guide.md). In short: create a Databricks token, add `DATABRICKS_HOST` and `DATABRICKS_TOKEN` as repo secrets, create the six GitHub Environments, and push to `main`.

## Built with

Databricks Asset Bundles · Databricks CLI · Unity Catalog · Serverless Jobs · PySpark · pytest · GitHub Actions
