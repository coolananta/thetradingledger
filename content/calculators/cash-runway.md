{
  "title": "Cash Runway Calculator",
  "description": "Estimate historical operating-burn runway from dated cash and cash flow.",
  "layout": "calculator",
  "calc": "cash-runway",
  "fields": [
    {
      "id": "cash",
      "label": "Cash and equivalents ($)",
      "example": 3800000
    },
    {
      "id": "burn",
      "label": "Operating cash outflow over period ($)",
      "example": 2400000
    },
    {
      "id": "months",
      "label": "Period length in months",
      "example": 3
    }
  ],
  "formula": "Monthly burn = period outflow \u00f7 months; runway = cash \u00f7 monthly burn.",
  "example": "Cash of $3.8 million and $2.4 million outflow over three months implies 4.75 months of runway from the cash observation date.",
  "limitations": "Excludes future financing, changes in burn, restricted cash, debt repayment and commitments. Positive operating cash flow does not imply infinite runway."
}
