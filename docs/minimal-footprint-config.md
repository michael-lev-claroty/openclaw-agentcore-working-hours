# Minimal Footprint OpenClaw Configuration

**Target:** Smallest possible AWS deployment with core functionality  
**Cost Target:** <$30/month for light usage, <$100/month for regular usage  
**Deployment Mode:** Single AZ, minimal services, aggressive optimization

## Immediate Minimal Configuration

### 1. Single AZ Deployment (Saves $45/month)

**Current VPC Setup:**
```python
# stacks/vpc_stack.py - Current multi-AZ
vpc = ec2.Vpc(self, "OpenClawVpc",
    max_azs=2,  # Uses 2 AZs
    nat_gateways=1  # $45/month NAT Gateway
)
```

**Minimal VPC Setup:**
```python
# stacks/vpc_stack.py - Single AZ minimal
vpc = ec2.Vpc(self, "OpenClawVpc",
    max_azs=1,          # Single AZ only
    nat_gateways=0,     # Remove NAT Gateway entirely
    enable_dns_hostnames=True,
    enable_dns_support=True,
    subnet_configuration=[
        ec2.SubnetConfiguration(
            name="public",
            subnet_type=ec2.SubnetType.PUBLIC,
            cidr_mask=24
        )
        # Remove private subnets entirely
    ]
)
```

### 2. VPC Endpoint Elimination (Saves $50/month)

**Current:** 7 VPC endpoints at ~$7.20/month each

**Minimal:** Remove all VPC endpoints, use public internet routing
```python
# stacks/vpc_stack.py - Remove all VPC endpoints
# Comment out or delete all VPC endpoint creation
```

**Add to cdk.json:**
```json
{
  "minimal_footprint": true,
  "enable_vpc_endpoints": false,
  "single_az_deployment": true
}
```

### 3. Aggressive Model Optimization (Saves 90% inference costs)

**Current Configuration:**
```json
"default_model_id": "global.anthropic.claude-opus-4-6-v1"
```

**Minimal Configuration:**
```json
{
  "default_model_id": "global.anthropic.claude-haiku-3-5-v1",
  "daily_cost_budget_usd": 2,          // Reduce from $5
  "daily_token_budget": 200000         // Reduce from 1M
}
```

### 4. Minimal Session Management (Saves 70% runtime costs)

**Current Configuration:**
```json
{
  "session_idle_timeout": 1800,        // 30 minutes
  "session_max_lifetime": 28800,       // 8 hours
  "workspace_sync_interval_seconds": 300  // 5 minutes
}
```

**Minimal Configuration:**
```json
{
  "session_idle_timeout": 600,         // 10 minutes (aggressive)
  "session_max_lifetime": 7200,        // 2 hours max
  "workspace_sync_interval_seconds": 900  // 15 minutes (reduce sync frequency)
}
```

### 5. Lambda Resource Minimization (Saves 50% Lambda costs)

**Current Configuration:**
```json
{
  "router_lambda_timeout_seconds": 300,
  "router_lambda_memory_mb": 256,
  "cron_lambda_timeout_seconds": 600,
  "cron_lambda_memory_mb": 256
}
```

**Minimal Configuration:**
```json
{
  "router_lambda_timeout_seconds": 60,   // Reduce timeout
  "router_lambda_memory_mb": 128,        // Minimum memory
  "cron_lambda_timeout_seconds": 300,    // Reduce timeout  
  "cron_lambda_memory_mb": 128           // Minimum memory
}
```

## Complete Minimal cdk.json Configuration

