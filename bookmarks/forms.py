from django import forms
from feeds.models import Category
from .models import Bookmark


class BookmarkForm(forms.ModelForm):
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(), required=False,
        empty_label="Use the article's category", label='Category')
    note = forms.CharField(
        required=False, max_length=500, label='Note',
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Why did you save this? Anything to remember?'}))

    class Meta:
        model = Bookmark
        fields = ('note', 'category')

    def clean_note(self):
        note = (self.cleaned_data.get('note') or '').strip()
        if len(note) > 500:
            raise forms.ValidationError("Note cannot exceed 500 characters.")
        return note