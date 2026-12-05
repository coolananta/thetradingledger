{
  "title": "Warrant Overhang Calculator",
  "description": "Model cash exercise of a single warrant series and its potential dilution.",
  "layout": "calculator",
  "calc": "warrant-overhang",
  "fields": [
    {
      "id": "shares",
      "label": "Existing shares outstanding",
      "example": 4000000
    },
    {
      "id": "quantity",
      "label": "Underlying common shares covered by warrants",
      "example": 2000000
    },
    {
      "id": "strike",
      "label": "Exercise price per underlying share ($)",
      "example": 2.5
    },
    {
      "id": "price",
      "label": "Assumed stock price ($)",
      "example": 4
    },
    {
      "id": "exercise",
      "label": "Assumed exercise percentage",
      "example": 100
    }
  ],
  "formula": "New shares = underlying shares \u00d7 exercise fraction; gross cash = new shares \u00d7 strike; intrinsic value = max(price \u2212 strike, 0) \u00d7 underlying shares.",
  "example": "Two million underlying shares exercised at $2.50 would raise $5 million gross and add two million shares.",
  "limitations": "Only cash exercise of a single series; excludes cashless exercise, caps, adjustments, expiry, registration and other restrictions. In the money does not establish exercise."
}
