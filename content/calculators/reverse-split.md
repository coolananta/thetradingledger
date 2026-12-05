{
  "title": "Reverse Stock Split Calculator",
  "description": "Convert historical prices and share quantities across a reverse split.",
  "layout": "calculator",
  "calc": "reverse-split",
  "fields": [
    {
      "id": "price",
      "label": "Pre-split price ($)",
      "example": 0.31
    },
    {
      "id": "shares",
      "label": "Pre-split shares",
      "example": 30000000
    },
    {
      "id": "ratio",
      "label": "Reverse split ratio (1 for N)",
      "example": 30
    }
  ],
  "formula": "Post-split price = old price \u00d7 N; shares = old shares \u00f7 N.",
  "example": "A 1-for-30 split converts $0.31 to $9.30 and 30 million shares to one million theoretical shares.",
  "limitations": "Fractional shares, cash-in-lieu, contractual warrant adjustments and subsequent issuances may differ. Apply consecutive splits by multiplying ratios."
}
