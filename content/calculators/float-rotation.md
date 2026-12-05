{
  "title": "Float Rotation Calculator",
  "description": "Calculate trading volume relative to a user-supplied dated float estimate.",
  "layout": "calculator",
  "calc": "float-rotation",
  "fields": [
    {
      "id": "float",
      "label": "Estimated tradable float (shares)",
      "example": 1200000
    },
    {
      "id": "volume",
      "label": "Trading volume (shares)",
      "example": 18500000
    }
  ],
  "formula": "Float turnover = trading volume \u00f7 estimated float.",
  "example": "18.5 million volume divided by 1.2 million estimated float is 15.42\u00d7.",
  "limitations": "Repeated trades in the same shares mean turnover does not reveal unique holders or establish accumulation or distribution. Never substitute shares outstanding for float without an explicit estimate."
}
