from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Card, Deck


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=False)

    class Meta(UserCreationForm.Meta):
        fields = ["username", "email"]


class DeckForm(forms.ModelForm):
    class Meta:
        model = Deck
        fields = ["name", "description"]


class CardForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ["question", "answer", "topic", "tags"]
        widgets = {"question": forms.Textarea(attrs={"rows": 3}),
                   "answer": forms.Textarea(attrs={"rows": 4})}
