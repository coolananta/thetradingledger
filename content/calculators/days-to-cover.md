{
  "title": "Days to Cover Calculator",
  "description": "Compare reported outstanding short positions to average daily volume.",
  "layout": "calculator",
  "calc": "days-to-cover",
  "fields": [
    {
      "id": "short",
      "label": "Reported short interest (shares)",
      "example": 1500000
    },
    {
      "id": "volume",
      "label": "Average daily trading volume (shares)",
      "example": 500000
    }
  ],
  "formula": "Days to cover = short interest shares \u00f7 average daily volume.",
  "example": "1.5 million short shares divided by 500,000 average daily volume yields three days.",
  "limitations": "Short interest is a dated position snapshot, not daily short-sale volume. This ratio does not forecast squeeze probability or actual time to exit."
}
