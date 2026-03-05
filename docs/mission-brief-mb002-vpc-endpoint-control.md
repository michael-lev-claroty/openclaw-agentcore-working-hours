# Mission Brief MB-002: VPC Endpoint Dynamic Control

**Priority:** P0 Critical  
**Effort:** Medium (2-3 days)  
**Risk:** Medium - Infrastructure complexity  
**Owner:** Infrastructure Engineer  

## Objective

Implement dynamic VPC endpoint management to enable/disable endpoints based on working hours schedule. This is critical for achieving the projected 47-65% cost savings by reducing VPC endpoint costs during off-hours.

## Background

The working hours controller sets `vpc_endpoints_enabled` parameter (`all`, `essential`, `minimal`) but no infrastructure actually enables/disables VPC endpoints. VPC endpoints cost ~$0.01/hour each, so disabling non-essential endpoints saves ~$16/month per endpoint during off-hours.

## Success Criteria (100% Complete When...)

✅ **VPC Endpoint Discovery**
- [ ] Working hours controller can identify all VPC endpoints in the VPC
- [ ] Endpoints categorized as `essential`, `standard`, or `minimal`
- [ ] Service mapping documented (S3=essential, CloudWatch=standard, etc.)

✅ **Dynamic Endpoint Management** 
- [ ] Controller can disable non-essential VPC endpoints programmatically
- [ ] Controller can re-enable VPC endpoints for business hours
- [ ] State tracking prevents duplicate enable/disable operations

✅ **Service Classification**
- [ ] **Essential** (always enabled): S3 Gateway, Secrets Manager, Bedrock
- [ ] **Standard** (business hours only): CloudWatch, STS, DynamoDB  
- [ ] **Minimal** (emergency only): ECR, ECS, Lambda (if used)

✅ **Graceful Degradation**
- [ ] Services handle missing VPC endpoints gracefully
- [ ] Fallback to public internet when endpoints unavailable
- [ ] No service failures during endpoint transitions

## Technical Approach

### Phase 1: VPC Endpoint Discovery
```python
# In lambda/working_hours_controller/index.py
def get_vpc_endpoints(vpc_id):
    """Discover and categorize VPC endpoints"""
    response = ec2.describe_vpc_endpoints(
        Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}]
    )
    
    endpoints = {
        'essential': [],   # S3, Secrets Manager, Bedrock
        'standard': [],    # CloudWatch, STS, DynamoDB
        'minimal': []      # ECR, ECS, Lambda
    }
    # Categorize by service name
    return endpoints
```

### Phase 2: Endpoint State Management
```python
def disable_non_essential_vpc_endpoints():
    """Disable VPC endpoints except essential ones"""
    endpoints = get_vpc_endpoints(os.environ['VPC_ID'])
    
    # Get current VPC mode from SSM
    vpc_mode = get_infrastructure_parameter('vpc_endpoints_enabled')
    
    if vpc_mode == 'minimal':
        disable_endpoints(endpoints['standard'] + endpoints['minimal'])
    elif vpc_mode == 'essential':  
        disable_endpoints(endpoints['minimal'])
    # 'all' mode enables everything
```

### Phase 3: Safe Transitions
```python
def transition_vpc_endpoints(from_mode, to_mode):
    """Safely transition between VPC endpoint configurations"""
    # Always enable before disable to prevent service disruption
    # Add health checks after transitions
    # Record transition metrics
```

## Service Classification Matrix

| Service | Category | Always On | Business Hours | Off Hours | Emergency |
|---------|----------|-----------|----------------|-----------|-----------|
| S3 Gateway | Essential | ✅ | ✅ | ✅ | ✅ |
| Secrets Manager | Essential | ✅ | ✅ | ✅ | ✅ |
| Bedrock | Essential | ✅ | ✅ | ✅ | ✅ |
| CloudWatch | Standard | ✅ | ✅ | ❌ | ✅ |
| STS | Standard | ✅ | ✅ | ❌ | ✅ |
| DynamoDB | Standard | ✅ | ✅ | ❌ | ✅ |
| ECR | Minimal | ✅ | ✅ | ❌ | ❌ |
| ECS | Minimal | ✅ | ✅ | ❌ | ❌ |

## Cost Impact Analysis

| Mode | Active Endpoints | Monthly Cost | Savings vs All |
|------|------------------|--------------|----------------|
| **All** (Business) | 7 endpoints | $50/month | Baseline |
| **Essential** (Off-hours) | 3 endpoints | $22/month | $28/month |
| **Minimal** (Weekend) | 3 endpoints | $22/month | $28/month |

**Annual Savings:** $336/year from VPC endpoint management alone

## Acceptance Tests

### Test 1: Endpoint Transition  
```python
def test_business_to_off_hours_transition():
    # Start in business hours (all endpoints enabled)
    # Trigger off-hours mode
    # Verify only essential endpoints remain
    # Verify services still function
    assert len(active_endpoints) == 3
    assert s3_access_works == True
    assert bedrock_access_works == True
```

### Test 2: Emergency Override
```python  
def test_emergency_override_enables_endpoints():
    # Start in minimal mode
    # Trigger emergency override
    # Verify all endpoints enabled within 2 minutes
    assert emergency_override_time < 120  # seconds
    assert len(active_endpoints) == 7
```

### Test 3: Service Graceful Degradation
```python
def test_cloudwatch_graceful_degradation():
    # Disable CloudWatch VPC endpoint
    # Verify services still log to CloudWatch via internet
    # Verify no service failures
    assert cloudwatch_logs_working == True
    assert service_health == "healthy"
```

## Implementation Files

**Primary:**
- `lambda/working_hours_controller/index.py` — Add VPC endpoint management functions
- `stacks/working_hours_stack.py` — Add EC2 VPC endpoint permissions

**Supporting:**
- `lambda/working_hours_controller/vpc_manager.py` — New module for endpoint management
- `lambda/working_hours_controller/test_vpc_endpoints.py` — New test file

## Risks & Mitigations

**Risk:** Service failures during endpoint transitions  
**Mitigation:** Always enable before disable, health checks after changes

**Risk:** VPC endpoint recreation costs time  
**Mitigation:** Use route table modifications instead of endpoint deletion

**Risk:** Insufficient IAM permissions for endpoint management  
**Mitigation:** Test in staging, add comprehensive EC2 VPC permissions

## Dependencies

- VPC stack with existing VPC endpoints (✅ Complete)
- Working hours controller with EC2 permissions (❓ Needs endpoint permissions)
- Service resilience to VPC endpoint changes (❓ Needs validation)

## Definition of Done

- [ ] VPC endpoints categorized by service criticality
- [ ] Dynamic enable/disable functionality implemented
- [ ] Route table modifications working (not endpoint deletion/creation)
- [ ] All services handle missing VPC endpoints gracefully
- [ ] Cost savings verified: $28/month from endpoint management
- [ ] Emergency override re-enables all endpoints within 2 minutes  
- [ ] Health checks validate service functionality after transitions
- [ ] CloudWatch metrics track endpoint state changes
- [ ] Documentation updated with VPC endpoint management flow