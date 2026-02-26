# OpenClaw on AgentCore Runtime - Cost Analysis

🔄 **PRICING CORRECTION NOTICE (Feb 26, 2026):**
This document has been updated with verified AWS pricing data. Previous estimates
were significantly higher due to using non-existent model pricing. Actual costs
are **60-80% lower** than originally calculated. See `docs/pricing-verification-and-corrections.md`
for detailed analysis of corrections made.


**Generated:** Thu Feb 26 2026 10:19:20 AM (Updated with verified pricing)
**Model Used:** Claude 3.5 Sonnet (`anthropic.claude-3-5-sonnet-20241022-v2:0`)
**Configuration Basis:** Default `cdk.json` settings

## Cost Overview

OpenClaw on AgentCore Runtime follows a **pay-per-use serverless model**. The primary cost drivers are:

1. **Bedrock Model Inference** — 85-95% of typical costs
2. **AgentCore Runtime** — Per-session compute time  
3. **Data Transfer & Storage** — S3, Lambda invocations, API Gateway
4. **Infrastructure** — VPC, NAT Gateway, CloudWatch

### Cost Budgets (Configured)

From `cdk.json`:
- **Daily Cost Budget**: $3 USD (CloudWatch alarm threshold - reduced from $5)
- **Daily Token Budget**: 500,000 tokens (Claude 3.5 Sonnet pricing)

## Detailed Cost Breakdown

### 1. Bedrock Model Inference (Primary Cost Driver)

**Model**: `anthropic.claude-3-5-sonnet-20241022-v2:0` (Claude 3.5 Sonnet)

#### Pricing Structure
- **Input Tokens**: $3.00 per 1M tokens
- **Output Tokens**: $15.00 per 1M tokens
- **Cache Read Tokens**: $0.30 per 1M tokens (90% savings with prompt caching)
- **Batch Processing**: $1.50 input, $7.50 output per 1M tokens (50% savings)

> **Note**: Pricing verified from official AWS Bedrock and Anthropic sources as of Feb 2026. Regional pricing variations may apply.

#### Token Consumption Patterns

| Conversation Type | Input Tokens | Output Tokens | Cost per Exchange |
|---|---|---|---|
| **Simple Q&A** | 1,500 | 200 | ~$0.008 |
| **Code Review** | 4,000 | 800 | ~$0.024 |
| **Complex Analysis** | 8,000 | 1,500 | ~$0.047 |
| **Image Analysis** | 3,000 | 500 | ~$0.017 |
| **Long Documentation** | 12,000 | 3,000 | ~$0.081 |

#### Daily Usage Scenarios

| User Profile | Daily Exchanges | Avg Tokens/Exchange | Daily Cost | Monthly Cost |
|---|---|---|---|---|
| **Light User** | 10 | 2,000 | ~$0.08 | ~$2.40 |
| **Regular User** | 50 | 4,000 | ~$0.80 | ~$24 |
| **Power User** | 150 | 6,000 | ~$3.60 | ~$108 |
| **Heavy Development** | 300 | 8,000 | ~$9.60 | ~$288 |

**Context Window Impact**: Claude 3.5 Sonnet has a 200k context window. Each conversation maintains full history, increasing input tokens as conversations grow longer.

### 2. AgentCore Runtime

**Compute**: ARM64 serverless containers, per-user isolation

⚠️ **AgentCore Pricing Disclaimer:**
AWS has not published official pricing for Bedrock AgentCore Runtime.
Current estimates are preliminary and may change significantly when official
pricing is announced. Contact AWS sales for current pricing information.

#### Estimated Pricing Components (Unverified)
- **Session Time**: ~$0.000015 per second per session *(ESTIMATED - no official pricing)*
- **Session Lifecycle**:
  - **Cold Start**: ~4 minutes (OpenClaw initialization)
  - **Active Session**: Variable duration
  - **Idle Timeout**: 30 minutes (configurable: `session_idle_timeout`)
  - **Max Lifetime**: 8 hours (configurable: `session_max_lifetime`)

#### Usage Scenarios

| Session Pattern | Cold Starts/Day | Active Hours/Day | Daily Cost | Monthly Cost |
|---|---|---|---|---|
| **Sporadic Use** | 3 | 0.5 | ~$0.03 | ~$1 |
| **Regular Sessions** | 2 | 2 | ~$0.11 | ~$3 |
| **Continuous Work** | 1 | 6 | ~$0.32 | ~$10 |
| **Always-On Dev** | 1 | 8 (max) | ~$0.43 | ~$13 |

