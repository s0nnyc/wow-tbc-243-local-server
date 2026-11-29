# AWS deployment and routine operation

The CloudFormation template provisions a single Ubuntu EC2 host with Docker,
SSM access, an encrypted root volume and no security-group inbound rules.
Game access uses Tailscale. See [ARCHITECTURE.md](ARCHITECTURE.md).

## Provision infrastructure

From a Linux operator machine with AWS CLI credentials and the intended VPC
and subnet selected:

```bash
aws sts get-caller-identity
AWS_REGION=eu-central-1 \
AWS_STACK_NAME=wow-tbc-243 \
SUBNET_ID='subnet-REPLACE_ME' \
VPC_ID='vpc-REPLACE_ME' \
./scripts/aws/deploy-infra.sh
```

The placeholders must be replaced before execution. The template defaults to
`t3.small` and a 60 GiB volume; these are example defaults, not measured capacity
recommendations. Review instance/storage settings before provisioning.
The script falls back to a default subnet when none is provided.

For unattended VPN enrollment, the helper accepts `TAILSCALE_AUTH_KEY`.
Otherwise open an SSM shell and enroll manually with `sudo tailscale up`.
Never commit enrollment keys or runtime `.env` files.

```bash
./scripts/aws/status.sh
./scripts/aws/ssm-shell.sh
```

Provisioning installs the host prerequisites. It does not copy the local server,
import databases or supply game data. Initial server setup follows
[OPERATIONS.md](OPERATIONS.md); copying existing local state is a separate
[replacement migration](MIGRATION.md).

## Normal start of an initialized EC2 installation

```bash
./scripts/aws/start.sh
./scripts/aws/ssm-shell.sh
```

Then in the remote shell:

```bash
cd /opt/wow-tbc-243-local-server
./scripts/compose.sh --profile server up -d
./scripts/compose.sh --profile server ps
```

`start.sh` only starts EC2 and waits for instance status checks. Existing
containers have restart policies, but `stop.sh` brings the Compose stack down;
explicitly start Compose after that workflow. These commands preserve database
state and do not invoke the restore helper.

## Normal stop

From the operator machine:

```bash
./scripts/aws/stop.sh
```

The helper attempts to bring Compose down over SSM, then stops EC2. The SSM
shutdown attempt is best-effort; inspect the result when a clean shutdown is
required. Stopping EC2 retains the volume. Terminating the instance deletes the
root volume according to the current template; keep independent backups.

## Other operator helpers

```bash
./scripts/aws/run-command.sh 'docker ps'
./scripts/aws/status.sh
```

Database replacement is documented only in [MIGRATION.md](MIGRATION.md).
Do not use `push-current-server.sh` as a routine deployment command.
