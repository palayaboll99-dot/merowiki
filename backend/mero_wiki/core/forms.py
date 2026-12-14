from django import forms

from .models import Features


class ProfessionalForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk or not self.instance.cover_photo:
            self.fields["cover_photo"].required = True

    class Meta:
        model = Features
        fields = [
            "category",
            "name",
            "profile",
            "cover_photo",
            "work_photo_1",
            "work_photo_2",
            "work_photo_3",
            "work_photo_4",
            "work_photo_5",
            "phone",
            "description",
            "location",
            "is_available",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }
