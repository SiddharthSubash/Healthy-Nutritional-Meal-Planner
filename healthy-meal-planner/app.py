'''
The healthy food App which allows you to select your dietary_restrictions,
choose your meal type (breakfast, lunch, dinner, snack)
along with excluding ingredients which you may be allergic to/dislike
and suggests a healthy food/meal plan for the week.

Routes:
  - `/`: Serves the landing page of the application with navigation links to other views.
  - `/find_recipes`: The FindRecipes view handles requests to "/find_recipes" and supports both GET and POST methods.
  - `/all_recipes`: Browse the full bundled recipe catalog.
'''

import os
import flask
from index import Index
from find_recipes import FindRecipes
from all_recipes import AllRecipes

app = flask.Flask(__name__)

app.add_url_rule('/',
                 view_func=Index.as_view('index'),
                 methods=["GET"])
app.add_url_rule('/find_recipes',
                 view_func=FindRecipes.as_view('find_recipes'),
                 methods=["GET", 'POST'])
app.add_url_rule('/all_recipes',
                 view_func=AllRecipes.as_view('all_recipes'),
                 methods=["GET"])

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port, debug=True)
