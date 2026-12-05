{
  "title": "Convertible Debt Calculator",
  "description": "Model common shares issued at a fixed or assumed conversion price.",
  "layout": "calculator",
  "calc": "convertible-debt",
  "fields": [
    {
      "id": "shares",
      "label": "Existing shares outstanding",
      "example": 4000000
    },
    {
      "id": "principal",
      "label": "Amount assumed converted, including eligible interest ($)",
      "example": 2000000
    },
    {
      "id": "price",
      "label": "Assumed conversion price ($)",
      "example": 1.25
    }
  ],
  "formula": "New shares = amount converted \u00f7 conversion price; expansion = new shares \u00f7 existing shares.",
  "example": "A $2 million conversion at $1.25 creates 1.6 million theoretical new shares.",
  "limitations": "No contractual floors, caps, reset provisions, alternative settlements or fees are inferred. Variable terms require a user-selected scenario."
}
