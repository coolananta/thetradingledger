{
  "title": "Short Locate Cost Calculator",
  "description": "Calculate gross and net short-sale P&L including locate costs and other fees.",
  "layout": "calculator",
  "calc": "short-locate-cost",
  "fields": [
    {
      "id": "shares",
      "label": "Executed short shares",
      "example": 1000
    },
    {
      "id": "located",
      "label": "Shares paid to locate",
      "example": 1500
    },
    {
      "id": "entry",
      "label": "Short entry ($)",
      "example": 5
    },
    {
      "id": "cover",
      "label": "Cover price ($)",
      "example": 4.5
    },
    {
      "id": "locate",
      "label": "Locate fee per located share ($)",
      "example": 0.08
    },
    {
      "id": "fees",
      "label": "Other total fees ($)",
      "example": 10
    }
  ],
  "formula": "Cost = located shares \u00d7 fee + other fees; gross = executed shares \u00d7 (entry \u2212 cover); break-even cover = entry \u2212 cost \u00f7 executed shares.",
  "example": "Locating 1,500 shares at $0.08 costs $120 even if only 1,000 are executed. With $10 other fees, the break-even cover is $4.87.",
  "limitations": "Include borrow charges, commissions, slippage and other fees where relevant. Assumes one completed short trade; a negative break-even cover cannot be reached with a nonnegative stock price."
}
