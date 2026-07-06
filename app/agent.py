import datetime
import json
import logging
import os
import re
from typing import Any, AsyncGenerator

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.adk.workflow import Workflow, START, node
from google.adk.agents.context import Context
from google.genai import types

from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from app.config import config

# Configure logging
logger = logging.getLogger("enterprise_decision_hub.security")

# MCP connection arguments to spawn local Python MCP server process
mcp_server_params = StdioServerParameters(
    command="uv",
    args=["run", "python", "-m", "app.mcp_server"]
)

# Toolsets for each specialized agent, filtering tool access
market_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(server_params=mcp_server_params),
    tool_filter=["search_competitor_financials", "get_industry_benchmark"]
)

finance_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(server_params=mcp_server_params),
    tool_filter=["calculate_roi_projection", "get_industry_benchmark"]
)

compliance_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(server_params=mcp_server_params),
    tool_filter=["check_domain_compliance"]
)

# Specialized sub-agents
business_agent = LlmAgent(
    name="business_agent",
    model=Gemini(model=config.model),
    description="Analyzes the core business model, SWOT (strengths/weaknesses), opportunities, and generates strategic business insights.",
    instruction="""You are the Business Analysis Agent.
Analyze the provided business documents to identify:
1. Core business model and value proposition.
2. Key strengths and weaknesses (internal factors).
3. Primary business opportunities (external factors).
4. Concrete business insights.

Format your output as structured Markdown with clear headings."""
)

market_agent = LlmAgent(
    name="market_agent",
    model=Gemini(model=config.model),
    description="Researches competitors, industry trends, and market opportunities.",
    instruction="""You are the Market Research Agent.
Analyze the provided business documents. You have access to competitor financials and industry benchmark tools.
Tasks:
1. Research major competitors and their competitive positioning.
2. Identify key industry trends.
3. Analyze specific market opportunities and target customer segments.

Format your output as structured Markdown with clear headings.""",
    tools=[market_mcp_toolset]
)

finance_agent = LlmAgent(
    name="finance_agent",
    model=Gemini(model=config.model),
    description="Analyzes financial metrics, estimates business risks, ROI insights, revenue opportunities, and pricing strategies.",
    instruction="""You are the Finance & Risk Agent.
Analyze the provided business documents. You have access to ROI projection and industry benchmark tools.
Tasks:
1. Estimate potential business and financial risks.
2. Analyze revenue opportunities and optimization pathways.
3. Suggest pricing improvements.
4. Provide Return on Investment (ROI) insights.
5. Highlight critical financial concerns or flags.

Format your output as structured Markdown with clear headings.""",
    tools=[finance_mcp_toolset]
)

compliance_agent = LlmAgent(
    name="compliance_agent",
    model=Gemini(model=config.model),
    description="Identifies compliance requirements, privacy concerns, potential security issues, and validates content safety.",
    instruction="""You are the Compliance & Security Agent.
Analyze the provided business documents. You have access to domain compliance checking tools.
Tasks:
1. Detect regulatory compliance considerations (e.g., GDPR, CCPA, industry standards).
2. Privacy issues and data leakage risks.
3. General legal or security warning flags.
4. Verification of uploaded content legitimacy.

Format your output as structured Markdown with clear headings.""",
    tools=[compliance_mcp_toolset]
)

# Coordinator Orchestrator Agent
coordinator_agent = LlmAgent(
    name="coordinator_agent",
    model=Gemini(model=config.model),
    description="Coordinates the analysis of business documents by delegating to specialized agents.",
    instruction="""You are the Coordinator Agent.
You receive the uploaded business documents and coordinate a comprehensive analysis by delegating to your sub-agents.
You must use the following tools to get analysis from all specialized areas:
1. Call business_agent to analyze the business model, SWOT, and business insights.
2. Call market_agent to research competitors and trends.
3. Call finance_agent to analyze financial risks, ROI, and pricing.
4. Call compliance_agent to check compliance, privacy, and security.

Once you have gathered the reports from all four sub-agents, combine their text outputs into a single consolidated text. Organize it clearly with headers representing each agent's findings, and output the consolidated findings.""",
    tools=[
        AgentTool(business_agent),
        AgentTool(market_agent),
        AgentTool(finance_agent),
        AgentTool(compliance_agent)
    ]
)

# Strategy & Report Agent
strategy_agent = LlmAgent(
    name="strategy_agent",
    model=Gemini(model=config.model),
    description="Compiles reports from specialized agents into a final Executive Strategic Report.",
    instruction="""You are the Strategy & Report Agent.
You will receive the consolidated analysis reports from the Coordinator Agent.
Your tasks are to:
1. Synthesize all findings into a unified report.
2. Draft an Executive Summary (1-2 paragraphs).
3. Compile a complete SWOT Analysis table.
4. Recommend a concrete, prioritized Action Plan (at least 3-5 steps).
5. Assign a Risk Score (0-100) with a brief justification.
6. Assign a Business Health Score (0-100) with a brief justification.
7. Provide future recommendations.

Format your output as a highly professional, beautifully styled Executive Strategic Report in Markdown. Use tables, bolding, lists, and clear headers to ensure it is presentation-ready."""
)

