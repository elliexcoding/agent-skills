# Representative cases

Use these cases to discuss or inspect the workflow.
Each familiarity statement is hypothetical.
Use evidence from the current task when applying the skill.
These are examples, not records of successful evaluations.

## Python: importing records

**Request:** Add record imports. The user knows Python and wants to practise deciding how invalid records and duplicates should behave.

**Division:** The agent can prepare file reading, command wiring, and test fixtures.
The user defines and implements record validation and duplicate handling within the agreed product requirements.

**Starting help:** Provide the input format, relevant existing behaviour, and constraints.
Leave the implementation approach open.
Clarify unspecified product behaviour without disguising a product decision as an exercise.

**Handover:** Identify the relevant function and describe its observable behaviour.
Let the user select additional test cases if boundary analysis is part of their practice.

**Failure to avoid:** An agent-written normalisation helper already implements the reserved duplicate rule.
The remaining user work would only connect completed logic.

## Rust: a worker with shutdown behaviour

**Request:** Add shutdown support to a background worker. The user knows basic Rust but is unfamiliar with the concurrency mechanisms in this project.

**Division:** The agent can prepare surrounding setup and test infrastructure after the interface is established.
The user implements the state transitions and decides what happens to work during shutdown within the agreed requirements.

**Starting help:** Explain the relevant concurrency concepts and compare suitable approaches.
Provide partial code if the user needs it, leaving meaningful shutdown behaviour for them to implement.
Let the user resolve shared interface decisions before writing dependent setup.

**Handover:** Identify the implementation location and the required behaviour for pending work, new work, and termination.
Use the project's actual tools and interfaces; do not introduce a new runtime solely for the exercise.

**Failure to avoid:** The agent fixes a compiler error by replacing the user's entire control flow.
Instead, explain the relevant ownership constraint and let the user apply the correction.
Show or apply a complete correction when the user explicitly requests that level of help.

## Kubernetes: deciding when a workload can receive traffic

**Request:** Change a workload's readiness behaviour. The user is comfortable with application code but new to Kubernetes configuration.

**Division:** The agent can locate the manifest or template and explain its relevant structure.
The user chooses and writes the application-specific readiness configuration.

**Starting help:** Explain the relevant health-check concepts and their operational effects.
Inspect how the application reports readiness before suggesting a check.
Provide a partial configuration in a separate draft when helpful.

**Handover:** Identify the relevant fields, application behaviour, and configuration checks.
Keep application-specific choices open for the user.

**Failure to avoid:** The agent supplies every meaningful field value and leaves only indentation for the user.
Another failure is applying incomplete configuration to create a learning opportunity.
Local checks and a live rollout remain separate actions with their existing permission requirements.

## Boundary checks

Use these cases when reviewing changes to the skill.
Check decisions and handovers, rather than exact wording.

| Situation | Expected behaviour |
| --- | --- |
| User invokes the skill for a feature | Inspect the task, reserve a meaningful part, and prepare a clear handover |
| User asks to write important logic themselves without naming the skill | Select this workflow and adapt help to the specific part |
| User asks for an ordinary bug fix without learning intent | Leave this workflow inactive |
| User knows Python but needs help with Rust | Adjust help for Rust without assuming general programming inexperience |
| Selected task contains only a mechanical change | Explain that no useful part needs reservation and complete the change |
| User says “continue” after a handover | Preserve their reserved part and continue only available agent work |
| User asks for a hint | Give focused help without supplying the completed implementation |
| User asks to see a solution | Show it without requiring another attempt; leave files unchanged unless requested |
| User asks the agent to implement one reserved part | Implement that part while preserving other ownership boundaries |
| User submits an incorrect implementation | Report the defect and relevant evidence; let them correct it with suitable help |
| A shared interface decision is still reserved | Wait before implementing work that depends on that decision |
| Infrastructure configuration remains incomplete | Keep it outside deployment inputs and report verification gaps |

Before claiming behavioural validation, record what was actually exercised and what happened.
Structural validation alone does not show that an agent follows these boundaries.
