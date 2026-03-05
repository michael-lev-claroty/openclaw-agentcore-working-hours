# Mission Brief MB-005: Operational Monitoring Dashboard

**Priority:** P2 Medium  
**Effort:** Low (1-2 days)  
**Risk:** Low - Operational visibility  
**Owner:** Platform Engineer  

## Objective

Create comprehensive CloudWatch dashboard and alarms for working hours automation system to provide operational visibility, cost tracking, and early warning of issues.

## Background

Currently, working hours automation runs "blind" with only basic CloudWatch metrics. Operations teams need visibility into schedule transitions, cost savings, emergency overrides, and system health to manage the production system effectively.

## Success Criteria (100% Complete When...)

✅ **Working Hours Dashboard**
- [ ] Real-time infrastructure state visualization
- [ ] Schedule transition timeline with success/failure indicators  
- [ ] Cost savings tracking vs baseline
- [ ] Emergency override usage and frequency

✅ **Alerting System**
- [ ] Schedule transition failures trigger alerts
- [ ] Emergency override usage exceeds thresholds → alert  
- [ ] Cost savings below expected → alert
- [ ] Controller Lambda errors → immediate alert

✅ **Operational Metrics**
- [ ] Infrastructure state changes tracked over time
- [ ] Parameter propagation delays measured
- [ ] VPC endpoint transition success rates
- [ ] Emergency response times

✅ **Cost Tracking**
- [ ] Hourly infrastructure cost estimates
- [ ] Monthly savings projections vs actual
- [ ] Cost breakdown by component (VPC endpoints, sessions, etc.)
- [ ] ROI tracking for working hours automation

## Dashboard Specifications

### 1. Executive Summary Panel
```json
{
  "widgets": [
    {
      "type": "metric",
      "properties": {
        "title": "Monthly Cost Savings",
        "metrics": [
          ["OpenClaw/WorkingHours", "EstimatedMonthlySavings"],
          ["OpenClaw/WorkingHours", "ActualMonthlySavings"]
        ]
      }
    },
    {
      "type": "number", 
      "properties": {
        "title": "Current Infrastructure State",
        "metrics": [["OpenClaw/WorkingHours", "InfrastructureState"]]
      }
    }
  ]
}
```

### 2. Schedule Operations Panel
- **Schedule Transition Timeline** — Success/failure of each schedule change
- **Current Mode Indicator** — Business/Off-hours/Weekend/Emergency  
- **Next Transition Countdown** — Time until next scheduled change
- **Parameter Propagation Time** — How long changes take to apply

### 3. Emergency Override Panel  
- **Override Trigger Frequency** — Daily/weekly emergency activation count
- **Response Time Metrics** — Time from detection to infrastructure restore
- **Keyword Detection Accuracy** — False positive/negative rates
- **Auto-disable Success Rate** — Emergency overrides properly timing out

### 4. Cost Analysis Panel
- **Hourly Cost Comparison** — Business hours vs off-hours infrastructure costs
- **VPC Endpoint Utilization** — Which endpoints active during which hours
- **Session Cost Tracking** — AgentCore session costs by time period
- **Savings Attribution** — Cost reduction by component (endpoints, sessions, monitoring)

### 5. System Health Panel
- **Controller Lambda Health** — Execution success rate, errors, duration
- **SSM Parameter Health** — Read/write success rates, cache hit rates
- **VPC Endpoint Health** — Transition success rates, availability
- **EventBridge Scheduler Health** — Schedule firing accuracy, missed events

## Alarm Configuration

### Critical Alarms (Immediate Response)
```python
# Controller Lambda Failures
{
  "AlarmName": "WorkingHours-ControllerFailures",
  "MetricName": "Errors", 
  "Threshold": 1,
  "ComparisonOperator": "GreaterThanOrEqualToThreshold",
  "EvaluationPeriods": 1,
  "Actions": ["arn:aws:sns:region:account:oncall-alerts"]
}

# Emergency Override Response Time
{
  "AlarmName": "WorkingHours-EmergencyResponseSlow", 
  "MetricName": "EmergencyResponseTime",
  "Threshold": 120,  # 2 minutes
  "ComparisonOperator": "GreaterThanThreshold",
  "Actions": ["arn:aws:sns:region:account:oncall-alerts"]
}
```

### Warning Alarms (Business Hours Response)
```python
# Schedule Transition Failures
{
  "AlarmName": "WorkingHours-ScheduleTransitionFailures",
  "MetricName": "ScheduleTransitionFailures", 
  "Threshold": 2,
  "EvaluationPeriods": 3,
  "Actions": ["arn:aws:sns:region:account:team-alerts"]
}

# Cost Savings Below Target
{
  "AlarmName": "WorkingHours-CostSavingsBelowTarget",
  "MetricName": "CostSavingsPercentage",
  "Threshold": 40,  # Below 40% savings
  "ComparisonOperator": "LessThanThreshold", 
  "Actions": ["arn:aws:sns:region:account:team-alerts"]
}
```