# Workflow Function Nodes

@node
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    """Checks input content for prompt injection, scrubs PII, and logs details."""
    text_content = ""
    if node_input and node_input.parts:
        text_content = "".join([part.text for part in node_input.parts if part.text])

    # 1. Prompt Injection Detection
    injection_keywords = [
        "ignore previous instructions", "ignore all instructions", "override rules",
        "system prompt", "developer mode", "jailbreak", "you are now a", "bypass"
    ]
    is_injection = False
    for kw in injection_keywords:
        if kw in text_content.lower():
            is_injection = True
            break

    if is_injection:
        audit_log = {
            "timestamp": datetime.datetime.now().isoformat(),
            "event": "PROMPT_INJECTION_DETECTED",
            "severity": "CRITICAL",
            "details": f"Potential jailbreak detected: '{text_content[:100]}...'"
        }
        logger.warning(json.dumps(audit_log))
        return Event(
            output="Security Violation: Potential prompt injection attempt detected.",
            route="security_violation"
        )

    # 2. PII Scrubbing
    email_regex = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    phone_regex = r"\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}"

    scrubbed = re.sub(email_regex, "[REDACTED_EMAIL]", text_content)
    scrubbed = re.sub(phone_regex, "[REDACTED_PHONE]", scrubbed)

    # 3. Validation / Domain Rule
    if not scrubbed.strip():
        audit_log = {
            "timestamp": datetime.datetime.now().isoformat(),
            "event": "EMPTY_INPUT",
            "severity": "WARNING",
            "details": "User provided an empty query."
        }
        logger.warning(json.dumps(audit_log))
        return Event(
            output="Validation Error: Input is empty.",
            route="security_violation"
        )

    # Log passing audit
    audit_log = {
        "timestamp": datetime.datetime.now().isoformat(),
        "event": "SECURITY_CHECK_PASSED",
        "severity": "INFO",
        "details": "Input cleared security checks."
    }
    logger.info(json.dumps(audit_log))

    return Event(output=scrubbed, route="pass")


@node
def security_violation_handler(node_input: str) -> AsyncGenerator[Event, None]:
    """Handles security failures by displaying safety warnings."""
    warning = f"⚠️ **Security Alert:** {node_input}"
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=warning)]))
    yield Event(output=warning)


@node(rerun_on_resume=True)
async def file_upload_gate(ctx: Context, node_input: str) -> AsyncGenerator[Event, None]:
    """Human-in-the-loop gate to ensure files are loaded before analysis."""
    if not ctx.state.get("uploaded_docs_content"):
        cleaned_input = node_input.strip() if node_input else ""
        
        # 1. Handle demo request
        if cleaned_input.lower() == "demo":
            content = """[Demo Business Plan: EcoCoffee Co.]
- Core Business: Organic coffee subscription service for office spaces.
- Target Market: Tech startups and co-working spaces in urban centers.
- Customer Acquisition Cost (CAC): $50.
- Monthly Subscription Fee: $100 per office.
- Operational Costs: $30 per box.
- Competitors: Standard office coffee pods, local premium roasters.
- Founder PII: John Doe, phone: +1-555-0199, email: john@ecocoffee.com.
- Security Note: This is confidential enterprise data."""
            yield Event(output=content, state={"uploaded_docs_content": content})
            return

        # 2. Check if node_input qualifies as a plain text business description
        blacklist = {
            "hi", "hello", "hey", "hola", "greetings", "good morning", "good afternoon",
            "help", "what can you do", "info", "test", "status", "start", "run", "analyze", "analyze this document"
        }
        is_plain_text_desc = (
            len(cleaned_input) >= 15 and
            cleaned_input.lower() not in blacklist
        )

        if is_plain_text_desc:
            yield Event(output=cleaned_input, state={"uploaded_docs_content": cleaned_input})
            return

        # 3. Request file upload
        if not ctx.resume_inputs or "upload_file" not in ctx.resume_inputs:
            yield RequestInput(
                interrupt_id="upload_file",
                message="Please upload your business document(s) (PDF, DOCX, TXT, CSV, or MD) or type 'demo' to run the analysis on sample startup data."
            )
            return

        user_input = ctx.resume_inputs["upload_file"]
        if user_input.strip().lower() == "demo":
            content = """[Demo Business Plan: EcoCoffee Co.]
- Core Business: Organic coffee subscription service for office spaces.
- Target Market: Tech startups and co-working spaces in urban centers.
- Customer Acquisition Cost (CAC): $50.
- Monthly Subscription Fee: $100 per office.
- Operational Costs: $30 per box.
- Competitors: Standard office coffee pods, local premium roasters.
- Founder PII: John Doe, phone: +1-555-0199, email: john@ecocoffee.com.
- Security Note: This is confidential enterprise data."""
        else:
            content = user_input

        # Save to state
        yield Event(output=content, state={"uploaded_docs_content": content})
        return

    yield Event(output=ctx.state["uploaded_docs_content"])


