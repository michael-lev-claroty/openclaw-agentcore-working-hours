# LAMBDA FUNCTIONS

Serverless functions for webhook routing, cron execution, token monitoring, and CloudFormation helpers.

## OVERVIEW

Python Lambda functions handling channel ingestion, scheduled tasks, analytics, and infrastructure automation.

## STRUCTURE

```
lambda/
├── router/                   # Webhook router (Telegram/Slack + image uploads)
│   ├── index.py              # Main handler: webhook → user resolution → AgentCore
│   └── test_image_upload.py  # Pytest: image download/upload flows
├── cron/                     # Cron task executor
│   └── index.py              # EventBridge → session warmup → message delivery
├── token_metrics/            # Bedrock usage analytics
│   └── index.py              # CloudWatch logs → DynamoDB + custom metrics
└── runtime_waiter/           # CloudFormation custom resource
    └── index.py              # Poll AgentCore runtime readiness
```

## WHERE TO LOOK

| Task | Function | Purpose |
|------|----------|---------|
| **Webhook handling** | `router/` | Telegram/Slack ingestion, user resolution, image uploads |
| **Message routing** | `router/index.py` | DynamoDB identity lookup, InvokeAgentRuntime calls |
| **Image uploads** | `router/index.py` + test | Download from channels, upload to S3, multimodal |
| **Scheduled tasks** | `cron/index.py` | EventBridge trigger → AgentCore warmup → response delivery |
| **Cost monitoring** | `token_metrics/index.py` | Bedrock log processing → usage analytics |
| **Infrastructure** | `runtime_waiter/index.py` | CDK custom resource for AgentCore readiness |

## CONVENTIONS

**Shared Dependencies:**
- Single `requirements.txt` at project root (not per-function)
- Common imports: `boto3`, `json`, `logging`, `os`, `time`

**Function Patterns:**
- Router: Async self-invoke pattern (webhook → 200 → background processing)
- Cron: Synchronous execution with session warmup + retry logic
- Metrics: Event-driven processing of CloudWatch log streams

**Error Handling:**
- Router: 401 for auth failures, 200 for valid webhooks (even if processing fails)
- Cron: Exponential backoff for session warmup failures
- All: Structured logging with correlation IDs

**Security:**
- Webhook validation: Telegram secret token, Slack HMAC signature
- Least-privilege IAM: Function-specific resource access only
- Secrets from Secrets Manager (never environment variables)

## ANTI-PATTERNS

**Never:**
- Block webhook response on AgentCore processing (use async invoke)
- Store secrets in Lambda environment variables (use Secrets Manager)
- Share Lambda execution role across functions (least-privilege violation)
- Process images >3.75MB (Bedrock Converse limit)
- Skip webhook signature validation (security vulnerability)

**Function-Specific:**
- **Router**: Don't synchronously wait for AgentCore (causes timeout)
- **Cron**: Don't exceed `cron_lead_time_minutes` for session warmup
- **Metrics**: Don't batch DynamoDB writes without error handling
- **Waiter**: Don't poll indefinitely (CloudFormation 1-hour timeout)