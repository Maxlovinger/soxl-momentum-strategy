# Analysis

## Research Walkthrough

This notebook-style markdown file is a short narrative version of the repo.

### Question

Can a simple, cost-aware intraday momentum rule survive on a small account when traded on high-beta leveraged ETFs?

### What the broader lab found first

- Most baseline intraday systems on `SPY` failed after costs.
- More indicators did not help.
- Lower trade count helped more than signal complexity.

### What changed the result

- Moving into a Concretum-style momentum family
- Requiring fair-value confirmation
- Evaluating less often
- Testing leveraged ETFs instead of staying locked to `SPY`

### What held up in this standalone repo

- The recent-window intraday logic stayed positive on `SOXL`, `FNGU`, and `TQQQ`.
- The standalone reproduction stayed close enough to the archived source results to support the same conclusion.
- The daily adaptation failed hard, which clarified the scope of the edge.

### Practical takeaway

This is a promising intraday research result, not a finished live-trading system.
