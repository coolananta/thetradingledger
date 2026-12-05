{
  "title": "ATM Offering Calculator",
  "description": "Model conditional share issuance at an assumed average sale price.",
  "layout": "calculator",
  "calc": "atm-offering",
  "fields": [
    {
      "id": "shares",
      "label": "Existing shares outstanding",
      "example": 4000000
    },
    {
      "id": "capacity",
      "label": "Assumed gross sale amount ($)",
      "example": 10000000
    },
    {
      "id": "price",
      "label": "Assumed average sale price ($)",
      "example": 2.5
    }
  ],
  "formula": "Potential shares = gross amount \u00f7 sale price; ownership dilution = potential shares \u00f7 expanded shares.",
  "example": "A hypothetical $10 million sale at $2.50 produces four million new shares before fees.",
  "limitations": "Not actual issuance, remaining ATM capacity or a forecast. Sale prices, restrictions, fees and market conditions can change."
}
