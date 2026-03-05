"""
OpenClaw Working Hours Automation Stack

Provides cost optimization through automated infrastructure scheduling:
- Business hours: Full infrastructure active (8 AM - 6 PM weekdays)
- Off-hours: Minimal infrastructure (evenings, nights, weekends)
- Emergency override: Keyword detection for urgent requests
- Cost savings: 47-65% reduction in infrastructure costs

This stack creates EventBridge rules that invoke a Lambda controller to
adjust infrastructure parameters (VPC endpoints, session timeouts, features)
based on time-of-day and day-of-week schedules.
"""

from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    aws_events as events,
    aws_events_targets as targets,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_ssm as ssm,
    aws_ec2 as ec2,
    aws_logs as logs,
)
from constructs import Construct
from . import logs_retention_from_days


class OpenClawWorkingHoursStack(Stack):
    """
    Automated infrastructure scheduling for cost optimization.

    Creates EventBridge rules that adjust infrastructure components based on
    working hours schedule. Supports business hours, off-hours, weekend, and
    emergency override modes.
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc_stack: Stack,
        agentcore_stack: Stack,
        security_stack: Stack,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Get configuration from CDK context
        working_hours_config = self.node.try_get_context("working_hours_schedule") or {}
        enabled = working_hours_config.get("enabled", False)

        if not enabled:
            return  # Skip stack creation if working hours automation is disabled

        timezone = working_hours_config.get("timezone", "America/New_York")
        business_hours = working_hours_config.get("business_hours", {})
        start_hour = business_hours.get("start", "08:00").split(":")[0]
        end_hour = business_hours.get("end", "18:00").split(":")[0]
        business_days = business_hours.get("days", ["MON", "TUE", "WED", "THU", "FRI"])
        weekend_mode = working_hours_config.get("weekend_mode", "minimal")
        emergency_override = working_hours_config.get("emergency_override", True)

        log_retention_days = (
            self.node.try_get_context("cloudwatch_log_retention_days") or 30
        )

        # SSM parameters for infrastructure configuration
        self.create_config_parameters()

        # Working hours controller Lambda
        self.controller_function = lambda_.Function(
            self,
            "WorkingHoursController",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="index.handler",
            code=lambda_.Code.from_asset("lambda/working_hours_controller"),
            timeout=Duration.minutes(5),
            memory_size=256,
            log_retention=logs_retention_from_days(log_retention_days),
            environment={
                "VPC_ID": vpc_stack.vpc.vpc_id,
                "TIMEZONE": timezone,
                "EMERGENCY_OVERRIDE_ENABLED": str(emergency_override).lower(),
                # Reference to other stacks for infrastructure control
                "AGENTCORE_RUNTIME_ID": agentcore_stack.runtime_id,
                "KMS_KEY_ID": security_stack.kms_key.key_id,
            },
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Grant permissions for infrastructure control
        self.grant_infrastructure_permissions()

        # Business hours start rule (e.g., 8 AM on weekdays)
        business_start_rule = events.Rule(
            self,
            "BusinessHoursStart",
            schedule=events.Schedule.cron(
                minute="0", hour=start_hour, weekday="-".join(business_days)
            ),
            description=f"Enable business hours mode at {start_hour}:00 on {', '.join(business_days)}",
        )

        business_start_rule.add_target(
            targets.LambdaFunction(
                self.controller_function,
                event={
                    "action": "enable_business_mode",
                    "timezone": timezone,
                    "triggered_by": "scheduled_business_start",
                },
            )
        )

        # Business hours end rule (e.g., 6 PM on weekdays)
        business_end_rule = events.Rule(
            self,
            "BusinessHoursEnd",
            schedule=events.Schedule.cron(
                minute="0", hour=end_hour, weekday="-".join(business_days)
            ),
            description=f"Enable off-hours mode at {end_hour}:00 on {', '.join(business_days)}",
        )

        business_end_rule.add_target(
            targets.LambdaFunction(
                self.controller_function,
                event={
                    "action": "enable_minimal_mode",
                    "timezone": timezone,
                    "triggered_by": "scheduled_business_end",
                },
            )
        )

        # Weekend mode rule (Saturday 12 AM)
        if weekend_mode == "minimal":
            weekend_rule = events.Rule(
                self,
                "WeekendMode",
                schedule=events.Schedule.cron(minute="0", hour="0", weekday="SAT"),
                description="Enable weekend minimal mode on Saturday at midnight",
            )

            weekend_rule.add_target(
                targets.LambdaFunction(
                    self.controller_function,
                    event={
                        "action": "enable_weekend_mode",
                        "timezone": timezone,
                        "triggered_by": "scheduled_weekend",
                    },
                )
            )

        # Store configuration in outputs
        self.function_name = self.controller_function.function_name
        self.function_arn = self.controller_function.function_arn

    def create_config_parameters(self) -> None:
        """Create SSM parameters for infrastructure configuration."""

        # Session timeout configurations
        ssm.StringParameter(
            self,
            "SessionIdleTimeoutParam",
            parameter_name="/openclaw/config/session_idle_timeout",
            string_value="1800",  # 30 minutes default
            description="AgentCore session idle timeout in seconds",
            tier=ssm.ParameterTier.STANDARD,
        )

        ssm.StringParameter(
            self,
            "SessionMaxLifetimeParam",
            parameter_name="/openclaw/config/session_max_lifetime",
            string_value="28800",  # 8 hours default
            description="AgentCore session maximum lifetime in seconds",
            tier=ssm.ParameterTier.STANDARD,
        )

        # Feature toggles
        ssm.StringParameter(
            self,
            "DetailedMonitoringParam",
            parameter_name="/openclaw/config/detailed_monitoring",
            string_value="true",
            description="Enable detailed CloudWatch monitoring",
            tier=ssm.ParameterTier.STANDARD,
        )

        ssm.StringParameter(
            self,
            "ImageUploadsParam",
            parameter_name="/openclaw/config/enable_image_uploads",
            string_value="true",
            description="Enable image upload functionality",
            tier=ssm.ParameterTier.STANDARD,
        )

        ssm.StringParameter(
            self,
            "CronSchedulerParam",
            parameter_name="/openclaw/config/enable_cron_scheduler",
            string_value="true",
            description="Enable cron scheduling functionality",
            tier=ssm.ParameterTier.STANDARD,
        )

        ssm.StringParameter(
            self,
            "EmergencyModeParam",
            parameter_name="/openclaw/config/emergency_mode_only",
            string_value="false",
            description="Emergency mode only (text-only responses)",
            tier=ssm.ParameterTier.STANDARD,
        )

        # VPC endpoint control
        ssm.StringParameter(
            self,
            "VpcEndpointsParam",
            parameter_name="/openclaw/config/vpc_endpoints_enabled",
            string_value="all",  # "all", "essential", "minimal"
            description="VPC endpoints configuration level",
            tier=ssm.ParameterTier.STANDARD,
        )

    def grant_infrastructure_permissions(self) -> None:
        """Grant the controller Lambda permissions to manage infrastructure."""

        # SSM parameter access for configuration updates
        self.controller_function.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["ssm:GetParameter", "ssm:GetParameters", "ssm:PutParameter"],
                resources=[
                    f"arn:aws:ssm:{self.region}:{self.account}:parameter/openclaw/config/*"
                ],
            )
        )

        # EventBridge permissions for emergency override scheduling
        self.controller_function.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "events:PutRule",
                    "events:PutTargets",
                    "events:DeleteRule",
                    "events:RemoveTargets",
                    "events:DescribeRule",
                ],
                resources=[
                    f"arn:aws:events:{self.region}:{self.account}:rule/emergency-*"
                ],
            )
        )

        # Lambda invoke permissions for emergency override callbacks
        self.controller_function.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["lambda:InvokeFunction"],
                resources=[self.controller_function.function_arn],
            )
        )

        # CloudWatch metrics for monitoring
        self.controller_function.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["cloudwatch:PutMetricData", "cloudwatch:GetMetricStatistics"],
                resources=["*"],
                conditions={
                    "StringEquals": {
                        "cloudwatch:namespace": ["OpenClaw/WorkingHours", "OpenClaw"]
                    }
                },
            )
        )

        # EC2 permissions for VPC endpoint management (read-only for now)
        self.controller_function.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "ec2:DescribeVpcEndpoints",
                    "ec2:DescribeVpcs",
                    "ec2:DescribeNatGateways",
                ],
                resources=["*"],
            )
        )
