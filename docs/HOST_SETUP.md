# Host Setup

This repo expects Docker, Docker Compose, Git, and optionally Tailscale.

## Ubuntu 24.04

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2 git
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
```

After adding the user to the `docker` group, log out and back in so the new group membership applies.

If your distribution packages Compose as the plugin instead:

```bash
sudo apt install -y docker-compose-plugin
```

Verify:

```bash
docker --version
docker compose version
docker info
```

The helper wrapper also supports legacy `docker-compose`:

```bash
./scripts/compose.sh version
```

## Tailscale

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
tailscale ip -4
```

Then set `TAILSCALE_IP` and `REALM_ADDRESS` in `.env` to that IPv4 address.

## Required Data

Extract these from a legally owned 2.4.3 build 8606 client and place them here:

```text
data/dbc/
data/maps/
data/vmaps/
data/mmaps/
```

The repo intentionally keeps these folders out of git.
