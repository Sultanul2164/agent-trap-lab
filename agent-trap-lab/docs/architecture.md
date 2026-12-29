# Architecture

```mermaid
flowchart LR
  V[Visitor] --> S[Decoy site]
  S -->|page is rendered| H[Person sees a normal portfolio]
  S -->|source or robots.txt is read| A[Automated agent finds bait]
  A --> T[Third-party trap service]
  T --> E[Email alert]
  T -.->|planned| N[n8n webhook]
  N -.-> C[Verify signature] -.-> L[Log and notify] -.-> R[Analyst review] -.-> W[Temporary WAF block]
```

Solid lines are the design of the decoy site and trap service. Dotted lines are planned work.

## Design decisions
- The decoy holds no real personal data.
- Trap endpoints are hosted by the service, not on the decoy server.
- Blocks are reviewed by a person and expire, because agents change IP addresses.

## Limits
- An agent can ignore the bait.
- A curious person can trigger an alert.
- Some traps are destructive to whatever unpacks or parses the download, which can include scanners and authorised testers.
- Traps do not fix vulnerabilities.
