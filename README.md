# Aethelgard: Enterprise Portfolio Management, Compliance & Fixed-Income Risk Analytics Engine

A production-grade investment operations and risk engineering platform modeled after BlackRock's Aladdin architecture. The system establishes a unified multi-asset data state, executes vectorized parallel interest rate curve shocks, and operates a deterministic pre-trade compliance state machine to intercept and evaluate order routing boundaries.

## 🏗️ Structural System Design

The architecture centralizes position tracking to ensure risk, compliance, and ledger states share an identical data frame:

```mermaid
graph TD
    classDef storage fill:#f1f8e9,stroke:#558b2f,stroke-width:2px;
    classDef logic fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef gate fill:#ffebee,stroke:#c62828,stroke-width:2px;

    A[(Unified Security Master)] --> B[(Portfolio Ledger State)]
    B --> C{Active Analytics Core}
    
    C --> D[Fixed-Income Engine: Duration & DV01 Cash-Flow Pricing Loops]
    C --> E[Pre-Trade Compliance Gateway: Mandate & Concentration Checks]
    
    E -- Breach Detected --> F[🚨 TRANSACTION SYSTEMATICALLY BLOCKED]
    E -- Limit Cleared --> G[🚀 ROUTED FOR STREET EXECUTION]

    class A,B storage;
    class C,D logic;
    class E,F,G gate;
