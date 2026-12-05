{
  "title": "Share Dilution Calculator",
  "description": "Compare post-financing share count and existing ownership dilution.",
  "layout": "calculator",
  "calc": "share-dilution",
  "fields": [
    {
      "id": "shares",
      "label": "Existing shares outstanding",
      "example": 4000000
    },
    {
      "id": "new",
      "label": "New common shares issued",
      "example": 2000000
    }
  ],
  "formula": "Expanded shares = existing + new; expansion = new \u00f7 existing; ownership dilution = new \u00f7 expanded.",
  "example": "Four million outstanding plus two million newly issued means 50% share expansion and 33.33% relative ownership dilution.",
  "limitations": "Assumes a single class of common shares with no other changes. Ownership dilution is not a prediction of price decline."
}
