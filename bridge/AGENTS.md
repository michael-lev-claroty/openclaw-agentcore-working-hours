# AGENTCORE BRIDGE CONTAINER

Node.js container runtime bridging OpenClaw to AWS Bedrock AgentCore Runtime with per-user isolation.

## OVERVIEW

ARM64 container implementing AgentCore HTTP contract, OpenClaw headless mode, Bedrock proxy, and S3 workspace sync.

## STRUCTURE

```
bridge/
├── Dockerfile                # ARM64 container (Node.js 22, OpenClaw, custom skills)
├── entrypoint.sh             # IPv4 patch + contract server startup
├── agentcore-contract.js     # AgentCore /ping + /invocations with lazy init
├── agentcore-proxy.js        # OpenAI → Bedrock ConverseStream + multimodal
├── workspace-sync.js         # .openclaw/ ↔ S3 persistence
├── force-ipv4.js             # Node.js 22 VPC DNS patch
├── *.test.js                 # Node.js test runner tests
└── skills/                   # Custom OpenClaw skills
    ├── s3-user-files/        # Per-user S3 file storage (6 files)
    └── eventbridge-cron/     # EventBridge cron scheduling (5 files)
```

## WHERE TO LOOK

| Task | File | Purpose |
|------|------|---------|
| **Container build** | `Dockerfile` | ARM64 + OpenClaw + skills install |
| **Startup issues** | `entrypoint.sh` | IPv4 patch, contract server launch |
| **AgentCore protocol** | `agentcore-contract.js` | /ping health, /invocations bridge |
| **Bedrock integration** | `agentcore-proxy.js` | OpenAI → Bedrock + image support |
| **Workspace persistence** | `workspace-sync.js` | S3 backup/restore logic |
| **VPC networking** | `force-ipv4.js` | Node.js 22 IPv6 workaround |
| **User file storage** | `skills/s3-user-files/` | Custom skill for per-user S3 |
| **Cron scheduling** | `skills/eventbridge-cron/` | EventBridge Scheduler integration |
| **Image uploads** | `image-support.test.js` | Multimodal content tests |
| **Identity resolution** | `proxy-identity.test.js` | User namespace extraction |

## CONVENTIONS

**Container Build:**
- ARM64 mandatory: `--platform linux/arm64` (AgentCore requirement)
- OpenClaw installed globally via npm (not local)
- Custom skills in `/skills/` for OpenClaw `extraDirs` scanning

**Startup Sequence:**
1. IPv4 DNS patch via `NODE_OPTIONS`
2. Contract server on port 8080 (immediate health checks)
3. Lazy init on first invocation: S3 restore → proxy + OpenClaw start

**Skills Configuration:**
- `allowBundled: ["*"]` (array, not boolean)
- Custom skills in `extraDirs: ["/skills"]`
- Each skill has package.json with OpenClaw metadata

**Networking:**
- Force IPv4 via `force-ipv4.js` (Node.js 22 VPC compatibility)
- Contract server binds to 0.0.0.0:8080
- Internal proxy on 18790, OpenClaw on 18789

## ANTI-PATTERNS

**Never:**
- Use slow operations in entrypoint.sh before starting contract server (health timeout)
- Return `HealthyBusy` from contract (prevents idle termination)
- Use boolean for `skills.allowBundled` (must be `["*"]` array)
- Assume root filesystem persistence (microVMs are ephemeral)
- Skip IPv4 patch in VPC (Node.js 22 IPv6 issue causes ETIMEDOUT)

**Container-Specific:**
- Don't install ClawHub skills during ARM64 build (emulation issues)
- Don't store secrets in image layers (fetch from Secrets Manager at runtime)
- Don't bind OpenClaw to external interface (localhost only, proxy handles external)
- Don't perform long operations in SIGTERM handler (15s grace period)