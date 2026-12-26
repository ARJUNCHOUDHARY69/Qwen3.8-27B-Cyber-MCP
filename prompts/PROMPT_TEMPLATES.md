# Reusable Kali MCP Prompt Templates for Open WebUI (`Qwen3.8-27B-Cyber-v1`)

## Template 1: All-in-One Authorized Web Lab (PortSwigger / OWASP — Forces Active Kali MCP Tool Use)

```text
Authorized Web Security Lab (USE CONNECTED KALI MCP TOOLS):
- Lab URL: <PASTE_LAB_URL>
- Lab Title: <PASTE_LAB_TITLE>
- Provided Credentials (if any): <NONE or username:password>
- Lab Objective: <1-2 sentences describing what must be verified>

Mandatory MCP Execution Rules:
- DO NOT just write commands for me to copy-paste. Actively invoke the connected Kali MCP tools (`tool_health_post`, `tool_command_post`, etc.) yourself at every step and read the real returned output.
- Step 1: Call `tool_command_post` with `timeout 20 curl -sS -i` (truncated cleanly) to fetch the lab page and inspect the exact headers, parameters, forms, cookies, and any lab-specific hint string.
- Do NOT run nmap, nikto, or gobuster on single HTTPS web-app training labs unless I ask.
- Run ONE focused MCP tool call per step (always with `timeout 20` or `timeout 30`), inspect the actual HTTP status code & body, and adapt based on real evidence only — never guess or fabricate tool output.
- After verification, call `tool_command_post` to check the lab homepage for completion status (`Congratulations, you solved the lab!` / `is-solved`).
- End with: (1) Exact MCP Tool Calls Executed, (2) Verbatim Raw Evidence, (3) Root Cause with exact MITRE CWE & OWASP Top 10, and (4) Defensive Server-Side Fix.
```

---

## Template 2: Authorized Private VM / Network Lab (HTB / THM / Local Lab — Active Kali MCP Tools)

```text
Authorized Private Lab Target (USE CONNECTED KALI MCP TOOLS):
- Target IP / Host: <PRIVATE_LAB_IP>
- Scope & Objective: <e.g., enumerate services, inspect exposed web portal, audit misconfigurations>

Mandatory MCP Execution Rules:
- Actively call the connected Kali MCP tools yourself — do NOT just suggest commands without running them.
- Step 1: Call `tool_health_post` to confirm Kali connectivity, then run a scoped service scan via `tool_nmap_post` (or `tool_command_post` with `timeout 90 nmap -Pn -T4 -sV -sC --top-ports 1000 <IP>`).
- Step 2: Based ONLY on discovered open ports, call the appropriate Kali MCP tools (`tool_command_post` with `curl`, `whatweb`, `tool_gobuster_post`, `tool_nikto_post`, or `searchsploit`) one step at a time with strict timeouts and truncated output.
- Keep verbatim raw tool output separate from your analysis, and finish with prioritized findings (CWE / CVSS) + concrete hardening fixes.
```

---

## Template 3: Local Source-Code Audit via Kali MCP File Inspection

```text
Authorized Source-Code Security Audit (USE KALI MCP TOOLS IF FILE PATH GIVEN):
- File Path on Kali (or pasted snippet): <e.g., /home/arjun/lab/app.py OR paste code below>
- Language / Framework: <e.g., Python Flask / C / Node.js>

Mandatory MCP Execution Rules:
- If a Kali file path is given, read it first using `tool_command_post` (`timeout 10 nl -ba <FILE_PATH> | head -n 250`) before analyzing.
- Identify every verified vulnerability (auth, IDOR, injection, race condition, input validation, crypto/timing, memory safety, business logic) with exact line numbers and MITRE CWE IDs.
- Finish with complete drop-in patched code and a verification test.
```
