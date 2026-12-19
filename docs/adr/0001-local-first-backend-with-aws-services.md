# ADR-0001: Run the backend locally first, call AWS services in the cloud

## Status
Accepted

## Date
2026-12-19

## Context
The build window is about 24 hours. Packaging ffmpeg and the pipeline as a Lambda container, wiring S3 events and EventBridge, and debugging IAM is the largest schedule risk. The rules require AWS to be used and shown in the demo, and they allow AWS open source tools run locally together with cloud services.

## Decision
The FastAPI backend and pipeline run locally by default. They still use S3, Transcribe, DynamoDB and Bedrock in the cloud, and the frontend is hosted on Amplify. A Lambda deploy (SAM) is attempted only if everything works by Sun 15:00 IST.

## Alternatives considered
- Lambda from the start: closest to a "real" architecture but spends hours on packaging and permissions before the product works.
- Fully local with LocalStack: weaker "built on AWS" story and no real Transcribe.

## Consequences
The demo shows real AWS resources (S3 object, Transcribe job, DynamoDB item) while the compute is a laptop. Stages must read and write through S3 and DynamoDB, not local paths, so moving to Lambda later needs no redesign.
