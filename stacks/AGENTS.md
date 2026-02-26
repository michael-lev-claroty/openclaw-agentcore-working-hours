# CDK INFRASTRUCTURE STACKS

CDK v2 infrastructure for OpenClaw AgentCore Runtime — 7 Python stacks with dependency ordering.

## STRUCTURE

```
stacks/
├── __init__.py           # Helper: RetentionDays enum converter
├── vpc_stack.py          # VPC, subnets, NAT, 7 VPC endpoints, flow logs
├── security_stack.py     # KMS CMK, Secrets Manager, Cognito, CloudTrail
├── agentcore_stack.py    # Runtime, WorkloadIdentity, ECR, S3, IAM
├── router_stack.py       # Router Lambda + API Gateway + DynamoDB identity
├── observability_stack.py # Dashboards, alarms, Bedrock logging
├── token_monitoring_stack.py # DynamoDB + Lambda processor + analytics
└── cron_stack.py         # EventBridge Scheduler + Cron executor + IAM
```

## WHERE TO LOOK

| Task | Stack | Key Resources |
|------|-------|---------------|
| **Network changes** | `vpc_stack.py` | VPC, subnets, NAT Gateway, 7 VPC endpoints |
| **Security config** | `security_stack.py` | KMS CMK, 7 Secrets Manager secrets, Cognito |
| **AgentCore setup** | `agentcore_stack.py` | CfnRuntime, CfnRuntimeEndpoint, ECR, S3 |
| **API Gateway** | `router_stack.py` | HTTP API, Lambda, DynamoDB identity table |
| **Monitoring** | `observability_stack.py` | CloudWatch dashboards, SNS alarms |
| **Token analytics** | `token_monitoring_stack.py` | DynamoDB analytics + processor Lambda |
| **Cron scheduling** | `cron_stack.py` | EventBridge Scheduler group + executor |

## CONVENTIONS

**Stack Dependencies:**
- Security + VPC → AgentCore → Router + Cron + Observability + TokenMonitoring
- Cross-stack refs use string ARNs + `add_to_policy()` (no `grant_*()` cyclic deps)

**Resource Naming:**
- Stack classes: `OpenClaw{Purpose}` (OpenClawVpc, OpenClawAgentCore)
- AgentCore resources: `^[a-zA-Z][a-zA-Z0-9_]{0,47}$` (underscores, not hyphens)

**Configuration:**
- All parameters from `cdk.json` context (not env vars or hardcoded values)
- RetentionDays uses enum helper: `retention_days_from_int()` from `__init__.py`
- Account/region fall back to `CDK_DEFAULT_*` env vars if empty in context

**VPC Endpoints:**
- 7 endpoints for private subnet AWS service access
- `bedrock-agentcore-runtime` endpoint omitted in unsupported regions

## ANTI-PATTERNS

**Never:**
- Use `grant_*()` methods between stacks (creates cyclic dependencies)
- Hardcode account/region in stack code (use context or CDK_DEFAULT_*)
- Pass `logs.RetentionDays` as int (use enum helper from `__init__.py`)
- Create AgentCore resource names with hyphens (violates naming regex)

**Stack-Specific:**
- **VPC**: Don't create VPC endpoints in unsupported regions
- **Security**: Don't store secrets in code (Secrets Manager placeholders only)
- **AgentCore**: Don't forget `agent_runtime_version` sync on CfnRuntimeEndpoint
- **Router**: Don't create DynamoDB without proper GSI design for identity lookups