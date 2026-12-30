# Runtime profile required by the Deep Research MCP

**Status:** declared by the product; **application is owned by the managers**
(Percival / nanobot broker). This file states what the image expects from
whoever runs it. It does not change any running container.

## Why the product cannot enforce this itself

The image ships the security posture it can control (non-root `percival`
UID 1000, no init embedded, no `apt`, no setuid binaries). The remaining
posture — read-only rootfs, capability drop, `no-new-privileges`, the
secret mount, network profile — is decided by whoever creates the
container. The managed stdio profile below is exercised directly; Compose remains a local
fixture and preserves the Positronic `/app/.env` integration.

## Reference profile

| Control | Value | Rationale |
|---|---|---|
| `user` | `1000:1000` | Matches the image's `percival` account (UID/GID 1000). |
| `read_only` | `true` | The server writes nothing outside the mounted paths; the rootfs stays immutable. |
| `cap_drop` | `ALL` | The server needs no Linux capabilities. |
| `security_opt` | `no-new-privileges:true` | Blocks setuid escalation. The image has no setuid binaries left. |
| `init` | `true` | **The launcher owns the init layer.** The image deliberately embeds no init, so a second supervisor would mask which process answers `SIGTERM`. |
| `capabilities` | none added | `CAP_DAC_OVERRIDE`/`CAP_NET_BIND_SERVICE` are unnecessary: the server listens on 8000 (>1024) as a non-root user. |
| `pids_limit` | `256` (direct fixture) | The limit includes Linux threads. Reports and resource cache misses also start workers outside the shared research/search limiter. |
| `tmpfs` | `/tmp:size=64m,mode=1777,noexec,nosuid,nodev` | Scratch space for the worker, not persisted. |
| `network` | default bridge or an internal network | Outbound access is required **only** to the configured inference endpoint and retriever. See the network policy below. |

## Mounts and inference configuration

The managed profile supplies `INFERENCE_API_KEY_FILE=/app/.secrets/inference_api_key`
through an individual read-only bind of a regular file readable by UID 1000.
A nonempty `INFERENCE_API_KEY` takes precedence; otherwise the selected file
is read and validated, followed by the legacy `OPENAI_API_KEY` fallback only
when no file was configured. An invalid selected file fails closed, even if an
endpoint or legacy key is configured. With no key source, a custom inference
URL remains supported. The effective key is propagated to the upstream client.

Positronic's existing `/app/.env` read-only bind remains supported and is
loaded without overriding process environment variables. For direct stdio,
logs go to stderr and reports are returned as text: no `/app/logs` or
`/app/reports` bind is needed for the synthetic pipeline. Clients may export
reports themselves. Research sessions, contexts and cache are in process
memory and expire according to their configured TTL (one hour by default); a restart discards them.

Do not mount a host package cache (`/var/cache/pacman/pkg`,
`/var/cache/apt`, a shared pip cache) into the container. The broker
runtime currently does this; the image no longer needs a package manager
(`apt` was removed from the runtime stage), so such a mount is a writable
host path exposed to the process with no consumer.

## Direct sizing evidence for Percival 18

On 2026-12-30, Docker Engine 29.10.1 ran the local image
`sha256:1839281630106f0deb7dcfeefad45faf2af98e895595beabdc93a69b9950bc45`
(version 3.0.1, built before this documentation/probe change) using
`scripts/docker_direct_pipeline_probe.py --measure` and isolated synthetic
services. The direct profile used a 2 GiB memory limit and 256 task limit;
Docker swap remained at its default. Three deep researches, two reports and
two distinct cache-miss resource reads ran concurrently and succeeded. Docker
stats sampled a peak of 1.150 GiB (its cache-adjusted metric) and 100 tasks,
including threads; sampling can miss peaks. These limits are evidence for
this fixture and concurrency, not a universal capacity guarantee. Reports and
cache misses are not bounded by the shared limiter (default three).

During a second active batch, `docker stop -t 10` returned in 0.351 seconds;
the container exited with 143 and was not OOM-killed. This is termination by
SIGTERM, not proof of graceful completion or a shutdown hook. EOF, SIGINT,
timeout and cancellation remain separate lifecycle qualifications. The image
is local and is not the release digest.

The same direct profile was qualified on the published digest
`sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd`
(`3.1.2`), in a disposable Docker-in-Docker Engine 29.10.1 `linux/amd64`
with an empty `overlay2` store and no Docker credentials. Seven concurrent
calls under the same 2 GiB and 256-task limits peaked at 918.9 MiB and 76
tasks; `docker stop -t 10` returned in 0.272 s with exit 143 and no
OOM-kill. EOF closed with exit 0, SIGTERM returned in 0.163 s with exit 143,
and SIGINT left the container running for the 12 s observed. The broker's
1024 MiB default is above this peak and below the 1.150 GiB observed on the
earlier local image, so Plano 18 still has to reconcile broker policy
against both figures. Details are in the
[origin card](plans/ficha-percival-deep-research-3.1.2.md).

The Percival broker currently defaults to a 1024 MiB ceiling, below the
sampled usage in this scenario; a declared resource requirement cannot raise
that ceiling. Plano 18 must reconcile broker policy and expected concurrency,
then requalify the actual managed image and transport. The schema has no PID
limit field; retain that requirement here rather than inventing a YAML field.
The index draft uses a 10-second grace period as the exercised direct setting,
while manager lifecycle observations remain unverified.

## Network policy

The image preloads the `o200k_base` tiktoken encoding and uses LiteLLM's
bundled model-cost map, so **startup and pipeline initialization do not
download metadata from the Internet**. The only outbound traffic the
server generates is to:

1. the configured inference endpoint (`INFERENCE_BASE_URL`);
2. DuckDuckGo and, on failure or empty results, Yahoo for the default
   `RETRIEVER=duckduckgo` (five-second socket timeout per attempt); and
3. source pages returned by the retriever. Other configured retrievers, such
   as SearX or Brave, require access to their own endpoints.

`/health` validates that the configured retriever exists in the embedded
`gpt-researcher` registry and that its required environment variables are
present. It does not check provider reachability or credential validity.

## What the managers must return

For each reconciliation (image/runtime), the owner of the manager returns:

- the image ID actually running and the `org.opencontainers.image.revision`
  label it carries;
- `docker inspect` evidence of `User`, `CapDrop`, `SecurityOpt`,
  `ReadonlyRootfs`, `Init` and `HostConfig.Mounts`;
- the network the container is attached to and the egress destinations
  actually needed by the inference endpoint and the retriever;
- the rollback path (previous image ID and previous configuration).

Application of this profile is a change to another system's runtime and
therefore requires the owner's approval; this repository only declares it.
