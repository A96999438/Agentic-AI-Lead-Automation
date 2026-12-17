
flowchart TD
    A["Incoming Lead"] --> B{"Lead Source"}
    B --> C["Website Form"]
    B --> D["Instagram Message"]

    C --> E["FastAPI Lead Capture"]
    D --> E

    E --> F["Payload Validation and Normalization"]
    F --> G["Duplicate and Idempotency Check"]
    G --> H["Gemini Qualification Agent"]

    H --> I["Structured Pydantic Validation"]
    I --> J["Extract Business Need, Budget, Timeline, Decision Maker and Contact"]

    J --> K["Lead Scoring Service"]
    K --> L["Hot / Warm / Cold Classification"]

    L --> M{"Routing Decision"}

    M -->|"Hot"| N["Consultation Booking Draft"]
    M -->|"Warm"| O["Personalized Follow-up Draft"]
    M -->|"Cold"| P["Nurture / Park"]
    M -->|"Sensitive or Low Confidence"| Q["Human Review"]
    M -->|"Opt-out"| R["Suppress Contact"]

    N --> S["CRM Database"]
    O --> S
    P --> S
    Q --> S
    R --> S

    S --> T["Activity History and Audit Logs"]
    T --> U["Lead Status and Follow-up Controls"]

    V["Security, Validation and Error Handling"] -.-> H
    V -.-> K
    V -.-> S