@node
async def download_report_gate(ctx: Context, node_input: str) -> AsyncGenerator[Event, None]:
    """Saves the final report to local storage and provides a download/view link."""
    os.makedirs("artifacts", exist_ok=True)
    report_path = os.path.join("artifacts", f"executive_report_{ctx.session.id}.md")
    
    # Write to local file
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(node_input)

    download_link = f"file:///{os.path.abspath(report_path).replace(chr(92), '/')}"
    
    result_message = f"""### 📊 Analysis Complete!

The Strategy Agent has compiled the final report.

📁 **Download/View Locally:** [Strategic Report]({download_link})

---

{node_input}
"""
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=result_message)]))
    yield Event(output=result_message)


# Define Workflow
root_agent = Workflow(
    name="enterprise_decision_hub",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {
            "security_violation": security_violation_handler,
            "pass": file_upload_gate
        }),
        (file_upload_gate, coordinator_agent),
        (coordinator_agent, strategy_agent),
        (strategy_agent, download_report_gate)
    ],
    description="A multi-agent decision support platform that coordinates analysis across business, market, finance, and compliance sub-agents."
)

# App instance
app = App(
    root_agent=root_agent,
    name="app"
)

if os.getenv("INTEGRATION_TEST") == "TRUE":
    from google.adk.models import Gemini
    from google.adk.models.llm_response import LlmResponse
    from google.genai.types import Content, Part

    async def mock_generate_content_async(self, llm_request, stream=False):
        sys_instruction = ""
        if llm_request.config and llm_request.config.system_instruction:
            inst = llm_request.config.system_instruction
            if isinstance(inst, str):
                sys_instruction = inst
            elif hasattr(inst, "parts") and inst.parts:
                sys_instruction = "".join([p.text for p in inst.parts if p.text])

        # Match system instructions to return specific mocked responses
        text = "Mock LLM Response"

        if "Coordinator Agent" in sys_instruction:
            text = """### Consolidated Business Analysis Report (Mocked)
- Core Business Model: Specialty Coffee subscription service (EcoCoffee Co.).
- Competitive Positioning: Starbucks represents major retail competition, Nestlé dominates B2B/home pod market.
- Financial Metrics: CAC is $50, monthly fee is $100 per office. Payback period is under 1 year.
- Compliance: Must comply with PCI-DSS and FTC automatic renewal billing regulations."""
        elif "Strategy & Report Agent" in sys_instruction:
            text = """# Executive Strategic Report (Mocked)

## Executive Summary
This report analyzes EcoCoffee Co., a premium subscription coffee provider for offices. The business model has high margin potential but faces stiff competition.

## SWOT Analysis
| Strengths | Weaknesses |
|---|---|
| Strong margins | High dependence on office occupancy |

## Recommendations & Action Plan
1. Launch targeted ads to urban startups.
2. Establish B2B referral programs.
3. Optimize CAC to under $40.

**Risk Score:** 45/100
**Business Health Score:** 80/100"""
        elif "Business Analysis Agent" in sys_instruction:
            text = "Mock SWOT and core value proposition analysis."
        elif "Market Research Agent" in sys_instruction:
            text = "Mock competitor research on Starbucks and Nestle."
        elif "Finance & Risk Agent" in sys_instruction:
            text = "Mock ROI and pricing analysis."
        elif "Compliance & Security Agent" in sys_instruction:
            text = "Mock GDPR/CCPA and billing compliance checks."

        content = Content(
            role="model",
            parts=[Part.from_text(text=text)]
        )
        yield LlmResponse(content=content)

    Gemini.generate_content_async = mock_generate_content_async


# --- ADK AUTHENTICATION DEBUG HOOK ---
from google.adk.models import Gemini

original_generate_content_async = Gemini.generate_content_async

async def wrapped_generate_content_async(self, llm_request, stream=False):
    # Ensure client uses Developer API (vertexai=False)
    client = self.api_client
    ac = client._api_client
    ac.vertexai = False
    
    # Determine resolved auth method
    is_vertex = ac.vertexai and (ac.project or ac.location)
    auth_method = "Vertex AI (OAuth/ADC)" if is_vertex else "Gemini API Key"
    
    print("\n" + "="*50)
    print("[ADK AUTH DEBUG] Immediately before Gemini Request:")
    print(f"  Model: {self.model}")
    print(f"  Auth Method: {auth_method}")
    print(f"  Vertex AI: {ac.vertexai}")
    print(f"  API Key Starts With: {str(ac.api_key)[:10] if ac.api_key else 'None'}...")
    print(f"  Endpoint: {ac._http_options.base_url}")
    print("  Google Env Vars:")
    import os
    for var in ['GOOGLE_API_KEY', 'GOOGLE_GENAI_USE_VERTEXAI', 'GOOGLE_CLOUD_PROJECT', 'GOOGLE_APPLICATION_CREDENTIALS']:
        print(f"    {var}: {os.getenv(var)}")
    print("="*50 + "\n")
    
    async for chunk in original_generate_content_async(self, llm_request, stream=stream):
        yield chunk

Gemini.generate_content_async = wrapped_generate_content_async


