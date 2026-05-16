# AWS CLI Deployment

This is the AWS-first path for running the local CMaNGOS TBC Docker stack on a private, Tailscale-only EC2 instance.

The goal is not a public private-server host. The goal is a personal server that can be started and stopped easily.

## Architecture

```text
WoW 2.4.3 client
realmlist.wtf = EC2 Tailscale IP or MagicDNS name
        |
        | Tailscale VPN
        v
AWS EC2 Ubuntu 24.04
Security group: no public inbound ports
IAM role: SSM access for AWS CLI shell
        |
        +-- Docker Compose
        |     +-- realmd  :3724 on Tailscale IP
        |     +-- mangosd :8085 on Tailscale IP
        |     +-- mariadb :3306 Docker network only
        |
        +-- Encrypted gp3 root EBS
              +-- /opt/wow-tbc-243-local-server
              +-- data/dbc maps vmaps mmaps
              +-- mysql/data
              +-- logs
```

## Cost Model

Use EC2 instead of Lightsail for this phase. EC2 stops compute billing when stopped; EBS storage remains billed.

Recommended first instance:

```text
t3.small
2 vCPU / 2 GiB RAM
60 GiB gp3
```

This is for login, questing, local-style testing, and small play sessions. For raids or many bots, stop the instance, resize to a larger x86 type, start it, then scale back down when finished.

Raid/bot instance:

```text
m7i.2xlarge
8 vCPU / 32 GiB RAM
100 GiB gp3
```

## Prerequisites

Verify AWS CLI identity:

```bash
aws sts get-caller-identity
```

Optional but recommended: create an ephemeral reusable Tailscale auth key so the EC2 host joins your tailnet during first boot. Without it, use SSM to open a shell and run `sudo tailscale up` manually.

## Create AWS Host

This creates one EC2 instance, one security group with no inbound rules, and one IAM role for SSM.

```bash
AWS_REGION=eu-central-1 \
AWS_STACK_NAME=wow-tbc-243 \
INSTANCE_TYPE=t3.small \
ROOT_VOLUME_SIZE=60 \
TAILSCALE_AUTH_KEY=tskey-auth-... \
TAILSCALE_HOSTNAME=wow-tbc-243 \
./scripts/aws/deploy-infra.sh
```

If you do not want unattended Tailscale enrollment, omit `TAILSCALE_AUTH_KEY`.

Check status:

```bash
./scripts/aws/status.sh
```

Open an AWS CLI shell through SSM:

```bash
./scripts/aws/ssm-shell.sh
```

## Move Local Server To EC2

For repeat migrations after local changes, use the helper:

```bash
./scripts/aws/push-current-server.sh
```

That script starts the existing EC2 instance if needed, stops local `realmd`/`mangosd` for a consistent DB dump, exports the local databases, saves the current local `wow-tbc-243/cmangos:master` image, syncs the repo, restores the DB on AWS, fixes grants, updates the realm address, and starts the remote stack.

The manual process is below.

Keep the first migration simple. Do not rebuild CMaNGOS on the tiny instance. Copy the already-built Docker image from your local machine.

Stop the local stack and export MariaDB as SQL. Do not copy `mysql/data` directly; those files are owned by the database container and are easy to copy inconsistently.

```bash
./scripts/compose.sh --profile server down
```

Start only MariaDB long enough to create a dump:

```bash
MYSQL_ROOT_PASSWORD="$(awk -F= '$1=="MYSQL_ROOT_PASSWORD"{print substr($0,index($0,"=")+1)}' .env)"

./scripts/compose.sh up -d db

./scripts/compose.sh exec -T -e MYSQL_PWD="$MYSQL_ROOT_PASSWORD" db \
  mariadb-dump -uroot --single-transaction --routines --events \
  --databases tbcrealmd tbccharacters tbcmangos tbclogs \
  | gzip -1 > /tmp/wow-tbc-db.sql.gz

./scripts/compose.sh stop db
```

Save the local CMaNGOS image:

```bash
docker save wow-tbc-243/cmangos:master | gzip > /tmp/wow-tbc-cmangos-image.tar.gz
```

Copy the repo and image over Tailscale:

```bash
rsync -a --delete \
  --exclude sources \
  --exclude build \
  --exclude mysql/data \
  /home/altaira/GIT/wow-tbc-243-local-server/ \
  ubuntu@wow-tbc-243:/opt/wow-tbc-243-local-server/

rsync -a /tmp/wow-tbc-cmangos-image.tar.gz /tmp/wow-tbc-db.sql.gz \
  ubuntu@wow-tbc-243:/opt/wow-tbc-transfer/
```

On the EC2 host:

```bash
cd /opt/wow-tbc-243-local-server
docker load -i /opt/wow-tbc-transfer/wow-tbc-cmangos-image.tar.gz

TAILSCALE_IP="$(tailscale ip -4)"
sed -i "s/^TAILSCALE_IP=.*/TAILSCALE_IP=${TAILSCALE_IP}/" .env
sed -i "s/^REALM_ADDRESS=.*/REALM_ADDRESS=${TAILSCALE_IP}/" .env

rm -rf mysql/data
./scripts/compose.sh up -d db

MYSQL_ROOT_PASSWORD="$(awk -F= '$1=="MYSQL_ROOT_PASSWORD"{print substr($0,index($0,"=")+1)}' .env)"
MYSQL_PASSWORD="$(awk -F= '$1=="MYSQL_PASSWORD"{print substr($0,index($0,"=")+1)}' .env)"

gzip -dc /opt/wow-tbc-transfer/wow-tbc-db.sql.gz \
  | ./scripts/compose.sh exec -T -e MYSQL_PWD="$MYSQL_ROOT_PASSWORD" db mariadb -uroot

./scripts/compose.sh exec -T -e MYSQL_PWD="$MYSQL_ROOT_PASSWORD" db mariadb -uroot <<SQL
CREATE USER IF NOT EXISTS 'mangos'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}';
ALTER USER 'mangos'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}';
GRANT ALL PRIVILEGES ON tbcrealmd.* TO 'mangos'@'%';
GRANT ALL PRIVILEGES ON tbccharacters.* TO 'mangos'@'%';
GRANT ALL PRIVILEGES ON tbcmangos.* TO 'mangos'@'%';
GRANT ALL PRIVILEGES ON tbclogs.* TO 'mangos'@'%';
UPDATE tbcrealmd.realmlist SET address='${TAILSCALE_IP}', port=8085 WHERE id=1;
FLUSH PRIVILEGES;
SQL

./scripts/compose.sh --profile server up -d
```

Set the client:

```text
set realmlist <ec2-tailscale-ip-or-magicdns-name>
```

Do not add `:3724` to `realmlist.wtf`.

## Daily Operation

Start:

```bash
./scripts/aws/start.sh
```

Stop cleanly:

```bash
./scripts/aws/stop.sh
```

Run one command through SSM:

```bash
./scripts/aws/run-command.sh 'docker ps'
```

## Scaling Up Temporarily

Stop first:

```bash
./scripts/aws/stop.sh
```

Resize:

```bash
INSTANCE_ID="$(aws cloudformation describe-stacks \
  --stack-name wow-tbc-243 \
  --query "Stacks[0].Outputs[?OutputKey=='InstanceId'].OutputValue | [0]" \
  --output text)"

aws ec2 modify-instance-attribute \
  --instance-id "$INSTANCE_ID" \
  --instance-type '{"Value":"m7i.2xlarge"}'
```

Start again:

```bash
./scripts/aws/start.sh
```

Scale back down after the session to control cost.