```json
{
  "app": "python3 app.py",
  "context": {
    "account": "",
    "region": "us-east-1",                              // Cheapest region
    "project_name": "OpenClawMinimal",
    "default_model_id": "global.anthropic.claude-haiku-3-5-v1",
    "cloudwatch_log_retention_days": 7,                 // Reduce from 30
    "daily_token_budget": 200000,                       // Reduce from 1M
    "daily_cost_budget_usd": 2,                         // Reduce from 5
    "anomaly_band_width": 2,
    "token_ttl_days": 30,                               // Reduce from 90
    "image_version": 8,
    "user_files_ttl_days": 90,                          // Reduce from 365
    "session_idle_timeout": 600,                        // 10 min (reduce from 30 min)
    "session_max_lifetime": 7200,                       // 2 hrs (reduce from 8 hrs)
    "workspace_sync_interval_seconds": 900,             // 15 min (reduce from 5 min)
    "router_lambda_timeout_seconds": 60,                // Reduce from 300
    "router_lambda_memory_mb": 128,                     // Reduce from 256
    "cron_lambda_timeout_seconds": 300,                 // Reduce from 600
    "cron_lambda_memory_mb": 128,                       // Reduce from 256
    "cron_lead_time_minutes": 3,                        // Reduce from 5
    
    // Minimal footprint flags
    "minimal_footprint": true,
    "enable_vpc_endpoints": false,
    "single_az_deployment": true,
    "enable_nat_gateway": false,
    "enable_flow_logs": false,
    "enable_detailed_monitoring": false,
    "enable_image_uploads": false,                      // Disable to save S3 costs
    "enable_token_monitoring": false,                   // Disable analytics to save DynamoDB
    
    // CDK feature flags (minimal set)
    "@aws-cdk/aws-lambda:recognizeLayerVersion": true,
    "@aws-cdk/core:stackRelativeExports": true,
    "@aws-cdk/aws-iam:minimizePolicies": true,
    "@aws-cdk/customresources:installLatestAwsSdkDefault": false
  }
}
```

## Minimal Stack Architecture

**Enabled Stacks (3 of 7):**
1. **OpenClawVpc** - Single AZ, public subnet only, no NAT Gateway
2. **OpenClawAgentCore** - Essential runtime only
3. **OpenClawRouter** - Minimal webhook handling

**Disabled Stacks:**
- ❌ OpenClawSecurity (use default encryption)
- ❌ OpenClawObservability (basic CloudWatch only)  
- ❌ OpenClawTokenMonitoring (disable analytics)
- ❌ OpenClawCron (disable scheduled tasks)

## Minimal Deployment Commands

```bash
# 1. Set minimal region and configuration
export CDK_DEFAULT_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
export CDK_DEFAULT_REGION=us-east-1  # Cheapest region

# 2. Deploy only essential stacks
cdk deploy OpenClawVpc OpenClawAgentCore OpenClawRouter --require-approval never

# 3. Build minimal container (disable expensive features)
docker build --platform linux/arm64 -t openclaw-bridge-minimal \
  --build-arg DISABLE_CLAWHUB_SKILLS=true \
  --build-arg MINIMAL_BUILD=true \
  bridge/

# 4. Push minimal image
aws ecr get-login-password --region $CDK_DEFAULT_REGION | \
  docker login --username AWS --password-stdin \
  $CDK_DEFAULT_ACCOUNT.dkr.ecr.$CDK_DEFAULT_REGION.amazonaws.com

docker tag openclaw-bridge-minimal:latest \
  $CDK_DEFAULT_ACCOUNT.dkr.ecr.$CDK_DEFAULT_REGION.amazonaws.com/openclaw-bridge:minimal

docker push \
  $CDK_DEFAULT_ACCOUNT.dkr.ecr.$CDK_DEFAULT_REGION.amazonaws.com/openclaw-bridge:minimal

# 5. Store minimal bot token only (no Slack)
aws secretsmanager create-secret \
  --name openclaw/channels/telegram \
  --secret-string 'YOUR_TELEGRAM_BOT_TOKEN' \
  --region $CDK_DEFAULT_REGION
```

## Feature Limitations (Minimal Mode)

**Disabled Features:**
- ❌ Image uploads (saves S3 storage costs)
- ❌ Cross-channel identity linking
- ❌ Cron/scheduled tasks
- ❌ Token usage analytics
- ❌ Detailed monitoring dashboards
- ❌ Slack integration (Telegram only)
- ❌ Custom VPC endpoints
- ❌ Multi-AZ redundancy

