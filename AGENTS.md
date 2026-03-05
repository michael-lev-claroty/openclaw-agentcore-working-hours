# PROJECT KNOWLEDGE BASE

**Generated:** Thu Feb 26 2026 10:19:20 AM  
**Commit:** 3e48df8  
**Branch:** main

## OVERVIEW

OpenClaw on AgentCore Runtime — multi-channel AI messaging bot (Telegram, Slack) running as per-user serverless containers on AWS Bedrock AgentCore Runtime. CDK v2 (Python) deploys 8 stacks, ARM64 containers bridge OpenClaw to Bedrock ConverseStream API, per-user workspace persistence via S3.

## STRUCTURE

```
openclaw-on-agentcore/
├── stacks/           # CDK infrastructure (8 stacks, Python)
├── bridge/           # Container runtime (Node.js + OpenClaw + skills)
├── lambda/           # Serverless functions (webhook router, cron, metrics)
├── docs/             # Documentation and cost analysis
└── app.py            # CDK entry point
```

## WHERE TO LOOK

| Task | Location | Notes |
|------|----------|-------|
|| **Infrastructure changes** | `stacks/` | 8 CDK stacks, see stacks/AGENTS.md |
|| **Container runtime** | `bridge/` | AgentCore contract + OpenClaw bridge, see bridge/AGENTS.md |
|| **Webhook handling** | `lambda/router/` | Telegram/Slack ingestion, see lambda/AGENTS.md |
|| **Cron scheduling** | `lambda/cron/` + `bridge/skills/eventbridge-cron/` | EventBridge + skill |
|| **Cost monitoring** | `lambda/token_metrics/` | Bedrock usage analytics |
|| **Working hours automation** | `stacks/working_hours_stack.py` + `lambda/working_hours_controller/` | Cost optimization scheduling |
|| **Configuration** | `cdk.json` | All tunable parameters (timeouts, budgets, model) |
|| **Deployment** | `scripts/deploy.sh` | Custom CDK + container build/push |
|| **Cost analysis** | `docs/cost-analysis.md` | Comprehensive cost breakdown |

## CONVENTIONS

**CDK Specific:**
- Context parameters in `cdk.json` (not env vars) — model_id, timeouts, budgets
- Stack classes: `OpenClaw{Purpose}` naming (OpenClawVpc, OpenClawAgentCore)
- `logs.RetentionDays` requires helper from `stacks/__init__.py` (enum, not int)
- Empty account/region fall back to `CDK_DEFAULT_*` env vars

**Container Requirements:**
- ARM64 builds mandatory: `--platform linux/arm64` (AgentCore Runtime requirement)
- IPv4 forcing via `force-ipv4.js` patch (Node.js 22 VPC compatibility)
- Health check on port 8080 within seconds (lazy init after health check passes)

**Multi-Language Project:**
- Python: CDK infrastructure, Lambda functions (snake_case)
- JavaScript: Container runtime, proxy, skills (camelCase)
- Environment variables: UPPER_SNAKE_CASE consistently

**Deployment Pattern:**
- CDK deploys infrastructure first → ECR repo created
- Manual container build/push → `docker build --platform linux/arm64`
- Bump `image_version` in `cdk.json` → force AgentCore image refresh

## ANTI-PATTERNS (THIS PROJECT)

**Never:**
- Manually create ECR repository (CDK creates it; pre-creation causes "Resource already exists")
- Use hyphens in AgentCore resource names (must match `^[a-zA-Z][a-zA-Z0-9_]{0,47}$`)
- Push container image before CDK deploy (ECR repo doesn't exist yet)
- Use `skills.allowBundled: true` in OpenClaw config (must be `["*"]` array)
- Return `HealthyBusy` from contract server (prevents natural idle termination)
- Assume session persistence across termination (microVMs are ephemeral)

**Avoid:**
- Slow operations in container entrypoint before health check server (causes timeout)
- Cross-stack cyclic dependencies (use string ARN + `add_to_policy()`)
- Manual VPC endpoint creation in unsupported regions (`bedrock-agentcore-runtime`)

## COMMANDS

```bash
# CDK Operations
source .venv/bin/activate                    # Activate Python venv
cdk synth                                    # Validate + run cdk-nag security checks
cdk deploy --all --require-approval never    # Deploy all 8 stacks
cdk deploy OpenClawAgentCore                 # Deploy single stack
cdk diff                                     # Preview changes
cdk destroy --all                            # Tear down (KMS + Cognito retained)

# Container Operations  
export CDK_DEFAULT_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
export CDK_DEFAULT_REGION=us-west-2         # Set your region
aws ecr get-login-password --region $CDK_DEFAULT_REGION | \
  docker login --username AWS --password-stdin \
  $CDK_DEFAULT_ACCOUNT.dkr.ecr.$CDK_DEFAULT_REGION.amazonaws.com
docker build --platform linux/arm64 -t openclaw-bridge bridge/
docker tag openclaw-bridge:latest \
  $CDK_DEFAULT_ACCOUNT.dkr.ecr.$CDK_DEFAULT_REGION.amazonaws.com/openclaw-bridge:latest
docker push \
  $CDK_DEFAULT_ACCOUNT.dkr.ecr.$CDK_DEFAULT_REGION.amazonaws.com/openclaw-bridge:latest

# Testing
cd bridge && node --test proxy-identity.test.js       # Identity + workspace tests
cd bridge && node --test image-support.test.js         # Image upload tests
cd bridge/skills/s3-user-files && AWS_REGION=$CDK_DEFAULT_REGION node --test common.test.js
cd lambda/router && python -m pytest test_image_upload.py -v

# Channel Setup
aws secretsmanager update-secret \
  --secret-id openclaw/channels/telegram \
  --secret-string 'BOT_TOKEN' --region $CDK_DEFAULT_REGION
```

## NOTES

**Cold Start Performance:** First message per user triggers microVM creation + OpenClaw initialization (~4 min). Router sends typing indicator while waiting. Subsequent messages in same session are fast.

**Cost Drivers:** Bedrock inference (85-95% of costs), AgentCore runtime, infrastructure (NAT Gateway $45/month). See `docs/cost-analysis.md` for detailed breakdown.

**Per-User Isolation:** Each user gets dedicated microVM + S3 namespace. Cross-channel account linking via temporary bind codes enables unified sessions across Telegram/Slack.

**Image Version Bumps:** After pushing new container image, bump `image_version` in `cdk.json` and redeploy `OpenClawAgentCore`. AgentCore caches by digest — won't pull new image without config change.

**Security Model:** Defense-in-depth with VPC isolation, webhook authentication (secret tokens + HMAC), least-privilege IAM, KMS encryption, per-user namespaces, automated compliance via cdk-nag.

**Working Hours Automation:** Automated infrastructure scheduling reduces costs 47-65% during off-hours. EventBridge rules trigger Lambda controller to adjust VPC endpoints, session timeouts, and feature availability. Emergency override system detects urgent keywords ('urgent', 'critical', 'emergency') and temporarily restores full infrastructure during off-hours.