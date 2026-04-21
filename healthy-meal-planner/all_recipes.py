from flask import render_template, request
from flask.views import MethodView
from recipes_data import RECIPES


class AllRecipes(MethodView):
    """Browse the full bundled recipe catalog with optional filtering by meal type."""

    def get(self):
        meal_filter = request.args.get('meal', '').lower()
        recipes = RECIPES
        if meal_filter and meal_filter != 'all':
            recipes = [r for r in RECIPES if r['meal_type'].lower() == meal_filter]
        return render_template(
            'all_recipes.html',
            recipes=recipes,
            meal_filter=meal_filter or 'all',
            total=len(RECIPES),
        )