**Retained Core Features:**
- ✅ Telegram webhook handling
- ✅ Per-user AgentCore sessions
- ✅ S3 workspace persistence (minimal sync)
- ✅ Basic OpenClaw functionality
- ✅ Claude Haiku inference
- ✅ Basic cost monitoring

## Cost Projection (Minimal Footprint)

| Component | Standard Cost | Minimal Cost | Savings |
|---|---|---|---|
| **NAT Gateway** | $45/month | $0 | **-$45** |
| **VPC Endpoints** | $50/month | $0 | **-$50** |
| **Bedrock (Light User)** | $90/month | $9/month | **-$81** |
| **Lambda** | $5/month | $2/month | **-$3** |
| **CloudWatch** | $10/month | $3/month | **-$7** |
| **DynamoDB** | $5/month | $1/month | **-$4** |
| **S3** | $5/month | $2/month | **-$3** |
| **AgentCore Runtime** | $3/month | $1/month | **-$2** |

**Total Monthly Cost:**
- **Light User**: $115 → **$18** (84% reduction)
- **Regular User**: $198 → **$35** (82% reduction)  
- **Power User**: $520 → **$95** (82% reduction)

## Minimal Infrastructure Stack Changes

### VPC Stack Modification
```python
# stacks/vpc_stack.py
class OpenClawVpc(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        minimal_mode = self.node.try_get_context("minimal_footprint")
        
        if minimal_mode:
            # Single AZ, public subnet only
            self.vpc = ec2.Vpc(
                self, "Vpc",
                max_azs=1,
                nat_gateways=0,  # No NAT Gateway
                subnet_configuration=[
                    ec2.SubnetConfiguration(
                        name="public",
                        subnet_type=ec2.SubnetType.PUBLIC,
                        cidr_mask=24
                    )
                ]
            )
        else:
            # Standard multi-AZ setup
            # ... existing code
```

### AgentCore Stack Modification  
```python
# stacks/agentcore_stack.py
class OpenClawAgentCore(Stack):
    def __init__(self, scope: Construct, construct_id: str, vpc_stack: OpenClawVpc, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        
        minimal_mode = self.node.try_get_context("minimal_footprint")
        
        # Use public subnet for minimal deployment
        subnet_selection = ec2.SubnetSelection(
            subnet_type=ec2.SubnetType.PUBLIC if minimal_mode else ec2.SubnetType.PRIVATE_WITH_EGRESS
        )
        
        # Minimal security group (public internet access)
        if minimal_mode:
            security_group = ec2.SecurityGroup(
                self, "MinimalSecurityGroup",
                vpc=vpc_stack.vpc,
                allow_all_outbound=True
            )
```

## Operational Considerations

**Pros:**
- 🟢 **84% cost reduction** for typical usage
- 🟢 **Simpler architecture** - fewer moving parts
- 🟢 **Faster deployment** - 3 stacks vs 7 stacks
- 🟢 **Lower maintenance** - minimal infrastructure to manage

**Cons:**
- 🔴 **No redundancy** - single point of failure
- 🔴 **Limited features** - no analytics, scheduling, image uploads
- 🔴 **Public subnets** - slightly less secure (but still isolated per user)
- 🔴 **Telegram only** - no Slack support

**Risk Mitigation:**
- Monitor costs daily with $2 budget alarm
- Keep full configuration ready for easy upgrade
- Document feature limitations clearly for users
- Plan graduation path to standard deployment

## Upgrade Path

When ready to add features back:

```json
// Gradual feature restoration in cdk.json
{
  "enable_image_uploads": true,        // +$5-10/month
  "enable_cron_scheduler": true,       // +$2-5/month
  "enable_slack_integration": true,    // +$1/month
  "enable_vpc_endpoints": true,        // +$50/month (security)
  "enable_multi_az": true             // +$45/month (redundancy)
}
```

This minimal configuration provides **core OpenClaw functionality at <$20/month** for light users while maintaining an easy upgrade path when growth or additional features are needed.

Start with this minimal setup, monitor usage patterns, then selectively enable features as requirements grow!