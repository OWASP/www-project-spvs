# Who SPVS Is For

SPVS is written for everyone responsible for building, running or assuring a software
delivery pipeline. Different roles use it differently.

## Platform and DevOps engineers

You get a concrete backlog instead of "harden the pipeline". Each control names a
condition you can verify and close, so a vague mandate becomes a finite list of tickets.

Start with the Level 1 controls in [Integrate](stages.md#v3-integrate-ci); it is the
largest stage and usually where the gaps are.

## Application security teams

You get a shared vocabulary with the people who own the pipeline. "We fail V3.13.13" is
a conversation with an obvious next step; "your SBOM story is weak" is not.

Control IDs are stable within a release and traceable across releases, so findings
survive from one assessment to the next.

## Auditors and compliance teams

Every control carries mappings to NIST SP 800-53 Rev. 5, and most carry NIST SSDF
(SP 800-218 v1.1) and OWASP Top 10 CI/CD Security Risks references. Pipeline evidence
slots into a framework the organization already reports against rather than sitting
beside it as a separate exercise.

Cite controls with the version prefix (`v2.0-V1.1.1`) so references stay unambiguous as
the standard evolves.

## Security testers and red teams

The control set doubles as a map of where pipelines are weak. The AI-specific
sub-categories in particular (agent runtime isolation, prompt input classification,
deterministic tool authorization) describe attack surface that most pipeline threat
models have not caught up with.

## Engineering leadership

The three levels give you a maturity scale you can plan and budget against. Level 1 is
the baseline every team should meet, Level 2 is the target for most organizations, and
Level 3 is for regulated or high-risk environments.

Because levels are cumulative and each control is marked at the lowest level where it
applies, "we are at Level 1 across all five stages" is a meaningful, measurable
statement.

## Vendors and procurement

Controls are vendor-neutral by design; they describe the property to verify, not the
product that verifies it. That makes SPVS usable as a baseline in supplier questionnaires
and as a reference when evaluating pipeline tooling.

## Where to go next

- [How to Use SPVS](../2.0/OWASP_SPVS_How_To_Use_SPVS.md): the adoption walkthrough
- [The five stages](stages.md): what each stage covers
- [How SPVS compares](comparison.md): where it sits against SLSA, SSDF and others
- [SPVS Toolkit](../toolkit/README.md): the audit workbook and the other reference
  tools, whichever role you came here as
