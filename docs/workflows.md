# Agent Workflow

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant O as Orchestrator Agent
    participant P as Per-Company Agents
    participant C as Cross-Company Agents
    participant R as Reporting Agent
    participant U as UI / Stakeholders

    S->>O: Trigger close cycle
    O->>P: Start TB validation, variance, cash reconciliation
    P->>P: Run accrual, rev rec, and expense checks
    P->>C: Publish findings and handoffs
    C->>C: Intercompany elimination and consolidation
    C->>R: Generate package + summary
    R->>U: WebSocket updates + report artifacts + email content
```

## Implemented Autonomous Behaviors

- Startup kicks off one close cycle immediately for demo visibility.
- APScheduler repeats the close cycle on an interval.
- Socket.IO updates push agent events into the UI without refresh.
- Report artifacts are persisted after each cycle.
- Celery worker wiring is included for moving orchestration off-process.
- Generated assignment CSV data is created automatically on first boot if the dataset directory is empty.
- Email preview HTML and the PDF package are refreshed after each close cycle.
