from flask import request, render_template
from flask.views import MethodView
from collections import defaultdict
import re

from recipes_data import RECIPES


class FindRecipes(MethodView):
    """
    A Flask view responsible for finding recipes based on user dietary
    preferences from a built-in catalog of healthy recipes.

    It scores recipes against nutritional goals, classifies them by meal type,
    aggregates ingredients into a consolidated shopping list, and generates a
    weekly meal plan.
    """

    # Class-level state so a GET after a POST can re-render the last result.
    summaries = []
    meal_plan = {}
    shopping_list = {}

    # ----------------------------- scoring -----------------------------------

    def score_recipe(self, recipe, goals):
        """
        Scores a recipe based on nutritional content (and a popularity signal)
        compared to user-defined goals.

        :param recipe: A dictionary containing the recipe's details.
        :param goals: A dictionary of user-defined nutritional goals.
        :return: An integer score reflecting the recipe's alignment with the goals.
        """
        score = 0
        nutrition = recipe['nutritional_info']

        sentiment_score = recipe.get('sentiment_score', 0)
        sentiment_threshold = 0.1
        sentiment_weight = 1

        protein = float(nutrition.get('PROCNT', '0 g').split(' ')[0])
        if protein >= goals['Protein'] / 3:
            score += 1

        fats = float(nutrition.get('FAT', '0 g').split(' ')[0])
        if fats <= goals['Fats'] / 3:
            score += 1

        carbohydrates = float(nutrition.get('CHOCDF', '0 g').split(' ')[0])
        if carbohydrates >= goals['Carbohydrates'] / 3:
            score += 1

        fiber = float(nutrition.get('FIBTG', '0 g').split(' ')[0])
        if fiber >= goals['Fiber'] / 3:
            score += 1

        calories = float(nutrition.get('ENERC_KCAL', '0 kcal').split(' ')[0])
        if calories <= goals['Calories'] / 3:
            score += 1

        sugar = float(nutrition.get('SUGAR', '0 g').split(' ')[0])
        if sugar <= goals.get('Sugar', 30) / 3:
            score -= 1

        vitamin_c = float(nutrition.get('VITC', '0 mg').split(' ')[0])
        if vitamin_c >= goals.get('Vitamin C', 90) / 3:
            score += 1

        vitamin_d = float(nutrition.get('VITD', '0 µg').split(' ')[0])
        if vitamin_d >= goals.get('Vitamin D', 20) / 3:
            score += 1

        if sentiment_score > sentiment_threshold:
            score += sentiment_weight

        return score

    # ----------------------------- classification ----------------------------

    def classify_recipe(self, recipe):
        """Determine meal type from explicit field, falling back to title keywords."""
        meal = recipe.get('meal_type')
        if meal in ('Breakfast', 'Lunch', 'Dinner', 'Snack'):
            return meal
        title = recipe['title'].lower()
        if 'breakfast' in title:
            return 'Breakfast'
        if 'snack' in title:
            return 'Snack'
        if 'dinner' in title:
            return 'Dinner'
        if 'lunch' in title:
            return 'Lunch'
        return 'General'

    # ----------------------------- ingredient parsing ------------------------

    def parse_quantity(self, quantity_string):
        """Parse a quantity string like '2 cups' into (2.0, 'cups')."""
        match = re.match(r"(\d+(\.\d+)?)(\s*)([a-zA-Z]+)", quantity_string)
        if match:
            quantity = float(match.group(1))
            unit = match.group(4)
            return quantity, unit
        return 0, ""

    def aggregate_ingredients(self, recipes):
        """Combine ingredients from many recipes into a single shopping list."""
        shopping_list = defaultdict(float)
        for recipe in recipes:
            for ingredient_line in recipe['ingredients'].split(', '):
                parts = ingredient_line.split(' ')
                if len(parts) >= 3:
                    try:
                        quantity, unit = self.parse_quantity(parts[0] + ' ' + parts[1])
                        if quantity > 0:
                            ingredient = ' '.join(parts[2:])
                            shopping_list[(ingredient, unit)] += quantity
                    except ValueError:
                        continue
        return shopping_list

    # ----------------------------- filtering ---------------------------------

    def matches_diet(self, recipe, diet):
        """Loose matching of a recipe against a chosen diet label."""
        if not diet:
            return True
        diet = diet.lower()
        labels = [label.lower() for label in recipe.get('dietary_restrictions', [])]
        # 'vegan' implies 'vegetarian'
        if diet == 'vegetarian' and any(d in labels for d in ('vegetarian', 'vegan')):
            return True
        return diet in labels or diet.replace('-', ' ') in labels

    def has_excluded_ingredient(self, recipe, exclusions):
        """Return True if any excluded ingredient appears in the recipe."""
        if not exclusions:
            return False
        ingredients = recipe['ingredients'].lower()
        return any(ex.lower() in ingredients for ex in exclusions if ex)

    # ----------------------------- planning ----------------------------------

    def generate_weekly_meal_plan(self, recipes_summaries, goals, user_input):
        """Build a 7-day meal plan, picking the best-scoring recipes for each slot."""
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        meal_types = ['Breakfast', 'Lunch', 'Dinner', 'Snack']
        weekly_plan = {day: {meal: None for meal in meal_types} for day in days}

        classified_recipes = {meal: [] for meal in meal_types + ['General']}
        for recipe in recipes_summaries:
            classified_recipes[self.classify_recipe(recipe)].append(recipe)

        used_recipes = set()

        for day in weekly_plan:
            for meal_type in meal_types:
                if user_input == 'any' or user_input == '' or user_input == meal_type.lower():
                    available = [r for r in classified_recipes[meal_type] if r['title'] not in used_recipes]
                else:
                    available = [r for r in classified_recipes['General'] if r['title'] not in used_recipes]

                if not available:
                    # Allow reuse rather than leaving slots blank when the catalog is small.
                    available = list(classified_recipes[meal_type]) or list(classified_recipes['General'])

                if available:
                    scored = [(self.score_recipe(r, goals), r) for r in available]
                    best = max(scored, key=lambda x: x[0])[1]
                    weekly_plan[day][meal_type] = best
                    used_recipes.add(best['title'])

        all_recipes = [r for meals in weekly_plan.values() for r in meals.values() if r]
        shopping_list = self.aggregate_ingredients(all_recipes)
        formatted_shopping_list = {
            f"{ingredient} ({unit})": f"{quantity:.2f}"
            for (ingredient, unit), quantity in sorted(shopping_list.items())
        }
        return weekly_plan, formatted_shopping_list

    # ----------------------------- request handlers --------------------------

    def post(self):
        """Handle the user's preferences form and produce the meal plan."""
        diet = request.form.get('diet', '').strip()
        exclusions_raw = request.form.get('exclusions', '')
        exclusions = [e.strip() for e in exclusions_raw.split(',') if e.strip()]
        meal_type = request.form.get('mealType', '').strip().lower()

        # Filter the bundled catalog.
        filtered = [
            r for r in RECIPES
            if self.matches_diet(r, diet) and not self.has_excluded_ingredient(r, exclusions)
        ]

        # Build summaries shaped like the original Edamam pipeline.
        FindRecipes.summaries = [
            {
                "title": r['title'],
                "image": r.get('image', '🍽️'),
                "ingredients": r['ingredients'],
                "instructions": r['instructions'],
                "dietary_restrictions": ', '.join(r.get('dietary_restrictions', [])),
                "nutritional_info": r['nutritional_info'],
                "sentiment_score": r.get('sentiment_score', 0),
                "recipeId": r['id'],
                "meal_type": r.get('meal_type', 'General'),
            }
            for r in filtered
        ]

        nutritional_goals = {
            'Protein': 150,
            'Fats': 70,
            'Carbohydrates': 300,
            'Fiber': 30,
            'Calories': 2000,
            'Sugar': 50,
            'Vitamin C': 90,
            'Vitamin D': 20,
        }

        FindRecipes.meal_plan, FindRecipes.shopping_list = self.generate_weekly_meal_plan(
            FindRecipes.summaries, nutritional_goals, meal_type
        )

        return render_template(
            'find_recipes.html',
            meal_plan=FindRecipes.meal_plan,
            recipes=FindRecipes.summaries,
            shopping_list=FindRecipes.shopping_list,
            selected_diet=diet,
            selected_exclusions=exclusions_raw,
            selected_meal=meal_type,
        )

    def get(self):
        """Render the form, optionally with the previously-computed result."""
        return render_template(
            'find_recipes.html',
            meal_plan=FindRecipes.meal_plan,
            recipes=FindRecipes.summaries,
            shopping_list=FindRecipes.shopping_list,
        )
