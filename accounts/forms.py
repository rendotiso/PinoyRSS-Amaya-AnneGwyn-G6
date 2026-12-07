from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from .models import CustomUser


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'display_name')

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("A user with that email already exists.")
        return email

    def clean_display_name(self):
        name = (self.cleaned_data.get('display_name') or '').strip()
        if len(name) > 150:
            raise forms.ValidationError("Display name must be 150 characters or fewer.")
        return name


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('email', 'display_name')

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("A user with that email already exists.")
        return email

    def clean_display_name(self):
        return (self.cleaned_data.get('display_name') or '').strip()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.updated_at = timezone.now()
        if commit:
            user.save()
        return user