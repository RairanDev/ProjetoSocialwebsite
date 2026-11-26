
from django import forms
from .models import Image
import requests
from django.core.files.base import ContentFile
from django.utils.text import slugify
from urllib.parse import urlparse
from io import BytesIO
from PIL import Image as PILImage
from PIL import UnidentifiedImageError


class ImageCreateForm(forms.ModelForm):
    class Meta:
        model = Image
        fields = ['title', 'url', 'description']
        widgets = {
            'url': forms.HiddenInput,
        }

    def clean_url(self):
        url = self.cleaned_data['url']
        path = urlparse(url).path
        extension = path.rsplit('.', 1)[-1].lower()
        valid_extensions = ['jpg', 'jpeg', 'png']

        if extension not in valid_extensions:
            raise forms.ValidationError(
                'The given URL does not match valid image extensions'
            )

        return url

    def save(self, force_insert=False, force_update=False, commit=True):
        image = super().save(commit=False)
        image_url = self.cleaned_data['url']
        name = slugify(image.title)

        path = urlparse(image_url).path
        extension = path.rsplit('.', 1)[-1].lower()
        image_name = f'{name}.{extension}'

        try:
            response = requests.get(
                image_url,
                headers={
                    'User-Agent': 'DjangoBookmarks/1.0 (image bookmarking project)'
                },
                timeout=20
            )
            response.raise_for_status()
        except requests.RequestException as e:
            raise forms.ValidationError(
                f'Could not download the image: {e}'
            )

        content_type = response.headers.get('Content-Type', '').lower()

        if not content_type.startswith('image/'):
            raise forms.ValidationError(
                'The URL did not return an image.'
            )

        try:
            downloaded_image = PILImage.open(BytesIO(response.content))
            downloaded_image.verify()
        except (UnidentifiedImageError, OSError):
            raise forms.ValidationError(
                'The downloaded file is not a valid image.'
            )

        image.image.save(
            image_name,
            ContentFile(response.content),
            save=False
        )

        if commit:
            image.save()

        return image
