from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Card, Deck


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=False)

    class Meta(UserCreationForm.Meta):
        fields = ["username", "email"]


class DeckForm(forms.ModelForm):
    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    class Meta:
        model = Deck
        fields = ["name", "description"]

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        owner = self.owner or (self.instance.owner if self.instance.pk else None)
        if owner is not None:
            clash = Deck.objects.filter(owner=owner, name__iexact=name)
            if self.instance.pk:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise forms.ValidationError("You already have a deck with this name.")
        return name


class CardForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ["question", "answer", "topic", "tags"]
        widgets = {"question": forms.Textarea(attrs={"rows": 3}),
                   "answer": forms.Textarea(attrs={"rows": 4})}
