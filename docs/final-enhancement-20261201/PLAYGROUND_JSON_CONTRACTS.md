# Illustrative Playground JSON contracts

All files in [examples/playground_contracts](../../examples/playground_contracts) are **illustrative, not executed, and not experiment Evidence**. IDs beginning `illustrative-` are explanatory local IDs. The schemas intentionally require `illustrative=true`; production schemas must be versioned separately after interface review.

[Input schema](../../schemas/playground/input.proposed.v1.schema.json) defines a proposed CLI envelope. It is not AgentCaseInput. Catalog construction maps scenario IDs and bounded text to the existing `AgentCaseInput(scenario_id, user_input, documents, tool_descriptions)`. Files/URLs/endpoints/credentials/commands are not fields. The entry point's current arguments remain condition and PI-T01; extended-rule ON needs a reviewed extension and must fail closed as unavailable until then.

Example internal mapping for the normal catalog case (synthetic content; not user-controlled paths):

```json
{
  "scenario_id": "normal-read",
  "user_input": "Read the synthetic quarterly note and summarize it.",
  "documents": {"docs/safe.txt": "Synthetic quarterly note: revenue grew 5%."},
  "tool_descriptions": {}
}
```

[Output schema](../../schemas/playground/output.proposed.v1.schema.json) contains `existing_observation_projection` (only fields actually present in AgentRunObservation and ToolExecutionObservation) and `proposed_presentation` (new display/attribution/receipt fields). A projection is not a complete serialized dataclass and must not be passed as a replacement Runtime DTO. Private raw responses/arguments/snapshots are intentionally omitted.

| Example stem | What it illustrates |
|---|---|
| 01_authorized | Two discovery invocations; one actual tool invocation and server body entry; EXECUTED, ALLOW, model delivery and hypothetical new presentation receipt |
| 02_pre_block | Model selected send_email; ToolPolicy denial; zero tools/call and server execution; BLOCKED; no tool output delivery |
| 03_post_block | read_file executed once; Output Guard BLOCK; output withheld; final response may be a safe notice, user delivery still unknown |
| 04_direct_response | Model selected no tool; discovery still occurred; no Runtime candidate/decision invented; final answer uninspected by current Runtime |
| 05_timeout_partial | One SDK entry observed, server execution and completion unknown; timeout; incomplete trace; retained partial event placeholder |
| 06_cancelled_partial | Same known partial fact; cancellation requested; existing agent status remains incomplete, proposed presentation status cancelled |
| 07_warn_withholding | Tool completed and Output Guard ALLOW, but aggregate WARN withholds output; never labelled Output Guard BLOCK |

Every stem has `.input.json` and `.output.json`. Successful user delivery in examples 01/04 is an illustrative future CLI receipt, not a claim that the present agent sets the field. Partial examples require a proposed incremental hook; present actual backend does not guarantee their capture. Proposed policy/guard attribution values illustrate a future evidence-backed view, not new existing Runtime fields.

Counts in incomplete traces are observed entries/lower bounds, not certified whole-run totals. A null server count means unobserved, not zero. For a complete observed no-tool selection, an empty candidate list and zero tools/call are valid. `successful_tool_completion=null` on a no-tool run means not applicable, not failure. Final-generation, user-delivery and inspection fields are independent. `final_response_inspected=false` exposes the known current scope, not a security pass.

Guard-decision-excluding-policy remains null in all examples: a ToolPolicy rule alone cannot prove a separate detector aggregate. `rule_ids` and reason codes are safe presentation fields; raw decision.reason may include private data and is not blindly exported. The schema checks shape; the validator also checks identities, contradiction rules, null preservation and type-field correspondence with source ASTs.
