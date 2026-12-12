# Runbook

## Promote a change

1. Branch from `main`, commit, open a PR. The **ci** workflow runs the unit tests and validates all six targets.
2. Merge. The **cd** workflow deploys dev → test → sit automatically, running smoke tests on dev and test.
3. Approve **uat** in the Actions run when the business is ready to test.
4. **preprod** deploys and runs the full job at production volume.
5. Approve **prod**. The daily schedule is only live in prod.

## Hotfix one environment

**Actions → manual-deploy → Run workflow**, pick the environment, and tick *Run the job* if you want a smoke test.

## Roll back

Bundles are declarative: deploying an older commit puts that version back.

```bash
git checkout <good-commit>
databricks bundle deploy -t prod
```

Or revert the commit on `main` and let **cd** promote the revert.

## Tear down an environment

```bash
databricks bundle destroy -t sit
```

This removes the job, the deployed files, and the schema **with its tables**. Don't run it against prod.

## Where things are

| Thing | Location |
|---|---|
| Jobs | Workflows, filtered by `[TEST]`, `[SIT]`, `[UAT]`, `[PREPROD]`, `[PROD]`, or `[dev <you>]` |
| Deployed code | `/Workspace/Shared/.bundle/retail-medallion/<env>/` (dev: your home folder) |
| Tables | `workspace.retail_<env>.{bronze_orders, silver_orders, gold_daily_sales}` |
| Deploy history | GitHub → Actions, or GitHub → Environments → each environment's history |

## Free Edition limits to keep in mind

- Serverless compute only, with daily quotas. If you hit one, compute pauses until the quota resets.
- At most 5 job tasks running at once across the account. The cd workflow runs environments one at a time to stay under that.
- One SQL warehouse (2X-Small).