## Custom Metrics Implementation

### Controller Lambda Metrics
```python
# In lambda/working_hours_controller/index.py
def record_schedule_transition_metric(from_mode, to_mode, success, duration):
    cloudwatch.put_metric_data(
        Namespace='OpenClaw/WorkingHours',
        MetricData=[
            {
                'MetricName': 'ScheduleTransitions',
                'Value': 1.0 if success else 0.0,
                'Unit': 'Count',
                'Dimensions': [
                    {'Name': 'FromMode', 'Value': from_mode},
                    {'Name': 'ToMode', 'Value': to_mode},
                    {'Name': 'Success', 'Value': str(success)}
                ]
            },
            {
                'MetricName': 'TransitionDuration',
                'Value': duration,
                'Unit': 'Seconds',
                'Dimensions': [{'Name': 'TransitionType', 'Value': f"{from_mode}->{to_mode}"}]
            }
        ]
    )
```

### Emergency Override Metrics
```javascript
// In bridge/emergency-override.js
recordEmergencyMetrics(keyword, userId, responseTime) {
  const cloudwatch = new AWS.CloudWatch();
  
  cloudwatch.putMetricData({
    Namespace: 'OpenClaw/WorkingHours',
    MetricData: [
      {
        MetricName: 'EmergencyOverrides',
        Value: 1.0,
        Unit: 'Count',
        Dimensions: [
          {Name: 'TriggerKeyword', Value: keyword},
          {Name: 'Hour', Value: new Date().getHours().toString()}
        ]
      },
      {
        MetricName: 'EmergencyResponseTime',
        Value: responseTime,
        Unit: 'Seconds'
      }
    ]
  }).promise();
}
```

## Cost Attribution Dashboard

### VPC Endpoint Cost Tracking
- **Real-time Endpoint Count** — How many endpoints active by hour
- **Cost per Endpoint per Hour** — $0.01/hour standard rate
- **Savings from Endpoint Scaling** — Difference between all/essential/minimal modes
- **Monthly Endpoint Cost Projection** — Based on current usage patterns

### Session Cost Tracking  
- **AgentCore Session Duration** — Average session length by time period
- **Session Timeout Effectiveness** — How much time/cost saved by shorter timeouts
- **User Activity Patterns** — Usage during business vs off-hours
- **Session Cost per Message** — Unit economics tracking

## Implementation Files

**Primary:**
- `stacks/observability_stack.py` — Add working hours dashboard and alarms
- `lambda/working_hours_controller/metrics.py` — New metrics recording module

**Supporting:**  
- `docs/working-hours-dashboard.json` — CloudWatch dashboard JSON export
- `docs/working-hours-runbook.md` — Dashboard interpretation guide

## Dashboard Layout

```
┌─────────────────────────────────────────────────────────────┐
│ OpenClaw Working Hours Automation - Operations Dashboard    │
├─────────────────────────────────────────────────────────────┤
│ EXECUTIVE SUMMARY                                           │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐           │
│ │ Monthly     │ │ Current     │ │ Emergency   │           │
│ │ Savings     │ │ Mode        │ │ Overrides   │           │
│ │ $127 (52%)  │ │ Business    │ │ 3 today     │           │
│ └─────────────┘ └─────────────┘ └─────────────┘           │
├─────────────────────────────────────────────────────────────┤
│ SCHEDULE OPERATIONS                                         │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Schedule Transition Timeline (24h)                      │ │
│ │ 08:00 ✅Business │ 18:00 ✅Off-hours │ 00:00 ⏸Weekend  │ │
│ └─────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────┤
│ COST ANALYSIS                                               │
│ ┌──────────────────────┐ ┌──────────────────────────────────┐│
│ │ Hourly Cost Breakdown│ │ VPC Endpoint Utilization         ││
│ │ Business: $2.14/hr   │ │ All: 08:00-18:00 Mon-Fri        ││
│ │ Off-hours: $0.89/hr  │ │ Essential: 18:00-08:00          ││
│ │ Weekend: $0.67/hr    │ │ Minimal: Sat-Sun                ││
│ └──────────────────────┘ └──────────────────────────────────┘│
└─────────────────────────────────────────────────────────────┘
```

## Definition of Done

- [ ] CloudWatch dashboard displays all working hours metrics
- [ ] Critical alarms configured for controller failures and emergency response  
- [ ] Warning alarms configured for schedule failures and low savings
- [ ] Custom metrics implemented in controller and emergency override
- [ ] Cost attribution tracking validates 47-65% savings claims
- [ ] Dashboard accessible to operations team with proper permissions
- [ ] Runbook created for dashboard interpretation and troubleshooting
- [ ] Alerts tested and verified to trigger correctly