{
  "title": "Baby Shelf Calculator",
  "description": "Estimate limited primary offering headroom under stated SEC assumptions.",
  "layout": "calculator",
  "calc": "baby-shelf",
  "fields": [
    {
      "id": "float",
      "label": "Non-affiliate public float market value ($)",
      "example": 24000000
    },
    {
      "id": "sold",
      "label": "Counted sales in prior 12 calendar months ($)",
      "example": 3000000
    },
    {
      "id": "capacity",
      "label": "Verified remaining registered capacity ($)",
      "example": 10000000
    }
  ],
  "formula": "Illustrative headroom = max(0, min(public float \u00f7 3 \u2212 counted sales, remaining registered capacity)).",
  "example": "A $24 million qualifying float and $3 million counted sales leave $5 million theoretical headroom if registered capacity is at least that high.",
  "limitations": "Only for an issuer actually relying on S-3 I.B.6 or F-3 I.B.5; not an eligibility determination. Public float is market value of non-affiliate equity, not shares or market cap. Use the applicable price within 60 days, correct derivative valuation and all counted sales; registration, eligibility and other offering restrictions may further limit sales. A float at or above $75 million is outside this simplified model."
}
