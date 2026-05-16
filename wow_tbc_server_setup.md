# WoW TBC (2.4.3) Private Server on AWS with Tailscale
## Full Implementation Guide (CMaNGOS)

---

## 1. Overview

This document describes how to build and run a **World of Warcraft: The Burning Crusade (2.4.3 build 8606)** private server using:

- CMaNGOS (TBC core)
- AWS EC2
- Docker
- MariaDB
- Tailscale (private networking only)

Goal:
- Fully private server (no public ports)
- Accessible only via Tailscale VPN
- Capable of running 25-man raids + bots

---

## 2. Architecture

Client → Tailscale → AWS EC2 → mangosd + realmd → MariaDB

---

## 3. Hardware Requirements

### Minimum (playable)
- CPU: 4 cores
- RAM: 8 GB
- Disk: SSD

### Recommended (25-man raid)
- CPU: 6–8 cores (high clock)
- RAM: 16 GB
- Disk: NVMe

### With bots
- CPU: 8–12 cores
- RAM: 24–32 GB

---

## 4. AWS Setup

For the current budget-first implementation, use the AWS CLI / CloudFormation workflow in:

- [docs/AWS_CLI_DEPLOY.md](docs/AWS_CLI_DEPLOY.md)

The original large-instance recommendation below is for raid/bot load testing, not for the first always-affordable deployment.

### Recommended first instance
- t3.small or t3a.small (2 vCPU / 2 GB RAM)
- Use for login, questing, testing, and small sessions
- Stop when unused to keep monthly cost low

### Recommended raid/bot instance
- m7i.2xlarge (8 vCPU / 32 GB RAM)
- Resize temporarily for raids or heavy bot testing, then scale back down

### Disk
- 60 GB gp3 for the first AWS move
- 100 GB gp3 if keeping extra logs, snapshots, and full extracted navigation data

### OS
- Ubuntu 24.04

### Security Group
Inbound:
- NONE for public internet
- Use Tailscale for WoW traffic and AWS SSM for AWS CLI shell access

Outbound:
- Allow all

---

## 5. Tailscale Setup

Install:
```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

Verify:
```bash
ping <tailscale-ip>
ssh ubuntu@<tailscale-ip>
```

---

## 6. Required Components

### Core
- cmangos/mangos-tbc

### Database
- cmangos/tbc-db

### Client
- WoW TBC 2.4.3 (build 8606)

### Extracted data
- dbc/
- maps/
- vmaps/
- mmaps/

---

## 7. Installation (Docker)

Install dependencies:
```bash
sudo apt update
sudo apt install -y docker.io docker-compose-plugin git
sudo systemctl enable --now docker
```

Clone repos:
```bash
git clone https://github.com/cmangos/mangos-tbc.git
git clone https://github.com/cmangos/tbc-db.git
```

---

## 8. Upload Client Data

From local machine:
```bash
scp -r dbc maps vmaps mmaps ubuntu@<tailscale-ip>:/opt/cmangos/data/
```

---

## 9. Configuration

### realmlist.wtf (client)
```text
set realmlist <tailscale-ip>
```

### Database realmlist table
```text
address = <tailscale-ip>
port = 8085
```

---

## 10. Ports (internal only)

- 3724 → auth
- 8085 → world
- 3306 → database (local only)

---

## 11. Running Server

```bash
docker compose up -d
docker compose logs -f
```

---

## 12. Performance Expectations

### 25-man raid
- Stable on m7i.2xlarge

### 25-man + bots
- Prefer c7i.4xlarge

---

## 13. AWS Cost Estimate

| Setup | Cost per 6h |
|------|------------|
| m7i.2xlarge | $3–4 |
| c7i.4xlarge | $5–6 |

---

## 14. Common Issues

### Cannot enter world
- Wrong realmlist IP

### Server fails to start
- Missing maps/vmaps/mmaps

### Lag during raid
- CPU bottleneck
- Too many bots

---

## 15. Optimization

- Use NVMe
- Limit bots
- Reduce visibility distance
- Tune DB buffer pool

---

## 16. Best Setup Summary

- AWS EC2 (m7i.2xlarge)
- Ubuntu 24.04
- Docker Compose
- Tailscale only
- CMaNGOS TBC
- MariaDB
- Optional PlayerBots

---

## 17. Legal Note

Use only:
- Private server
- No monetization
- Own client data

---

## END
