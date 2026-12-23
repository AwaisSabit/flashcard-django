from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("register/", views.register, name="register"),
    path("login/", LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("decks/", views.deck_list, name="deck_list"),
    path("decks/new/", views.deck_create, name="deck_create"),
    path("decks/<int:pk>/", views.deck_detail, name="deck_detail"),
    path("decks/<int:pk>/edit/", views.deck_update, name="deck_update"),
    path("decks/<int:pk>/delete/", views.deck_delete, name="deck_delete"),
    path("decks/<int:deck_pk>/cards/new/", views.card_create, name="card_create"),
    path("cards/<int:pk>/edit/", views.card_update, name="card_update"),
    path("cards/<int:pk>/delete/", views.card_delete, name="card_delete"),
    path("search/", views.search_cards, name="search"),
    path("review/", views.review, name="review"),
    path("review/deck/<int:deck_pk>/", views.review, name="review_deck"),
    path("review/card/<int:pk>/grade/", views.grade_card, name="grade_card"),
    path("progress/", views.progress, name="progress"),
]
