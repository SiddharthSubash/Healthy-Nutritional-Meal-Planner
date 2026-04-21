from flask import render_template
from flask.views import MethodView


class Index(MethodView):
    """
    A view that handles requests for the index page of the application.

    The Index view responds to a GET request by serving the main landing page
    of the application, typically containing navigation and information about
    the application.
    """

    def get(self):
        """Render the index page upon a GET request."""
        return render_template('index.html')
