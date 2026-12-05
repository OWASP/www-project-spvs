window.SPVS_CONTROLS = [
  {
    "reqId": "V1.1.1",
    "reqName": "Documented Software Pipeline",
    "reqDescription": "Verify that a documented software pipeline exists.",
    "stage": "Plan",
    "subCategory": "Security Requirements and Risk Assessment",
    "level": 1,
    "tags": [
      "governance"
    ]
  },
  {
    "reqId": "V1.1.2",
    "reqName": "Secure Development Policy Coverage",
    "reqDescription": "Verify that an established secure development policy covers, at minimum, the OWASP Top 10 Continuous Integration/Continuous Delivery (CI/CD) Security Risks.",
    "stage": "Plan",
    "subCategory": "Security Requirements and Risk Assessment",
    "level": 1,
    "tags": [
      "governance"
    ]
  },
  {
    "reqId": "V1.1.3",
    "reqName": "Secure Open Source Software Policy",
    "reqDescription": "Verify that a secure open-source software (OSS) policy is established.",
    "stage": "Plan",
    "subCategory": "Security Requirements and Risk Assessment",
    "level": 1,
    "tags": [
      "governance",
      "dependencies"
    ]
  },
  {
    "reqId": "V1.1.4",
    "reqName": "Secrets and Credentials Policy",
    "reqDescription": "Verify that a security policy for secrets and credentials is established.",
    "stage": "Plan",
    "subCategory": "Security Requirements and Risk Assessment",
    "level": 1,
    "tags": [
      "governance",
      "secrets"
    ]
  },
  {
    "reqId": "V1.1.5",
    "reqName": "Developer Acknowledgement of Secure Development Policy",
    "reqDescription": "Verify that developers have reviewed the secure development policy, specifically as it pertains to the OWASP Top 10 CI/CD Security Risks.",
    "stage": "Plan",
    "subCategory": "Security Requirements and Risk Assessment",
    "level": 1,
    "tags": [
      "governance"
    ]
  },
  {
    "reqId": "V1.1.6",
    "reqName": "Separation of Build, Signing, and Publish Stages",
    "reqDescription": "Verify that build, signing, and publish each run as separate stages on independently managed systems, so that breaking into one stage doesn't automatically give access to the next.",
    "stage": "Plan",
    "subCategory": "Security Requirements and Risk Assessment",
    "level": 3,
    "tags": [
      "build",
      "deployment",
      "integrity"
    ]
  },
  {
    "reqId": "V1.1.7",
    "reqName": "AI Governance Exception Process",
    "reqDescription": "Verify that a documented exception process exists for AI assets or pipeline integrations that cannot meet standard governance requirements, including required compensating controls, time-bounded approval, and mandatory review cadence.",
    "stage": "Plan",
    "subCategory": "Security Requirements and Risk Assessment",
    "level": 2,
    "tags": [
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.1.8",
    "reqName": "AI Risk Acceptance Documentation",
    "reqDescription": "Verify that risk acceptance decisions for AI assets are documented with business justification, risk owner sign-off, and a defined expiration date requiring re-evaluation.",
    "stage": "Plan",
    "subCategory": "Security Requirements and Risk Assessment",
    "level": 2,
    "tags": [
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.1.9",
    "reqName": "Secure Coding Standard",
    "reqDescription": "Verify that a documented secure coding standard covering the languages and frameworks in use is established and required by the secure development policy.",
    "stage": "Plan",
    "subCategory": "Security Requirements and Risk Assessment",
    "level": 1,
    "tags": [
      "governance"
    ]
  },
  {
    "reqId": "V1.2.1",
    "reqName": "Role-Specific Secure Development Training",
    "reqDescription": "Verify that developers and pipeline administrators complete role-specific secure development training at an organization-defined interval.",
    "stage": "Plan",
    "subCategory": "Developer Security Training",
    "level": 1,
    "tags": [
      "governance"
    ]
  },
  {
    "reqId": "V1.3.1",
    "reqName": "MFA for Developer Endpoints and Critical Systems",
    "reqDescription": "Verify that Multi-Factor Authentication (MFA) is enabled for accessing developer laptops and critical systems.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 2,
    "tags": [
      "identity",
      "endpoint"
    ]
  },
  {
    "reqId": "V1.3.2",
    "reqName": "Centralized Identity Provider for All Identities",
    "reqDescription": "Verify that all identities (human and programmatic) are managed through a centralized Identity Provider (IdP).",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 2,
    "tags": [
      "identity"
    ]
  },
  {
    "reqId": "V1.3.3",
    "reqName": "Least Privilege Across Pipeline Tooling",
    "reqDescription": "Verify that each tool in the documented software pipeline has a documented role-to-permission matrix that grants each role only the permissions required for its function.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 3,
    "tags": [
      "access-control"
    ]
  },
  {
    "reqId": "V1.3.4",
    "reqName": "Stale Identity Disablement",
    "reqDescription": "Verify that stale identities are disabled or removed after a predetermined period of inactivity.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 2,
    "tags": [
      "identity"
    ]
  },
  {
    "reqId": "V1.3.5",
    "reqName": "Service Account Token Permission Review",
    "reqDescription": "Verify that service account tokens in the Version Control System (VCS) and in pipeline tools and secret stores are reviewed for excessive permissions.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 2,
    "tags": [
      "access-control",
      "secrets",
      "identity"
    ]
  },
  {
    "reqId": "V1.3.6",
    "reqName": "MFA on the Version Control System",
    "reqDescription": "Verify that the Version Control System (VCS) requires multi-factor authentication (MFA) for all users.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 1,
    "tags": [
      "identity",
      "source-control"
    ]
  },
  {
    "reqId": "V1.3.7",
    "reqName": "Periodic VCS Administrator Audit",
    "reqDescription": "Verify that Version Control System (VCS) administrator accounts are audited at the frequency defined in documented organizational policy.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 2,
    "tags": [
      "access-control",
      "identity",
      "source-control"
    ]
  },
  {
    "reqId": "V1.3.8",
    "reqName": "Secret Encryption at Rest and in Transit",
    "reqDescription": "Verify that secrets are encrypted both at rest and in transit.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 1,
    "tags": [
      "secrets"
    ]
  },
  {
    "reqId": "V1.3.9",
    "reqName": "Phishing-Resistant MFA for Publishing Accounts",
    "reqDescription": "Verify that every account with publish rights to a package requires phishing-resistant multi-factor authentication (MFA), enforced for each package and not satisfied by an organization-level setting alone.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 1,
    "tags": [
      "identity",
      "deployment"
    ]
  },
  {
    "reqId": "V1.3.10",
    "reqName": "Single-Purpose Write Credentials",
    "reqDescription": "Verify that no single credential can write to more than one repository, package, or service. Break broad-access credentials into smaller, single-purpose ones.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 2,
    "tags": [
      "secrets",
      "access-control"
    ]
  },
  {
    "reqId": "V1.3.11",
    "reqName": "Team-Scoped Repository Read Access",
    "reqDescription": "Verify that source code repository read access for all identities, including human users and programmatic identities such as service accounts, CI/CD tokens, and bot accounts, is scoped by team or project and is not granted organization-wide by default.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 2,
    "tags": [
      "access-control",
      "source-control"
    ]
  },
  {
    "reqId": "V1.3.12",
    "reqName": "Read-Only Default Workflow Permissions",
    "reqDescription": "Verify that CI/CD workflow permissions default to read-only at the platform or organization level, and that write permissions are granted only per workflow with documented justification.",
    "stage": "Plan",
    "subCategory": "Identity and Access Management",
    "level": 1,
    "tags": [
      "access-control",
      "build"
    ]
  },
  {
    "reqId": "V1.4.1",
    "reqName": "AI Agent Non-Human Identity Registration",
    "reqDescription": "Verify that all AI agents operating within the SDLC (Software Development Life Cycle) are registered as NHIs (Non-Human Identities) with documented owner, purpose, and approved scope.",
    "stage": "Plan",
    "subCategory": "NHI (Non-Human Identity) Governance for AI Agents",
    "level": 1,
    "tags": [
      "ai-agent",
      "identity",
      "inventory",
      "ai"
    ]
  },
  {
    "reqId": "V1.4.2",
    "reqName": "AI Agent Identity Lifecycle Procedures",
    "reqDescription": "Verify that AI agent NHIs (Non-Human Identities) have defined onboarding and offboarding procedures.",
    "stage": "Plan",
    "subCategory": "NHI (Non-Human Identity) Governance for AI Agents",
    "level": 2,
    "tags": [
      "ai-agent",
      "identity",
      "ai"
    ]
  },
  {
    "reqId": "V1.4.3",
    "reqName": "AI Agent Credential Automated Expiry",
    "reqDescription": "Verify that AI agent NHIs (Non-Human Identities) have automated expiration or disablement controls.",
    "stage": "Plan",
    "subCategory": "NHI (Non-Human Identity) Governance for AI Agents",
    "level": 2,
    "tags": [
      "ai-agent",
      "identity",
      "secrets",
      "ai"
    ]
  },
  {
    "reqId": "V1.4.4",
    "reqName": "Maximum Permission Scope Policy for Agent Identities",
    "reqDescription": "Verify that a policy defines maximum allowable permission scopes for AI agent NHIs (Non-Human Identities).",
    "stage": "Plan",
    "subCategory": "NHI (Non-Human Identity) Governance for AI Agents",
    "level": 2,
    "tags": [
      "ai-agent",
      "access-control",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.4.5",
    "reqName": "AI Agent Permission Review Cadence",
    "reqDescription": "Verify that AI agent NHI (Non-Human Identity) permissions are reviewed on a documented cadence.",
    "stage": "Plan",
    "subCategory": "NHI (Non-Human Identity) Governance for AI Agents",
    "level": 2,
    "tags": [
      "ai-agent",
      "access-control",
      "ai"
    ]
  },
  {
    "reqId": "V1.4.6",
    "reqName": "Inactive AI Agent Identity Disablement",
    "reqDescription": "Verify that inactive AI agent NHIs (Non-Human Identities) are automatically disabled after a defined inactivity threshold.",
    "stage": "Plan",
    "subCategory": "NHI (Non-Human Identity) Governance for AI Agents",
    "level": 2,
    "tags": [
      "ai-agent",
      "identity",
      "ai"
    ]
  },
  {
    "reqId": "V1.5.1",
    "reqName": "Endpoint Protection Running",
    "reqDescription": "Verify that endpoint protection is running on developer laptops.",
    "stage": "Plan",
    "subCategory": "Hardening User Machines",
    "level": 1,
    "tags": [
      "endpoint",
      "monitoring"
    ]
  },
  {
    "reqId": "V1.5.2",
    "reqName": "Endpoint Protection Update Cadence",
    "reqDescription": "Verify that endpoint protection on developer laptops is configured to update routinely.",
    "stage": "Plan",
    "subCategory": "Hardening User Machines",
    "level": 1,
    "tags": [
      "endpoint",
      "configuration"
    ]
  },
  {
    "reqId": "V1.5.3",
    "reqName": "Full Disk Encryption on Developer Laptops",
    "reqDescription": "Verify that full disk encryption is enabled on developer laptops.",
    "stage": "Plan",
    "subCategory": "Hardening User Machines",
    "level": 1,
    "tags": [
      "endpoint",
      "configuration"
    ]
  },
  {
    "reqId": "V1.5.4",
    "reqName": "Patch Management on Developer Laptops",
    "reqDescription": "Verify that patch management is configured and enabled on developer laptops.",
    "stage": "Plan",
    "subCategory": "Hardening User Machines",
    "level": 1,
    "tags": [
      "endpoint",
      "configuration"
    ]
  },
  {
    "reqId": "V1.5.5",
    "reqName": "Automatic Screen Lock on Developer Machines",
    "reqDescription": "Verify that developer machines are configured to lock automatically after a period of inactivity.",
    "stage": "Plan",
    "subCategory": "Hardening User Machines",
    "level": 1,
    "tags": [
      "endpoint",
      "configuration"
    ]
  },
  {
    "reqId": "V1.5.6",
    "reqName": "CIS Benchmark OS Hardening",
    "reqDescription": "Verify that the applicable controls from the relevant CIS Benchmark for OS hardening are in place.",
    "stage": "Plan",
    "subCategory": "Hardening User Machines",
    "level": 3,
    "tags": [
      "configuration",
      "endpoint"
    ]
  },
  {
    "reqId": "V1.6.1",
    "reqName": "Approved Development Tooling",
    "reqDescription": "Verify that developers use only organization-approved Integrated Development Environments (IDEs) and code editors.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 1,
    "tags": [
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V1.6.2",
    "reqName": "Approved IDE Plugins",
    "reqDescription": "Verify that Integrated Development Environment (IDE) and code editor plugins meet organization policy and are approved.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 1,
    "tags": [
      "developer-tools",
      "access-control"
    ]
  },
  {
    "reqId": "V1.6.3",
    "reqName": "IDE Plugin Update Cadence",
    "reqDescription": "Verify that Integrated Development Environment (IDE) and code editor plugins are updated routinely.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 1,
    "tags": [
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V1.6.4",
    "reqName": "Encrypted Developer Tool Communications",
    "reqDescription": "Verify that developer tools are configured to use secure communication protocols (e.g. HTTPS).",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 2,
    "tags": [
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V1.6.5",
    "reqName": "IDE Extension Allowlisting and Checksum Verification",
    "reqDescription": "Verify that IDE extensions are limited to a centrally approved list, pinned to a specific version, and verified by checksum at install and update, with auto-update disabled or routed through the same approval and verification process.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 2,
    "tags": [
      "developer-tools",
      "access-control",
      "integrity"
    ]
  },
  {
    "reqId": "V1.6.6",
    "reqName": "Developer Tool Inventory Drift Monitoring",
    "reqDescription": "Verify that developer tool installations, configuration files, and extension or add-on inventory are monitored for unauthorized changes, and that alerts are routed to a documented response process.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 2,
    "tags": [
      "developer-tools",
      "monitoring",
      "inventory"
    ]
  },
  {
    "reqId": "V1.6.7",
    "reqName": "Developer Tool Egress Destination Governance",
    "reqDescription": "Verify that runtime communication destinations of installed developer tool extensions and add-ons are governed by a destination allowlist or a documented destination policy with periodic review, and that communication with a destination outside the allowlist or policy triggers an alert.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 3,
    "tags": [
      "developer-tools",
      "network",
      "monitoring"
    ]
  },
  {
    "reqId": "V1.6.8",
    "reqName": "Developer Toolchain Isolation from Host",
    "reqDescription": "Verify that developer toolchain execution is isolated from host operating system credentials, configuration files, and network resources through containerized development environments, sandboxed application profiles, or equivalent process-level isolation.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 3,
    "tags": [
      "developer-tools",
      "configuration",
      "endpoint"
    ]
  },
  {
    "reqId": "V1.6.9",
    "reqName": "Workspace Trust Before Repository Open",
    "reqDescription": "Verify that opening a cloned or downloaded repository in a developer tool cannot trigger automatic code execution, including workspace task auto-run, tool activation hooks, and container initialization, until the user has explicitly assigned trust to that workspace.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 1,
    "tags": [
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V1.6.10",
    "reqName": "Approved AI Coding Assistant Policy",
    "reqDescription": "Verify that a policy governs which AI coding assistants and AI-powered development tools are approved for use, and that approved tools have documented data handling practices including code transmission scope, training data use restrictions, and retention limitations.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 1,
    "tags": [
      "developer-tools",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.6.11",
    "reqName": "Development Tooling Version Currency",
    "reqDescription": "Verify that each approved Integrated Development Environment (IDE) and code editor runs a vendor-supported version and is updated to new releases within an organization-defined timeframe.",
    "stage": "Plan",
    "subCategory": "Developer Tool Operation",
    "level": 1,
    "tags": [
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V1.7.1",
    "reqName": "AI Shadow Tooling Discovery Process",
    "reqDescription": "Verify that a documented discovery process exists to identify unauthorized or ungoverned AI tooling within the SDLC (Software Development Life Cycle) and pipeline environment.",
    "stage": "Plan",
    "subCategory": "AI Asset Discovery and Inventory Governance",
    "level": 2,
    "tags": [
      "inventory",
      "ai"
    ]
  },
  {
    "reqId": "V1.7.2",
    "reqName": "AI Tool and Framework Inventory",
    "reqDescription": "Verify that AI tools and agent frameworks are recorded in an AI asset inventory prior to production pipeline use.",
    "stage": "Plan",
    "subCategory": "AI Asset Discovery and Inventory Governance",
    "level": 1,
    "tags": [
      "inventory",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V1.7.3",
    "reqName": "Model Integration and Endpoint Inventory",
    "reqDescription": "Verify that model integrations and external model endpoints are recorded in an AI asset inventory prior to production pipeline use.",
    "stage": "Plan",
    "subCategory": "AI Asset Discovery and Inventory Governance",
    "level": 1,
    "tags": [
      "inventory",
      "ai"
    ]
  },
  {
    "reqId": "V1.7.4",
    "reqName": "MCP and Tool Server Inventory",
    "reqDescription": "Verify that MCP (Model Context Protocol) and tool servers are recorded in an AI asset inventory prior to production pipeline use.",
    "stage": "Plan",
    "subCategory": "AI Asset Discovery and Inventory Governance",
    "level": 1,
    "tags": [
      "inventory",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V1.7.5",
    "reqName": "Retrieval Source Inventory",
    "reqDescription": "Verify that retrieval sources used by pipeline-integrated agents are recorded in an AI asset inventory prior to production pipeline use.",
    "stage": "Plan",
    "subCategory": "AI Asset Discovery and Inventory Governance",
    "level": 2,
    "tags": [
      "inventory",
      "ai"
    ]
  },
  {
    "reqId": "V1.7.6",
    "reqName": "Unapproved AI Asset Integration Block",
    "reqDescription": "Verify that a pipeline release gate blocks production pipeline integration of any AI asset that lacks a completed governance review record in the AI asset inventory.",
    "stage": "Plan",
    "subCategory": "AI Asset Discovery and Inventory Governance",
    "level": 2,
    "tags": [
      "change-control",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.7.7",
    "reqName": "AI Asset Inventory Attribute Completeness",
    "reqDescription": "Verify that AI asset inventory entries include ownership, risk classification, approved usage scope, and data sensitivity impact.",
    "stage": "Plan",
    "subCategory": "AI Asset Discovery and Inventory Governance",
    "level": 2,
    "tags": [
      "inventory",
      "ai"
    ]
  },
  {
    "reqId": "V1.8.1",
    "reqName": "Role-Based Access Control in Version Control",
    "reqDescription": "Verify that the Version Control System (VCS) enforces role-based access control (RBAC) using documented role definitions that grant each role only the permissions it requires.",
    "stage": "Plan",
    "subCategory": "Source Code Management Hardening",
    "level": 1,
    "tags": [
      "source-control",
      "access-control"
    ]
  },
  {
    "reqId": "V1.8.2",
    "reqName": "Ignore File Coverage for Sensitive Content",
    "reqDescription": "Verify that each repository contains a version control ignore file configured to exclude files that commonly hold sensitive data from commits.",
    "stage": "Plan",
    "subCategory": "Source Code Management Hardening",
    "level": 1,
    "tags": [
      "source-control",
      "secrets"
    ]
  },
  {
    "reqId": "V1.8.3",
    "reqName": "Branch Schema Enforcement",
    "reqDescription": "Verify that the Version Control System (VCS) enforces a documented branch naming convention.",
    "stage": "Plan",
    "subCategory": "Source Code Management Hardening",
    "level": 3,
    "tags": [
      "source-control",
      "configuration"
    ]
  },
  {
    "reqId": "V1.8.4",
    "reqName": "Pipeline-Side Commit Author Verification",
    "reqDescription": "Verify that the pipeline verifies the author of each commit, without relying on warnings shown in the Version Control System (VCS) web interface.",
    "stage": "Plan",
    "subCategory": "Source Code Management Hardening",
    "level": 2,
    "tags": [
      "source-control",
      "integrity",
      "identity"
    ]
  },
  {
    "reqId": "V1.9.1",
    "reqName": "AIBOM Scope Policy",
    "reqDescription": "Verify that an AIBOM (AI Bill of Materials) policy defines required scope for models, datasets, prompts, agent frameworks/SDKs (Software Development Kits), tool servers, retrieval sources, and external endpoints.",
    "stage": "Plan",
    "subCategory": "AIBOM (AI Bill of Materials) Governance",
    "level": 2,
    "tags": [
      "provenance",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.9.2",
    "reqName": "AIBOM Schema and Format Policy",
    "reqDescription": "Verify that an AIBOM (AI Bill of Materials) policy defines approved schemas/formats and required machine-readable output.",
    "stage": "Plan",
    "subCategory": "AIBOM (AI Bill of Materials) Governance",
    "level": 2,
    "tags": [
      "provenance",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.9.3",
    "reqName": "AIBOM Mandatory Field Policy",
    "reqDescription": "Verify that an AIBOM (AI Bill of Materials) policy defines mandatory fields and completeness requirements.",
    "stage": "Plan",
    "subCategory": "AIBOM (AI Bill of Materials) Governance",
    "level": 2,
    "tags": [
      "provenance",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.9.4",
    "reqName": "AIBOM Integrity Protection Policy",
    "reqDescription": "Verify that an AIBOM (AI Bill of Materials) policy defines signing or integrity-protection requirements.",
    "stage": "Plan",
    "subCategory": "AIBOM (AI Bill of Materials) Governance",
    "level": 3,
    "tags": [
      "provenance",
      "integrity",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.9.5",
    "reqName": "AIBOM Retention and Access Policy",
    "reqDescription": "Verify that an AIBOM (AI Bill of Materials) policy defines retention and access control requirements.",
    "stage": "Plan",
    "subCategory": "AIBOM (AI Bill of Materials) Governance",
    "level": 2,
    "tags": [
      "provenance",
      "access-control",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V1.9.6",
    "reqName": "AIBOM Ownership Assignment",
    "reqDescription": "Verify that each pipeline-integrated AI system/agent has an assigned AIBOM (AI Bill of Materials) owner accountable for accuracy and updates.",
    "stage": "Plan",
    "subCategory": "AIBOM (AI Bill of Materials) Governance",
    "level": 2,
    "tags": [
      "provenance",
      "inventory",
      "ai"
    ]
  },
  {
    "reqId": "V1.9.7",
    "reqName": "AIBOM Regeneration Triggers",
    "reqDescription": "Verify that documented triggers require AIBOM (AI Bill of Materials) regeneration upon model, dataset, prompt, retrieval source, tool server, framework, or endpoint changes.",
    "stage": "Plan",
    "subCategory": "AIBOM (AI Bill of Materials) Governance",
    "level": 2,
    "tags": [
      "provenance",
      "ai"
    ]
  },
  {
    "reqId": "V1.9.8",
    "reqName": "Criticality-Tiered AIBOM Depth",
    "reqDescription": "Verify that AIBOM (AI Bill of Materials) depth requirements are tiered by AI system criticality classification.",
    "stage": "Plan",
    "subCategory": "AIBOM (AI Bill of Materials) Governance",
    "level": 3,
    "tags": [
      "provenance",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V2.1.1",
    "reqName": "Lint Scanning Cadence",
    "reqDescription": "Verify that linting with code style, formatting, and syntax bug rules runs before each commit.",
    "stage": "Develop",
    "subCategory": "Software Quality",
    "level": 1,
    "tags": [
      "security-scanner"
    ]
  },
  {
    "reqId": "V2.1.2",
    "reqName": "Lint Finding Remediation",
    "reqDescription": "Verify that lint findings at or above an organization-defined severity are remediated before commit.",
    "stage": "Develop",
    "subCategory": "Software Quality",
    "level": 1,
    "tags": [
      "security-scanner"
    ]
  },
  {
    "reqId": "V2.2.1",
    "reqName": "Security Code Review Policy",
    "reqDescription": "Verify that changes designated by the security code review policy are approved before merge by a human application security specialist or trained security champion.",
    "stage": "Develop",
    "subCategory": "Code Review and Analysis",
    "level": 2,
    "tags": [
      "change-control",
      "source-control"
    ]
  },
  {
    "reqId": "V2.3.1",
    "reqName": "Pre-Commit First Party Code Scanning",
    "reqDescription": "Verify that a first-party code security tool scans source code before commit.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools"
    ]
  },
  {
    "reqId": "V2.3.2",
    "reqName": "Developer First Party Scanning Tool Version Currency",
    "reqDescription": "Verify that the first-party code security tool in the development environment runs a vendor-supported version and is updated to new releases within an organization-defined timeframe.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V2.3.3",
    "reqName": "Developer First Party Scanning Ruleset Freshness",
    "reqDescription": "Verify that each scan by the first-party code security tool in the development environment uses the latest ruleset available from its approved update source.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V2.3.4",
    "reqName": "Pre-Commit Dependency Scanning",
    "reqDescription": "Verify that a dependency analysis tool scans third-party components, including open source software (OSS), for known vulnerabilities before commit.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "dependencies",
      "developer-tools"
    ]
  },
  {
    "reqId": "V2.3.5",
    "reqName": "Developer Dependency Scanning Tool Version Currency",
    "reqDescription": "Verify that the dependency analysis tool in the development environment runs a vendor-supported version and is updated to new releases within an organization-defined timeframe.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration",
      "dependencies"
    ]
  },
  {
    "reqId": "V2.3.6",
    "reqName": "Developer Dependency Scanning Vulnerability Database Freshness",
    "reqDescription": "Verify that each scan by the dependency analysis tool in the development environment uses the latest vulnerability database available from its approved update source.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration",
      "dependencies"
    ]
  },
  {
    "reqId": "V2.3.7",
    "reqName": "Pre-Commit Secrets Detection Scanning",
    "reqDescription": "Verify that a secret detection tool scans changes before commit.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "secrets",
      "security-scanner",
      "developer-tools"
    ]
  },
  {
    "reqId": "V2.3.8",
    "reqName": "Developer Secrets Detection Tool Version Currency",
    "reqDescription": "Verify that the secret detection tool in the development environment runs a vendor-supported version and is updated to new releases within an organization-defined timeframe.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration",
      "secrets"
    ]
  },
  {
    "reqId": "V2.3.9",
    "reqName": "Developer Secrets Detection Rule Freshness",
    "reqDescription": "Verify that each scan by the secret detection tool in the development environment uses the latest detection rules available from its approved update source.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration",
      "secrets"
    ]
  },
  {
    "reqId": "V2.3.10",
    "reqName": "Pre-Commit IaC Security Scanning",
    "reqDescription": "Verify that an Infrastructure as Code (IaC) security tool scans IaC files before commit.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V2.3.11",
    "reqName": "Developer IaC Scanning Tool Version Currency",
    "reqDescription": "Verify that the Infrastructure as Code (IaC) security tool in the development environment runs a vendor-supported version and is updated to new releases within an organization-defined timeframe.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V2.3.12",
    "reqName": "Developer IaC Scanning Ruleset Freshness",
    "reqDescription": "Verify that each scan by the Infrastructure as Code (IaC) security tool in the development environment uses the latest ruleset available from its approved update source.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V2.3.13",
    "reqName": "Developer IaC Policy Check Configuration",
    "reqDescription": "Verify that the Infrastructure as Code (IaC) security tool is configured to check the organization's IaC security policies.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "configuration"
    ]
  },
  {
    "reqId": "V2.3.14",
    "reqName": "Third Party Library Patch Currency",
    "reqDescription": "Verify that third-party libraries are updated to a patched version within organization-defined timeframes tiered by vulnerability severity after a security patch is released.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "dependencies",
      "configuration"
    ]
  },
  {
    "reqId": "V2.3.15",
    "reqName": "Pre-Commit Security Scanning",
    "reqDescription": "Verify that every security scan type required by the organization's security policy runs in the development environment before commit.",
    "stage": "Develop",
    "subCategory": "Perform Security Checks",
    "level": 2,
    "tags": [
      "security-scanner",
      "developer-tools",
      "source-control"
    ]
  },
  {
    "reqId": "V2.4.1",
    "reqName": "AI-Generated Change Review Enforcement",
    "reqDescription": "Verify that AI-generated changes cannot bypass mandatory peer review and branch protection controls.",
    "stage": "Develop",
    "subCategory": "AI-Assisted Secure Development Controls",
    "level": 1,
    "tags": [
      "change-control",
      "source-control",
      "ai"
    ]
  },
  {
    "reqId": "V2.4.2",
    "reqName": "Security Analysis of AI-Generated Code",
    "reqDescription": "Verify that Artificial Intelligence (AI)-generated source code passes through the same automated security analysis as all other source code before merge, with no bypass for AI tool or agent identities.",
    "stage": "Develop",
    "subCategory": "AI-Assisted Secure Development Controls",
    "level": 1,
    "tags": [
      "security-scanner",
      "change-control",
      "ai"
    ]
  },
  {
    "reqId": "V2.4.3",
    "reqName": "Dependency and License Analysis of AI-Generated Code",
    "reqDescription": "Verify that dependencies introduced by Artificial Intelligence (AI)-generated source code pass through the same automated vulnerability and license analysis as all other dependencies before merge, with no bypass for AI tool or agent identities.",
    "stage": "Develop",
    "subCategory": "AI-Assisted Secure Development Controls",
    "level": 1,
    "tags": [
      "dependencies",
      "security-scanner",
      "change-control",
      "ai"
    ]
  },
  {
    "reqId": "V2.4.4",
    "reqName": "Secret Detection on AI-Generated Changes",
    "reqDescription": "Verify that Artificial Intelligence (AI)-generated changes pass through the same automated secret and credential detection as all other changes before merge, with no bypass for AI tool or agent identities.",
    "stage": "Develop",
    "subCategory": "AI-Assisted Secure Development Controls",
    "level": 1,
    "tags": [
      "secrets",
      "security-scanner",
      "change-control",
      "ai"
    ]
  },
  {
    "reqId": "V2.4.5",
    "reqName": "Misconfiguration Analysis of AI-Generated IaC",
    "reqDescription": "Verify that Artificial Intelligence (AI)-generated infrastructure as code (IaC) passes through the same automated misconfiguration analysis as all other IaC before merge or deployment, with no bypass for AI tool or agent identities.",
    "stage": "Develop",
    "subCategory": "AI-Assisted Secure Development Controls",
    "level": 1,
    "tags": [
      "configuration",
      "security-scanner",
      "change-control",
      "ai"
    ]
  },
  {
    "reqId": "V2.5.1",
    "reqName": "No Hardcoded Credentials in Repositories",
    "reqDescription": "Verify that credentials are not hardcoded in code repositories or pipeline configuration files.",
    "stage": "Develop",
    "subCategory": "Credential Hygiene",
    "level": 1,
    "tags": [
      "secrets",
      "source-control"
    ]
  },
  {
    "reqId": "V2.5.2",
    "reqName": "No Plaintext Secrets in Local Environment Files",
    "reqDescription": "Verify that local environment files are never used to store secrets in plain text. Use a secrets manager or encrypted storage instead.",
    "stage": "Develop",
    "subCategory": "Credential Hygiene",
    "level": 1,
    "tags": [
      "secrets",
      "endpoint"
    ]
  },
  {
    "reqId": "V2.5.3",
    "reqName": "System Prompt Secret Review Before Commit",
    "reqDescription": "Verify that system prompts authored during development are reviewed for embedded secrets, credentials, API keys, and sensitive organizational data prior to being committed to version control.",
    "stage": "Develop",
    "subCategory": "Credential Hygiene",
    "level": 1,
    "tags": [
      "secrets",
      "change-control",
      "ai"
    ]
  },
  {
    "reqId": "V2.6.1",
    "reqName": "Approved Dependency Sources",
    "reqDescription": "Verify that dependencies are fetched only from organization-approved package sources.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 2,
    "tags": [
      "dependencies",
      "access-control"
    ]
  },
  {
    "reqId": "V2.6.2",
    "reqName": "Dependency Hash Verification",
    "reqDescription": "Verify that fetched dependencies are checked against known cryptographic hashes before use.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 2,
    "tags": [
      "dependencies",
      "integrity"
    ]
  },
  {
    "reqId": "V2.6.3",
    "reqName": "Dependency Version Pinning",
    "reqDescription": "Verify that dependency versions are pinned to exact versions in manifest files or lockfiles.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 1,
    "tags": [
      "dependencies",
      "integrity"
    ]
  },
  {
    "reqId": "V2.6.4",
    "reqName": "Install Script Execution Disabled by Default",
    "reqDescription": "Verify that scripts which run automatically during package installation, such as preinstall or postinstall hooks, are turned off by default. Only turn them on for packages that have been specifically reviewed and approved.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 1,
    "tags": [
      "dependencies",
      "configuration"
    ]
  },
  {
    "reqId": "V2.6.5",
    "reqName": "Package Risk Signal Screening",
    "reqDescription": "Verify that new packages and package versions that fail screening for defined risk signals, including at minimum install scripts, low maintainer count, recent maintainer or ownership change, and no linked source repository, are blocked from development and build environments.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 2,
    "tags": [
      "dependencies",
      "change-control"
    ]
  },
  {
    "reqId": "V2.6.6",
    "reqName": "Package Publish-Age Cooldown",
    "reqDescription": "Verify that a new package version is blocked from development and build environments until it reaches an organization-defined minimum publish age.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 2,
    "tags": [
      "dependencies",
      "change-control"
    ]
  },
  {
    "reqId": "V2.6.7",
    "reqName": "Lockfile Change Verification",
    "reqDescription": "Verify that lockfiles are checked for unexpected changes, such as a different package source or a hash that doesn't match the manifest file, before a build trusts them.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 2,
    "tags": [
      "dependencies",
      "integrity"
    ]
  },
  {
    "reqId": "V2.6.8",
    "reqName": "Dependency Count and Depth Review",
    "reqDescription": "Verify that a documented review of third-party dependency count and transitive depth occurs at an organization-defined interval and records a keep or remove decision for each dependency the review flags.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 3,
    "tags": [
      "dependencies",
      "inventory"
    ]
  },
  {
    "reqId": "V2.6.9",
    "reqName": "Private Registry Proxy for Public Packages",
    "reqDescription": "Verify that packages from public registries are consumed through a private registry proxy or mirror, and that direct installation from public registries is blocked in CI/CD environments.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 2,
    "tags": [
      "dependencies",
      "access-control"
    ]
  },
  {
    "reqId": "V2.6.10",
    "reqName": "Package Name Similarity Screening",
    "reqDescription": "Verify that a requested package name is screened against known-good internal and public names before first resolution, and that a near-match to an existing name, or a name never previously used in the organization, requires review before install.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 2,
    "tags": [
      "dependencies",
      "change-control"
    ]
  },
  {
    "reqId": "V2.6.11",
    "reqName": "Open Source Secure Coding Policy Enforcement",
    "reqDescription": "Verify that an automated check in the development workflow enforces the secure open source software (OSS) policy by failing changes that introduce open source components that violate the policy.",
    "stage": "Develop",
    "subCategory": "3rd Party library Audit",
    "level": 1,
    "tags": [
      "dependencies",
      "governance",
      "change-control"
    ]
  },
  {
    "reqId": "V2.7.1",
    "reqName": "Automated Unit Test Execution on Change",
    "reqDescription": "Verify that unit tests are automated and run on every code change.",
    "stage": "Develop",
    "subCategory": "Unit Testing",
    "level": 2,
    "tags": [
      "testing"
    ]
  },
  {
    "reqId": "V2.7.2",
    "reqName": "Unit Test Coverage of Security-Relevant Paths",
    "reqDescription": "Verify that unit tests cover security-relevant code paths.",
    "stage": "Develop",
    "subCategory": "Unit Testing",
    "level": 2,
    "tags": [
      "testing"
    ]
  },
  {
    "reqId": "V3.1.1",
    "reqName": "Build Server Hardening and Patching",
    "reqDescription": "Verify that build servers are hardened and regularly patched.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 1,
    "tags": [
      "configuration",
      "build"
    ]
  },
  {
    "reqId": "V3.1.2",
    "reqName": "Build Server Access Restriction",
    "reqDescription": "Verify that access to build servers is restricted to authorized personnel only.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 2,
    "tags": [
      "access-control",
      "build"
    ]
  },
  {
    "reqId": "V3.1.3",
    "reqName": "Build Server Access Monitoring",
    "reqDescription": "Verify that build servers are monitored for unauthorized access attempts.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 2,
    "tags": [
      "monitoring",
      "access-control",
      "build"
    ]
  },
  {
    "reqId": "V3.1.4",
    "reqName": "Build System Hardening to Platform Guidance",
    "reqDescription": "Verify that build systems are hardened according to the guidelines for the specific platform or industry guidelines where available.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 2,
    "tags": [
      "configuration",
      "build"
    ]
  },
  {
    "reqId": "V3.1.5",
    "reqName": "Build System Misconfiguration Review",
    "reqDescription": "Verify that build systems are regularly reviewed for security misconfigurations.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 3,
    "tags": [
      "configuration",
      "build"
    ]
  },
  {
    "reqId": "V3.1.6",
    "reqName": "No Interpolation of External Text into Pipeline Commands",
    "reqDescription": "Verify that text coming from outside the organization, such as a contributor's branch name, commit message, or pull request title, is never inserted directly into a command that the pipeline runs.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 1,
    "tags": [
      "configuration"
    ]
  },
  {
    "reqId": "V3.1.7",
    "reqName": "Lockfile-Exact Dependency Installation",
    "reqDescription": "Verify that build and CI/CD pipelines install dependencies using a command that installs exactly what's listed in the lockfile, instead of a command that can pull in newer versions on its own.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 1,
    "tags": [
      "dependencies",
      "integrity"
    ]
  },
  {
    "reqId": "V3.1.8",
    "reqName": "Separate Build and Publish Stages",
    "reqDescription": "Verify that build and publish run as separate pipeline stages with the built artifact held between them for review, and that no single pipeline run can both build and publish without that check.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 2,
    "tags": [
      "deployment",
      "artifacts",
      "change-control"
    ]
  },
  {
    "reqId": "V3.1.9",
    "reqName": "Automated Scanning of Pipeline Definition Changes",
    "reqDescription": "Verify that every change to a pipeline or workflow file is scanned by an automated tool before it's merged, checking for unsafe triggers, unescaped external input in commands, and permissions broader than needed.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 2,
    "tags": [
      "security-scanner",
      "change-control"
    ]
  },
  {
    "reqId": "V3.1.10",
    "reqName": "Container Base Image Digest Pinning",
    "reqDescription": "Verify that every container base image used in a build or CI step is pinned to a specific digest, and that the pipeline fails when the digest does not match the expected value.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 2,
    "tags": [
      "integrity",
      "dependencies",
      "build"
    ]
  },
  {
    "reqId": "V3.1.11",
    "reqName": "Ephemeral or Re-Imaged CI/CD Runners",
    "reqDescription": "Verify that CI/CD runners are ephemeral and destroyed after each job, or that persistent runners are re-imaged on a defined schedule and scanned for tampering before reuse.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 2,
    "tags": [
      "build",
      "integrity"
    ]
  },
  {
    "reqId": "V3.1.12",
    "reqName": "Egress-Restricted Install and Build Isolation",
    "reqDescription": "Verify that dependency installation and build execution occur in an isolated environment whose outbound network access is denied by default and permitted only to approved package sources and explicitly approved endpoints, so that code executing during install or build cannot download additional stages or send data to arbitrary destinations.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 2,
    "tags": [
      "network",
      "build",
      "dependencies"
    ]
  },
  {
    "reqId": "V3.1.13",
    "reqName": "Agent Execution Resource Limits",
    "reqDescription": "Verify that AI agent execution environments enforce resource consumption limits including maximum CPU, memory, wall-clock execution time, and external API call quotas per invocation.",
    "stage": "Integrate (CI*)",
    "subCategory": "Security of Pipeline Environment",
    "level": 2,
    "tags": [
      "ai-agent",
      "configuration",
      "ai"
    ]
  },
  {
    "reqId": "V3.2.1",
    "reqName": "Isolated Agent Runtime Environments",
    "reqDescription": "Verify that AI agent executions occur in isolated runtime environments appropriate to task sensitivity.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Runtime Isolation",
    "level": 2,
    "tags": [
      "configuration",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.2.2",
    "reqName": "Ephemeral Agent Execution Environments",
    "reqDescription": "Verify that AI agent execution environments are ephemeral and destroyed after job completion.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Runtime Isolation",
    "level": 2,
    "tags": [
      "configuration",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.2.3",
    "reqName": "Agent Filesystem Workspace Confinement",
    "reqDescription": "Verify that agent filesystem access is restricted to the designated workspace.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Runtime Isolation",
    "level": 2,
    "tags": [
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.2.4",
    "reqName": "Host Mount and Credential Directory Isolation",
    "reqDescription": "Verify that agent execution environments are prevented from accessing host mounts and credential directories.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Runtime Isolation",
    "level": 2,
    "tags": [
      "access-control",
      "secrets",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.2.5",
    "reqName": "Runtime Configuration Immutability During Execution",
    "reqDescription": "Verify that AI agents cannot modify their runtime configuration or tool bindings during active execution.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Runtime Isolation",
    "level": 3,
    "tags": [
      "ai-agent",
      "configuration",
      "integrity",
      "ai"
    ]
  },
  {
    "reqId": "V3.2.6",
    "reqName": "Prohibition of Agent-Created Identities and Privilege Escalation",
    "reqDescription": "Verify that AI agents are technically prevented from creating new agent identities, registering new NHIs (Non-Human Identities), or spawning processes with permission scopes beyond those of the invoking agent during execution.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Runtime Isolation",
    "level": 3,
    "tags": [
      "identity",
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.3.1",
    "reqName": "Agent Egress Allowlist",
    "reqDescription": "Verify that outbound network access from agent execution environments is restricted to an approved allowlist.",
    "stage": "Integrate (CI*)",
    "subCategory": "Network and Dependency Control",
    "level": 2,
    "tags": [
      "network",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.3.2",
    "reqName": "Enforced Blocking of Unapproved Endpoints",
    "reqDescription": "Verify that outbound connections to unapproved endpoints are blocked by network or policy enforcement controls.",
    "stage": "Integrate (CI*)",
    "subCategory": "Network and Dependency Control",
    "level": 2,
    "tags": [
      "network",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.3.3",
    "reqName": "Approved Registries for Runtime Dependency Retrieval",
    "reqDescription": "Verify that dependencies retrieved during agent execution are restricted to approved registries or sources.",
    "stage": "Integrate (CI*)",
    "subCategory": "Network and Dependency Control",
    "level": 2,
    "tags": [
      "dependencies",
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.3.4",
    "reqName": "Integrity Validation of Runtime-Retrieved Dependencies",
    "reqDescription": "Verify that retrieved dependencies are integrity-validated (hash/signature/pinning) prior to use.",
    "stage": "Integrate (CI*)",
    "subCategory": "Network and Dependency Control",
    "level": 2,
    "tags": [
      "dependencies",
      "integrity",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.4.1",
    "reqName": "Secrets Manager or Built-In Credential Store",
    "reqDescription": "Verify that the pipeline uses built-in credential management or a secrets manager, rather than hard-coding credentials.",
    "stage": "Integrate (CI*)",
    "subCategory": "Credential Hygiene",
    "level": 1,
    "tags": [
      "secrets"
    ]
  },
  {
    "reqId": "V3.4.2",
    "reqName": "Restricted Visibility of Pipeline Secrets",
    "reqDescription": "Verify that only authorized users can view secrets used by the pipeline.",
    "stage": "Integrate (CI*)",
    "subCategory": "Credential Hygiene",
    "level": 1,
    "tags": [
      "secrets",
      "access-control"
    ]
  },
  {
    "reqId": "V3.4.3",
    "reqName": "Secret Masking in Pipeline Logs",
    "reqDescription": "Verify that secrets are masked and not exposed in pipeline logs.",
    "stage": "Integrate (CI*)",
    "subCategory": "Credential Hygiene",
    "level": 1,
    "tags": [
      "secrets",
      "logging"
    ]
  },
  {
    "reqId": "V3.4.4",
    "reqName": "Post-Run Secret Scanning of Pipeline Logs",
    "reqDescription": "Verify that pipeline logs are scanned for secret patterns, including encoded forms, after each pipeline run.",
    "stage": "Integrate (CI*)",
    "subCategory": "Credential Hygiene",
    "level": 2,
    "tags": [
      "secrets",
      "security-scanner",
      "logging"
    ]
  },
  {
    "reqId": "V3.4.5",
    "reqName": "Stage-Scoped Secret Use",
    "reqDescription": "Verify that secrets are scoped to a single pipeline stage or deployment environment and are not shared with any other stage or environment, including production.",
    "stage": "Integrate (CI*)",
    "subCategory": "Credential Hygiene",
    "level": 2,
    "tags": [
      "secrets",
      "access-control"
    ]
  },
  {
    "reqId": "V3.4.6",
    "reqName": "Secret Rotation to Policy",
    "reqDescription": "Verify that secret rotation is implemented and secrets are rotated as required by the secrets policy.",
    "stage": "Integrate (CI*)",
    "subCategory": "Credential Hygiene",
    "level": 2,
    "tags": [
      "secrets",
      "governance"
    ]
  },
  {
    "reqId": "V3.4.7",
    "reqName": "Job-Scoped Secrets in Reusable Pipelines",
    "reqDescription": "Verify that secrets given to a shared or reusable pipeline are limited to the one job that needs them, instead of being automatically passed to every job in the chain.",
    "stage": "Integrate (CI*)",
    "subCategory": "Credential Hygiene",
    "level": 2,
    "tags": [
      "secrets",
      "access-control"
    ]
  },
  {
    "reqId": "V3.4.8",
    "reqName": "Project-Scoped Pipeline Secrets",
    "reqDescription": "Verify that each project has its own pipeline secrets, scoped to only what that project needs, and that no secret is shared across an entire organization or across all repositories.",
    "stage": "Integrate (CI*)",
    "subCategory": "Credential Hygiene",
    "level": 2,
    "tags": [
      "secrets",
      "access-control"
    ]
  },
  {
    "reqId": "V3.4.9",
    "reqName": "Removal of Static Token Fallback Beside OIDC",
    "reqDescription": "Verify that when a publish workflow has both a short-lived OIDC credential and a static token configured, the static token is removed rather than left as a silent fallback.",
    "stage": "Integrate (CI*)",
    "subCategory": "Credential Hygiene",
    "level": 2,
    "tags": [
      "secrets",
      "identity",
      "deployment"
    ]
  },
  {
    "reqId": "V3.5.1",
    "reqName": "Federated Workload Identity for Agents",
    "reqDescription": "Verify that AI agents authenticate using federated workload identity mechanisms for pipeline execution.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Identity Enforcement",
    "level": 2,
    "tags": [
      "identity",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.5.2",
    "reqName": "Prohibition of Long-Lived Agent Credentials",
    "reqDescription": "Verify that long-lived static credentials such as PATs (Personal Access Tokens) and API keys (Application Programming Interface keys) are prohibited for AI agent pipeline execution.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Identity Enforcement",
    "level": 2,
    "tags": [
      "ai-agent",
      "secrets",
      "ai"
    ]
  },
  {
    "reqId": "V3.5.3",
    "reqName": "Agent Credential Maximum Time-To-Live",
    "reqDescription": "Verify that AI agent credentials enforce a maximum TTL (time-to-live) consistent with policy.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Identity Enforcement",
    "level": 2,
    "tags": [
      "secrets",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.5.4",
    "reqName": "Agent Credential Audience Restriction",
    "reqDescription": "Verify that AI agent credentials are restricted to an intended audience and cannot be used across unrelated services.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Identity Enforcement",
    "level": 3,
    "tags": [
      "secrets",
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.5.5",
    "reqName": "Execution-Context Binding of Agent Credentials",
    "reqDescription": "Verify that AI agent credentials are bound to the pipeline execution context and are non-reusable across separate invocations.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Identity Enforcement",
    "level": 3,
    "tags": [
      "secrets",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.5.6",
    "reqName": "Agent Credential Issuance Logging",
    "reqDescription": "Verify that AI agent credential issuance events are logged and auditable.",
    "stage": "Integrate (CI*)",
    "subCategory": "Agent Identity Enforcement",
    "level": 2,
    "tags": [
      "logging",
      "secrets",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.6.1",
    "reqName": "Dedicated Secret Store for Agent Identities",
    "reqDescription": "Verify that AI agents retrieve secrets only from a dedicated NHI (Non-Human Identity) secret store.",
    "stage": "Integrate (CI*)",
    "subCategory": "Secret Isolation for Agents",
    "level": 2,
    "tags": [
      "secrets",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.6.2",
    "reqName": "Agent Isolation from Human Secret Namespaces",
    "reqDescription": "Verify that AI agents are technically prevented from accessing human user secret namespaces.",
    "stage": "Integrate (CI*)",
    "subCategory": "Secret Isolation for Agents",
    "level": 2,
    "tags": [
      "secrets",
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.6.3",
    "reqName": "Deny-by-Default Agent Secret Access",
    "reqDescription": "Verify that agent secret access is denied by default.",
    "stage": "Integrate (CI*)",
    "subCategory": "Secret Isolation for Agents",
    "level": 2,
    "tags": [
      "access-control",
      "secrets",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.6.4",
    "reqName": "Per-Secret Agent Access Allowlisting",
    "reqDescription": "Verify that agent secret access is explicitly allowlisted per secret and job scope.",
    "stage": "Integrate (CI*)",
    "subCategory": "Secret Isolation for Agents",
    "level": 3,
    "tags": [
      "access-control",
      "secrets",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.6.5",
    "reqName": "Secret Exclusion from Model Context Channels",
    "reqDescription": "Verify that secrets are not exposed to agents via prompts, logs, issue comments, pull request (PR) text, or other model context channels.",
    "stage": "Integrate (CI*)",
    "subCategory": "Secret Isolation for Agents",
    "level": 1,
    "tags": [
      "secrets",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.7.1",
    "reqName": "First Party Code Scanning in CI",
    "reqDescription": "Verify that a first-party code security tool scans every change in the CI pipeline before merge.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner"
    ]
  },
  {
    "reqId": "V3.7.2",
    "reqName": "CI First Party Scanning Tool Version Currency",
    "reqDescription": "Verify that the first-party code security tool in the CI pipeline runs a vendor-supported version and is updated to new releases within an organization-defined timeframe.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "configuration"
    ]
  },
  {
    "reqId": "V3.7.3",
    "reqName": "CI First Party Scanning Ruleset Freshness",
    "reqDescription": "Verify that each scan by the first-party code security tool in the CI pipeline uses the latest ruleset available from its approved update source.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "configuration"
    ]
  },
  {
    "reqId": "V3.7.4",
    "reqName": "Dependency Scanning in CI",
    "reqDescription": "Verify that a dependency analysis tool scans every change in the CI pipeline for known vulnerabilities in third-party components, including open source software (OSS), before merge.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "dependencies"
    ]
  },
  {
    "reqId": "V3.7.5",
    "reqName": "CI Dependency Scanning Tool Version Currency",
    "reqDescription": "Verify that the dependency analysis tool in the CI pipeline runs a vendor-supported version and is updated to new releases within an organization-defined timeframe.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "configuration",
      "dependencies"
    ]
  },
  {
    "reqId": "V3.7.6",
    "reqName": "CI Dependency Scanning Vulnerability Database Freshness",
    "reqDescription": "Verify that each scan by the dependency analysis tool in the CI pipeline uses the latest vulnerability database available from its approved update source.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "configuration",
      "dependencies"
    ]
  },
  {
    "reqId": "V3.7.7",
    "reqName": "Secrets Detection Scanning in CI",
    "reqDescription": "Verify that a secret detection tool scans every change in the CI pipeline before merge.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "secrets"
    ]
  },
  {
    "reqId": "V3.7.8",
    "reqName": "CI Secrets Detection Tool Version Currency",
    "reqDescription": "Verify that the secret detection tool in the CI pipeline runs a vendor-supported version and is updated to new releases within an organization-defined timeframe.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "secrets",
      "configuration"
    ]
  },
  {
    "reqId": "V3.7.9",
    "reqName": "CI Secrets Detection Rule Freshness",
    "reqDescription": "Verify that each scan by the secret detection tool in the CI pipeline uses the latest detection rules available from its approved update source.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "secrets",
      "configuration"
    ]
  },
  {
    "reqId": "V3.7.10",
    "reqName": "IaC Security Scanning in CI",
    "reqDescription": "Verify that an Infrastructure as Code (IaC) security tool scans every change in the CI pipeline before merge.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner"
    ]
  },
  {
    "reqId": "V3.7.11",
    "reqName": "CI IaC Scanning Tool Version Currency",
    "reqDescription": "Verify that the Infrastructure as Code (IaC) security tool in the CI pipeline runs a vendor-supported version and is updated to new releases within an organization-defined timeframe.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "configuration"
    ]
  },
  {
    "reqId": "V3.7.12",
    "reqName": "CI IaC Scanning Ruleset Freshness",
    "reqDescription": "Verify that each scan by the Infrastructure as Code (IaC) security tool in the CI pipeline uses the latest ruleset available from its approved update source.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "configuration"
    ]
  },
  {
    "reqId": "V3.7.13",
    "reqName": "CI IaC Policy Enforcement Configuration",
    "reqDescription": "Verify that the Infrastructure as Code (IaC) security tool is configured to enforce the organization's IaC security policies.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "configuration"
    ]
  },
  {
    "reqId": "V3.7.14",
    "reqName": "Dynamic Application Security Testing",
    "reqDescription": "Verify that a dynamic application security testing (DAST) tool scans running applications.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner",
      "testing"
    ]
  },
  {
    "reqId": "V3.7.15",
    "reqName": "Automated Security Scanning on Integration",
    "reqDescription": "Verify that every automated security scan type required by the organization's security policy runs on each change in the CI pipeline before merge.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 2,
    "tags": [
      "security-scanner"
    ]
  },
  {
    "reqId": "V3.7.16",
    "reqName": "Security Test Cases in Integration Testing",
    "reqDescription": "Verify that integration tests include security test cases to detect vulnerabilities early.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 2,
    "tags": [
      "testing"
    ]
  },
  {
    "reqId": "V3.7.17",
    "reqName": "Branch Protection Rule Enforcement",
    "reqDescription": "Verify that branch protection rules are enforced on all repositories.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "source-control",
      "change-control"
    ]
  },
  {
    "reqId": "V3.7.18",
    "reqName": "Auto-Merge Restriction and Review",
    "reqDescription": "Verify that auto-merge rules are restricted and reviewed for security implications.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 2,
    "tags": [
      "change-control",
      "source-control"
    ]
  },
  {
    "reqId": "V3.7.19",
    "reqName": "Manual Approval for Sensitive Pipeline Operations",
    "reqDescription": "Verify that pipelines require manual approval for sensitive operations.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 2,
    "tags": [
      "change-control",
      "access-control"
    ]
  },
  {
    "reqId": "V3.7.20",
    "reqName": "Integrity Verification of Security Scanning Tools",
    "reqDescription": "Verify that security scanning tools are themselves checked for integrity before they run, so a compromised scanning tool can't falsely mark its own output as clean.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 3,
    "tags": [
      "security-scanner",
      "integrity"
    ]
  },
  {
    "reqId": "V3.7.21",
    "reqName": "Instrumented Dependency Install and Build",
    "reqDescription": "Verify that dependency installation and build steps in pipeline build environments run in an instrumented environment, and that a child process, script interpreter launch, or network connection that is not expected for the declared build triggers an alert.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 3,
    "tags": [
      "monitoring",
      "build",
      "dependencies"
    ]
  },
  {
    "reqId": "V3.7.22",
    "reqName": "Lint Enforcement in CI",
    "reqDescription": "Verify that linting with code style, formatting, and syntax bug rules runs in the CI pipeline on every pull request.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner"
    ]
  },
  {
    "reqId": "V3.7.23",
    "reqName": "Lint Finding Remediation Before Merge",
    "reqDescription": "Verify that lint findings at or above an organization-defined severity are remediated before merge.",
    "stage": "Integrate (CI*)",
    "subCategory": "Continuous Security Checks",
    "level": 1,
    "tags": [
      "security-scanner"
    ]
  },
  {
    "reqId": "V3.8.1",
    "reqName": "Untrusted Classification of External Content Sources",
    "reqDescription": "Verify that untrusted content sources (issues, PR (pull request) text, comments, external inputs) are classified and handled as untrusted by default.",
    "stage": "Integrate (CI*)",
    "subCategory": "Prompt Input Classification and Sanitization",
    "level": 1,
    "tags": [
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.8.2",
    "reqName": "Sanitization of Untrusted Content Before Prompt Inclusion",
    "reqDescription": "Verify that untrusted content is sanitized prior to inclusion in agent prompt context.",
    "stage": "Integrate (CI*)",
    "subCategory": "Prompt Input Classification and Sanitization",
    "level": 2,
    "tags": [
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.8.3",
    "reqName": "Deterministic Validation of Model Output Before Action",
    "reqDescription": "Verify that model-generated text output and agent-provided instructions are treated as untrusted and subject to deterministic validation before being used to invoke tool calls, execute commands, or trigger downstream pipeline actions.",
    "stage": "Integrate (CI*)",
    "subCategory": "Prompt Input Classification and Sanitization",
    "level": 1,
    "tags": [
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.8.4",
    "reqName": "Prompt Injection Detection and Alerting",
    "reqDescription": "Verify that prompt injection detection controls generate alerts when known or suspected injection patterns are identified in untrusted input sources prior to prompt inclusion.",
    "stage": "Integrate (CI*)",
    "subCategory": "Prompt Input Classification and Sanitization",
    "level": 2,
    "tags": [
      "monitoring",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.8.5",
    "reqName": "Prompt Context and Token Consumption Limits",
    "reqDescription": "Verify that agent prompt context size and token consumption are bounded by enforceable limits that prevent context overflow and token-stuffing attacks, model behavioral degradation, and safety control bypass.",
    "stage": "Integrate (CI*)",
    "subCategory": "Prompt Input Classification and Sanitization",
    "level": 2,
    "tags": [
      "configuration",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.9.1",
    "reqName": "Deterministic Policy Enforcement for Privileged Actions",
    "reqDescription": "Verify that model-generated text output or agent-provided instructions cannot directly invoke privileged actions without deterministic policy enforcement.",
    "stage": "Integrate (CI*)",
    "subCategory": "Deterministic Tool Authorization",
    "level": 1,
    "tags": [
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.9.2",
    "reqName": "Agent Tool Invocation Allowlist",
    "reqDescription": "Verify that agent tool invocation is restricted to an explicit allowlist.",
    "stage": "Integrate (CI*)",
    "subCategory": "Deterministic Tool Authorization",
    "level": 1,
    "tags": [
      "ai-agent",
      "access-control",
      "ai"
    ]
  },
  {
    "reqId": "V3.9.3",
    "reqName": "Separate Authorization Gate for Privileged Tools",
    "reqDescription": "Verify that privileged tools require separate authorization gates beyond model output.",
    "stage": "Integrate (CI*)",
    "subCategory": "Deterministic Tool Authorization",
    "level": 2,
    "tags": [
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.10.1",
    "reqName": "Explicit Orchestrator to Sub-Agent Trust Policy",
    "reqDescription": "Verify that trust relationships between orchestrator agents and sub-agents are explicitly defined in policy and are not implicitly inherited.",
    "stage": "Integrate (CI*)",
    "subCategory": "Multi-Agent Delegation Controls",
    "level": 3,
    "tags": [
      "ai-agent",
      "access-control",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V3.10.2",
    "reqName": "Sub-Agent Permission Bounding",
    "reqDescription": "Verify that sub-agents are technically prevented from operating with permissions exceeding those explicitly delegated at invocation.",
    "stage": "Integrate (CI*)",
    "subCategory": "Multi-Agent Delegation Controls",
    "level": 3,
    "tags": [
      "ai-agent",
      "access-control",
      "ai"
    ]
  },
  {
    "reqId": "V3.10.3",
    "reqName": "Trust Boundary Approval in Multi-Agent Workflows",
    "reqDescription": "Verify that multi-agent workflows cannot traverse repository or environment trust boundaries without explicit approval at each boundary crossing.",
    "stage": "Integrate (CI*)",
    "subCategory": "Multi-Agent Delegation Controls",
    "level": 3,
    "tags": [
      "change-control",
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.10.4",
    "reqName": "Agent Chain Blast Radius Bounding",
    "reqDescription": "Verify that the blast radius of an agent chain is bounded such that compromise of one agent cannot grant full orchestrator permission scope.",
    "stage": "Integrate (CI*)",
    "subCategory": "Multi-Agent Delegation Controls",
    "level": 3,
    "tags": [
      "ai-agent",
      "access-control",
      "ai"
    ]
  },
  {
    "reqId": "V3.10.5",
    "reqName": "Injection Controls on Inter-Agent Input",
    "reqDescription": "Verify that prompt injection controls applied to external inputs are equally applied to inputs received from other agents.",
    "stage": "Integrate (CI*)",
    "subCategory": "Multi-Agent Delegation Controls",
    "level": 2,
    "tags": [
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.11.1",
    "reqName": "Retrieval Source Classification and Access Review",
    "reqDescription": "Verify that retrieval data sources are classified and subject to access control review prior to use.",
    "stage": "Integrate (CI*)",
    "subCategory": "Retrieval Data Governance",
    "level": 2,
    "tags": [
      "access-control",
      "inventory",
      "ai"
    ]
  },
  {
    "reqId": "V3.11.2",
    "reqName": "Retrieval Source Allowlist Enforcement",
    "reqDescription": "Verify that retrieval sources are restricted to an explicitly approved allowlist enforced at the access control layer.",
    "stage": "Integrate (CI*)",
    "subCategory": "Retrieval Data Governance",
    "level": 2,
    "tags": [
      "access-control",
      "ai"
    ]
  },
  {
    "reqId": "V3.11.3",
    "reqName": "Untrusted Handling of Retrieved Content",
    "reqDescription": "Verify that retrieved content is treated as untrusted input and is subject to injection controls prior to use.",
    "stage": "Integrate (CI*)",
    "subCategory": "Retrieval Data Governance",
    "level": 1,
    "tags": [
      "access-control",
      "ai"
    ]
  },
  {
    "reqId": "V3.11.4",
    "reqName": "Retrieval Provenance Capture",
    "reqDescription": "Verify that retrieval queries and returned content are captured in execution provenance sufficient for forensic reconstruction.",
    "stage": "Integrate (CI*)",
    "subCategory": "Retrieval Data Governance",
    "level": 3,
    "tags": [
      "provenance",
      "logging",
      "ai"
    ]
  },
  {
    "reqId": "V3.12.1",
    "reqName": "MCP and Tool Server Endpoint Allowlist",
    "reqDescription": "Verify that MCP (Model Context Protocol) and tool server endpoints are restricted to an explicitly approved allowlist.",
    "stage": "Integrate (CI*)",
    "subCategory": "MCP and Tool Server Security",
    "level": 2,
    "tags": [
      "network",
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.12.2",
    "reqName": "MCP and Tool Server Authentication",
    "reqDescription": "Verify that MCP (Model Context Protocol) and tool server connections are authenticated and unauthenticated servers are blocked.",
    "stage": "Integrate (CI*)",
    "subCategory": "MCP and Tool Server Security",
    "level": 1,
    "tags": [
      "ai-agent",
      "identity",
      "ai"
    ]
  },
  {
    "reqId": "V3.12.3",
    "reqName": "Tool Manifest Integrity Validation",
    "reqDescription": "Verify that tool definitions and capability manifests provided by MCP (Model Context Protocol) and tool servers are integrity-checked prior to use.",
    "stage": "Integrate (CI*)",
    "subCategory": "MCP and Tool Server Security",
    "level": 3,
    "tags": [
      "integrity",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.12.4",
    "reqName": "Runtime Tool Definition Substitution Detection",
    "reqDescription": "Verify that runtime substitution of MCP (Model Context Protocol) and tool definitions is detected and blocked.",
    "stage": "Integrate (CI*)",
    "subCategory": "MCP and Tool Server Security",
    "level": 3,
    "tags": [
      "integrity",
      "monitoring",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V3.13.1",
    "reqName": "Cryptographic Signing of Build Artifacts",
    "reqDescription": "Verify that build artifacts are cryptographically signed.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 2,
    "tags": [
      "integrity",
      "artifacts"
    ]
  },
  {
    "reqId": "V3.13.2",
    "reqName": "Artifact Checksum Validation Before Deployment",
    "reqDescription": "Verify that checksums are used to validate the integrity of build artifacts before deployment.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 1,
    "tags": [
      "integrity",
      "artifacts",
      "deployment"
    ]
  },
  {
    "reqId": "V3.13.3",
    "reqName": "Commit Pin Reachability Verification",
    "reqDescription": "Verify that pinned commit references actually point to a commit that exists on a real branch, not an orphan or \"shadow\" commit that was never merged anywhere.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 3,
    "tags": [
      "integrity",
      "source-control"
    ]
  },
  {
    "reqId": "V3.13.4",
    "reqName": "CI/CD Cache Integrity Value at Write",
    "reqDescription": "Verify that Continuous Integration and Continuous Delivery (CI/CD) cache contents are signed or checksummed at write time, and that the resulting signature, checksum, or verification key is stored in a trust boundary separate from the cache.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 2,
    "tags": [
      "integrity",
      "build"
    ]
  },
  {
    "reqId": "V3.13.5",
    "reqName": "CI/CD Cache Verification at Restore",
    "reqDescription": "Verify that restored Continuous Integration and Continuous Delivery (CI/CD) cache contents are checked against their write-time integrity value before use, and that the build fails when the check fails or when the integrity value is stored with the cache.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 2,
    "tags": [
      "integrity",
      "build"
    ]
  },
  {
    "reqId": "V3.13.6",
    "reqName": "Build Environment Validation in Provenance Attestations",
    "reqDescription": "Verify that build provenance attestations are validated against an expected baseline for recorded builder identity and isolation state as well as signature, and that an attestation missing these fields or not matching the baseline fails validation.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 3,
    "tags": [
      "provenance",
      "build",
      "integrity"
    ]
  },
  {
    "reqId": "V3.13.7",
    "reqName": "Immutable Release Tags and Version References",
    "reqDescription": "Verify that a release tag or version reference cannot be quietly overwritten once it has been published.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 1,
    "tags": [
      "artifacts",
      "integrity"
    ]
  },
  {
    "reqId": "V3.13.8",
    "reqName": "Direct Dependency Pinning of External Build Steps",
    "reqDescription": "Verify that the direct dependencies of each pinned external build step or plugin are pinned.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 2,
    "tags": [
      "dependencies",
      "integrity"
    ]
  },
  {
    "reqId": "V3.13.9",
    "reqName": "Transitive Dependency Pinning of External Build Steps",
    "reqDescription": "Verify that all transitive dependencies of each pinned external build step or plugin are pinned, as shown by a recursive dependency manifest or vendored dependencies.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 3,
    "tags": [
      "dependencies",
      "integrity"
    ]
  },
  {
    "reqId": "V3.13.10",
    "reqName": "Inter-Stage Artifact Signature Verification",
    "reqDescription": "Verify that each pipeline stage checks the signature of any artifact it receives from the stage before it against a known trust source, and that the pipeline run fails when the check fails.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 3,
    "tags": [
      "integrity",
      "artifacts"
    ]
  },
  {
    "reqId": "V3.13.11",
    "reqName": "Signed Build Provenance Attestation",
    "reqDescription": "Verify that build outputs include a signed provenance attestation that binds the artifact to its source, builder identity, and build parameters, and that downstream consumers validate this attestation before use.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 2,
    "tags": [
      "provenance",
      "integrity",
      "build"
    ]
  },
  {
    "reqId": "V3.13.12",
    "reqName": "Published Artifact to Build Output Reconciliation",
    "reqDescription": "Verify that every published artifact is automatically compared against the output of its release pipeline, including declared version, embedded build metadata, and content digest, and that any divergence triggers an alert and blocks promotion.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 3,
    "tags": [
      "artifacts",
      "integrity",
      "monitoring"
    ]
  },
  {
    "reqId": "V3.13.13",
    "reqName": "SBOM Generation for Each Build",
    "reqDescription": "Verify that the build pipeline generates a machine-readable software bill of materials (SBOM) for each build and stores it as a release artifact.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 2,
    "tags": [
      "provenance",
      "artifacts"
    ]
  },
  {
    "reqId": "V3.13.14",
    "reqName": "SBOM Validation Before Deployment",
    "reqDescription": "Verify that the software bill of materials (SBOM) for each release is validated against an approved machine-readable format before deployment, and that deployment is blocked when the SBOM is missing or fails validation.",
    "stage": "Integrate (CI*)",
    "subCategory": "Integrity of Artifacts",
    "level": 2,
    "tags": [
      "provenance",
      "deployment"
    ]
  },
  {
    "reqId": "V4.1.1",
    "reqName": "Release Candidate Security Assessment",
    "reqDescription": "Verify that the release candidate undergoes every security assessment type that the documented security policy requires before release.",
    "stage": "Release (CD*)",
    "subCategory": "Final Security Assessments",
    "level": 1,
    "tags": [
      "testing",
      "deployment"
    ]
  },
  {
    "reqId": "V4.1.2",
    "reqName": "AI Behavioral Regression Testing Before Promotion",
    "reqDescription": "Verify that AI model behavioral regression tests are executed against documented behavioral baselines prior to production promotion following model version, configuration, or system prompt changes.",
    "stage": "Release (CD*)",
    "subCategory": "Final Security Assessments",
    "level": 3,
    "tags": [
      "testing",
      "ai"
    ]
  },
  {
    "reqId": "V4.2.1",
    "reqName": "Pre-Production Adversarial Testing of Agents",
    "reqDescription": "Verify that pipeline-integrated agents are tested for prompt injection, jailbreak attempts, and sensitive data extraction prior to production deployment.",
    "stage": "Release (CD*)",
    "subCategory": "Adversarial Testing and AI Red Teaming",
    "level": 2,
    "tags": [
      "testing",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V4.2.2",
    "reqName": "Adversarial Testing Cadence and Remediation SLAs",
    "reqDescription": "Verify that adversarial testing is performed on a documented cadence and tracked to remediation with defined SLAs (service-level agreements).",
    "stage": "Release (CD*)",
    "subCategory": "Adversarial Testing and AI Red Teaming",
    "level": 3,
    "tags": [
      "testing",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V4.2.3",
    "reqName": "Non-Text Input Coverage in Adversarial Testing",
    "reqDescription": "Verify that adversarial testing covers non-text inputs where agents accept files, images, or structured data.",
    "stage": "Release (CD*)",
    "subCategory": "Adversarial Testing and AI Red Teaming",
    "level": 3,
    "tags": [
      "testing",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V4.2.4",
    "reqName": "Adversarial Findings Drive Control Hardening",
    "reqDescription": "Verify that adversarial testing results inform updates to prompt controls, tool allowlists, and system prompt hardening prior to promotion to production.",
    "stage": "Release (CD*)",
    "subCategory": "Adversarial Testing and AI Red Teaming",
    "level": 3,
    "tags": [
      "testing",
      "configuration",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V4.3.1",
    "reqName": "Pipeline Policy Documentation and Review",
    "reqDescription": "Verify that pipeline-related policies are formally documented, maintained as compliance artifacts, and reviewed periodically for accuracy and relevance.",
    "stage": "Release (CD*)",
    "subCategory": "Compliance Checks",
    "level": 1,
    "tags": [
      "governance"
    ]
  },
  {
    "reqId": "V4.4.1",
    "reqName": "Automated Deployment Scripting",
    "reqDescription": "Verify that automated deployment scripts are used to minimize human error.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 1,
    "tags": [
      "deployment"
    ]
  },
  {
    "reqId": "V4.4.2",
    "reqName": "Deployment Script Security Review",
    "reqDescription": "Verify that deployment scripts are reviewed for security vulnerabilities and adhere to change control best practices and company policy.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 2,
    "tags": [
      "change-control",
      "deployment"
    ]
  },
  {
    "reqId": "V4.4.3",
    "reqName": "Production Configuration Secret Protection",
    "reqDescription": "Verify that production configuration secrets are stored in a secrets manager, or in encrypted configuration files whose encryption keys are held in a separate key management service or hardware security module.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 2,
    "tags": [
      "secrets",
      "configuration",
      "deployment"
    ]
  },
  {
    "reqId": "V4.4.4",
    "reqName": "Production Environment Isolation",
    "reqDescription": "Verify that production environments are isolated from development and testing environments.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 2,
    "tags": [
      "network",
      "deployment"
    ]
  },
  {
    "reqId": "V4.4.5",
    "reqName": "Deployment-Time Unauthorized Change Detection",
    "reqDescription": "Verify that deployment scripts include checks for unauthorized changes before execution.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 2,
    "tags": [
      "integrity",
      "change-control",
      "deployment"
    ]
  },
  {
    "reqId": "V4.4.6",
    "reqName": "Non-Bypassable Signature and Attestation Checks",
    "reqDescription": "Verify that signature and attestation checks for deployment cannot be bypassed except through a documented break-glass process that generates an immediate alert and requires post-incident review.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 2,
    "tags": [
      "integrity",
      "provenance",
      "deployment"
    ]
  },
  {
    "reqId": "V4.4.7",
    "reqName": "Release-Stage Credential Isolation",
    "reqDescription": "Verify that the release stage accepts only credentials issued specifically for release and refuses any credential carried over from the integrate stage or any earlier stage.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 3,
    "tags": [
      "secrets",
      "deployment",
      "access-control"
    ]
  },
  {
    "reqId": "V4.4.8",
    "reqName": "Publish Rate Limiting Across Multiple Packages",
    "reqDescription": "Verify that a publishing identity authorized to release more than one package cannot release new versions of multiple packages within a defined time window without additional approval, or that an equivalent detective control automatically blocks further releases from that identity when such activity occurs.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 2,
    "tags": [
      "deployment",
      "identity",
      "change-control",
      "monitoring"
    ]
  },
  {
    "reqId": "V4.4.9",
    "reqName": "Staged Rollout for AI Agent Changes",
    "reqDescription": "Verify that changes to pipeline-integrated AI agents are subject to a staged rollout or canary deployment process before full production promotion.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 3,
    "tags": [
      "ai-agent",
      "deployment",
      "change-control",
      "ai"
    ]
  },
  {
    "reqId": "V4.4.10",
    "reqName": "Change Control for Derived Model Artifacts",
    "reqDescription": "Verify that changes to model fine-tuning, quantization format, or other derived model artifacts are treated as model version changes subject to review and approval controls.",
    "stage": "Release (CD*)",
    "subCategory": "Secure Deployment Practices",
    "level": 3,
    "tags": [
      "change-control",
      "artifacts",
      "ai"
    ]
  },
  {
    "reqId": "V4.5.1",
    "reqName": "Elevated Approval for Agent Pipeline File Changes",
    "reqDescription": "Verify that AI agent modifications to pipeline definition files require elevated approval gates beyond standard review.",
    "stage": "Release (CD*)",
    "subCategory": "Agentic Release Assurance and Change Control",
    "level": 2,
    "tags": [
      "change-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V4.5.2",
    "reqName": "Security Owner Approval for Agent Capability Changes",
    "reqDescription": "Verify that changes to agent permissions, capability allowlists, or tool integrations require designated security owner approval.",
    "stage": "Release (CD*)",
    "subCategory": "Agentic Release Assurance and Change Control",
    "level": 2,
    "tags": [
      "change-control",
      "ai-agent",
      "access-control",
      "ai"
    ]
  },
  {
    "reqId": "V4.5.3",
    "reqName": "Prohibition of Agent Self-Approval",
    "reqDescription": "Verify that AI agents cannot approve, merge, or alter the protection rules governing review of their own outputs.",
    "stage": "Release (CD*)",
    "subCategory": "Agentic Release Assurance and Change Control",
    "level": 1,
    "tags": [
      "ai-agent",
      "change-control",
      "source-control",
      "ai"
    ]
  },
  {
    "reqId": "V4.5.4",
    "reqName": "Human Approval Gate for Agent-Triggered Deployment",
    "reqDescription": "Verify that AI agents cannot trigger production deployments without an explicit human-authorized approval gate.",
    "stage": "Release (CD*)",
    "subCategory": "Agentic Release Assurance and Change Control",
    "level": 1,
    "tags": [
      "deployment",
      "change-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V4.6.1",
    "reqName": "Secure Transfer Protocols in Deployment",
    "reqDescription": "Verify that secure transfer protocols are used during deployment.",
    "stage": "Release (CD*)",
    "subCategory": "Transition Security",
    "level": 2,
    "tags": [
      "network",
      "deployment"
    ]
  },
  {
    "reqId": "V4.7.1",
    "reqName": "Approved Model and Framework Registries",
    "reqDescription": "Verify that AI models and agent frameworks used in pipeline execution are sourced exclusively from approved registries with documented provenance.",
    "stage": "Release (CD*)",
    "subCategory": "Model Supply Chain Integrity",
    "level": 2,
    "tags": [
      "dependencies",
      "provenance",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V4.7.2",
    "reqName": "Cryptographic Pinning of Model References",
    "reqDescription": "Verify that model references are pinned by cryptographic digest (or equivalent) and unpinned references are blocked.",
    "stage": "Release (CD*)",
    "subCategory": "Model Supply Chain Integrity",
    "level": 3,
    "tags": [
      "integrity",
      "dependencies",
      "ai"
    ]
  },
  {
    "reqId": "V4.7.3",
    "reqName": "Risk Assessment and Allowlisting of External Model Endpoints",
    "reqDescription": "Verify that externally hosted model endpoints are subject to documented risk assessment and explicit allowlisting prior to use.",
    "stage": "Release (CD*)",
    "subCategory": "Model Supply Chain Integrity",
    "level": 2,
    "tags": [
      "access-control",
      "governance",
      "ai"
    ]
  },
  {
    "reqId": "V4.8.1",
    "reqName": "Model Version Change Control",
    "reqDescription": "Verify that changes to model version are treated as pipeline changes subject to review and approval controls.",
    "stage": "Release (CD*)",
    "subCategory": "Model Change Control",
    "level": 2,
    "tags": [
      "change-control",
      "ai"
    ]
  },
  {
    "reqId": "V4.8.2",
    "reqName": "Model Configuration Change Control",
    "reqDescription": "Verify that changes to model configuration are treated as pipeline changes subject to review and approval controls.",
    "stage": "Release (CD*)",
    "subCategory": "Model Change Control",
    "level": 2,
    "tags": [
      "change-control",
      "configuration",
      "ai"
    ]
  },
  {
    "reqId": "V4.8.3",
    "reqName": "Agent Framework and SDK Version Change Control",
    "reqDescription": "Verify that changes to agent framework/SDK (Software Development Kit) versions are treated as pipeline changes subject to review and approval controls.",
    "stage": "Release (CD*)",
    "subCategory": "Model Change Control",
    "level": 2,
    "tags": [
      "change-control",
      "ai-agent",
      "dependencies",
      "ai"
    ]
  },
  {
    "reqId": "V4.9.1",
    "reqName": "System Prompt Version Control and Review",
    "reqDescription": "Verify that system prompts used by pipeline-integrated agents are version-controlled and subject to peer review and change approval.",
    "stage": "Release (CD*)",
    "subCategory": "System Prompt Integrity and Governance",
    "level": 1,
    "tags": [
      "change-control",
      "ai"
    ]
  },
  {
    "reqId": "V4.9.2",
    "reqName": "System Prompt Integrity Validation at Initialization",
    "reqDescription": "Verify that system prompt integrity is validated at agent initialization and execution is blocked on deviation from approved configuration.",
    "stage": "Release (CD*)",
    "subCategory": "System Prompt Integrity and Governance",
    "level": 3,
    "tags": [
      "integrity",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V4.9.3",
    "reqName": "System Prompt Secret Exclusion",
    "reqDescription": "Verify that system prompts do not contain embedded secrets, credentials, or sensitive organizational data.",
    "stage": "Release (CD*)",
    "subCategory": "System Prompt Integrity and Governance",
    "level": 1,
    "tags": [
      "secrets",
      "ai"
    ]
  },
  {
    "reqId": "V4.9.4",
    "reqName": "System Prompt Version in Execution Provenance",
    "reqDescription": "Verify that the active system prompt version is captured in provenance records for each agent execution.",
    "stage": "Release (CD*)",
    "subCategory": "System Prompt Integrity and Governance",
    "level": 3,
    "tags": [
      "provenance",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.1",
    "reqName": "AIBOM Generation as a Release Artifact",
    "reqDescription": "Verify that an AIBOM (AI Bill of Materials) is generated for each pipeline-integrated AI system/agent prior to production release and stored as a release artifact.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 2,
    "tags": [
      "provenance",
      "artifacts",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.2",
    "reqName": "AIBOM Schema Conformance Gate",
    "reqDescription": "Verify that the AIBOM (AI Bill of Materials) conforms to an approved machine-readable schema/format and non-conformant AIBOMs are rejected.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 2,
    "tags": [
      "provenance",
      "change-control",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.3",
    "reqName": "Release Block on Incomplete AIBOM",
    "reqDescription": "Verify that release is blocked when required AIBOM (AI Bill of Materials) fields are missing according to the documented completeness policy.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 2,
    "tags": [
      "provenance",
      "change-control",
      "deployment",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.4",
    "reqName": "AIBOM Model Component Fields",
    "reqDescription": "Verify that the AIBOM (AI Bill of Materials) includes model identifiers, versions, provenance/lineage, supplier/provider details, and integrity metadata for each model component.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 2,
    "tags": [
      "provenance",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.5",
    "reqName": "AIBOM Dataset and Retrieval Source Fields",
    "reqDescription": "Verify that the AIBOM (AI Bill of Materials) includes dataset and retrieval-source identifiers, provenance, licensing/usage constraints, and update cadence where applicable.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 3,
    "tags": [
      "provenance",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.6",
    "reqName": "AIBOM System Prompt Fields",
    "reqDescription": "Verify that the AIBOM (AI Bill of Materials) includes system prompt identifiers/versions and prompt configuration artifact references.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 2,
    "tags": [
      "provenance",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.7",
    "reqName": "AIBOM Framework and SDK Fields",
    "reqDescription": "Verify that the AIBOM (AI Bill of Materials) includes agent frameworks, AI SDKs (Software Development Kits), client libraries, and toolchain dependency components.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 2,
    "tags": [
      "provenance",
      "dependencies",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.8",
    "reqName": "AIBOM External Endpoint Fields",
    "reqDescription": "Verify that the AIBOM (AI Bill of Materials) includes external endpoints used by agents, including model APIs (application programming interfaces), retrieval stores, and MCP (Model Context Protocol) and tool servers, with allowlist status recorded.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 2,
    "tags": [
      "provenance",
      "ai-agent",
      "network",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.9",
    "reqName": "AIBOM Integrity Validation at Release Gate",
    "reqDescription": "Verify that the AIBOM (AI Bill of Materials) is integrity-protected (signed or equivalent) and signature/integrity validation occurs as part of the release gate.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 3,
    "tags": [
      "integrity",
      "provenance",
      "deployment",
      "ai"
    ]
  },
  {
    "reqId": "V4.10.10",
    "reqName": "Automated AIBOM Generation in CI/CD",
    "reqDescription": "Verify that AIBOM (AI Bill of Materials) generation is automated such that relevant changes in models, datasets, prompts, retrieval sources, tool servers, frameworks, or endpoints produce an updated AIBOM (AI Bill of Materials) in the same CI/CD (continuous integration/continuous delivery) workflow.",
    "stage": "Release (CD*)",
    "subCategory": "AIBOM Generation and Validation",
    "level": 3,
    "tags": [
      "provenance",
      "ai"
    ]
  },
  {
    "reqId": "V5.1.1",
    "reqName": "Periodic User Access Audit",
    "reqDescription": "Verify that user access entitlements to pipeline systems, including version control, continuous integration/continuous delivery (CI/CD) platforms, artifact registries, and secret stores, are reviewed on a documented cadence.",
    "stage": "Operate",
    "subCategory": "Access Audit",
    "level": 2,
    "tags": [
      "identity",
      "access-control"
    ]
  },
  {
    "reqId": "V5.1.2",
    "reqName": "Access Log Retention and Review",
    "reqDescription": "Verify that access logs are maintained and reviewed periodically.",
    "stage": "Operate",
    "subCategory": "Access Audit",
    "level": 2,
    "tags": [
      "logging",
      "access-control"
    ]
  },
  {
    "reqId": "V5.1.3",
    "reqName": "Privileged Access Management",
    "reqDescription": "Verify that privileged access management is implemented and monitored.",
    "stage": "Operate",
    "subCategory": "Access Audit",
    "level": 2,
    "tags": [
      "access-control",
      "identity",
      "monitoring"
    ]
  },
  {
    "reqId": "V5.2.1",
    "reqName": "Continuous Production Security Policy Enforcement",
    "reqDescription": "Verify that security policies for the production environment are enforced by an automated policy mechanism that blocks deployment and configuration changes that violate those policies.",
    "stage": "Operate",
    "subCategory": "Security Standard Enforcement",
    "level": 3,
    "tags": [
      "configuration",
      "change-control",
      "deployment"
    ]
  },
  {
    "reqId": "V5.2.2",
    "reqName": "Operational Practice Security Review",
    "reqDescription": "Verify that production operational practices are reviewed against documented security policies on a defined cadence.",
    "stage": "Operate",
    "subCategory": "Security Standard Enforcement",
    "level": 3,
    "tags": [
      "governance"
    ]
  },
  {
    "reqId": "V5.2.3",
    "reqName": "Production Component Traceability to SBOM",
    "reqDescription": "Verify that every software component running in production can be traced to a current, pinned SBOM generated by the build pipeline and validated before deployment, confirming nothing was installed outside the approved build process.",
    "stage": "Operate",
    "subCategory": "Security Standard Enforcement",
    "level": 2,
    "tags": [
      "provenance",
      "inventory",
      "deployment"
    ]
  },
  {
    "reqId": "V5.3.1",
    "reqName": "Timely Patch and Update Application",
    "reqDescription": "Verify that security patches for production pipeline infrastructure, including continuous integration/continuous delivery (CI/CD) servers, build agents, and runtime hosts, are applied within documented severity-based remediation timeframes.",
    "stage": "Operate",
    "subCategory": "Secure Maintenance Practices",
    "level": 1,
    "tags": [
      "configuration",
      "build"
    ]
  },
  {
    "reqId": "V5.3.2",
    "reqName": "Continuous Vulnerability Monitoring of Production Dependencies",
    "reqDescription": "Verify that third-party components in production software are continuously monitored against vulnerability feeds, and that newly disclosed vulnerabilities trigger remediation within organization-defined timeframes.",
    "stage": "Operate",
    "subCategory": "Secure Maintenance Practices",
    "level": 2,
    "tags": [
      "dependencies",
      "monitoring"
    ]
  },
  {
    "reqId": "V5.4.1",
    "reqName": "Real-Time Pipeline Monitoring and Anomaly Detection",
    "reqDescription": "Verify that real-time monitoring tools generate pipeline security logs and detect anomalies.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 2,
    "tags": [
      "monitoring",
      "logging"
    ]
  },
  {
    "reqId": "V5.4.2",
    "reqName": "Manual Pipeline Log Review",
    "reqDescription": "Verify that pipeline security logs are routinely reviewed and analyzed for anomalies not automatically detected.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 2,
    "tags": [
      "logging",
      "monitoring"
    ]
  },
  {
    "reqId": "V5.4.3",
    "reqName": "Timely Security Alert Triage",
    "reqDescription": "Verify that pipeline security alerts are reviewed and responded to in a timely manner.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 2,
    "tags": [
      "monitoring",
      "incident-response"
    ]
  },
  {
    "reqId": "V5.4.4",
    "reqName": "Runner Egress Monitoring",
    "reqDescription": "Verify that outbound network traffic from CI/CD runners is monitored, and that an alert fires when a connection goes to an unexpected or unauthorized destination.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 2,
    "tags": [
      "monitoring",
      "network",
      "build"
    ]
  },
  {
    "reqId": "V5.4.5",
    "reqName": "Cloud Metadata Endpoint Access Restriction",
    "reqDescription": "Verify that only the specific processes that need it are allowed to query internal cloud metadata endpoints from a build agent, and that any other process doing so triggers an alert.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 2,
    "tags": [
      "network",
      "access-control",
      "monitoring",
      "build"
    ]
  },
  {
    "reqId": "V5.4.6",
    "reqName": "Cross-Process Memory Read Detection on Build Agents",
    "reqDescription": "Verify that one process reading another process's memory on a build agent is treated as abnormal and triggers an alert.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 3,
    "tags": [
      "monitoring",
      "build"
    ]
  },
  {
    "reqId": "V5.4.7",
    "reqName": "Publish Notification and Unexpected Release Investigation",
    "reqDescription": "Verify that publishing a new package version from an automated pipeline always sends a notification, and that any publish the team didn't expect gets investigated before it's trusted.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 1,
    "tags": [
      "monitoring",
      "deployment",
      "artifacts"
    ]
  },
  {
    "reqId": "V5.4.8",
    "reqName": "Runtime Cluster Workload Allowlisting",
    "reqDescription": "Verify that any workload appearing in a shared or system-level part of a runtime cluster is checked against an approved list, so anything deployed with stolen pipeline credentials gets caught quickly.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 3,
    "tags": [
      "monitoring",
      "access-control",
      "deployment"
    ]
  },
  {
    "reqId": "V5.4.9",
    "reqName": "Pipeline Definition Change Alerting",
    "reqDescription": "Verify that changes to CI/CD pipeline definitions, workflow files, and build configurations generate alerts and are logged with the identity of the actor who made the change.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 1,
    "tags": [
      "monitoring",
      "logging",
      "change-control"
    ]
  },
  {
    "reqId": "V5.4.10",
    "reqName": "Developer Endpoint Behavioral Anomaly Alerting",
    "reqDescription": "Verify that developer endpoints generate alerts when an installed extension, add-on, or tool bundle produces anomalous behavior, including network egress from test runners or build tools, reads of credential files outside the user session context, or process activity inconsistent with the approved purpose of the tool.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 3,
    "tags": [
      "endpoint",
      "monitoring",
      "developer-tools"
    ]
  },
  {
    "reqId": "V5.4.11",
    "reqName": "Prompt Injection Event Logging",
    "reqDescription": "Verify that prompt injection detection events are logged with full context including the input source, detected pattern or classification result, sanitization or blocking outcome, and the handling decision with rationale.",
    "stage": "Operate",
    "subCategory": "Detection & Monitoring",
    "level": 2,
    "tags": [
      "logging",
      "ai"
    ]
  },
  {
    "reqId": "V5.5.1",
    "reqName": "Agent Action Logging with Identity Context",
    "reqDescription": "Verify that agent actions are logged with identity context, permission scope, tool usage, and outcome.",
    "stage": "Operate",
    "subCategory": "Agent Observability and Logging",
    "level": 1,
    "tags": [
      "logging",
      "ai-agent",
      "identity",
      "ai"
    ]
  },
  {
    "reqId": "V5.5.2",
    "reqName": "Agent Secret Access Logging",
    "reqDescription": "Verify that secret access attempts by agents are logged.",
    "stage": "Operate",
    "subCategory": "Agent Observability and Logging",
    "level": 2,
    "tags": [
      "logging",
      "secrets",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.5.3",
    "reqName": "Agent Egress Destination Logging",
    "reqDescription": "Verify that outbound network destinations contacted by agent environments are logged.",
    "stage": "Operate",
    "subCategory": "Agent Observability and Logging",
    "level": 2,
    "tags": [
      "logging",
      "network",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.5.4",
    "reqName": "Tamper-Evident Agent Log Storage",
    "reqDescription": "Verify that agent activity logs are stored in tamper-evident or append-only systems with controlled access.",
    "stage": "Operate",
    "subCategory": "Agent Observability and Logging",
    "level": 3,
    "tags": [
      "logging",
      "integrity",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.5.5",
    "reqName": "Inter-Agent Communication Logging",
    "reqDescription": "Verify that inter-agent communications including delegated instructions, sub-agent invocations, and inter-agent responses are logged as distinct events with sufficient context to reconstruct the full delegation chain.",
    "stage": "Operate",
    "subCategory": "Agent Observability and Logging",
    "level": 3,
    "tags": [
      "logging",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.5.6",
    "reqName": "Agent Tool Invocation Forensic Logging",
    "reqDescription": "Verify that agent tool invocations, including invocations of MCP (Model Context Protocol) and tool servers, are logged with sufficient detail to reconstruct the request and response for forensic purposes.",
    "stage": "Operate",
    "subCategory": "Agent Observability and Logging",
    "level": 2,
    "tags": [
      "logging",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.6.1",
    "reqName": "Human Approval for Irreversible Agent Operations",
    "reqDescription": "Verify that agents are prevented from performing irreversible high-impact operations without explicit out-of-band human approval.",
    "stage": "Operate",
    "subCategory": "Blast Radius and Runtime Safeguards",
    "level": 1,
    "tags": [
      "change-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.6.2",
    "reqName": "Per-Identity Agent Rate Limits and Quotas",
    "reqDescription": "Verify that execution rate limits and action quotas are enforced per agent identity to prevent runaway automation.",
    "stage": "Operate",
    "subCategory": "Blast Radius and Runtime Safeguards",
    "level": 2,
    "tags": [
      "ai-agent",
      "access-control",
      "ai"
    ]
  },
  {
    "reqId": "V5.6.3",
    "reqName": "Outbound Data Volume Monitoring for Agents",
    "reqDescription": "Verify that outbound data volume from agent execution environments is monitored and threshold violations generate alerts.",
    "stage": "Operate",
    "subCategory": "Blast Radius and Runtime Safeguards",
    "level": 3,
    "tags": [
      "monitoring",
      "network",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.6.4",
    "reqName": "Agent Permission Ceiling Enforcement",
    "reqDescription": "Verify that the maximum permission scope achievable by any agent or agent chain is enforced and cannot be expanded through agent-initiated requests.",
    "stage": "Operate",
    "subCategory": "Blast Radius and Runtime Safeguards",
    "level": 3,
    "tags": [
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.6.5",
    "reqName": "Agent Credential Usage Reconciliation",
    "reqDescription": "Verify that agent credential usage is continuously reconciled against logged task scope and deviations generate alerts.",
    "stage": "Operate",
    "subCategory": "Blast Radius and Runtime Safeguards",
    "level": 3,
    "tags": [
      "secrets",
      "monitoring",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.6.6",
    "reqName": "Data Classification Controls on Prompt Logs",
    "reqDescription": "Verify that prompt inputs and outputs are logged with data classification controls applied to prevent sensitive data from being written to insecure log targets.",
    "stage": "Operate",
    "subCategory": "Blast Radius and Runtime Safeguards",
    "level": 2,
    "tags": [
      "logging",
      "ai"
    ]
  },
  {
    "reqId": "V5.6.7",
    "reqName": "Sensitive Data Exclusion from Agent Context",
    "reqDescription": "Verify that data classified as sensitive is technically excluded from agent context windows when not required for the assigned task and cannot appear in outputs transmitted to external endpoints.",
    "stage": "Operate",
    "subCategory": "Blast Radius and Runtime Safeguards",
    "level": 3,
    "tags": [
      "access-control",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.6.8",
    "reqName": "Runtime Behavioral Anomaly Detection for Agents",
    "reqDescription": "Verify that runtime behavioral monitoring detects anomalous agent activity including unexpected tool invocation sequences, unusual data access patterns, and execution timing anomalies, and that detected anomalies generate alerts.",
    "stage": "Operate",
    "subCategory": "Blast Radius and Runtime Safeguards",
    "level": 3,
    "tags": [
      "monitoring",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.7.1",
    "reqName": "AIBOM Drift Reconciliation",
    "reqDescription": "Verify that the deployed AI components (model version, prompt version, retrieval sources, tool servers, frameworks, endpoints) are reconciled against the approved AIBOM (AI Bill of Materials) and drift generates alerts.",
    "stage": "Operate",
    "subCategory": "AIBOM Drift and Runtime Reconciliation",
    "level": 3,
    "tags": [
      "provenance",
      "monitoring",
      "inventory",
      "ai"
    ]
  },
  {
    "reqId": "V5.7.2",
    "reqName": "AIBOM Retention for Audit and Forensics",
    "reqDescription": "Verify that AIBOM (AI Bill of Materials) records are retained and queryable for audits and forensics, including historical versions aligned to releases and deployments.",
    "stage": "Operate",
    "subCategory": "AIBOM Drift and Runtime Reconciliation",
    "level": 2,
    "tags": [
      "provenance",
      "logging",
      "ai"
    ]
  },
  {
    "reqId": "V5.7.3",
    "reqName": "Continuous Vulnerability Monitoring of AIBOM Components",
    "reqDescription": "Verify that AIBOM (AI Bill of Materials) components including models, agent frameworks, SDKs (Software Development Kits), and tool servers are continuously monitored against vulnerability feeds and that identified vulnerabilities trigger remediation workflows or block execution depending on severity classification.",
    "stage": "Operate",
    "subCategory": "AIBOM Drift and Runtime Reconciliation",
    "level": 2,
    "tags": [
      "monitoring",
      "provenance",
      "dependencies",
      "ai"
    ]
  },
  {
    "reqId": "V5.8.1",
    "reqName": "Pipeline-Specific Incident Response Plan",
    "reqDescription": "Verify that incident response plans are developed, maintained, and include procedures specific to pipeline security incidents.",
    "stage": "Operate",
    "subCategory": "Incident Response & Recovery",
    "level": 2,
    "tags": [
      "incident-response",
      "governance"
    ]
  },
  {
    "reqId": "V5.8.2",
    "reqName": "Incident Response Plan Testing",
    "reqDescription": "Verify that incident response plans are tested regularly to ensure effectiveness.",
    "stage": "Operate",
    "subCategory": "Incident Response & Recovery",
    "level": 3,
    "tags": [
      "incident-response",
      "testing"
    ]
  },
  {
    "reqId": "V5.8.3",
    "reqName": "Recovery Procedure Testing",
    "reqDescription": "Verify that pipeline recovery tests demonstrate recovery within the documented recovery time objective (RTO).",
    "stage": "Operate",
    "subCategory": "Incident Response & Recovery",
    "level": 3,
    "tags": [
      "incident-response",
      "testing"
    ]
  },
  {
    "reqId": "V5.8.4",
    "reqName": "Revoke-Before-Reissue Credential Rotation",
    "reqDescription": "Verify that when a credential is rotated because of an incident, the compromised credential is revoked before the replacement is activated, and within a defined SLO.",
    "stage": "Operate",
    "subCategory": "Incident Response & Recovery",
    "level": 2,
    "tags": [
      "secrets",
      "incident-response"
    ]
  },
  {
    "reqId": "V5.8.5",
    "reqName": "Post-Incident Review of the AI Control Stack",
    "reqDescription": "Verify that post-incident reviews for AI agent compromise events include evaluation of whether prompt controls, tool allowlists, system prompts, AIBOM entries, and detection thresholds require updates, and that identified gaps are tracked to remediation.",
    "stage": "Operate",
    "subCategory": "Incident Response & Recovery",
    "level": 3,
    "tags": [
      "incident-response",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.9.1",
    "reqName": "AI Agent Compromise Playbooks",
    "reqDescription": "Verify that incident response procedures include playbooks for AI agent compromise and prompt injection scenarios.",
    "stage": "Operate",
    "subCategory": "Incident Response for Agent Compromise",
    "level": 2,
    "tags": [
      "incident-response",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.9.2",
    "reqName": "Agent Identity Suspension and Credential Rotation",
    "reqDescription": "Verify that response procedures can suspend agent identities and rotate associated credentials without requiring full pipeline shutdown.",
    "stage": "Operate",
    "subCategory": "Incident Response for Agent Compromise",
    "level": 2,
    "tags": [
      "incident-response",
      "identity",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.9.3",
    "reqName": "Agent Activity Forensic Evidence Preservation",
    "reqDescription": "Verify that forensic procedures preserve sufficient evidence of agent activity (inputs, tool calls, accessed data classes, outputs, downstream effects) with data classification controls.",
    "stage": "Operate",
    "subCategory": "Incident Response for Agent Compromise",
    "level": 3,
    "tags": [
      "incident-response",
      "logging",
      "ai-agent",
      "ai"
    ]
  },
  {
    "reqId": "V5.9.4",
    "reqName": "Agent Compromise Playbook Exercises",
    "reqDescription": "Verify that agent compromise playbooks are exercised on a documented cadence and that gaps identified during exercises are tracked to remediation.",
    "stage": "Operate",
    "subCategory": "Incident Response for Agent Compromise",
    "level": 3,
    "tags": [
      "incident-response",
      "testing",
      "ai-agent",
      "ai"
    ]
  }
];
