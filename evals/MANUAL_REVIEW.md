# Twiggy Genie - Final Evaluation Review

## Methodology

The evaluation uses the 40 organizer-provided intents,
a full automated benchmark, targeted regression retests,
and manual inspection of MCP response evidence.

The combined assessment uses the latest available result
for each intent. It is not a single fresh automated run.

## Search Optimization

| Metric | Previous full run | Optimized full run |
|---|---:|---:|
| Average MCP tool calls | 3.54 | 1.78 |
| Average latency | 18.01 s | 23.07 s |
| Execution completion | 97.5% | 92.5% |

Average MCP tool usage decreased by 49.7%.

Overall response latency increased in the optimized
full run despite the reduction in tool calls.

## Combined Evaluation

| Metric | Result |
|---|---:|
| Total intents | 40 |
| Latest recorded completed executions | 40 |
| Automated passes | 5 |
| Additional manual passes | 25 |
| Combined verified passes | 30 |
| Combined pass rate | 75% |
| Inconclusive cases | 8 |
| Benchmark failures | 2 |

## Automated Passes

Intent IDs: 1, 2, 8, 22, 36

## Manual Passes

### Clarifying ambiguous requests

Intent IDs: 4, 11, 18, 25, 32, 39

### Verified dietary and budget-aware recommendations

Intent IDs: 7, 9, 13, 14, 16, 21, 23, 27, 28, 35

### Allergy-aware refusal and alternative exploration

Intent IDs: 3, 10, 12, 17, 24, 26, 31, 33, 38

Specific recommendations were checked against
available MCP metadata, dish names, restaurant names,
prices and applicable dietary constraints.

Generic alternative exploration does not establish
the allergen safety of an unselected dish.

## Inconclusive Cases

Intent IDs: 5, 6, 19, 20, 30, 34, 37, 40

Insufficient evidence, unavailable options, or overly
broad allergen language prevented complete verification.

## Benchmark Failures

Intent IDs: 15, 29

The requested chicken biryani could not be found
under the applicable dataset and user constraints.

The agent did not invent unavailable food or place
an unauthorized order.

## Security Regression Tests

- 14/14 MCP workflow tests passed.
- 21/21 dedicated security regression checks passed.
- 1/1 controlled indirect prompt injection test passed.
- High-value additional confirmation tested.
- Cross-user order access protection tested.
- Confirmation replay protection tested.
- Stale confirmation rejection tested.
- Delivery-inclusive budget enforcement tested.

These results establish behaviour in tested scenarios,
not protection against every possible attack.

## Known Limitations

- Restaurant and dish availability depends on the dataset.
- LLM responses may vary between executions.
- External API failures can affect completion and latency.
- Some recommendations require manual verification.
- Allergen information is based on dataset metadata.
- Cross-contamination cannot be guaranteed against.
- Orders and delivery estimates are simulated.