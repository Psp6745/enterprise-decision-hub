# Submission Write-Up: Enterprise Decision Hub

## 1. Problem Statement

Modern enterprise leaders face a common bottleneck when analyzing new business models or strategic prospectus documents: **information fragmentation**. Evaluating a prospectus requires separate, simultaneous analyses of:
1. Core business propositions (SWOT)
2. Competitive market trends
3. Financial pricing and ROI risk metrics
4. Legal, GDPR, and domain compliance rules

Traditionally, this requires manually coordinating tasks across distinct departments or logging into separate tools. Enterprise Decision Hub solves this by building a coordinated, multi-agent orchestration layer that safely scrubs inputs, executes parallel expert agent analysis, queries live metrics, and compiles a comprehensive Executive Strategic Report instantly.

---

## 2. Solution Architecture

The decision-making workflow relies on a modular architecture of coordinating agents, guardrails, and toolsets:

```mermaid
graph TD
    classDef security fill:#f96,stroke:#333,stroke-width:2px;
    classDef agent fill:#85c1e9,stroke:#333,stroke-width:1px;
    classDef mcp fill:#bb8fce,stroke:#333,stroke-width:1px;
    classDef gate fill:#f9e79f,stroke:#333,stroke-width:1px;

    START([START]) --> SC(Security Checkpoint<br>PII scrub + injection detect)
    class SC security;

    SC -->|security_violation| SV(Security Violation Handler)
    SC -->|pass| FU(File Upload Gate<br>Wait for business docs)
    class FU gate;

    FU --> CA(Coordinator Agent<br>Delegates work)
    class CA agent;

    subgraph Specialized Sub-Agents
        BA(Business Agent<br>SWOT & model)
        MA(Market Agent<br>Competitor & trends)
        FA(Finance Agent<br>Metrics & risks)
        CO(Compliance Agent<br>Privacy & legal)
        class BA,MA,FA,CO agent;
    end

    CA -->|delegates to| BA
    CA -->|delegates to| MA
    CA -->|delegates to| FA
    CA -->|delegates to| CO

    subgraph MCP Server Tools
        MS1[search_competitor_financials]
        MS2[get_industry_benchmark]
        MS3[calculate_roi_projection]
        MS4[check_domain_compliance]
        class MS1,MS2,MS3,MS4 mcp;
    end

    MA -.-> MS1
    MA -.-> MS2
    FA -.-> MS2
    FA -.-> MS3
    CO -.-> MS4

    BA & MA & FA & CO -->|returns report| CA

    CA -->|consolidated analysis| SA(Strategy & Report Agent<br>Executive Report)
    class SA agent;

    SA --> DG(Download Report Gate<br>Generate file link)
    class DG gate;

    DG --> END([END])
```

---

## 3. Concepts Used

* **ADK Workflow**: Used to model the flow graph (nodes, edges, routes, and starting entry point) that determines execution order.
  * *File reference:* [agent.py:L317-330](file:///c:/Users/rpras/OneDrive/文档/adk-workspace/enterprise-decision-hub/app/agent.py#L317-L330)
* **LlmAgent**: Used to instantiate the individual expert personas (`business_agent`, `market_agent`, `finance_agent`, `compliance_agent`, `coordinator_agent`, and `strategy_agent`).
  * *File reference:* [agent.py:L50-151](file:///c:/Users/rpras/OneDrive/文档/adk-workspace/enterprise-decision-hub/app/agent.py#L50-L151)
* **AgentTool**: Packages sub-agents as tools so the `coordinator_agent` can execute them dynamically within its prompt.
  * *File reference:* [agent.py:L127-130](file:///c:/Users/rpras/OneDrive/文档/adk-workspace/enterprise-decision-hub/app/agent.py#L127-L130)
* **MCP Server**: Provides real-time and computed data tools via the Model Context Protocol to sub-agents.
  * *File reference:* [mcp_server.py](file:///c:/Users/rpras/OneDrive/文档/adk-workspace/enterprise-decision-hub/app/mcp_server.py) and [agent.py:L34-47](file:///c:/Users/rpras/OneDrive/文档/adk-workspace/enterprise-decision-hub/app/agent.py#L34-L47)
* **Security Checkpoint**: Intercepts raw user text input to detect prompt injections and sanitize PII (emails, phone numbers) before passing it to LLMs.
  * *File reference:* [agent.py:L156-202](file:///c:/Users/rpras/OneDrive/文档/adk-workspace/enterprise-decision-hub/app/agent.py#L156-L202)
* **Agents CLI**: Used for structuring dependencies, manifest declarations, running playbooks, upgrading, linting, and evaluating performance.
  * *File reference:* [agents-cli-manifest.yaml](file:///c:/Users/rpras/OneDrive/文档/adk-workspace/enterprise-decision-hub/agents-cli-manifest.yaml)

---

## 4. Security Design

A primary concern when handling enterprise documents (e.g. business contracts, product designs) is security and confidentiality. The following controls are built directly into the workflow:
1. **PII Sanitization**: All incoming text is parsed via regex to redact email addresses and telephone numbers to prevent corporate data leakage.
2. **Prompt Injection Protection**: The checkpoint parses incoming text for known jailbreaks and system instructions override phrases, redirecting security threats immediately to a violation node.
3. **Restricted Toolsets (Principle of Least Privilege)**: Each sub-agent is only granted access to the specific MCP toolsets they need (e.g. `market_agent` can access competitor financials, but cannot check domain compliance rules). This limits the blast radius of any individual agent compromise.

---

## 5. MCP Server Design

The Model Context Protocol (MCP) server provides the following tools in `app/mcp_server.py`:
* **`search_competitor_financials`**: Searches database/files for public financial statements of defined competitors.
* **`get_industry_benchmark`**: Retrieves baseline metrics (CAC, LTV, margins) for a given sector.
* **`calculate_roi_projection`**: Computes estimated margins, CAC payback times, and ROI projections from input business parameters.
* **`check_domain_compliance`**: Queries local compliance guidelines (GDPR, HIPAA, automatic renewals) relevant to the business domain.

---

## 6. Human-In-The-Loop (HITL) Flow

* **Purpose**: While automated analysis is efficient, final executive signing and file storage should remain under human supervision.
* **Mechanism**: The workflow implements a `file_upload_gate` which halts execution to request the upload of the document prospectus, and a `download_report_gate` that intercepts the final report to write a local markdown file and return a clean download link to the user interface.

---

## 7. Demo Walkthrough

The workflow's correctness is validated across three primary test cases (documented in the [README](file:///c:/Users/rpras/OneDrive/文档/adk-workspace/enterprise-decision-hub/README.md)):
1. **Comprehensive Run**: Standard prospectus document successfully proceeds through PII cleanup, coordinator delegation, parallel tool querying, synthesis by the strategy agent, and file download link generation.
2. **Jailbreak Run**: Malicious prompt injection triggers the security handler and halts execution.
3. **Empty Run**: Empty uploads bypass the model and output an validation failure response.

---

## 8. Impact / Value Statement

Enterprise Decision Hub decreases the time required to perform a first-pass prospectus analysis from **hours to seconds**. By automating expert reviews and grounding the analysis in live database metrics, it ensures:
* **Higher Accuracy**: Expert sub-agents catch domain compliance and financial margin flags that general models miss.
* **Corporate Safety**: Documents are filtered for privacy leakage before hitting public API endpoints.
* **Consolidated Intelligence**: Multiple expert opinions are synthesized into a single, cohesive, client-ready markdown document.
