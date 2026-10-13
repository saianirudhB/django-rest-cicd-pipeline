# This app intentionally has no models of its own -- it authenticates
# and exposes Django's built-in auth.User model via JWT (see views.py /
# serializers.py). Kept as an explicit module so Django's app-loading
# and `makemigrations` tooling behave normally.
