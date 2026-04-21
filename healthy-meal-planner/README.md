# GreenPlate — Healthy Meal Planner

A small Flask web app that helps you plan a week of healthy meals.
Pick a diet, exclude any ingredients you'd rather avoid, and choose a meal focus
— the app returns scored recipes, a 7-day meal plan, and a consolidated
shopping list.

This version is **fully self-contained**: it ships with a built-in catalog of
20 healthy recipes and uses no external APIs (no Edamam, no Google Cloud
Natural Language).

## Project structure

```
healthy-meal-planner/
├── app.py              # Flask entry point + URL rules
├── index.py            # Index (home) view
├── find_recipes.py     # Scoring, classification, plan + shopping list
├── all_recipes.py      # Browse the full bundled catalog
├── recipes_data.py     # 20 sample recipes (the data source)
├── templates/
│   ├── layout.html
│   ├── index.html
│   ├── find_recipes.html
│   └── all_recipes.html
├── static/
│   └── style.css
├── requirements.txt
├── Dockerfile
└── .dockerignore
```

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

The app starts on http://localhost:8080.

## Run with Docker

```bash
docker build -t greenplate .
docker run --rm -p 8080:8080 greenplate
```

## Deploy

It's a plain WSGI app — deploy it anywhere that runs Python (Render, Fly.io,
Railway, a VPS, AWS App Runner, GCP Cloud Run, etc.). The container's start
command is `gunicorn --bind :$PORT --workers 1 --threads 8 app:app`.

## How the scoring works

`find_recipes.py` keeps the same algorithm shape as the original project:

- **`score_recipe`** rewards protein, fiber, complex carbs, vitamin C/D, and a
  positive popularity (`sentiment_score`) signal; penalizes excess sugar.
- **`classify_recipe`** sorts each recipe into Breakfast / Lunch / Dinner /
  Snack.
- **`aggregate_ingredients`** parses ingredient lines like `"1 cup quinoa"`
  and sums identical items across the week into one shopping list.
- **`generate_weekly_meal_plan`** picks the highest-scoring unused recipe for
  each day and meal slot.

## Customising the catalog

Add or remove recipes in `recipes_data.py`. Each recipe needs:

```python
{
    "id": "r21",
    "title": "...",
    "meal_type": "Lunch",          # Breakfast | Lunch | Dinner | Snack
    "image": "🥗",                 # any short string / emoji
    "ingredients": "1 cup quinoa, 1 cup chickpeas, ...",
    "instructions": "...",
    "dietary_restrictions": ["Vegan", "Gluten-Free"],
    "nutritional_info": {
        "ENERC_KCAL": "520 kcal", "PROCNT": "20 g", "FAT": "20 g",
        "CHOCDF": "65 g", "FIBTG": "11 g", "SUGAR": "6 g",
        "VITC": "18 mg", "VITD": "0 µg",
    },
    "sentiment_score": 0.8,        # -1..1, higher = more popular
}
```
