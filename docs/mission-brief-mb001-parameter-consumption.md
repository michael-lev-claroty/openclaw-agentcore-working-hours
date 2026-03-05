# Mission Brief MB-001: Parameter Consumption Implementation

**Priority:** P0 Critical  
**Effort:** High (3-5 days)  
**Risk:** High - Core functionality blocker  
**Owner:** Backend Engineer  

## Objective

Implement SSM parameter reading in Router and Cron Lambda functions to make working hours automation functional. Currently, the working hours controller sets SSM parameters but no services consume them to adjust behavior.

## Background

The working hours automation system is architecturally complete but non-functional because infrastructure components don't read the SSM parameters that control their behavior. This is the critical missing link that prevents the 47-65% cost savings from being realized.

## Success Criteria (100% Complete When...)

✅ **Router Lambda reads session timeouts**
- [ ] Router reads `/openclaw/config/session_idle_timeout` from SSM
- [ ] Router reads `/openclaw/config/session_max_lifetime` from SSM  
- [ ] Router applies timeouts when invoking AgentCore runtime
- [ ] Timeouts change correctly based on working hours schedule

✅ **Cron Lambda respects scheduling parameters**
- [ ] Cron executor reads `/openclaw/config/enable_cron_scheduler` from SSM
- [ ] Cron jobs are disabled when parameter is `false`
- [ ] Cron respects emergency mode parameters

✅ **Feature toggles work**
- [ ] Image upload functionality checks `/openclaw/config/enable_image_uploads`
- [ ] Emergency mode affects available features via `/openclaw/config/emergency_mode_only`

✅ **Parameter caching implemented**
- [ ] SSM parameters cached for 5 minutes to avoid API throttling
- [ ] Cache invalidation on parameter change events
- [ ] Graceful fallbacks if SSM is unavailable

## Technical Approach

### Phase 1: Router Lambda Session Timeouts
```python
# In lambda/router/index.py
def get_infrastructure_config():
    """Get current infrastructure configuration from SSM with caching"""
    # Implementation: Cache for 5 min, handle failures gracefully
    
def invoke_agentcore_with_timeouts(runtime_arn, payload, config):
    """Apply working hours timeouts to AgentCore invocation"""
    # Use config['session_idle_timeout'] and config['session_max_lifetime']
```

### Phase 2: Feature Toggle Integration  
```python
# In lambda/router/index.py
def should_process_images(config):
    """Check if image processing is enabled based on working hours"""
    return config.get('enable_image_uploads', 'true').lower() == 'true'
```

### Phase 3: Cron Scheduling Control
```python
# In lambda/cron/index.py  
def is_cron_enabled(config):
    """Check if cron scheduling is enabled"""
    return config.get('enable_cron_scheduler', 'true').lower() == 'true'
```

## Acceptance Tests

### Test 1: Session Timeout Changes
```python
def test_session_timeout_during_off_hours():
    # Set working hours controller to minimal mode
    # Verify Router uses 10-minute timeout
    # Verify AgentCore sessions terminate after 10 minutes
    assert session_timeout == 600  # 10 minutes
```

### Test 2: Feature Toggle Response  
```python
def test_image_uploads_disabled_off_hours():
    # Set enable_image_uploads = false
    # Send image to Router
    # Verify image is rejected with appropriate message
    assert image_processing_disabled == True
```

### Test 3: Emergency Mode Override
```python
def test_emergency_override_restores_features():
    # Trigger emergency override
    # Verify all features re-enabled within 2 minutes
    assert emergency_mode_active == False
    assert all_features_enabled == True
```

## Implementation Files

**Primary:**
- `lambda/router/index.py` — Add SSM parameter reading and timeout application
- `lambda/cron/index.py` — Add cron enablement checks
- `bridge/agentcore-proxy.js` — Add feature toggle checks for image processing

**Supporting:**
- `lambda/router/ssm_config.py` — New module for SSM parameter management with caching
- `lambda/router/test_ssm_integration.py` — New test file for parameter integration

## Risks & Mitigations

**Risk:** SSM API throttling under high load  
**Mitigation:** Implement 5-minute caching with exponential backoff

**Risk:** Parameter changes not reflected immediately  
**Mitigation:** Document 5-minute propagation delay, add manual cache refresh endpoint

**Risk:** Services fail if SSM unavailable  
**Mitigation:** Graceful fallbacks to default values, health check alerts

## Dependencies

- Working Hours Controller Lambda (✅ Complete)
- SSM Parameters created by CDK stack (✅ Complete)  
- AgentCore Runtime timeout configuration support (❓ Verify)

## Definition of Done

- [ ] Router Lambda reads and applies session timeouts from SSM
- [ ] Cron Lambda respects enable/disable parameters  
- [ ] Image processing toggles based on SSM parameters
- [ ] Parameter caching implemented with 5-minute TTL
- [ ] Unit tests cover all parameter reading scenarios
- [ ] Integration test validates end-to-end timeout changes
- [ ] Emergency override restores full functionality within 2 minutes
- [ ] Documentation updated with parameter consumption flow