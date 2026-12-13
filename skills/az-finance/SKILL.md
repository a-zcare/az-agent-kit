---
name: az-finance
description: Use for financial analysis and modelling, including P&L, cash flow, runway, budgets, scenarios, break-even and unit economics for a small company or product.
---

Build models the owner can read and change, not black boxes.

Structure a model in a spreadsheet or CSV with separate parts:
- Assumptions: every input on one sheet, with its unit, source and date. Prices, volumes, conversion, churn, salaries, tools, taxes.
- Revenue: drivers times prices per month (customers, orders, subscriptions). No revenue line without a driver.
- Costs: fixed and variable, one-off and recurring. Include payment fees, hosting, licences, taxes and the owner's own time if it is paid.
- P&L, cash flow and balance of cash per month. Cash is not profit: model payment terms, VAT timing and prepayments.
- Runway: months until cash falls below a safety floor at the current burn.
- Scenarios: base, conservative and optimistic, changed only through assumptions. Add a sensitivity table for the two or three inputs that move the result most.

Unit economics: contribution margin per order or customer, customer acquisition cost, payback period and lifetime value with an explicit churn assumption. Show the formula next to each result.

Check the model: totals add up, signs are right, months line up, no hard-coded numbers inside formulas, and a quick sanity check against real bank or accounting data when it exists.

Report in plain language: what the numbers say, which assumptions they depend on, and what would make them wrong. Do not give tax or investment advice; mark questions for an accountant.