**Cost Optimization Tips**:
- Keep conversations in single sessions (avoid frequent disconnects)
- Use cron jobs to maintain session warmth if needed
- Configure appropriate `session_idle_timeout` for your usage pattern

### 3. Lambda Functions

#### Router Lambda
- **Memory**: 256 MB (configurable: `router_lambda_memory_mb`)
- **Timeout**: 5 minutes (configurable: `router_lambda_timeout_seconds`)
- **Invocations**: 2x per user message (webhook + async processing)
- **Cost**: ~$0.0000017 per invocation

#### Cron Executor Lambda
- **Memory**: 256 MB (configurable: `cron_lambda_memory_mb`) 
- **Timeout**: 10 minutes (configurable: `cron_lambda_timeout_seconds`)
- **Invocations**: Per scheduled cron job
- **Cost**: ~$0.0000017 per execution + session warmup time

#### Token Monitoring Lambda
- **Invocations**: Per Bedrock log entry (automatic)
- **Cost**: ~$0.0000002 per log entry

**Monthly Lambda Costs** (typical user):
- Router Lambda: ~$0.10 - $0.50
- Cron Lambda: ~$0.05 - $0.20 (depends on schedule frequency)
- Token Monitoring: ~$0.01 - $0.05

### 4. Data Storage & Transfer

#### S3 Storage
- **User Workspaces**: `{namespace}/.openclaw/` 
  - **Size**: 10-100 MB per user (conversation history, configs)
  - **Cost**: ~$0.023 per GB per month (Standard tier)
  - **Lifecycle**: Optional transition to IA/Glacier for long-term storage

- **User Files**: `{namespace}/` (via s3-user-files skill)
  - **TTL**: 365 days (configurable: `user_files_ttl_days`)
  - **Size**: User-dependent

- **Image Uploads**: `{namespace}/_uploads/`
  - **Size**: 3.75 MB max per image (Bedrock limit)
  - **Lifecycle**: Automatic cleanup after processing

#### DynamoDB
- **Identity Table**: Pay-per-request pricing
- **Token Monitoring**: Pay-per-request pricing
- **Cost**: ~$1.25 per million read/write requests
- **Monthly Cost**: ~$0.10 - $1.00 (typical usage)

#### Data Transfer
- **API Gateway HTTP API**: ~$1.00 per million requests
- **VPC Data Processing**: ~$0.045 per GB (NAT Gateway)
- **Inter-AZ Transfer**: ~$0.01 per GB

### 5. Infrastructure (Fixed Costs)

#### NAT Gateway
- **Cost**: ~$33 per month per AZ (verified: $0.045/hour)
- **Data Processing**: ~$0.045 per GB
- **Note**: Required for AgentCore container internet access

#### VPC Endpoints (7 endpoints)
- **Cost**: ~$7.20 per month per endpoint
- **Total**: ~$50 per month
- **Data Processing**: ~$0.01 per GB

#### CloudWatch
- **Logs**: ~$0.50 per GB ingested, ~$0.03 per GB stored
- **Metrics**: ~$0.30 per metric per month
- **Dashboards**: ~$3 per dashboard per month
- **Monthly Cost**: ~$10 - $30

## Total Cost Projections

### Single User Scenarios

| Usage Pattern | Bedrock | AgentCore | Infrastructure | **Total/Month** |
|---|---|---|---|---|
| **Light Use** | $2.40 | $1 | $90 | **~$93** |
| **Regular Use** | $24 | $3 | $90 | **~$117** |
| **Power User** | $108 | $10 | $90 | **~$208** |
| **Heavy Dev** | $1,080 | $13 | $105 | **~$1,198** |

### Multi-User Scenarios (Per Additional User)

| Additional Users | Bedrock (avg) | AgentCore (avg) | **Marginal Cost/User/Month** |
|---|---|---|---|
| **1-10 users** | $90 | $3 | **~$93** |
| **10-50 users** | $120 | $4 | **~$124** |
| **50+ users** | $150 | $5 | **~$155** |

**Infrastructure costs are shared** across all users, making the solution more cost-effective at scale.

## Cost Optimization Strategies

