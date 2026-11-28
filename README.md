# nhl-aws-platform

NHL data platform on AWS.

| Folder | Purpose |
|---|---|
| `ingest/` | Pull raw NHL data from source APIs into S3 |
| `loader/` | Transform raw data and load it into the data store |
| `api/` | Serve processed data to clients |
| `infra/` | Infrastructure as code for AWS resources |
| `legacy/` | Prior code kept for reference during migration |
| `docs/` | Architecture, runbooks, design decisions |
