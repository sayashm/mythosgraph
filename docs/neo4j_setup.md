# Neo4j setup — Task 6.1

The Compose service runs Neo4j Community 5.26 with authentication, persistent
ignored data/log directories, localhost-only HTTP (7474) and Bolt (7687),
a 512 MB heap and 256 MB page cache inside a 1.5 GB container limit.

Set a strong NEO4J_PASSWORD in local .env before starting Neo4j. Keep the
same password for an existing data directory; changing the environment does
not reset database credentials. Then run:

```bash
docker compose up -d neo4j
uv run python scripts/check_neo4j.py --env-file .env
```

The smoke check uses authenticated connectivity and a read-only RETURN 1.
No graph schema or claims are created. The local browser is at
http://localhost:7474. Stop with `docker compose stop neo4j`; data persists.
On an 8 GB machine, stop database containers before full embedding workloads.

Python configuration uses NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD and
NEO4J_DATABASE. Passwords are omitted from configuration repr. Plain Bolt is
allowed only for loopback hosts; remote hosts require bolt+s or neo4j+s
with certificate verification. Credentials in URIs and self-signed TLS
schemes are rejected. Drivers use bounded connection pools and timeouts and
close even when connectivity verification fails.

The task's local instance and generated credential live in the Phase 6
worktree's ignored .env and neo4j directories. No existing project .env was
changed. Future checkouts must supply their own local credentials.

References: [Python driver connection](https://neo4j.com/docs/python-manual/current/connect/)
and [Docker operations](https://neo4j.com/docs/operations-manual/current/docker/).