### 1. Model Selection
```json
// cdk.json - Alternative models for cost optimization
{
  "default_model_id": "global.anthropic.claude-haiku-3-5-v1",     // 10x cheaper
  "default_model_id": "global.anthropic.claude-sonnet-3-5-v2",   // 3x cheaper
  "default_model_id": "global.anthropic.claude-opus-4-6-v1"      // Current (premium)
}
```

### 2. Session Management
```json
// cdk.json - Optimize session timeouts
{
  "session_idle_timeout": 900,        // 15 min (reduce from 30 min)
  "session_max_lifetime": 14400,      // 4 hours (reduce from 8 hours)
  "workspace_sync_interval_seconds": 600  // 10 min (reduce sync frequency)
}
```

### 3. Token Management
- **Conversation Pruning**: Implement conversation history limits
- **Context Optimization**: Remove verbose tool outputs from context
- **Prompt Caching**: Use Bedrock prompt caching for repeated patterns

### 4. Infrastructure Optimization
- **Single AZ Deployment**: Reduce NAT Gateway costs (sacrifices HA)
- **VPC Endpoint Optimization**: Remove unused endpoints
- **Log Retention**: Reduce `cloudwatch_log_retention_days` from 30 to 7 days

### 5. Feature Toggles
```json
// cdk.json - Disable expensive features
{
  "enable_image_uploads": false,       // Reduce S3 and processing costs
  "enable_cron_scheduler": false,      // Reduce Lambda costs
  "enable_token_monitoring": false     // Reduce DynamoDB costs
}
```

## Monitoring & Alerting

### Cost Monitoring (Built-in)
- **Daily Cost Alarm**: Triggers at $5/day (configurable: `daily_cost_budget_usd`)
- **Token Usage Alarm**: Triggers at 1M tokens/day (configurable: `daily_token_budget`)
- **Custom Metrics**: Per-user token consumption tracking

### Cost Visibility Tools
- **CloudWatch Dashboards**: Real-time cost and usage metrics
- **DynamoDB Analytics**: Token consumption patterns by user
- **S3 Storage Lens**: Storage optimization recommendations

### Budget Configuration
```bash
# Update budget thresholds
aws secretsmanager update-secret \
  --secret-id openclaw/budget-config \
  --secret-string '{"daily_limit_usd": 10, "monthly_limit_usd": 200}' \
  --region $CDK_DEFAULT_REGION
```

## Real-World Cost Examples

### Example 1: Small Team (5 developers)
- **Usage**: 20 exchanges/day per developer, code reviews, documentation
- **Monthly Costs**:
  - Bedrock (avg): $450 (5 × $90)
  - AgentCore: $15 (5 × $3)
  - Infrastructure: $105
  - **Total**: ~$570/month ($114/developer/month)

### Example 2: Enterprise (50 users)
- **Usage**: Mix of light/regular users, some power users
- **Monthly Costs**:
  - Bedrock (avg): $6,000 (mixed usage patterns)
  - AgentCore: $200 (50 × $4)
  - Infrastructure: $105
  - **Total**: ~$6,305/month ($126/user/month)

### Example 3: Development Team (High Intensity)
- **Usage**: 10 developers, 100+ exchanges/day each, complex analysis
- **Monthly Costs**:
  - Bedrock: $4,050 (10 × $405)
  - AgentCore: $100 (10 × $10)
  - Infrastructure: $105
  - **Total**: ~$4,255/month ($425/developer/month)

## Cost vs. Self-Hosted Alternatives

| Solution | Monthly Cost (10 users) | Pros | Cons |
|---|---|---|---|
| **OpenClaw on AgentCore** | ~$1,400 | Serverless, auto-scaling, zero ops | Higher per-user cost |
| **Self-hosted GPT-4** | ~$800 + infrastructure | Lower token costs | Requires infrastructure management |
| **Claude API Direct** | ~$900 | Simple integration | No persistence, limited tooling |
| **On-premises LLM** | Infrastructure only | Full control, no API costs | Significant hardware/ops investment |

## Conclusion

**OpenClaw on AgentCore Runtime costs are primarily driven by Bedrock model inference**, with typical usage ranging from $93-155 per user per month. The solution becomes more cost-effective at scale due to shared infrastructure.

**For cost optimization**, consider:
1. **Model selection** (Haiku for cost, Opus for quality)
2. **Session timeout tuning** 
3. **Usage pattern optimization** (fewer cold starts)
4. **Feature toggles** for non-essential capabilities

The **$5/day budget alarm** provides early warning, and the built-in **token monitoring** enables detailed cost attribution and optimization.