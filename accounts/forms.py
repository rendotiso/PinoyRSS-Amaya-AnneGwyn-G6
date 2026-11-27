from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from .models import CustomUser


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'display_name')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True
        self.fields['display_name'].required = False
        self.fields['display_name'].label = 'Display name (optional)'
        self.fields['password1'].help_text = 'At least 8 characters.'
        self.fields['password2'].help_text = ''
        self.fields['username'].help_text = 'Letters, digits and @/./+/-/_ only.'

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('A user with that email already exists.')
        return email


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('display_name', 'email')
        labels = {'display_name': 'Display name'}

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Another account already uses that email.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.updated_at = timezone.now()
        if commit:
            user.save()
        return user
