# Deployment architecture

The local and EC2 deployments use the same Compose definition. The default
local bind is `127.0.0.1`; the EC2 setup uses an explicitly configured Tailscale
IPv4 address for game access.

```mermaid
flowchart TB
    Client[Independently supplied game client] -->|Tailscale VPN: TCP 3724| Auth
    Client -->|Tailscale VPN: TCP 8085| World
    Admin[Operator with AWS CLI] -->|SSM session| Host
    subgraph Host[EC2 Ubuntu host]
        subgraph Compose[Docker Compose network]
            Auth[realmd: authentication] --> DB[(MariaDB:3306)]
            World[mangosd: world and local C++ patches] --> DB
        end
        RA[Host loopback:3443] --> World
        Config[Generated config: read only] --> Auth
        Config --> World
        Data[Extracted client data: read only] --> World
        DB --> State[mysql/data on encrypted EBS]
        Auth --> Logs[logs on EBS]
        World --> Logs
    end
```

The CloudFormation template creates an x86 EC2 host, an SSM instance role,
an encrypted gp3 root volume and a security group with no inbound rules.
The host has a public IPv4 address in a public subnet for outbound connectivity;
application access uses the VPN. Internet egress is allowed. It is a single-host
deployment with no high availability or off-host backup automation. The root
volume is deleted on instance termination.

| Path/interface | Role | In the company package? |
| --- | --- | --- |
| `compose.yaml`, Dockerfile, patches | Build and service topology | Yes, source only |
| `infra/aws/`, `scripts/aws/` | Provisioning and operator helpers | Yes, source only |
| `.env.example` | Generic example settings | Yes |
| `.env`, `config/*.conf` | Credentials and rendered runtime settings | No |
| `data/` | DBC, maps, vmaps, optional mmaps | No |
| `mysql/data/`, SQL dumps | Accounts, characters and world state | No |
| `sources/` | Downloaded upstream checkouts | No |
| `logs/`, container archives, `.git/` | Operational output, binaries and history | No |

MariaDB is available only on the Compose network. `3443` is the CMaNGOS RA
interface and is published on host loopback; it is used by the character tool.
Auth/world host port mappings are `3724`/`8085` in the current Compose file.
`REALM_PORT` must remain consistent with that mapping if changed.

`start.sh` starts EC2. Normal Compose startup starts existing services and uses
existing database state. Only the separately named restore workflow replaces
target state; see [MIGRATION.md](MIGRATION.md).
